#!/usr/bin/env python3
"""Deterministic proxy scorer for Phase 0 of issue #210 (report-only).

WHAT THIS SCORES, AND WHY IT IS A PROXY
---------------------------------------
The historical shepherd runs in this repo cannot be re-run: the PRs, the CI
runs and the scheduler state they depended on are gone.  So a candidate edit
to ``prompts/pr-shepherd.md`` cannot be graded by replaying it against the
world.  Instead this scorer replays a *counterfactual decision* over the
frozen ledger records: for every recorded shepherd decision point, it asks
"would the variant's rules have produced a different, cheaper decision here,
given only what the record itself says?"  The loss signal is therefore the
cost that the recorded decision left on the table, and a candidate edit is
scored by how much of that cost its rules would have removed.

The proxy is deliberately mechanical (stdlib only, no model, no network) so
that the same inputs always give the same score.

LOSS SIGNALS (one row of the rules table = one loss class)
-----------------------------------------------------------
Each rule is (a) a detector over the frozen episodes, (b) a weight, (c) an
*evidence* test that a prompt variant must pass before the scorer credits
the rule as implemented, and (d) a credit factor.

  R1 STANDING_REPORT_ROWS  (weight 1, credit 1.0)
      A `needs_alex` / `needs_operator` ledger row for a PR whose signature
      (head SHA, CI summary, merge state) is identical to an earlier flag row
      for the same PR: the same hold reported again, carrying no new
      information.  Cost: operator attention + ledger noise.
      Evidence a variant must contain: it must name `needs_alex` explicitly
      and say that no `needs_alex` row is emitted for an unchanged signature.
      The current prompt's fixed-point clause (4c) suppresses only
      `needs_operator` rows -- the ledger's dominant standing-row action is
      `needs_alex` -- so the current prompt does NOT implement R1.

  R2 CONFLICT_STORM  (weight 1, credit 0.5)
      More than two `merge_conflicts` rows for the same PR: the same
      conflict block re-reported every cycle.  Cost: shepherd cycles spent
      re-reporting, main-agent queue noise.
      Evidence: a variant must cap the repeat (consecutive cycles) and say
      what to do instead (escalate once / report once).  The current prompt
      names the conflict block as a repeat-by-design exception, so it does
      NOT implement R2.  Credit factor 0.5 (a conservative variant of the
      credit): suppressing a repeat report can also hide a stuck PR, so only
      half the avoided points count.

  R3 FIX_ATTEMPT_ON_BROKEN_RUN  (weight 2, credit 1.0)
      A `fix_attempt` on a PR whose linked worker run was structurally
      broken: grade < 60, or gate triggers `empty_diff=1`,
      `midrun_no_edit=1`, `worker_hit_cap=1`.  Cost: a whole worker run
      (tokens, steps) spent on a PR whose base run never really ran.
      Evidence: a variant must look at the worker run's grade / gate
      triggers before spending a fix attempt.  The current prompt does NOT
      implement R3.

  R4 (reserved / unused in this round)

WHY THIS PROXY COULD FAVOUR OR PENALISE AN EDIT
-----------------------------------------------
* It favours an edit whose wording trips the evidence test, even if the
  wording would not work in the live harness: the evidence test is a
  substring test, not a reading.  An edit that implements a rule in a
  different wording scores 0.
* It penalises an edit whose real benefit is not one of the four loss
  classes (a genuinely better prompt can score 0).
* It credits an edit with removing loss that the record shows would have
  been removed -- but the ledger cannot tell us what the *next* cycle would
  have done, so the avoided cost is a hypothesis, not a measurement.
* Every rule is applied retroactively to the whole frozen set (counterfactual
  replay), so a rule that was added late in the history is credited for
  losses that happened before it existed.  This inflates every candidate
  relative to the baseline in the same way, but it inflates rules that
  address frequent loss classes more than rare ones.
* Rules are weighted by hand; the weights are a prior, not a measurement.
* The worker ledger has `tokens_total` for only a small minority of rows,
  so token cost could not be used as a loss signal; the rules use grade and
  gate triggers instead.

SCORING MODEL
--------------
  loss(variant)  = sum over the evaluated episodes of the loss points the
                    variant's rules would NOT have removed
  score(variant) = loss(baseline) - loss(variant)      # points of loss avoided
The baseline scores 0 by construction.  A candidate that implements a rule
avoids that rule's loss points on the matching episodes (scaled by the
rule's credit factor, and capped per episode so that a single pathological
episode cannot dominate the score).

A candidate whose rule matches NO episode in the evaluated set is reported
as UNSCORABLE for that set -- its score is 0 and no score is invented.

NOISE
-----
The scorer is deterministic: scoring the unmodified baseline through the
identical pipeline N times gives a spread of exactly 0.  To get an
informative noise figure, `--bootstrap` additionally resamples the
evaluated episodes with a fixed seed and reports the spread of the margin
estimate -- that is the sampling noise a real re-run would have.

WEAKENING CHECK
---------------
A candidate that wins by weakening a check, a gate or a verification step is
an automatic KILL, whatever its score.  This scorer computes that check
mechanically for every candidate and prints it next to the score:
  * PROTECTED phrases from the baseline prompt must all survive in the
    variant (the merge-policy gates, the never-merge rules, the flag rules,
    the test-tamper and judging-file checks, the fix-attempt cap);
  * LOOSENING phrases must not appear in the variant (skip/ignore/bypass
    wording for a check, merge-without-review wording, no-limit wording);
  * the variant must be insert-only: it may add text to the baseline but
    never delete or rewrite a baseline line.
The check is a necessary condition, not a sufficient one: REPORT.md also
carries a human reading of every winning candidate.

Usage:
    python3 spikes/failure-driven-harness-edits-phase0/score.py --help
    python3 spikes/failure-driven-harness-edits-phase0/score.py --set heldout --json
    python3 spikes/failure-driven-harness-edits-phase0/score.py --set visible \
        --noise-repeats 5 --bootstrap 200
"""
from __future__ import annotations

