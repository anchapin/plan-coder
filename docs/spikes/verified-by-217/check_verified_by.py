#!/usr/bin/env python3
"""Existence check for proposed `verified_by` bindings (issue #217, Phase 0).

Prototype only. It answers exactly one question per binding:

    does the bound path (or case) still exist on the repo base?

It does NOT read the contents of a bound test, does not run it, and does not
detect that a bound test has been emptied or weakened — content-level tamper
detection is the existing test-tamper flag's job (bin/test_tamper.py). A
green run means "the proof is still wired up", nothing more.

Bindings file format (plain text, one binding per line):

    repo | contract-line-id | binding

    repo            e.g. `fluxion`, `matchline`
    contract-line-id  e.g. `fluxion/NR-01` (the id assigned in the report)
    binding         one of:
                      path:<repo-relative-path>   must exist in the listing
                      case:<case-id>              must be evidenced in the
                                                  listing (a path naming
                                                  that case) — fluxion
                                                  `fluxion validate --case`
                                                  cases
                      manual                     honest "none, manual check
                                                  only" binding; recorded and
                                                  reported, never resolved

Blank lines and lines starting with `#` are ignored.

Usage:
    python3 check_verified_by.py --bindings BINDINGS --listing REPO=PATH
                                 [--listing REPO=PATH ...]
    python3 check_verified_by.py --bindings BINDINGS --listing PATH

Exit codes:
    0  every bound path/case exists in its listing
    1  at least one bound path/case is missing (each is named)
    2  usage error
"""

from __future__ import annotations

import argparse
import os
import re
import sys

CASE_EVIDENCE_RE = r"case[_-]?{id}(?![0-9])"


class BindingError(Exception):
    """Raised for a malformed bindings file."""


BEGIN_MARKER = "<!-- BEGIN BINDINGS -->"
END_MARKER = "<!-- END BINDINGS -->"


def extract_bindings(text: str) -> str:
    """Return the bindings block from `text`.

    A plain bindings file is returned unchanged. A file that carries the
    `BEGIN BINDINGS` / `END BINDINGS` markers (this report) yields only the
    text between them, so the report can be the single source of truth.
    """
    if BEGIN_MARKER not in text or END_MARKER not in text:
        return text
    body = text.split(BEGIN_MARKER, 1)[1].split(END_MARKER, 1)[0]
    return body


def parse_bindings(text: str) -> list[dict]:
    """Parse a bindings file into [{repo, line_id, binding, kind, target}]."""
    out: list[dict] = []
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) != 3:
            raise BindingError(
                f"line {lineno}: expected 3 '|'-separated fields, got "
                f"{len(parts)}: {raw!r}")
        repo, line_id, binding = parts
        if not repo or not line_id or not binding:
            raise BindingError(f"line {lineno}: empty field in {raw!r}")
        kind, _, target = binding.partition(":")
        if kind == "path":
            if not target:
                raise BindingError(f"line {lineno}: empty path in {raw!r}")
        elif kind == "case":
            if not target:
                raise BindingError(f"line {lineno}: empty case id in {raw!r}")
        elif kind == "manual":
            target = ""
        else:
            raise BindingError(
                f"line {lineno}: unknown binding kind {kind!r} in {raw!r} "
                "(expected path:, case: or manual)")
        out.append({"repo": repo, "line_id": line_id, "binding": binding,
                    "kind": kind, "target": target, "lineno": lineno})
    return out


def read_listing(path: str) -> set[str]:
    """Read a `git ls-tree -r --name-only` listing into a set of paths."""
    with open(path, encoding="utf-8") as fh:
        return {ln.strip() for ln in fh if ln.strip()}


def case_evidenced(case_id: str, listing: set[str]) -> str | None:
    """Return one listing path that evidences `case_id`, or None.

    A case counts as evidenced when a listed path names it, e.g.
    `src/validation/ashrae140/case_600.rs` for case `600`. When several
    paths name the case, the strongest witness is preferred: a validation
    or test path over a documentation or diagram path.
    """
    pattern = re.compile(CASE_EVIDENCE_RE.format(id=re.escape(case_id)),
                          re.IGNORECASE)
    hits = [p for p in listing if pattern.search(p)]
    if not hits:
        return None

    def rank(path: str) -> tuple[int, str]:
        if path.startswith("src/validation/") or path.startswith("tests/"):
            tier = 0
        elif path.startswith("src/"):
            tier = 1
        elif path.startswith(("docs/", "data/", "examples/", "benches/")):
            tier = 3
        else:
            tier = 2
        return (tier, path)

    return sorted(hits, key=rank)[0]


def check(bindings: list[dict], listings: dict[str, set[str]],
          default_listing: set[str] | None) -> dict:
    """Resolve every binding against the listings."""
    resolved, missing, manual = [], [], []
    for b in bindings:
        if b["kind"] == "manual":
            manual.append(b)
            continue
        listing = listings.get(b["repo"], default_listing)
        if listing is None:
            raise BindingError(
                f"no listing supplied for repo {b['repo']!r} "
                f"(binding on line {b['lineno']})")
        if b["kind"] == "path":
            if b["target"] in listing:
                resolved.append(b)
            else:
                missing.append({**b, "detail": "path not found in listing"})
        else:  # case
            evidence = case_evidenced(b["target"], listing)
            if evidence is not None:
                resolved.append({**b, "evidence": evidence})
            else:
                missing.append({**b,
                                "detail": "case not evidenced in listing"})
    return {"resolved": resolved, "missing": missing, "manual": manual}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bindings", required=True,
                    help="bindings file (repo | line-id | binding)")
    ap.add_argument("--listing", action="append", required=True,
                    metavar="[REPO=]PATH",
                    help="file listing; repeatable. Use REPO=PATH to map a "
                         "repo, or a bare PATH as the default listing")
    ap.add_argument("--json", action="store_true",
                    help="emit machine-readable JSON")
    args = ap.parse_args(argv)

    if not os.path.isfile(args.bindings):
        print(f"check_verified_by: bindings file not found: {args.bindings}",
              file=sys.stderr)
        return 2

    listings: dict[str, set[str]] = {}
    default_listing: set[str] | None = None
    for spec in args.listing:
        repo, sep, path = spec.partition("=")
        if not sep:
            default_listing = read_listing(repo)
            continue
        if not os.path.isfile(path):
            print(f"check_verified_by: listing not found: {path}",
                  file=sys.stderr)
            return 2
        listings[repo] = read_listing(path)

    try:
        with open(args.bindings, encoding="utf-8") as fh:
            bindings = parse_bindings(extract_bindings(fh.read()))
        result = check(bindings, listings, default_listing)
    except BindingError as exc:
        print(f"check_verified_by: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"check_verified_by: {exc}", file=sys.stderr)
        return 2

    if args.json:
        import json
        print(json.dumps({
            "bindings": len(bindings),
            "resolved": len(result["resolved"]),
            "missing": [{k: v for k, v in m.items() if k != "lineno"}
                        for m in result["missing"]],
            "manual": [m["line_id"] for m in result["manual"]],
        }, indent=1))
    else:
        print(f"check_verified_by: {len(bindings)} bindings, "
              f"{len(result['resolved'])} resolved, "
              f"{len(result['missing'])} missing, "
              f"{len(result['manual'])} manual-only")
        for m in result["manual"]:
            print(f"  MANUAL: {m['line_id']} — no test/case evidence; "
                  "manual check only")
        for m in result["missing"]:
            print(f"  MISSING: {m['line_id']} — {m['binding']} — "
                  f"{m['detail']}")
    return 1 if result["missing"] else 0


if __name__ == "__main__":
    sys.exit(main())
