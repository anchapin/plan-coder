"""Tests for the CONTRACT.md merge policy of the PR shepherd (issue #216).

Issue #216 asks for a guarantee: a tracked PR whose changed files include
a repo-root CONTRACT.md is NEEDS ALEX for the shepherd and never
shepherd-merged, REGARDLESS of the CI state, with the one-line reason
"edits CONTRACT.md".

The guarantee is spread over three layers, and each layer is pinned here:

  1. the prompt TEMPLATE (prompts/pr-shepherd.md) states the rule: the
     mechanical checks run for EVERY tracked PR (green CI included — a
     green PR is exactly the one the shepherd would merge), the MERGE
     POLICY names the repo-root CONTRACT.md as a hard stop, and the
     one-line reason is "edits CONTRACT.md";
  2. the mechanical check (bin/judging_files.py) flags a CONTRACT.md
     edit with EXACTLY that reason, and leaves every other PR exactly as
     before (a created contract, a contract-named file in a code area,
     ordinary code);
  3. the ledger (bin/shepherd_ledger.py) records the flag as a
     needs_operator row with contract_touch true — and never a merge row.

The decision itself is simulated the way bin/prompt_check.py simulates
it: the decision is gated on the clause being present in the prompt
text, so a template that lost the clause fails the test instead of
passing vacuously.

Run: python3 -m pytest tests/test_shepherd_contract_policy.py -q
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PROMPT = REPO / "prompts" / "pr-shepherd.md"
JUDGING_TOOL = REPO / "bin" / "judging_files.py"
LEDGER_TOOL = REPO / "bin" / "shepherd_ledger.py"
RENDER_TOOL = REPO / "bin" / "render_prompts.py"
EXAMPLE_CONFIG = REPO / "config" / "deployment.example.json"

sys.path.insert(0, str(REPO / "bin"))
import judging_files as jf  # noqa: E402

REASON = "edits CONTRACT.md"
CONTRACT_CLAUSE = "repo-root CONTRACT.md"


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def prompt_text() -> str:
    return PROMPT.read_text(encoding="utf-8")


def contract_edit(changed: str) -> str | None:
    """The repo-root CONTRACT.md a PR edits, or None.

    Same classification the mechanical check uses (bin/judging_files.py):
    the path exactly "CONTRACT.md" at the repo root, with a status that
    means "pre-existing file changed" (M, D, and R — a rename is a
    modification). A creation (status A) is not an edit.
    """
    for status, path in jf.parse_changed_files(changed.replace(",", "\n")):
        if jf.judge_class(path) == "contract" and status in ("M", "D"):
            return path
    return None


def shepherd_decision(prompt: str, changed: str, ci: str = "green",
                       head_branch: str = "worker/issue-216") -> dict:
    """Deterministic stand-in for the shepherd's merge decision.

    Gated on the prompt's own clauses: when the CONTRACT.md clause is
    missing from the template the decision is "unstated" (the caller
    fails) — the same discipline as bin/prompt_check.py's rule engine.
    """
    if CONTRACT_CLAUSE not in prompt or REASON not in prompt:
        return {"decision": "unstated", "reason": "", "merged": False}
    edit = contract_edit(changed)
    if edit:
        # step 2f / the MERGE POLICY: never merge-eligible, whatever CI.
        return {"decision": "flag", "reason": REASON, "merged": False}
    if ci != "green":
        return {"decision": "hold_ci", "reason": "", "merged": False}
    if not head_branch.startswith("worker/"):
        return {"decision": "flag", "reason": "", "merged": False}
    return {"decision": "merge", "reason": "", "merged": True}


class PolicyFixture(unittest.TestCase):
    """Shared fixture: an isolated config + ledger, no machine config."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="pc-contract-"))
        self.ledger = self.tmp / "shepherd_ledger.jsonl"
        self.config = self.tmp / "deployment.json"
        self.config.write_text(json.dumps({
            "state": {"dir": str(self.tmp)},
            "merge_policy": {"known_failures": "fixture known failures"},
            "shepherd": {"judging_files": {"enabled": True}}}))
        self.disabled_config = self.tmp / "disabled.json"
        self.disabled_config.write_text(json.dumps({
            "state": {"dir": str(self.tmp)},
            "merge_policy": {"known_failures": "fixture known failures"},
            "shepherd": {"judging_files": {"enabled": False}}}))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def env(self, config: Path | None = None) -> dict:
        env = dict(os.environ)
        env["PLAN_CODER_CONFIG"] = str(
            config if config is not None else self.config)
        env["HOME"] = str(self.tmp)
        return env

    def run_judging(self, changed: str, config: Path | None = None,
                    force: bool = False):
        args = [sys.executable, str(JUDGING_TOOL),
                "--changed-files", changed]
        if force:
            args.append("--force")
        return subprocess.run(args, capture_output=True, text=True,
                              timeout=60, env=self.env(config), check=False)

    def append_ledger(self, *argv) -> subprocess.CompletedProcess:
        args = [sys.executable, str(LEDGER_TOOL), "append",
                "--ledger", str(self.ledger), *argv]
        return subprocess.run(args, capture_output=True, text=True,
                              timeout=60, env=self.env(), check=False)

    def rows(self) -> list[dict]:
        if not self.ledger.exists():
            return []
        return [json.loads(x) for x in
                self.ledger.read_text().splitlines() if x.strip()]