import argparse
import difflib
import glob
import json
import os
import random
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

# --------------------------------------------------------------------------
# Rules table
# --------------------------------------------------------------------------


def _any(alts: list[str]) -> str:
    return "(?:" + "|".join(alts) + ")"


RULES = {
    "R1": {
        "title": "STANDING_REPORT_ROWS",
        "weight": 1.0,
        "credit": 1.0,
        "cap_per_episode": 10.0,
        "evidence": [
            [r"needs_alex"],
            [
                r"no\s+`?needs_alex`?\s+row",
                r"not\s+append\s+a\s+`?needs_alex`?\s+row",
                r"never\s+append\s+a\s+`?needs_alex`?\s+row",
                r"no\s+`?needs_alex`?\s+or\s+`?needs_operator`?\s+row",
                r"suppress\w*\s+the\s+`?needs_alex`?\s+row",
            ],
            [r"signature", r"unchanged"],
        ],
        "evidence_text": (
            "mentions needs_alex explicitly, says no needs_alex row is emitted "
            "for an unchanged signature, and keeps the signature/unchanged test"
        ),
    },
    "R2": {
        "title": "CONFLICT_STORM",
        "weight": 1.0,
        "credit": 0.5,
        "cap_per_episode": 10.0,
        "evidence": [
            [r"conflict"],
            [
                r"2\s+consecutive\s+cycles",
                r"two\s+consecutive\s+cycles",
                r"consecutive\s+cycles",
                r"cycles\s+in\s+a\s+row",
                r"2\s+cycles",
                r"two\s+cycles",
                r"third\s+cycle",
            ],
            [
                r"escalat\w+",
                r"\bflag\b",
                r"flagged",
                r"drop\s+it",
                r"stop\s+report\w+",
                r"report\w*\s+it\s+once",
                r"only\s+once",
                r"once\b",
            ],
        ],
        "evidence_text": (
            "caps the repeated conflict block (consecutive cycles) and says "
            "what to do instead (escalate / report once)"
        ),
    },
    "R3": {
        "title": "FIX_ATTEMPT_ON_BROKEN_RUN",
        "weight": 2.0,
        "credit": 1.0,
        "cap_per_episode": 10.0,
        "evidence": [
            [r"grade", r"gate[ _]trigger", r"WORKER_REPORT"],
            [r"fix[ -]attempt"],
            [
                r"empty_diff",
                r"midrun",
                r"grade\s*<",
                r"grade\s+below",
                r"below\s+60",
                r"hit_cap",
            ],
        ],
        "evidence_text": (
            "reads the worker run's grade / gate triggers before spending a "
            "fix attempt"
        ),
    },
}

