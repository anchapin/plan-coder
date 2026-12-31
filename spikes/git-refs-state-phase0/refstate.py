#!/usr/bin/env python3
"""Prototype: plan-coder JSON state stored in Git refs (Phase 0, issue #211).

One JSON document per ref, stored as a single blob in a one-entry tree,
with each write a commit whose parent is the previous head of the ref:

    refs/plan-coder/state/<name>  ->  commit -> tree -> { <name>: blob }

Writes use `git update-ref <ref> <new> <old>` as a compare-and-swap: the
write lands only if the ref still points at the commit the writer based
its new state on. A lost race is a loud ConflictError, never a silent
overwrite. Every prior version stays reachable from the ref's history
until garbage collection.

The module also exposes a state_write.py-shaped shim (validate / commit /
read) so the existing prompt call sites could keep their command shape:
`commit <staging> <dest>` validates the staging bytes as JSON, then stores
them under the ref named by dest's basename; `read <dest>` prints the
current bytes to stdout.

Nothing here touches live state: the repo is always a scratch repo named
by the caller.

Usage:
    python3 refstate.py init  --repo R
    python3 refstate.py write --repo R --name shepherd.json --file F [--expect SHA]
    python3 refstate.py read  --repo R --name shepherd.json
    python3 refstate.py log   --repo R --name shepherd.json
    python3 refstate.py shim-commit --repo R <staging> <dest>
    python3 refstate.py shim-read   --repo R <dest>
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys

REF_PREFIX = "refs/plan-coder/state/"
ZERO = "0" * 40


class ConflictError(RuntimeError):
    """The ref moved between the writer's read and its compare-and-swap."""


IDENT_ENV = {
    "GIT_AUTHOR_NAME": "plan-coder state prototype",
    "GIT_AUTHOR_EMAIL": "state-prototype@localhost",
    "GIT_COMMITTER_NAME": "plan-coder state prototype",
    "GIT_COMMITTER_EMAIL": "state-prototype@localhost",
}


def _git(repo: str, *args: str, inp: bytes | None = None) -> bytes:
    p = subprocess.run(["git", "-C", repo, *args], input=inp,
                       capture_output=True,
                       env={**os.environ, **IDENT_ENV})
    if p.returncode != 0:
        raise RuntimeError(
            f"git {' '.join(args[:2])} failed: "
            f"{p.stderr.decode('utf-8', 'replace').strip()}")
    return p.stdout


def ref_for(name: str) -> str:
    return REF_PREFIX + name


def head(repo: str, name: str) -> str | None:
    p = subprocess.run(
        ["git", "-C", repo, "rev-parse", "--verify", "--quiet",
         ref_for(name)], capture_output=True)
    if p.returncode != 0:
        return None
    return p.stdout.decode().strip()


def read(repo: str, name: str, at: str | None = None) -> bytes:
    rev = at or ref_for(name)
    return _git(repo, "cat-file", "blob", f"{rev}:{name}")


def read_with_head(repo: str, name: str) -> tuple[str | None, bytes | None]:
    h = head(repo, name)
    if h is None:
        return None, None
    return h, read(repo, name, at=h)


def write(repo: str, name: str, data: bytes,
          expect: str | None = None, message: str = "state write") -> str:
    """Store data as the new head of the ref. If expect is given, the
    write is a compare-and-swap against that commit; pass expect="" to
    require the ref to not exist yet. Returns the new commit sha."""
    blob = _git(repo, "hash-object", "-w", "--stdin", inp=data).decode().strip()
    tree = _git(repo, "mktree",
                inp=f"100644 blob {blob}\t{name}\n".encode()).decode().strip()
    argv = ["commit-tree", tree]
    parent = head(repo, name)
    if parent:
        argv += ["-p", parent]
    commit = _git(repo, *argv, inp=message.encode()).decode().strip()
    old = expect if expect is not None else (parent or ZERO)
    if expect == "":
        old = ZERO
    p = subprocess.run(["git", "-C", repo, "update-ref",
                        ref_for(name), commit, old], capture_output=True)
    if p.returncode != 0:
        raise ConflictError(
            f"update-ref CAS failed for {ref_for(name)}: "
            f"{p.stderr.decode('utf-8', 'replace').strip()}")
    return commit


def history(repo: str, name: str) -> list[str]:
    p = subprocess.run(["git", "-C", repo, "rev-list", ref_for(name)],
                       capture_output=True)
    if p.returncode != 0:
        return []
    return p.stdout.decode().split()


# --- state_write.py-shaped shim -------------------------------------------

def shim_commit(repo: str, staging: str, dest: str) -> dict:
    with open(staging, "rb") as fh:
        raw = fh.read()
    json.loads(raw.decode("utf-8"))  # refuse non-JSON, like state_write.py
    name = os.path.basename(dest)
    commit = write(repo, name, raw, message=f"shim commit {name}")
    return {"committed": dest, "ref": ref_for(name), "commit": commit,
            "bytes": len(raw)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", required=True)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init")
    p = sub.add_parser("write"); p.add_argument("--name"); p.add_argument("--file")
    p = sub.add_parser("read"); p.add_argument("--name")
    p = sub.add_parser("log"); p.add_argument("--name")
    p = sub.add_parser("shim-commit"); p.add_argument("staging"); p.add_argument("dest")
    p = sub.add_parser("shim-read"); p.add_argument("dest")
    args = ap.parse_args(argv)

    if args.cmd == "init":
        subprocess.run(["git", "init", "--quiet", args.repo], check=True)
        print(f"initialised scratch repo {args.repo}")
    elif args.cmd == "write":
        with open(args.file, "rb") as fh:
            data = fh.read()
        print(write(args.repo, args.name, data))
    elif args.cmd == "read":
        sys.stdout.buffer.write(read(args.repo, args.name))
    elif args.cmd == "log":
        print("\n".join(history(args.repo, args.name)))
    elif args.cmd == "shim-commit":
        print(json.dumps(shim_commit(args.repo, args.staging, args.dest)))
    elif args.cmd == "shim-read":
        sys.stdout.buffer.write(read(args.repo, os.path.basename(args.dest)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
