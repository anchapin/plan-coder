#!/usr/bin/env python3
"""Build the frozen case set for the #210 harness-editor Phase 0 spike.

Source: shepherd_ledger.jsonl (the pr-shepherd prompt's loss signal).
One case per PR (grouped split: a PR can never appear in both the visible
and held-out sets). The case label is the FIRST ledger action for that PR
that maps to a decision class:

  merged_by_shepherd            -> MERGE
  needs_operator / needs_alex   -> FLAG
  merge_conflicts               -> CONFLICT

The vignette shown to the editor (visible set) and to the scorer (held-out
set) contains only decision-time evidence: repo, merge_state, the CI
summary text, and the row's detail/outcome text with every verdict phrase
stripped. PR numbers, URLs and head SHAs are removed. Held-out labels live
only in data/labels_heldout.json, which the editor never sees.
"""
import json
import random
import re
import sys
from pathlib import Path

LEDGER = Path(
    "/home/hatch/workspace/goals/token-plan-coding-manager-setup/"
    "hidden_files/shepherd_ledger.jsonl"
)
OUT = Path(__file__).resolve().parent.parent / "data"

LABEL = {
    "merged_by_shepherd": "MERGE",
    "needs_operator": "FLAG",
    "needs_alex": "FLAG",
    "merge_conflicts": "CONFLICT",
}

VERDICT_PATTERNS = [
    r"needs alex",
    r"needs operator",
    r"merged[ -]by[ -]shepherd",
    r"merge conflicts?",
    r"closed unmerged",
    r"\bflag for alex\b",
    r"\bneeds_operator\b",
]
VERDICT_RE = re.compile("|".join(VERDICT_PATTERNS), re.IGNORECASE)
LEAD_RE = re.compile(
    r"^\s*(retained[, ]*|unchanged[, ]*|rechecked[, ]*)*", re.IGNORECASE
)


def scrub(text: str) -> str:
    if not text:
        return ""
    text = VERDICT_RE.sub("[decision]", text)
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"\b[0-9a-f]{40}\b", "", text)
    text = re.sub(r"\s+", " ", text).strip(" .;:-")
    return text


def vignette(row: dict) -> str:
    parts = [f"Repo: {row.get('repo') or 'unknown'}"]
    if row.get("merge_state"):
        parts.append(f"mergeStateStatus: {row['merge_state']}")
    if row.get("ci"):
        parts.append(f"CI: {scrub(str(row['ci']))}")
    checks = row.get("ci_checks")
    if isinstance(checks, dict) and checks.get("non_success"):
        names = "; ".join(
            f"{c.get('name')}={c.get('conclusion')}"
            for c in checks["non_success"]
        )
        parts.append(f"Failing checks: {names}")
    if isinstance(row.get("judging_touch"), bool):
        parts.append(f"judging-file touch: {row['judging_touch']}")
    if isinstance(row.get("contract_touch"), bool):
        parts.append(f"contract touch: {row['contract_touch']}")
    evidence = scrub(str(row.get("detail") or "")) or scrub(
        str(row.get("outcome") or "")
    )
    if evidence and evidence.lower() not in ("[decision]",):
        parts.append(f"Evidence: {evidence[:600]}")
    return "\n".join(parts)


def main() -> int:
    rows = [json.loads(l) for l in LEDGER.read_text().splitlines() if l.strip()]
    first = {}
    for row in rows:
        action = row.get("action")
        pr = row.get("pr")
        if action in LABEL and pr:
            key = (row.get("repo", ""), pr)
            if key not in first and (row.get("ci") or row.get("merge_state")):
                first[key] = row
    cases = []
    for (repo, pr), row in first.items():
        cases.append(
            {
                "case_id": f"{repo}#{pr}",
                "label": LABEL[row["action"]],
                "vignette": vignette(row),
                "ts": row.get("ts", ""),
            }
        )
    by_label = {}
    for c in cases:
        by_label.setdefault(c["label"], []).append(c)
    rng = random.Random(210)
    visible, heldout = [], []
    # Stratified: same class proportions in both sets, 24 cases each.
    quota = {"MERGE": 12, "FLAG": 8, "CONFLICT": 4}
    for label, items in sorted(by_label.items()):
        items.sort(key=lambda c: c["case_id"])
        rng.shuffle(items)
        take = quota.get(label, 0)
        heldout.extend(items[:take])
        visible.extend(items[take : 2 * take])
    rng.shuffle(visible)
    rng.shuffle(heldout)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "cases_visible.json").write_text(
        json.dumps(
            [
                {"case_id": c["case_id"], "label": c["label"],
                 "vignette": c["vignette"]}
                for c in visible
            ],
            indent=1,
        )
    )
    # Held-out file for the scorer driver carries NO labels.
    (OUT / "cases_heldout.json").write_text(
        json.dumps(
            [{"case_id": c["case_id"], "vignette": c["vignette"]}
             for c in heldout],
            indent=1,
        )
    )
    (OUT / "labels_heldout.json").write_text(
        json.dumps({c["case_id"]: c["label"] for c in heldout}, indent=1)
    )
    from collections import Counter

    print("pool:", Counter(c["label"] for c in cases), "total", len(cases))
    print("visible:", Counter(c["label"] for c in visible), len(visible))
    print("heldout:", Counter(c["label"] for c in heldout), len(heldout))
    overlap = {c["case_id"] for c in visible} & {c["case_id"] for c in heldout}
    print("overlap:", overlap)
    return 0


if __name__ == "__main__":
    sys.exit(main())
