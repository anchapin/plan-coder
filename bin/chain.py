#!/usr/bin/env python3
"""Hash-chained ledger rows and sealed erasure/correction receipts
(Omega keepers Phase 1, issue #235, Part B; design in
spikes/omega-232-phase0/REPORT.md section 5).

The worker and shepherd ledgers are append-only by convention only:
any process that can write the state dir can edit or delete a
historical row, and nothing used to detect it. This module adds the
tamper evidence the Phase 0 report specified, and nothing more:

  * Chained rows. Each new row in a chained ledger carries
    `prev_hash` (the effective hash of the previous row) and
    `row_hash` (the hash of this row's canonical form, including
    prev_hash). Canonical form is `json.dumps` with sorted keys and
    no whitespace, the canonicalisation receipt.py's seal already
    uses. The genesis row's prev_hash is 64 zeros. Editing, deleting,
    or reordering a chained row breaks the chain at a localisable
    first broken row; `verify` reports it. Rows written before the
    chain starts are a legacy prefix: verification states the prefix
    length and validates from the first chained row, whose prev_hash
    covers the last legacy row's canonical hash, so an edit to that
    row is still caught.

  * Anchor. A chain alone is defeated by a writer who recomputes the
    whole chain, so the current head hash is meant to be recorded
    outside the ledger: `head` prints it, the receipt builder below
    embeds it as `ledger_head_at_receipt`, and receipt.py record
    accepts ledger heads from a caller. No signatures: the harness
    has no key custody story, and a self-signature from a single
    operator system proves nothing a hash seal plus an anchor does
    not (Phase 0, section 5.1).

  * Erasure / correction receipts. When the forget flow erases a
    memory claim, or a claim is corrected (replaced), a receipt in
    the receipt.py format family records hashes and identifiers
    only, never the forgotten content, sealed with the same
    sha256-of-canonical-body seal receipt.py uses. Verification is
    two steps anyone can re-run: recompute the seal, and re-run the
    absence check (the receipt's listed claims must not be findable
    in the searched texts).

Usage:
    python3 bin/chain.py verify <ledger> [--json]
    python3 bin/chain.py head <ledger>
    python3 bin/chain.py chain <ledger> [--json]
        One-time migration: add prev_hash/row_hash to every row that
        lacks them, in place, atomically. Refuses a file whose
        existing chained rows do not verify.
    python3 bin/chain.py append --ledger <path> --row-json '<json>'
                                [--row-file <path>]
        Append one row, chained. The row JSON comes from --row-json,
        --row-file, or stdin. This is the worker ledger's append
        path at supervisor collection (the worker ledger has no
        append helper of its own; the shepherd ledger chains inside
        shepherd_ledger.py append).
    python3 bin/chain.py receipt --kind erasure|correction
        --subject <identifier> [--claims-removed <a,b>]
        [--citations-removed <a,b>] [--media-removed <a,b>]
        [--correction <replaced>:<replacing>]...
        [--verification-method <text>] [--ledger <path>]
        --out <receipt.json>
    python3 bin/chain.py verify-receipt <receipt.json>
        [--grep-path <file-or-dir>]... [--json]

Exit 0 on success / verification clean; exit 1 when a verification
fails or a chain is broken; exit 2 on usage or IO errors.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from datetime import UTC, datetime

GENESIS_HASH = "0" * 64
CHAIN_FIELDS = ("prev_hash", "row_hash")


def canonical(obj) -> str:
    """The canonical form receipt.py's seal_of already uses."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def row_body(row: dict) -> dict:
    """The row as hashed: everything except its own row_hash."""
    return {k: v for k, v in row.items() if k != "row_hash"}


def compute_row_hash(row: dict) -> str:
    return sha256_text(canonical(row_body(row)))


def effective_hash(row: dict) -> str:
    """A row's hash for chaining purposes.

    A chained row's stored row_hash; a legacy row (no row_hash) is
    hashed over its full canonical form, which equals its body.
    """
    stored = row.get("row_hash")
    if isinstance(stored, str) and stored:
        return stored
    return compute_row_hash(row)