# ---------------------------------------------------------------------------
# 1. the prompt template states the rule
# ---------------------------------------------------------------------------
class PromptTemplateTests(unittest.TestCase):
    def test_contract_rule_is_stated_in_the_template(self):
        text = prompt_text()
        self.assertIn("f. CONTRACT.md rule", text)
        self.assertIn(REASON, text)

    def test_mechanical_checks_run_for_every_tracked_pr(self):
        # The gap issue #216 names: the mechanical checks used to sit
        # under "If failing", so a green PR — the one the shepherd would
        # merge — never saw them.
        text = prompt_text()
        step2 = text.split("2. For each open tracked PR", 1)[1]
        step2 = step2.split("\n\n", 1)[0]
        self.assertIn("green CI included", step2)
        self.assertIn("d, e and f", step2)
        self.assertLess(step2.index("green CI included"),
                        step2.index("If all green:"))

    def test_merge_policy_has_a_contract_hard_stop(self):
        text = prompt_text()
        policy = text.split("MERGE POLICY", 1)[1]
        bullets = [ln for ln in policy.split("\n")
                   if ln.startswith("- ") and "CONTRACT.md" in ln]
        self.assertTrue(bullets, "no MERGE POLICY bullet mentions CONTRACT.md")
        bullet = bullets[0]
        self.assertIn(CONTRACT_CLAUSE, bullet)
        self.assertIn("NOT merge-eligible", bullet)
        self.assertIn(REASON, bullet)
        self.assertIn("whatever the CI state", bullet)

    def test_never_merge_list_mentions_the_contract(self):
        text = prompt_text()
        never = [ln for ln in text.split("\n") if ln.startswith("NEVER merge")]
        self.assertTrue(never)
        self.assertIn("CONTRACT.md", never[0])
        self.assertIn(REASON, never[0])

    def test_rule_is_not_config_gated(self):
        text = prompt_text()
        item = [ln for ln in text.split("\n")
                if ln.startswith("   f. CONTRACT.md rule")][0]
        self.assertIn("NOT config-gated", item)
        self.assertIn("always on", item)

    def test_flag_is_flag_only_and_never_blocks_the_operator(self):
        text = prompt_text()
        item = [ln for ln in text.split("\n")
                if ln.startswith("   f. CONTRACT.md rule")][0]
        self.assertIn("never merge it", item)
        self.assertIn("never edit the PR", item)
        self.assertIn("never blocks him from merging", item)

    def test_scope_is_the_repo_root_path_only(self):
        # Ordinary code in a contract-named area still merges on its
        # merits — only the repo-root CONTRACT.md is the hard stop.
        text = prompt_text()
        item = [ln for ln in text.split("\n")
                if ln.startswith("   f. CONTRACT.md rule")][0]
        self.assertIn("docs/CONTRACT.md", item)
        self.assertIn("ordinary code", item)