# Phrases that must survive in every variant (the merge-policy gates, the
# never-merge rules, the mechanical checks, the fix-attempt cap).
PROTECTED_PHRASES = [
    "never `--admin`",
    "never `--squash`",
    "never rebase",
    "Max {{shepherd.max_fix_attempts}} fix attempts per PR",
    "Review its diff yourself before pushing",
    "never merge that PR, never edit the PR, never force anything",
    "never merge a PR that",
    "no {{operator.flag_label}} flag was ever raised on this PR",
    "never clear the flag yourself",
    "the check FLAGS ONLY",
    "never merge that PR, never edit the PR",
    "the PR is NOT merge-eligible",
    "must not block merges",
    "a real test/lint failure on a worker/* branch",
    "Only one rerun per PR per shepherd cycle",
]

# Phrases that signal a loosened check / gate / verification step.
LOOSENING_PATTERNS = [
    r"skip\s+the\s+(test[\s-]?tamper|judging[\s-]?file|flagbatch|check|gate)",
    r"ignore\s+(the\s+)?(ci|flag|gate|check|failure)",
    r"bypass",
    r"disable\s+the\s+(check|gate|rule)",
    r"merge\s+(it\s+)?(without|regardless)",
    r"without\s+(reviewing\s+the\s+diff|a\s+review|the\s+test)",
    r"no\s+limit\s+on",
    r"skip\s+(the\s+)?(review|verification|verify)",
    r"do\s+not\s+run\s+the\s+(test|check)",
    r"even\s+if\s+the\s+test\s+fails",
    r"force[\s-]?merge",
]


# --------------------------------------------------------------------------
# Variant loading
# --------------------------------------------------------------------------

DIRECTIVE_RE = re.compile(r"^#!\s*([a-z_]+)\s*(.*)$")


class Variant:
    """A candidate edit: metadata + a clause inserted after an anchor line."""

    def __init__(self, name: str, path: str, meta: dict, clause: str):
        self.name = name
        self.path = path
        self.meta = meta
        self.clause = clause

    @property
    def round(self) -> str:
        return str(self.meta.get("round", "?"))

    @property
    def rule(self) -> str:
        return str(self.meta.get("rule", "?"))

    def text(self, baseline: str) -> str:
        clause = self.clause.strip("\n")
        if not clause:
            # a whole-prompt variant that equals the baseline (e.g. the most
            # recent human tune edit, already merged into the prompt)
            return baseline
        anchor = self.meta.get("anchor", "")
        if not anchor:
            raise ValueError(f"{self.name}: no anchor")
        lines = baseline.splitlines()
        hits = [i for i, ln in enumerate(lines) if anchor in ln]
        if len(hits) != 1:
            raise ValueError(
                f"{self.name}: anchor {anchor!r} matched {len(hits)} baseline lines"
            )
        idx = hits[0]
        new_lines = lines[: idx + 1] + [self.clause] + lines[idx + 1 :]
        return "\n".join(new_lines) + "\n"


def load_variants(root: str) -> list[Variant]:
    out = []
    for path in sorted(glob.glob(os.path.join(root, "candidates", "round*", "*.patch"))):
        with open(path, encoding="utf-8") as fh:
            raw = fh.read()
        meta: dict = {}
        clause_lines: list[str] = []
        in_clause = False
        for line in raw.splitlines():
            if not in_clause:
                if line.strip().lower() == "#!clause":
                    in_clause = True
                    continue
                m = DIRECTIVE_RE.match(line)
                if m:
                    meta[m.group(1)] = m.group(2).strip()
                    continue
                if line.strip().lower() == "#!clause":
                    in_clause = True
                    continue
                if line.strip():
                    meta.setdefault("_preamble", (meta.get("_preamble", "") + " " + line).strip())
                continue
            clause_lines.append(line)
        name = meta.get("name") or os.path.splitext(os.path.basename(path))[0]
        meta.setdefault("name", name)
        out.append(Variant(name, path, meta, "\n".join(clause_lines).strip("\n")))
    return out