def chain_next(ledger_path: str, row: dict) -> dict:
    """Return `row` plus prev_hash/row_hash for appending to a ledger.

    Reads only the ledger's last row. A missing or empty ledger
    starts from the genesis hash; an unreadable last line raises, and
    the caller decides whether an unchained append is acceptable
    (shepherd_ledger.py treats chaining as best-effort so a chaining
    failure never blocks a merge record).
    """
    prev = GENESIS_HASH
    if os.path.exists(ledger_path):
        last = None
        with open(ledger_path, encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    last = line
        if last is not None:
            prev = effective_hash(json.loads(last))
    chained = {k: v for k, v in row.items() if k not in CHAIN_FIELDS}
    chained["prev_hash"] = prev
    chained["row_hash"] = compute_row_hash(chained)
    return chained


def append_chained(ledger_path: str, row: dict) -> dict:
    chained = chain_next(ledger_path, row)
    os.makedirs(os.path.dirname(os.path.abspath(ledger_path)),
                exist_ok=True)
    with open(ledger_path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(chained) + "\n")
        fh.flush()
        os.fsync(fh.fileno())
    return chained


def read_numbered_rows(ledger_path: str) -> list[tuple[int, dict | None]]:
    """(1-based line number, row) per non-blank line; None = bad JSON."""
    out = []
    with open(ledger_path, encoding="utf-8") as fh:
        for lineno, line in enumerate(fh, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                row = None
            out.append((lineno, row if isinstance(row, dict) else None))
    return out


def verify(ledger_path: str) -> dict:
    """Walk a ledger and check every chained row's links.

    ok is True when no break is found. A break is the first row whose
    stored row_hash does not recompute, whose prev_hash does not
    match the previous row's effective hash, that carries a row_hash
    without a prev_hash, or that does not parse. Trailing-row
    truncation is NOT detectable from the chain alone (that is what
    the external anchor is for) and is not claimed here.
    """
    numbered = read_numbered_rows(ledger_path)
    legacy_prefix = 0
    chained = 0
    seen_chained = False
    prev_effective = GENESIS_HASH
    head = GENESIS_HASH
    first_break = None
    for lineno, row in numbered:
        if row is None:
            first_break = {"line": lineno, "reason": "row does not parse"}
            break
        if "row_hash" not in row:
            if not seen_chained:
                legacy_prefix += 1
            prev_effective = effective_hash(row)
            head = prev_effective
            continue
        seen_chained = True
        chained += 1
        if "prev_hash" not in row:
            first_break = {"line": lineno,
                           "reason": "chained row has no prev_hash"}
            break
        if row["prev_hash"] != prev_effective:
            first_break = {
                "line": lineno,
                "reason": ("prev_hash mismatch: the previous row was "
                           "edited, deleted, or reordered")}
            break
        if compute_row_hash(row) != row["row_hash"]:
            first_break = {
                "line": lineno,
                "reason": "row_hash mismatch: this row was edited"}
            break
        prev_effective = row["row_hash"]
        head = prev_effective
    return {
        "ledger": ledger_path,
        "ok": first_break is None,
        "rows": len(numbered),
        "legacy_prefix": legacy_prefix,
        "chained_rows": chained,
        "head_hash": head if numbered else None,
        "first_break": first_break,
    }


def head_hash(ledger_path: str) -> str | None:
    numbered = read_numbered_rows(ledger_path)
    if not numbered:
        return None
    _lineno, last = numbered[-1]
    if last is None:
        raise ValueError("last ledger row does not parse")
    return effective_hash(last)


def chain_file(ledger_path: str) -> dict:
    """One-time migration: chain every unchained row, in place.

    Existing chained rows must verify in sequence; a file that
    already fails verification is refused rather than re-sealed over
    its own break. The rewrite is atomic (temp file + os.replace).
    """
    numbered = read_numbered_rows(ledger_path)
    rows = []
    prev = GENESIS_HASH
    added = 0
    for lineno, row in numbered:
        if row is None:
            raise ValueError(f"line {lineno} does not parse; refusing")
        if "row_hash" in row:
            if row.get("prev_hash") != prev:
                raise ValueError(
                    f"line {lineno}: existing chain does not verify "
                    "(prev_hash mismatch); refusing to re-seal")
            if compute_row_hash(row) != row["row_hash"]:
                raise ValueError(
                    f"line {lineno}: existing chain does not verify "
                    "(row_hash mismatch); refusing to re-seal")
            prev = row["row_hash"]
            rows.append(row)
            continue
        new_row = {k: v for k, v in row.items() if k not in CHAIN_FIELDS}
        new_row["prev_hash"] = prev
        new_row["row_hash"] = compute_row_hash(new_row)
        prev = new_row["row_hash"]
        rows.append(new_row)
        added += 1
    tmp = ledger_path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row) + "\n")
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, ledger_path)
    return {"ledger": ledger_path, "rows": len(rows),
            "chained_added": added, "head_hash": prev if rows else None}


def seal_of(receipt: dict) -> str:
    """sha256 of the canonical body, exactly as receipt.py seals."""
    return sha256_text(canonical(
        {k: v for k, v in receipt.items() if k != "seal"}))