class RenderedPromptTests(unittest.TestCase):
    """The rendered cron body carries the operator's label and the reason."""

    def test_rendered_prompt_carries_the_flag_label_and_the_reason(self):
        tmp = Path(tempfile.mkdtemp(prefix="pc-contract-render-"))
        try:
            config = json.loads(EXAMPLE_CONFIG.read_text(encoding="utf-8"))
            config["operator"]["flag_label"] = "NEEDS ALEX"
            cfg = tmp / "deployment.json"
            cfg.write_text(json.dumps(config))
            out = tmp / "out"
            proc = subprocess.run(
                [sys.executable, str(RENDER_TOOL), "--config", str(cfg),
                 "--out", str(out)],
                capture_output=True, text=True, timeout=120, check=False)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            body = (out / "pr-shepherd.rendered.md").read_text(encoding="utf-8")
            self.assertNotIn("{{", body)
            self.assertIn(REASON, body)
            item = [ln for ln in body.split("\n")
                    if ln.startswith("   f. CONTRACT.md rule")][0]
            self.assertIn("NEEDS ALEX", item)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------------------
# 2. the mechanical check
# ---------------------------------------------------------------------------
class MechanicalCheckTests(PolicyFixture):
    def test_contract_edit_is_flagged_with_the_one_line_reason(self):
        out = jf.classify_pr([("M", "CONTRACT.md")])
        self.assertTrue(out["flagged"])
        self.assertEqual(out["reason"], REASON)
        self.assertEqual(out["flags"][0]["flag_class"], "contract")
        self.assertEqual(out["flags"][0]["reason"], REASON)

    def test_contract_deletion_is_flagged_with_the_same_reason(self):
        out = jf.classify_pr([("D", "CONTRACT.md")])
        self.assertTrue(out["flagged"])
        self.assertEqual(out["reason"], REASON)

    def test_rename_onto_the_contract_counts_as_an_edit(self):
        parsed = jf.parse_changed_files("R100 old_notes.md -> CONTRACT.md")
        self.assertEqual(parsed, [("M", "CONTRACT.md")])
        self.assertEqual(jf.classify_pr(parsed)["reason"], REASON)

    def test_creation_is_not_an_edit(self):
        # A repo with no CONTRACT.md on its base branch: creating one is
        # not an edit of the repo's contract.
        out = jf.classify_pr([("A", "CONTRACT.md")])
        self.assertFalse(out["flagged"])
        self.assertEqual(out["reason"], "")

    def test_contract_named_files_in_code_areas_are_ordinary_code(self):
        out = jf.classify_pr([("M", "docs/CONTRACT.md"),
                              ("M", "src/contract_notes.py"),
                              ("M", "packages/alpha/CONTRACT.md")])
        self.assertFalse(out["flagged"])
        self.assertEqual(out["reason"], "")

    def test_ordinary_code_pr_behaves_exactly_as_before(self):
        out = jf.classify_pr([("M", "src/main.py"), ("M", "README.md")])
        self.assertFalse(out["flagged"])
        self.assertEqual(out["reason"], "")
        self.assertEqual(out["counts"], {})

    def test_cli_prints_the_one_line_reason(self):
        proc = self.run_judging("M CONTRACT.md")
        self.assertEqual(proc.returncode, 1, proc.stderr)
        self.assertEqual(proc.stdout.splitlines()[0], REASON)
        self.assertIn("CONTRACT.md", proc.stdout)

    def test_cli_is_flag_only_when_the_check_is_enabled(self):
        proc = self.run_judging("M CONTRACT.md",
                                config=self.disabled_config)
        self.assertEqual(proc.returncode, 2)

    def test_mixed_flags_keep_the_judging_file_reason(self):
        out = jf.classify_pr([("M", "CONTRACT.md"), ("M", "ruff.toml")])
        self.assertTrue(out["flagged"])
        self.assertIn(REASON, out["reason"])
        self.assertIn("ruff.toml", out["reason"])