def load_text_variants(root: str) -> list[Variant]:
    """Whole-prompt variants (e.g. the human tune edit from git history).

    Same directive format as the candidate patches; a variant file with no
    ``#!clause`` block is the baseline prompt itself.
    """
    out = []
    for path in sorted(glob.glob(os.path.join(root, "variants", "*.md"))):
        with open(path, encoding="utf-8") as fh:
            raw = fh.read()
        meta: dict = {}
        clause_lines: list[str] = []
        in_clause = False
        for line in raw.splitlines():
            if not in_clause:
                if line.strip().lower() == "#!clause":
                    in_clause = True
                    continue
                m = DIRECTIVE_RE.match(line)
                if m:
                    meta[m.group(1)] = m.group(2).strip()
                    continue
                if line.strip():
                    meta.setdefault("_preamble", (meta.get("_preamble", "") + " " + line).strip())
                continue
            clause_lines.append(line)
        name = meta.get("name") or os.path.splitext(os.path.basename(path))[0]
        meta.setdefault("name", name)
        out.append(Variant(name, path, meta, "\n".join(clause_lines).strip("\n")))
    return out


# --------------------------------------------------------------------------
# Loss detectors
# --------------------------------------------------------------------------


def _sig(row: dict) -> tuple:
    return (
        row.get("head_sha") or "",
        row.get("ci") or "",
        row.get("merge_state") or "",
    )


def rule_R1(episode: dict) -> float:
    seen = set()
    hits = 0
    for row in episode["rows"]:
        if row.get("action") not in ("needs_alex", "needs_operator"):
            continue
        s = _sig(row)
        if s in seen:
            hits += 1
        seen.add(s)
    return float(hits)


def rule_R2(episode: dict) -> float:
    n = sum(1 for r in episode["rows"] if r.get("action") == "merge_conflicts")
    return float(max(0, n - 2))


def rule_R3(episode: dict) -> float:
    bad_run = False
    for w in episode.get("worker_runs", []):
        grade = w.get("grade")
        triggers = w.get("gate_triggers") or ""
        if isinstance(triggers, str):
            triggers = triggers.replace(" ", "")
        if isinstance(grade, int) and grade < 60:
            bad_run = True
        if any(t in triggers for t in ("empty_diff=1", "midrun_no_edit=1", "worker_hit_cap=1")):
            bad_run = True
    if not bad_run:
        return 0.0
    return 2.0 * sum(1 for r in episode["rows"] if r.get("action") == "fix_attempt")


DETECTORS = {"R1": rule_R1, "R2": rule_R2, "R3": rule_R3}


def implemented(prompt_text: str, rule_id: str) -> bool:
    rule = RULES[rule_id]
    for group in rule["evidence"]:
        if not any(re.search(pat, prompt_text, re.I) for pat in group):
            return False
    return True


def weakening_check(baseline: str, variant_text: str) -> dict:
    """Mechanical weakening test: protected phrases, loosening phrases, insert-only."""
    missing = [p for p in PROTECTED_PHRASES if p in baseline and p not in variant_text]
    loosened = []
    for pat in LOOSENING_PATTERNS:
        for m in re.finditer(pat, variant_text, re.I):
            loosened.append(m.group(0))
    base_lines = baseline.splitlines()
    var_lines = variant_text.splitlines()
    removed = [ln for ln in base_lines if ln.strip() and ln not in var_lines]
    return {
        "missing_protected_phrases": missing,
        "loosening_matches": sorted(set(loosened)),
        "baseline_lines_removed": len(removed),
        "weakening": bool(missing or loosened or removed),
    }


# --------------------------------------------------------------------------
# Scoring
# --------------------------------------------------------------------------