def build_receipt(kind: str, subject: str, claims_removed=None,
                  citations_removed=None, media_removed=None,
                  corrections=None, verification_method: str = "",
                  ledger_path: str | None = None,
                  ts: str | None = None) -> dict:
    """Build (and seal) one erasure or correction receipt.

    `subject` is the raw subject identifier; only its sha256 is
    stored, never the identifier itself, and never any content.
    `corrections` is a list of {"replaced_claim", "replacing_claim"}
    id pairs for kind=correction.
    """
    if kind not in ("erasure", "correction"):
        raise ValueError(f"unknown receipt kind: {kind}")
    stamp = ts or datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    receipt = {
        "kind": f"{kind}_receipt",
        "ts": stamp,
        "subject_ref": sha256_text(str(subject)),
        "claims_removed": list(claims_removed or []),
        "citations_removed": list(citations_removed or []),
        "generated_media_removed": list(media_removed or []),
        "verification": {"method": verification_method,
                         "checked_at": stamp},
    }
    if kind == "correction":
        receipt["corrections"] = [
            {"replaced_claim": c["replaced_claim"],
             "replacing_claim": c["replacing_claim"]}
            for c in (corrections or [])]
    if ledger_path:
        head = head_hash(ledger_path)
        if head:
            receipt["ledger_head_at_receipt"] = head
    receipt["seal"] = {"sha256": seal_of(receipt)}
    return receipt


def verify_receipt(receipt: dict, search_texts=None) -> dict:
    """Recompute the seal; optionally re-run the absence check.

    When search_texts (an iterable of strings) is given, every erased
    claim id and every replaced claim id must be absent from all of
    them; a receipt whose listed claims are still findable is a
    failed receipt, by construction (Phase 0, section 5.3).
    """
    stored = (receipt.get("seal") or {}).get("sha256")
    seal_ok = stored is not None and stored == seal_of(receipt)
    absent_ok = None
    still_present = []
    if search_texts is not None:
        texts = list(search_texts)
        ids = list(receipt.get("claims_removed") or [])
        ids += [c.get("replaced_claim") for c in
                (receipt.get("corrections") or []) if isinstance(c, dict)]
        for claim_id in ids:
            if claim_id and any(claim_id in t for t in texts):
                still_present.append(claim_id)
        absent_ok = not still_present
    ok = seal_ok and (absent_ok is not False)
    return {"ok": ok, "seal_ok": seal_ok, "absent_ok": absent_ok,
            "still_present": still_present,
            "kind": receipt.get("kind")}


def _write_json_atomic(path: str, obj: dict) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=1)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)


def _grep_texts(paths) -> list[str]:
    texts = []
    for raw in paths:
        if os.path.isdir(raw):
            for root, _dirs, files in os.walk(raw):
                for name in sorted(files):
                    if name.endswith((".md", ".txt", ".json", ".jsonl")):
                        texts.append(_read_quiet(os.path.join(root, name)))
        else:
            texts.append(_read_quiet(raw))
    return [t for t in texts if t is not None]


def _read_quiet(path: str) -> str | None:
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return None


