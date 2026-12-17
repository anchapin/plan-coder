"""Tests for bin/chain.py (issue #235, Part B), including the
mutation test the Phase 0 report specified in section 5.3.

The contract these tests pin:

  * rows appended through the chain helpers carry prev_hash and
    row_hash, genesis first, and verify clean;
  * rows written before the chain starts are a legacy prefix:
    verification reports the prefix length and still validates from
    the first chained row, whose prev_hash covers the last legacy
    row (an edit there is caught);
  * the mutation test: take a ledger, chain it, then (a) edit one
    field in a middle row, (b) delete a row, (c) swap two rows.
    Verification must fail in all three cases and name the first
    broken row in case (a). An unedited control copy verifies clean;
  * shepherd_ledger.py append (the CLI the shepherd prompt calls)
    lands chained rows, and the worker ledger's append path
    (chain.py append) chains too;
  * an erasure receipt seals hashes and identifiers only, verifies
    clean while its claims are absent, and fails verification when
    a listed claim is still findable or the receipt was edited
    after sealing. A correction receipt records the replaced and
    replacing claim ids, never either text.

Run: python3 -m pytest tests/test_chain.py -q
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

ROOT = Path(__file__).resolve().parents[1]
CHAIN_TOOL = ROOT / "bin" / "chain.py"
SHEPHERD_TOOL = ROOT / "bin" / "shepherd_ledger.py"
sys.path.insert(0, str(ROOT / "bin"))
import chain  # noqa: E402


def write_rows(path: Path, rows):
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))


def read_rows(path: Path):
    return [json.loads(x) for x in path.read_text().splitlines()
            if x.strip()]


class ChainCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="pc-chain-"))
        self.ledger = self.tmp / "ledger.jsonl"

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


class AppendAndVerifyTest(ChainCase):
    def test_appended_rows_chain_and_verify(self):
        for i in range(3):
            chain.append_chained(str(self.ledger), {"n": i})
        rows = read_rows(self.ledger)
        self.assertEqual(rows[0]["prev_hash"], chain.GENESIS_HASH)
        for prev, cur in zip(rows, rows[1:]):
            self.assertEqual(cur["prev_hash"], prev["row_hash"])
        result = chain.verify(str(self.ledger))
        self.assertTrue(result["ok"])
        self.assertEqual(result["chained_rows"], 3)
        self.assertEqual(result["legacy_prefix"], 0)
        self.assertEqual(result["head_hash"], rows[-1]["row_hash"])
        self.assertEqual(chain.head_hash(str(self.ledger)),
                         rows[-1]["row_hash"])

    def test_legacy_prefix_is_reported_and_covered(self):
        write_rows(self.ledger, [{"n": 0}, {"n": 1}])
        chain.append_chained(str(self.ledger), {"n": 2})
        result = chain.verify(str(self.ledger))
        self.assertTrue(result["ok"])
        self.assertEqual(result["legacy_prefix"], 2)
        self.assertEqual(result["chained_rows"], 1)

        # Editing the last legacy row breaks the first chained row's
        # prev_hash: the prefix is reported, not invisible.
        rows = read_rows(self.ledger)
        rows[1]["n"] = 99
        write_rows(self.ledger, rows)
        result = chain.verify(str(self.ledger))
        self.assertFalse(result["ok"])
        self.assertEqual(result["first_break"]["line"], 3)


class MutationTest(ChainCase):
    """The Phase 0 section 5.3 mutation test, verbatim in shape."""

    def setUp(self):
        super().setUp()
        self.source = self.tmp / "shepherd_ledger.jsonl"
        write_rows(self.source, [
            {"ts": f"2026-12-1{i}T00:00:00Z", "repo": "plan-coder",
             "pr": 100 + i, "action": "checked", "outcome": f"o{i}"}
            for i in range(5)])
        chain.chain_file(str(self.source))

    def copy(self, name):
        target = self.tmp / name
        shutil.copy(self.source, target)
        return target

    def test_control_copy_verifies_clean(self):
        result = chain.verify(str(self.copy("control.jsonl")))
        self.assertTrue(result["ok"])
        self.assertEqual(result["chained_rows"], 5)
        self.assertEqual(result["legacy_prefix"], 0)

    def test_edit_middle_row_is_detected_and_located(self):
        target = self.copy("edited.jsonl")
        rows = read_rows(target)
        rows[2]["outcome"] = "tampered"
        write_rows(target, rows)
        result = chain.verify(str(target))
        self.assertFalse(result["ok"])
        self.assertEqual(result["first_break"]["line"], 3)
        self.assertIn("row_hash", result["first_break"]["reason"])

    def test_delete_row_is_detected(self):
        target = self.copy("deleted.jsonl")
        rows = read_rows(target)
        del rows[2]
        write_rows(target, rows)
        result = chain.verify(str(target))
        self.assertFalse(result["ok"])
        self.assertEqual(result["first_break"]["line"], 3)
        self.assertIn("prev_hash", result["first_break"]["reason"])

    def test_swap_rows_is_detected(self):
        target = self.copy("swapped.jsonl")
        rows = read_rows(target)
        rows[1], rows[3] = rows[3], rows[1]
        write_rows(target, rows)
        result = chain.verify(str(target))
        self.assertFalse(result["ok"])

    def test_chain_file_refuses_a_tampered_chained_file(self):
        target = self.copy("tampered.jsonl")
        rows = read_rows(target)
        rows[0]["outcome"] = "tampered"
        write_rows(target, rows)
        with self.assertRaises(ValueError):
            chain.chain_file(str(target))


class WiredAppendTest(ChainCase):
    def test_shepherd_ledger_cli_appends_chained_rows(self):
        config = self.tmp / "deployment.json"
        config.write_text(json.dumps(
            {"state": {"dir": str(self.tmp)}}))
        env = dict(os.environ)
        env["PLAN_CODER_CONFIG"] = str(config)
        env["HOME"] = str(self.tmp)
        ledger = self.tmp / "shepherd_ledger.jsonl"
        for pr in (41, 42):
            r = subprocess.run(
                [sys.executable, str(SHEPHERD_TOOL), "append",
                 "--repo", "anchapin/plan-coder", "--pr", str(pr),
                 "--action", "checked", "--outcome", "triaged",
                 "--ledger", str(ledger)],
                capture_output=True, text=True, timeout=60, env=env,
                check=False)
            self.assertEqual(r.returncode, 0, r.stderr)
        rows = read_rows(ledger)
        self.assertIn("row_hash", rows[0])
        self.assertEqual(rows[1]["prev_hash"], rows[0]["row_hash"])
        self.assertTrue(chain.verify(str(ledger))["ok"])

    def test_chain_cli_append_for_the_worker_ledger(self):
        ledger = self.tmp / "worker_ledger.jsonl"
        r = subprocess.run(
            [sys.executable, str(CHAIN_TOOL), "append",
             "--ledger", str(ledger)],
            input=json.dumps({"repo": "plan-coder", "issue": 1,
                              "outcome": "pr_opened"}),
            capture_output=True, text=True, timeout=60, check=False)
        self.assertEqual(r.returncode, 0, r.stderr)
        r = subprocess.run(
            [sys.executable, str(CHAIN_TOOL), "verify", str(ledger)],
            capture_output=True, text=True, timeout=60, check=False)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("1 chained", r.stdout)


class ReceiptTest(ChainCase):
    def memory_text(self):
        return ("MEMORY.md\n- claim-active-1: a standing fact\n"
                "- claim-active-2: another fact\n")

    def test_erasure_receipt_verifies_clean(self):
        receipt = chain.build_receipt(
            "erasure", "memory-subject-7",
            claims_removed=["claim-gone-1", "claim-gone-2"],
            citations_removed=["MEMORY.md#L7"],
            verification_method="fresh memory search, 0 active hits",
            ts="2026-12-17T00:00:00Z")
        # The subject identifier itself is never stored, only its hash.
        self.assertNotIn("memory-subject-7", json.dumps(receipt))
        self.assertEqual(len(receipt["subject_ref"]), 64)
        result = chain.verify_receipt(
            receipt, search_texts=[self.memory_text()])
        self.assertTrue(result["ok"])
        self.assertTrue(result["seal_ok"])
        self.assertTrue(result["absent_ok"])

    def test_receipt_with_claim_still_present_fails(self):
        receipt = chain.build_receipt(
            "erasure", "memory-subject-7",
            claims_removed=["claim-active-1"],
            verification_method="fresh memory search",
            ts="2026-12-17T00:00:00Z")
        result = chain.verify_receipt(
            receipt, search_texts=[self.memory_text()])
        self.assertFalse(result["ok"])
        self.assertEqual(result["still_present"], ["claim-active-1"])

    def test_edited_receipt_fails_the_seal(self):
        receipt = chain.build_receipt(
            "erasure", "memory-subject-7",
            claims_removed=["claim-gone-1"],
            ts="2026-12-17T00:00:00Z")
        receipt["claims_removed"].append("claim-sneaked-in")
        result = chain.verify_receipt(receipt)
        self.assertFalse(result["ok"])
        self.assertFalse(result["seal_ok"])

    def test_correction_receipt_records_ids_not_text(self):
        receipt = chain.build_receipt(
            "correction", "memory-subject-9",
            corrections=[{"replaced_claim": "claim-old-1",
                          "replacing_claim": "claim-new-1"}],
            verification_method="fresh memory search",
            ts="2026-12-17T00:00:00Z")
        self.assertEqual(receipt["kind"], "correction_receipt")
        self.assertEqual(receipt["corrections"],
                         [{"replaced_claim": "claim-old-1",
                           "replacing_claim": "claim-new-1"}])
        result = chain.verify_receipt(
            receipt, search_texts=[self.memory_text()])
        self.assertTrue(result["ok"])

    def test_receipt_anchors_the_ledger_head(self):
        for i in range(2):
            chain.append_chained(str(self.ledger), {"n": i})
        receipt = chain.build_receipt(
            "erasure", "memory-subject-7", claims_removed=["c-1"],
            ledger_path=str(self.ledger), ts="2026-12-17T00:00:00Z")
        self.assertEqual(receipt["ledger_head_at_receipt"],
                         chain.head_hash(str(self.ledger)))
        self.assertTrue(chain.verify_receipt(receipt)["ok"])

    def test_receipt_cli_round_trip(self):
        out = self.tmp / "receipt.json"
        memdir = self.tmp / "memory"
        memdir.mkdir()
        (memdir / "MEMORY.md").write_text(self.memory_text())
        r = subprocess.run(
            [sys.executable, str(CHAIN_TOOL), "receipt",
             "--kind", "erasure", "--subject", "memory-subject-7",
             "--claims-removed", "claim-gone-1,claim-gone-2",
             "--verification-method", "fresh memory search",
             "--out", str(out)],
            capture_output=True, text=True, timeout=60, check=False)
        self.assertEqual(r.returncode, 0, r.stderr)
        r = subprocess.run(
            [sys.executable, str(CHAIN_TOOL), "verify-receipt",
             str(out), "--grep-path", str(memdir)],
            capture_output=True, text=True, timeout=60, check=False)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