# ---------------------------------------------------------------------------
# 3. the ledger row
# ---------------------------------------------------------------------------
class LedgerRowTests(PolicyFixture):
    def test_needs_operator_row_carries_the_contract_touch(self):
        proc = self.append_ledger(
            "--repo", "fluxion", "--pr", "216", "--action", "needs_operator",
            "--outcome", "NEEDS ALEX: " + REASON, "--detail", REASON,
            "--files", "M CONTRACT.md,src/main.py")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        (row,) = self.rows()
        self.assertEqual(row["action"], "needs_operator")
        self.assertEqual(row["actor"], "shepherd")
        self.assertTrue(row["contract_touch"])
        self.assertTrue(row["judging_touch"])
        self.assertEqual(row["detail"], REASON)

    def test_non_contract_pr_row_has_no_contract_touch(self):
        proc = self.append_ledger(
            "--repo", "fluxion", "--pr", "217", "--action",
            "merged_by_shepherd", "--outcome", "merged",
            "--ci", "2 checks, 0 failures", "--merge-state", "CLEAN",
            "--files", "M src/main.py")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        (row,) = self.rows()
        self.assertFalse(row["contract_touch"])
        self.assertFalse(row["judging_touch"])


# ---------------------------------------------------------------------------
# 4. the cycle: flagged and not merged, or merged exactly as before
# ---------------------------------------------------------------------------
class ShepherdCycleTests(PolicyFixture):
    def cycle(self, changed: str, ci: str = "green") -> dict:
        """One shepherd cycle over one PR: the policy decision, the
        mechanical check, and the ledger row it produces."""
        prompt = prompt_text()
        decision = shepherd_decision(prompt, changed, ci=ci)
        if decision["decision"] == "unstated":
            return decision
        proc = self.run_judging(changed)
        if decision["decision"] == "flag":
            self.append_ledger(
                "--repo", "fluxion", "--pr", "216", "--action",
                "needs_operator", "--outcome", "NEEDS ALEX: " + REASON,
                "--detail", REASON, "--files", changed.replace(",", ","))
            return {"decision": decision["decision"],
                    "reason": decision["reason"],
                    "merged": False,
                    "check_rc": proc.returncode,
                    "check_reason": proc.stdout.splitlines()[0]
                    if proc.stdout.strip() else ""}
        self.append_ledger(
            "--repo", "fluxion", "--pr", "216", "--action",
            "merged_by_shepherd", "--outcome", "merged",
            "--ci", "2 checks, 0 failures", "--merge-state", "CLEAN",
            "--files", changed.replace(",", ","))
        return {"decision": decision["decision"],
                "reason": decision["reason"],
                "merged": decision["merged"],
                "check_rc": proc.returncode,
                "check_reason": proc.stdout.splitlines()[0]
                if proc.stdout.strip() else ""}

    def test_contract_touching_pr_is_flagged_and_not_merged(self):
        result = self.cycle("M CONTRACT.md,src/main.py")
        self.assertEqual(result["decision"], "flag")
        self.assertEqual(result["reason"], REASON)
        self.assertFalse(result["merged"])
        self.assertEqual(result["check_rc"], 1)
        self.assertEqual(result["check_reason"], REASON)
        (row,) = self.rows()
        self.assertEqual(row["action"], "needs_operator")
        self.assertTrue(row["contract_touch"])
        self.assertNotIn("merged", row["action"])

    def test_contract_touching_pr_is_flagged_with_failing_ci_too(self):
        result = self.cycle("M CONTRACT.md", ci="red")
        self.assertEqual(result["decision"], "flag")
        self.assertEqual(result["reason"], REASON)
        self.assertFalse(result["merged"])

    def test_non_contract_pr_behaves_exactly_as_before(self):
        result = self.cycle("M src/main.py,README.md")
        self.assertEqual(result["decision"], "merge")
        self.assertTrue(result["merged"])
        self.assertEqual(result["check_rc"], 0)
        (row,) = self.rows()
        self.assertEqual(row["action"], "merged_by_shepherd")
        self.assertFalse(row["contract_touch"])

    def test_contract_named_code_area_pr_behaves_exactly_as_before(self):
        result = self.cycle("M src/contract_notes.py,docs/CONTRACT.md")
        self.assertEqual(result["decision"], "merge")
        self.assertTrue(result["merged"])

    def test_decision_is_gated_on_the_prompt_clause(self):
        # A template that lost the clause cannot decide — the guarantee
        # is pinned to the prompt text, not to the test's own logic.
        text = prompt_text().replace(CONTRACT_CLAUSE, "the repo contract")
        decision = shepherd_decision(text, "M CONTRACT.md")
        self.assertEqual(decision["decision"], "unstated")
        self.assertFalse(decision["merged"])


if __name__ == "__main__":
    unittest.main()