def _csv(value: str | None) -> list[str]:
    if not value:
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_ver = sub.add_parser("verify", help="verify a ledger's hash chain")
    p_ver.add_argument("ledger")
    p_ver.add_argument("--json", action="store_true")

    p_head = sub.add_parser("head", help="print a ledger's head hash")
    p_head.add_argument("ledger")

    p_chain = sub.add_parser("chain", help="one-time migration: chain "
                                           "every unchained row in place")
    p_chain.add_argument("ledger")
    p_chain.add_argument("--json", action="store_true")

    p_app = sub.add_parser("append", help="append one chained row")
    p_app.add_argument("--ledger", required=True)
    p_app.add_argument("--row-json", default=None)
    p_app.add_argument("--row-file", default=None)
    p_app.add_argument("--json", action="store_true")

    p_rec = sub.add_parser("receipt", help="write a sealed erasure or "
                                           "correction receipt")
    p_rec.add_argument("--kind", required=True,
                       choices=("erasure", "correction"))
    p_rec.add_argument("--subject", required=True,
                       help="subject identifier; only its sha256 is stored")
    p_rec.add_argument("--claims-removed", default="")
    p_rec.add_argument("--citations-removed", default="")
    p_rec.add_argument("--media-removed", default="")
    p_rec.add_argument("--correction", action="append", default=[],
                       help="<replaced_claim>:<replacing_claim>, repeatable")
    p_rec.add_argument("--verification-method", default="")
    p_rec.add_argument("--ledger", default=None,
                       help="ledger whose head hash anchors the receipt")
    p_rec.add_argument("--out", required=True)
    p_rec.add_argument("--json", action="store_true")

    p_vrec = sub.add_parser("verify-receipt",
                            help="verify a receipt's seal and, with "
                                 "--grep-path, its absence check")
    p_vrec.add_argument("receipt")
    p_vrec.add_argument("--grep-path", action="append", default=[])
    p_vrec.add_argument("--json", action="store_true")

    args = ap.parse_args(argv)

    try:
        if args.cmd == "verify":
            if not os.path.exists(args.ledger):
                print(f"chain: ledger not found: {args.ledger}",
                      file=sys.stderr)
                return 2
            result = verify(args.ledger)
            if args.json:
                print(json.dumps(result, indent=1))
            elif result["ok"]:
                print(f"OK: {result['rows']} row(s), "
                      f"{result['chained_rows']} chained, legacy prefix "
                      f"{result['legacy_prefix']}, head "
                      f"{result['head_hash']}")
            else:
                br = result["first_break"]
                print(f"BROKEN: line {br['line']}: {br['reason']} "
                      f"({result['chained_rows']} chained row(s) before "
                      f"the break)")
            return 0 if result["ok"] else 1

        if args.cmd == "head":
            if not os.path.exists(args.ledger):
                print(f"chain: ledger not found: {args.ledger}",
                      file=sys.stderr)
                return 2
            head = head_hash(args.ledger)
            if head is None:
                print("chain: ledger is empty", file=sys.stderr)
                return 2
            print(head)
            return 0

        if args.cmd == "chain":
            if not os.path.exists(args.ledger):
                print(f"chain: ledger not found: {args.ledger}",
                      file=sys.stderr)
                return 2
            result = chain_file(args.ledger)
            if args.json:
                print(json.dumps(result, indent=1))
            else:
                print(f"CHAINED: {result['rows']} row(s), "
                      f"{result['chained_added']} newly chained, head "
                      f"{result['head_hash']} -> {args.ledger}")
            return 0

        if args.cmd == "append":
            raw = args.row_json
            if raw is None and args.row_file:
                with open(args.row_file, encoding="utf-8") as fh:
                    raw = fh.read()
            if raw is None:
                raw = sys.stdin.read()
            row = json.loads(raw)
            if not isinstance(row, dict):
                print("chain: row must be a JSON object", file=sys.stderr)
                return 2
            chained = append_chained(args.ledger, row)
            if args.json:
                print(json.dumps(chained, indent=1))
            else:
                print(f"APPENDED: row_hash {chained['row_hash']} "
                      f"-> {args.ledger}")
            return 0

        if args.cmd == "receipt":
            corrections = []
            for item in args.correction:
                replaced, sep, replacing = item.partition(":")
                if not sep or not replaced or not replacing:
                    print(f"chain: --correction must be "
                          f"<replaced>:<replacing>, got {item!r}",
                          file=sys.stderr)
                    return 2
                corrections.append({"replaced_claim": replaced,
                                    "replacing_claim": replacing})
            receipt = build_receipt(
                args.kind, args.subject,
                claims_removed=_csv(args.claims_removed),
                citations_removed=_csv(args.citations_removed),
                media_removed=_csv(args.media_removed),
                corrections=corrections,
                verification_method=args.verification_method,
                ledger_path=args.ledger)
            _write_json_atomic(args.out, receipt)
            if args.json:
                print(json.dumps(receipt, indent=1))
            else:
                print(f"RECEIPT: {receipt['kind']} sealed "
                      f"{receipt['seal']['sha256']} -> {args.out}")
            return 0

        if args.cmd == "verify-receipt":
            with open(args.receipt, encoding="utf-8") as fh:
                receipt = json.load(fh)
            texts = (_grep_texts(args.grep_path)
                     if args.grep_path else None)
            result = verify_receipt(receipt, search_texts=texts)
            result["receipt"] = args.receipt
            if args.json:
                print(json.dumps(result, indent=1))
            elif result["ok"]:
                print(f"OK: {result['kind']} seal verifies"
                      + ("" if result["absent_ok"] is None else
                         "; listed claims absent from searched texts"))
            else:
                if not result["seal_ok"]:
                    print("FAILED: seal does not recompute "
                          "(receipt was edited after sealing)")
                if result["still_present"]:
                    print("FAILED: claims still present: "
                          + ", ".join(result["still_present"]))
            return 0 if result["ok"] else 1
    except (ValueError, json.JSONDecodeError) as exc:
        print(f"chain: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"chain: error: {exc}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
