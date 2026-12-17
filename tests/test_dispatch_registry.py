"""Tests for bin/dispatch_registry.py (issue #235, Part A).

The contract these tests pin (Phase 0 report, section 3.2/3.3):

  * a unit key is (repo, issue, phase); a claim recorded at dispatch
    is held through collection, merge, and an awaiting operator
    verdict, and does not expire while a report PR is open or a
    verdict is pending;
  * the two December 2026 duplicate incidents, replayed as fixtures,
    are held: PR #215 could not register or merge over the live
    PR #213 (issue #211), and PR #220 could not register or merge
    over the KILL in PR #212 (issue #210) until that KILL was
    disposed;
  * the normal single-run flow passes through unchanged, and a
    different phase of the same issue is a different unit;
  * backfill records a live claim for an open report PR that has no
    registry rows (the route that skipped the ledger is covered),
    and is idempotent;
  * expiry is a reconciliation row that refuses without the three
    caller assertions, and refuses outright while the registry
    shows a live PR or an undisposed verdict.

Run: python3 -m pytest tests/test_dispatch_registry.py -q
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "bin" / "dispatch_registry.py"
sys.path.insert(0, str(ROOT / "bin"))
import dispatch_registry as reg  # noqa: E402


class RegistryCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="pc-registry-"))
        self.registry = self.tmp / "dispatch_ledger.jsonl"

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def record(self, issue, phase, event, **kw):
        row = {"unit": reg.unit_key("plan-coder", issue, phase),
               "repo": "plan-coder", "issue": issue, "phase": phase,
               "event": event}
        row.update({k: v for k, v in kw.items() if v is not None})
        return reg.append_event(str(self.registry), row)

    def state(self, issue, phase):
        return reg.unit_state(reg.read_events(str(self.registry)),
                              reg.unit_key("plan-coder", issue, phase))

    def run_cli(self, *argv):
        return subprocess.run(
            [sys.executable, str(TOOL), *argv,
             "--registry", str(self.registry)],
            capture_output=True, text=True, timeout=60, check=False)


class NormalFlowTest(RegistryCase):
    def test_single_run_flow_passes_through(self):
        st = self.state(300, "phase0")
        self.assertEqual(st["status"], "clear")
        self.assertFalse(reg.dispatch_check(st)["blocked"])

        self.record(300, "phase0", "dispatched", run_id="run-a",
                    route="supervisor")
        st = self.state(300, "phase0")
        self.assertEqual(st["status"], "live")
        self.assertTrue(reg.dispatch_check(st)["blocked"])

        result = reg.registration_check(st, 301)
        self.assertFalse(result["duplicate"])
        self.record(300, "phase0", "pr_opened", run_id="run-a", pr=301,
                    verdict="PROCEED")
        st = self.state(300, "phase0")
        self.assertEqual(st["status"], "verdict_locked")
        self.assertFalse(reg.merge_check(st, 301)["hold"])

        self.record(300, "phase0", "disposed", pr=301,
                    disposition="merged")
        st = self.state(300, "phase0")
        self.assertEqual(st["status"], "clear")
        self.assertFalse(reg.dispatch_check(st)["blocked"])

    def test_other_phase_is_a_different_unit(self):
        self.record(300, "phase0", "pr_opened", pr=301, verdict="KILL")
        st = self.state(300, "phase1")
        self.assertEqual(st["status"], "clear")
        self.assertFalse(reg.dispatch_check(st)["blocked"])


class DecemberIncidentReplayTest(RegistryCase):
    def test_case1_pr215_held_over_live_pr213(self):
        # Issue #211: original run opened PR #213 on 2026-12-11; the
        # duplicate PR #215 was dispatched ~18h later and merged
        # while #213 sat open. Replayed: every mechanical check the
        # duplicate passed through must hold it.
        self.record(211, "phase0", "dispatched", run_id="run-orig",
                    route="supervisor")
        self.record(211, "phase0", "pr_opened", run_id="run-orig",
                    pr=213, verdict="PROCEED")
        st = self.state(211, "phase0")

        dispatch = reg.dispatch_check(st)
        self.assertTrue(dispatch["blocked"])
        self.assertIn("213", dispatch["reason"])

        dup = reg.registration_check(st, 215)
        self.assertTrue(dup["duplicate"])
        self.assertEqual(dup["held_by"], 213)

        self.assertTrue(reg.merge_check(st, 215)["hold"])
        self.assertEqual(reg.merge_check(st, 215)["held_by"], 213)
        # The original itself is not blocked by its own claim.
        self.assertFalse(reg.merge_check(st, 213)["hold"])

    def test_case1_backfill_covers_the_unrecorded_route(self):
        # The original #211 run left no ledger rows (Phase 0, section
        # 2): with an empty registry, backfill from the open PR list
        # must still record #213 as a live claim, and then #215 is
        # held at merge.
        prs = [{"number": 213,
                "headRefName": "worker/211-git-refs-state-phase0",
                "title": "[spike] Git refs as the state store, Phase 0",
                "body": "Verdict: PROCEED (narrow)",
                "url": "https://example.invalid/pr/213"}]
        appended = reg.backfill_scan(str(self.registry),
                                     "anchapin/plan-coder", prs)
        self.assertEqual(len(appended), 1)
        self.assertEqual(appended[0]["unit"], "plan-coder#211:phase0")
        self.assertEqual(appended[0]["route"], "backfill")
        self.assertEqual(appended[0]["verdict"], "PROCEED")

        st = self.state(211, "phase0")
        self.assertTrue(reg.merge_check(st, 215)["hold"])
        self.assertTrue(reg.registration_check(st, 215)["duplicate"])

        # Idempotent: a second scan records nothing new.
        self.assertEqual(
            reg.backfill_scan(str(self.registry),
                              "anchapin/plan-coder", prs), [])

    def test_case2_pr220_held_over_kill_in_pr212(self):
        # Issue #210: PR #212 carried a KILL on 2026-12-11; the
        # duplicate PR #220 (PROCEED) merged on 2026-12-13 without
        # the KILL being reconciled. Replayed: the unit is verdict
        # locked and #220 is held at registration and at merge.
        self.record(210, "phase0", "pr_opened", pr=212, verdict="KILL")
        st = self.state(210, "phase0")
        self.assertEqual(st["status"], "verdict_locked")

        dup = reg.registration_check(st, 220)
        self.assertTrue(dup["duplicate"])
        self.assertEqual(dup["held_by"], 212)
        self.assertIn("KILL", dup["reason"])

        merge = reg.merge_check(st, 220)
        self.assertTrue(merge["hold"])
        self.assertIn("KILL", merge["reason"])
        self.assertTrue(reg.dispatch_check(st)["blocked"])

        # Only a disposition of the KILL releases the unit: when the
        # operator closes #212 unmerged, the claim clears.
        self.record(210, "phase0", "disposed", pr=212,
                    disposition="closed_unmerged")
        st = self.state(210, "phase0")
        self.assertEqual(st["status"], "clear")
        self.assertFalse(reg.merge_check(st, 220)["hold"])


class ExpireTest(RegistryCase):
    def test_expire_refuses_without_assertions(self):
        self.record(300, "phase0", "dispatched", run_id="run-x")
        r = self.run_cli("expire", "--repo", "plan-coder",
                         "--issue", "300", "--phase", "phase0")
        self.assertEqual(r.returncode, 2)
        self.assertEqual(self.state(300, "phase0")["status"], "live")

    def test_expire_refuses_while_pr_live(self):
        self.record(300, "phase0", "pr_opened", pr=301)
        r = self.run_cli("expire", "--repo", "plan-coder",
                         "--issue", "300", "--phase", "phase0",
                         "--no-live-worker", "--no-open-pr",
                         "--no-pending-verdict")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(self.state(300, "phase0")["status"], "live")

    def test_expire_reconciles_an_abandoned_dispatch(self):
        self.record(300, "phase0", "dispatched", run_id="run-x")
        r = self.run_cli("expire", "--repo", "plan-coder",
                         "--issue", "300", "--phase", "phase0",
                         "--no-live-worker", "--no-open-pr",
                         "--no-pending-verdict")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.state(300, "phase0")["status"], "clear")


class CliTest(RegistryCase):
    def test_cli_checks_exit_codes_on_case2(self):
        r = self.run_cli("record", "--repo", "plan-coder",
                         "--issue", "210", "--phase", "phase0",
                         "--event", "pr_opened", "--pr", "212",
                         "--verdict", "KILL")
        self.assertEqual(r.returncode, 0, r.stderr)

        r = self.run_cli("check", "--repo", "anchapin/plan-coder",
                         "--issue", "210", "--phase", "phase0")
        self.assertEqual(r.returncode, 1)
        self.assertIn("HELD", r.stdout)

        r = self.run_cli("register-check", "--repo", "plan-coder",
                         "--issue", "210", "--phase", "phase0",
                         "--pr", "220")
        self.assertEqual(r.returncode, 1)
        self.assertIn("212", r.stdout)
        # The refused duplicate was NOT recorded as a fresh result.
        st = self.state(210, "phase0")
        self.assertEqual([e["pr"] for e in st["all_prs"]], [212])

        r = self.run_cli("merge-check", "--repo", "plan-coder",
                         "--branch", "worker/210-harness-edit-phase0",
                         "--pr", "220")
        self.assertEqual(r.returncode, 1)

        r = self.run_cli("merge-check", "--repo", "plan-coder",
                         "--issue", "210", "--phase", "phase0",
                         "--pr", "212")
        self.assertEqual(r.returncode, 0)

    def test_cli_register_check_records_pr_opened(self):
        r = self.run_cli("register-check", "--repo", "plan-coder",
                         "--issue", "300", "--phase", "build",
                         "--pr", "301")
        self.assertEqual(r.returncode, 0, r.stderr)
        st = self.state(300, "build")
        self.assertEqual([e["pr"] for e in st["live_prs"]], [301])


class DeriveTest(unittest.TestCase):
    def test_derive_from_branch(self):
        self.assertEqual(
            reg.derive_from_branch("worker/211-git-refs-state-phase0"),
            (211, "phase0"))
        self.assertEqual(
            reg.derive_from_branch("spike/232-omega-phase0"),
            (232, "phase0"))
        self.assertEqual(
            reg.derive_from_branch("worker/235-omega-phase1"),
            (235, "phase1"))
        self.assertEqual(
            reg.derive_from_branch("worker/99-small-fix"), (99, "build"))
        self.assertIsNone(reg.derive_from_branch("feat/no-number-here"))
        self.assertIsNone(reg.derive_from_branch("develop"))

    def test_scan_verdict(self):
        self.assertEqual(reg.scan_verdict("Verdict: KILL\nbody"), "KILL")
        self.assertEqual(
            reg.scan_verdict("some text\nVerdict: PROCEED (narrow)"),
            "PROCEED")
        self.assertIsNone(reg.scan_verdict("no verdict words here"))


if __name__ == "__main__":
    unittest.main()