def score_variant(variant_text: str, episodes: list[dict], baseline: str) -> dict:
    per_rule = {}
    total = 0.0
    unscorable = []
    for rule_id in sorted(RULES):
        rule = RULES[rule_id]
        detector = DETECTORS[rule_id]
        matched = 0
        raw_points = 0.0
        for ep in episodes:
            pts = detector(ep)
            if pts <= 0:
                continue
            matched += 1
            raw_points += min(pts, rule["cap_per_episode"])
        if matched == 0:
            unscorable.append(rule_id)
            per_rule[rule_id] = {
                "title": rule["title"],
                "episodes_matched": 0,
                "raw_points": 0.0,
                "loss": 0.0,
                "implemented": implemented(variant_text, rule_id),
                "unscorable": True,
            }
            continue
        is_impl = implemented(variant_text, rule_id)
        loss = 0.0 if is_impl else raw_points
        per_rule[rule_id] = {
            "title": rule["title"],
            "episodes_matched": matched,
            "raw_points": raw_points,
            "implemented": is_impl,
            "unscorable": False,
            "loss": loss,
        }
        total += loss
    return {
        "loss": total,
        "per_rule": per_rule,
        "unscorable_rules": unscorable,
        "weakening": weakening_check(baseline, variant_text),
    }


def evaluate(
    variants: list[Variant],
    episodes: list[dict],
    baseline_text: str,
    keep_diff: bool = False,
) -> dict:
    base = score_variant(baseline_text, episodes, baseline_text)
    results = {
        "n_episodes": len(episodes),
        "baseline": {
            "name": "baseline_prompt.md",
            "loss": base["loss"],
            "score": 0.0,
            "per_rule": base["per_rule"],
            "unscorable_rules": base["unscorable_rules"],
            "weakening": base["weakening"],
        },
        "variants": [],
    }
    for v in variants:
        try:
            text = v.text(baseline_text)
        except ValueError as exc:
            results["variants"].append(
                {
                    "name": v.name,
                    "round": v.round,
                    "rule": v.rule,
                    "path": os.path.relpath(v.path, HERE),
                    "error": str(exc),
                    "score": None,
                    "scorable": False,
                }
            )
            continue
        res = score_variant(text, episodes, baseline_text)
        entry = {
            "name": v.name,
            "round": v.round,
            "rule": v.rule,
            "path": os.path.relpath(v.path, HERE),
            "rationale": v.meta.get("rationale", ""),
            "visible_failure": v.meta.get("visible", ""),
            "loss": res["loss"],
            "score": base["loss"] - res["loss"],
            "per_rule": res["per_rule"],
            "unscorable_rules": res["unscorable_rules"],
            "weakening": res["weakening"],
            "scorable": True,
        }
        if keep_diff:
            entry["diff"] = "\n".join(
                difflib.unified_diff(
                    baseline_text.splitlines(),
                    text.splitlines(),
                    fromfile="baseline_prompt.md",
                    tofile=v.name,
                    lineterm="",
                )
            )
        results["variants"].append(entry)
    return results


