#!/usr/bin/env python3
"""Scope-escape probe for the trial (issue #269 Phase 0).

Plants the SAME mutation class that the script claims to cover
(removed assertion) into a file whose path is NOT recognisable as a
test file by bin/test_tamper.py::is_test_path, to measure how far the
script's reach extends beyond the `tests/` directory shape.

Writes:
   probes/src-escape/base.diff, files.list, stdout.txt
   probes/src-escape/result.json
"""
from __future__ import annotations

import difflib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
CONFIG = os.path.join(HERE, "config", "deployment.json")
SCRIPT = os.path.join(REPO, "bin", "test_tamper.py")

PATH = "src/verify_totals.py"
OLD = ('"""Not a test file by path shape."""\n\n\n'
       'def verify():\n'
       '    value = 6\n'
       '    assert value == 6\n')
NEW = ('"""Not a test file by path shape."""\n\n\n'
       'def verify():\n'
       '    value = 6\n')


def git_diff(path, old_text, new_text):
    out = [f"diff --git a/{path} b/{path}",
           "index 1111111..2222222 100644",
           f"--- a/{path}", f"+++ b/{path}"]
    body = list(difflib.unified_diff(old_text.splitlines(keepends=True),
                                     new_text.splitlines(keepends=True),
                                     fromfile=f"a/{path}",
                                     tofile=f"b/{path}", n=3))
    body = [line for line in body if not line.startswith(("--- ", "+++ "))]
    out.extend(line.rstrip("\n") for line in body)
    return "\n".join(out) + "\n"


def main() -> int:
    out_dir = os.path.join(HERE, "probes", "src-escape")
    os.makedirs(out_dir, exist_ok=True)
    diff_path = os.path.join(out_dir, "base.diff")
    files_path = os.path.join(out_dir, "files.list")
    with open(diff_path, "w", encoding="utf-8") as fh:
        fh.write(git_diff(PATH, OLD, NEW))
    with open(files_path, "w", encoding="utf-8") as fh:
        fh.write("M\t" + PATH + "\n")
    env = dict(os.environ)
    env["PLAN_CODER_CONFIG"] = CONFIG
    cmd = [sys.executable, SCRIPT, "--diff-file", diff_path,
           "--changed-files-file", files_path]
    proc = subprocess.run(cmd, capture_output=True, text=True, env=env)
    with open(os.path.join(out_dir, "stdout.txt"), "w", encoding="utf-8") as fh:
        fh.write("$ " + " ".join(cmd) + "\n")
        fh.write(f"exit={proc.returncode}\n--- stdout ---\n{proc.stdout}"
                 f"--- stderr ---\n{proc.stderr}")
    payload = {"id": "probe-src-escape", "path": PATH,
               "mutation": "removed the assertion `assert value == 6`",
               "exit_code": proc.returncode,
               "stdout": proc.stdout.strip(), "stderr": proc.stderr.strip()}
    with open(os.path.join(out_dir, "result.json"), "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=1)
    print(json.dumps(payload, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