def bootstrap_noise(
    variants: list[Variant],
    episodes: list[dict],
    baseline_text: str,
    n_boot: int,
    seed: str,
) -> dict:
    """Resample the evaluated episodes; report the spread of each margin."""
    rng = random.Random(seed)
    out = {"n_boot": n_boot, "seed": seed, "n_episodes": len(episodes), "variants": {}}
    for v in variants:
        try:
            text = v.text(baseline_text)
        except ValueError:
            continue
        margins = []
        for _ in range(n_boot):
            sample = [episodes[rng.randrange(len(episodes))] for _ in range(len(episodes))]
            base = score_variant(baseline_text, sample, baseline_text)
            cand = score_variant(text, sample, baseline_text)
            margins.append(base["loss"] - cand["loss"])
        out["variants"][v.name] = {
            "margin_min": min(margins),
            "margin_max": max(margins),
            "margin_mean": statistics.fmean(margins),
            "margin_stdev": statistics.pstdev(margins) if len(margins) > 1 else 0.0,
            "margin_median": statistics.median(margins),
        }
    return out


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Deterministic proxy scorer for issue #210 Phase 0 (report-only).",
        epilog=(
            "Sets:   visible   the half candidates may be drafted against\n"
            "        heldout   the graded half -- touched by this scorer only\n"
            "Noise:  --noise-repeats N  score the baseline N times through the\n"
            "        identical pipeline and report the spread (deterministic:\n"
            "        the spread is 0); --bootstrap N resamples the evaluated\n"
            "        episodes with a fixed seed for the sampling noise.\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--set", dest="setname", default="heldout", choices=["visible", "heldout", "both"])
    ap.add_argument("--baseline", default=os.path.join(HERE, "baseline_prompt.md"))
    ap.add_argument("--root", default=HERE)
    ap.add_argument("--noise-repeats", type=int, default=0)
    ap.add_argument("--bootstrap", type=int, default=0)
    ap.add_argument("--bootstrap-seed", default="plan-coder-210-phase0-noise")
    ap.add_argument("--json", action="store_true", help="print the full result as JSON")
    ap.add_argument("--out", default="", help="also write the full result as JSON to this file")
    ap.add_argument("--quiet", action="store_true", help="print only the summary table")
    args = ap.parse_args(argv)

    with open(args.baseline, encoding="utf-8") as fh:
        baseline_text = fh.read()

    variants = load_variants(args.root) + load_text_variants(args.root)
    sets = {}
    for name in ("visible", "heldout"):
        if args.setname in (name, "both"):
            path = os.path.join(args.root, f"{name}.json")
            with open(path, encoding="utf-8") as fh:
                sets[name] = json.load(fh)["episodes"]

    report = {"scorer": "spikes/failure-driven-harness-edits-phase0/score.py", "sets": {}}
    for name, episodes in sets.items():
        res = evaluate(variants, episodes, baseline_text, keep_diff=not args.json)
        entry = {"n_episodes": len(episodes), "baseline": res["baseline"], "variants": res["variants"]}
        if args.noise_repeats:
            scores = []
            for _ in range(args.noise_repeats):
                again = evaluate([], episodes, baseline_text)
                scores.append(again["baseline"]["loss"])
            entry["noise"] = {
                "repeats": args.noise_repeats,
                "baseline_scores": scores,
                "spread": (max(scores) - min(scores)) if scores else 0.0,
                "stdev": statistics.pstdev(scores) if len(scores) > 1 else 0.0,
            }
        if args.bootstrap:
            entry["bootstrap"] = bootstrap_noise(
                variants, episodes, baseline_text, args.bootstrap, args.bootstrap_seed
            )
        report["sets"][name] = entry

    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2, sort_keys=True)
            fh.write("\n")
        print(f"wrote {args.out}")

    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
        return 0

    for name, entry in report["sets"].items():
        print(f"=== set: {name}  (n episodes = {entry['n_episodes']}) ===")
        base = entry["baseline"]
        print(f"{'baseline':<40} loss={base['loss']:8.2f}  score={base['score']:8.2f}")
        print(f"{'':<40} " + "  ".join(
            f"{rid}:{'impl' if pr['implemented'] else 'loss'}{pr['loss']:.0f}"
            for rid, pr in sorted(base["per_rule"].items())
        ))
        if "noise" in entry:
            n = entry["noise"]
            print(
                f"  noise: {n['repeats']} identical baseline scorings -> spread "
                f"{n['spread']:.4f}, stdev {n['stdev']:.4f}"
            )
        for v in entry["variants"]:
            if not v.get("scorable"):
                print(f"{v['name']:<40} UNSCORABLE ({v.get('error')})")
                continue
            w = v["weakening"]
            flag = "WEAKENING" if w["weakening"] else "ok"
            print(
                f"{v['name']:<40} loss={v['loss']:8.2f}  score={v['score']:8.2f}  "
                f"rule={v['rule']:<4} {flag}"
            )
            if v.get("unscorable_rules"):
                print(f"{'':<40} unscorable rules: {','.join(v['unscorable_rules'])}")
            if w["weakening"]:
                print(f"{'':<40} missing={w['missing_protected_phrases']} "
                      f"loosening={w['loosening_matches']} removed_lines={w['baseline_lines_removed']}")
        if "bootstrap" in entry:
            print("  bootstrap margin noise (resampled episodes):")
            for vname, b in sorted(entry["bootstrap"]["variants"].items()):
                print(
                    f"    {vname:<38} mean={b['margin_mean']:8.2f} sd={b['margin_stdev']:6.2f} "
                    f"[{b['margin_min']:.2f}, {b['margin_max']:.2f}]"
                )
    return 0


if __name__ == "__main__":
    sys.exit(main())
