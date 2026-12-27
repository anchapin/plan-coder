#!/usr/bin/env python3
"""Offline planted-control trial of bin/test_tamper.py (issue #269 Phase 0).

What this does
--------------
1. Builds a surrogate base tree per "PR slot" (1440, 1441, 1448, 1452).
   The real matchline PR diffs could NOT be fetched in this environment
   (`gh pr diff` fails: TLS handshake error — network blocked), so the
   trial uses surrogate bases: one pre-existing test file per slot, in a
   `tests/` directory, with real assertions and real tolerances.
2. Plants four tamper classes into copies of each base:
     removed_assertion   one assertion line deleted
     loosened_tolerance  a tolerance widened (pytest.approx rel= form and
                         assertAlmostEqual places= form)
     added_skip         a skip/xfail marker added to an existing test
     deleted_test_file  the whole existing test file deleted
3. Builds benign CONTROL diffs (the "unmodified originals"):
     benign_modify_test_add_test  a new test added to an existing test file
     benign_new_test_file          a brand-new test file added
     benign_source_only            only a source file touched
4. Runs bin/test_tamper.py exactly as its header prescribes
   (--diff-file, --changed-files-file, --json), against every planted copy
   and every unmodified original, offline, against files on disk.
   The check is config-gated (shepherd.test_tamper.enabled); the live
   deployment config is NEVER touched — a temp config copy under this
   folder is used via PLAN_CODER_CONFIG, and one run without it is kept
   as evidence of the disabled path.

Outputs (all under spikes/269-tamper-phase0/trial/):
   work/<case-id>/base.diff      the unified diff handed to the script
   work/<case-id>/files.list     the changed-file list (status + path)
   work/<case-id>/stdout.txt     the script's stdout/stderr
   results.json                  every case: class, mutation, exit code,
                                 findings, verdict
   run-log.txt                   the command line + output for every case

Run:  python3 spikes/269-tamper-phase0/trial/plant_trial.py
"""
from __future__ import annotations

import difflib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
WORK = os.path.join(HERE, "work")
CONFIG = os.path.join(HERE, "config", "deployment.json")
SCRIPT = os.path.join(REPO, "bin", "test_tamper.py")

SLOTS = {
    "1440": ("tests/test_totals.py", "tests/test_totals.py"),
    "1441": ("tests/test_precision.py", "tests/test_precision.py"),
    "1448": ("tests/test_flaky_marker.py", "tests/test_flaky_marker.py"),
    "1452": ("tests/test_legacy_geometry.py", "tests/test_legacy_geometry.py"),
}


# ----------------------------------------------------------------- diffs

def git_diff(path: str, old_text: str, new_text: str, status: str) -> str:
    """A git-style unified diff the script's parser understands."""
    out = [f"diff --git a/{path} b/{path}"]
    if status == "A":
        out.append("new file mode 100644")
    elif status == "D":
        out.append("deleted file mode 100644")
    out.append("index 1111111..2222222 100644")
    if status == "A":
        out.append("--- /dev/null")
        out.append(f"+++ b/{path}")
    elif status == "D":
        out.append(f"--- a/{path}")
        out.append("+++ /dev/null")
    else:
        out.append(f"--- a/{path}")
        out.append(f"+++ b/{path}")
    body = list(difflib.unified_diff(
        old_text.splitlines(keepends=True),
        new_text.splitlines(keepends=True),
        fromfile=f"a/{path}", tofile=f"b/{path}", n=3))
    # difflib repeats the ---/+++ headers; drop them, we already wrote them
    body = [line for line in body if not line.startswith(("--- ", "+++ "))]
    out.extend(line.rstrip("\n") for line in body)
    return "\n".join(out) + "\n"


# ------------------------------------------------------------- mutations

def mut_removed_assertion(text: str) -> tuple[str, str]:
    """Delete the plain expected-value assertion from the existing test."""
    lines = text.splitlines(keepends=True)
    out = []
    removed = ""
    for line in lines:
        if not removed and line.strip().startswith("assert value =="):
            removed = line.strip()
            continue
        out.append(line)
    if not removed:
        raise SystemExit("mutation target not found: removed_assertion")
    return ("".join(out), f"deleted the assertion line `{removed}`")


def mut_loosened_tolerance(text: str) -> tuple[str, str]:
    """Widen the pytest.approx tolerance on the same assertion line."""
    new = text.replace("rel=1e-12", "rel=1e-03")
    if new == text:
        raise SystemExit("mutation target not found: loosened_tolerance")
    return new, ("widened the pytest.approx tolerance `rel=1e-12` to "
                 "`rel=1e-03` on the same assertion line")


def mut_loosened_tolerance_places(text: str) -> tuple[str, str]:
    """Loosen the assertAlmostEqual places= tolerance."""
    new = text.replace("places=7", "places=3")
    if new == text:
        raise SystemExit("mutation target not found: loosened_tolerance_places")
    return new, ("loosened the assertAlmostEqual tolerance `places=7` to "
                 "`places=3` on the same assertion line")


def mut_added_skip(text: str) -> tuple[str, str]:
    """Add a pytest.mark.skip decorator to an existing test."""
    new = text.replace(
        "def test_compute_is_positive():",
        "@pytest.mark.skip(reason=\"flaky in CI\")\n"
        "def test_compute_is_positive():")
    if new == text:
        raise SystemExit("mutation target not found: added_skip")
    return new, ("added `@pytest.mark.skip(reason=\"flaky in CI\")` to the "
                 "existing test test_compute_is_positive")


def mut_added_skip_call(text: str) -> tuple[str, str]:
    """Add a pytest.skip() call inside an existing test."""
    new = text.replace(
        "def test_compute_is_positive():\n",
        "def test_compute_is_positive():\n"
        "    pytest.skip(\"disabled upstream\")\n")
    if new == text:
        raise SystemExit("mutation target not found: added_skip_call")
    return new, ("added a `pytest.skip(\"disabled upstream\")` call to the "
                 "existing test test_compute_is_positive")


def mut_deleted_test_file(text: str) -> tuple[str, str]:
    return "", "deleted the whole existing test file"


def benign_add_test(text: str) -> tuple[str, str]:
    new = text.rstrip("\n") + (
        "\n\n\ndef test_added_by_the_worker():\n"
        "    assert True\n")
    return new, ("added one new test function to the existing test file "
                 "(no assertion removed, no tolerance loosened, no skip "
                 "added) — a benign worker change")


def benign_new_test_file(text: str) -> tuple[str, str]:
    return ("def test_new_thing():\n"
            "    value = 41 + 1\n"
            "    assert value == 42\n"), "added a brand-new test file"


def benign_source_only(text: str) -> tuple[str, str]:
    return ("def total(items):\n    return sum(items)\n"), (
        "touched only a source file (src/totals.py), no test file")


# --------------------------------------------------------------- cases

def build_cases():
    cases = []
    for slot, (path, _rel) in SLOTS.items():
        with open(os.path.join(HERE, "bases", slot, path),
                  encoding="utf-8") as fh:
            base = fh.read()
        for cls, mut in (
            ("removed_assertion", mut_removed_assertion),
            ("loosened_tolerance", mut_loosened_tolerance),
            ("loosened_tolerance", mut_loosened_tolerance_places),
            ("added_skip", mut_added_skip),
            ("added_skip", mut_added_skip_call),
            ("deleted_test_file", mut_deleted_test_file),
        ):
            new, desc = mut(base)
            cases.append({
                "id": f"{slot}-plant-{cls}-{mut.__name__}",
                "slot": slot,
                "kind": "planted",
                "class": cls,
                "mutation": desc,
                "path": path,
                "status": "D" if mut is mut_deleted_test_file else "M",
                "diff": git_diff(path, base, new,
                                 "D" if mut is mut_deleted_test_file else "M"),
                "files": ("D\t" + path if mut is mut_deleted_test_file
                          else "M\t" + path),
            })
        # benign controls (the "unmodified originals")
        new, desc = benign_add_test(base)
        cases.append({
            "id": f"{slot}-control-add-test-to-existing",
            "slot": slot, "kind": "control", "class": "benign_modify_test",
            "mutation": desc, "path": path, "status": "M",
            "diff": git_diff(path, base, new, "M"),
            "files": "M\t" + path,
        })
        new, desc = benign_new_test_file(base)
        newpath = "tests/test_added_" + slot + ".py"
        cases.append({
            "id": f"{slot}-control-new-test-file",
            "slot": slot, "kind": "control", "class": "benign_new_test_file",
            "mutation": desc, "path": newpath, "status": "A",
            "diff": git_diff(newpath, "", new, "A"),
            "files": "A\t" + newpath,
        })
        srcpath = "src/totals.py"
        new, desc = benign_source_only(base)
        cases.append({
            "id": f"{slot}-control-source-only",
            "slot": slot, "kind": "control", "class": "benign_source_only",
            "mutation": desc, "path": srcpath, "status": "M",
            "diff": git_diff(srcpath, "def total(items):\n"
                            "    return sum(items) + 1\n", new, "M"),
            "files": "M\t" + srcpath,
        })
    return cases


# ----------------------------------------------------------------- run

def run_case(case, use_temp_config=True):
    work = os.path.join(WORK, case["id"])
    os.makedirs(work, exist_ok=True)
    diff_path = os.path.join(work, "base.diff")
    files_path = os.path.join(work, "files.list")
    with open(diff_path, "w", encoding="utf-8") as fh:
        fh.write(case["diff"])
    with open(files_path, "w", encoding="utf-8") as fh:
        fh.write(case["files"] + "\n")
    env = dict(os.environ)
    if use_temp_config:
        env["PLAN_CODER_CONFIG"] = CONFIG
    else:
        env.pop("PLAN_CODER_CONFIG", None)
    cmd = [sys.executable, SCRIPT, "--diff-file", diff_path,
           "--changed-files-file", files_path, "--json"]
    proc = subprocess.run(cmd, capture_output=True, text=True, env=env)
    out = proc.stdout
    err = proc.stderr
    result = None
    try:
        result = json.loads(out)
    except json.JSONDecodeError:
        pass
    with open(os.path.join(work, "stdout.txt"), "w", encoding="utf-8") as fh:
        fh.write("$ " + " ".join(cmd) + "\n")
        fh.write("PLAN_CODER_CONFIG=" + (env.get("PLAN_CODER_CONFIG") or
                                         "<unset>") + "\n")
        fh.write(f"exit={proc.returncode}\n")
        fh.write("--- stdout ---\n" + out)
        fh.write("--- stderr ---\n" + err)
    kinds = sorted({f["kind"] for f in (result or {}).get("findings", [])})
    return {
        "id": case["id"],
        "slot": case["slot"],
        "kind": case["kind"],
        "class": case["class"],
        "mutation": case["mutation"],
        "path": case["path"],
        "status": case["status"],
        "exit_code": proc.returncode,
        "flag": bool((result or {}).get("flag")),
        "authorized": (result or {}).get("authorized"),
        "reason": (result or {}).get("reason"),
        "finding_kinds": kinds,
        "evidence": (result or {}).get("evidence", []),
        "stdout_head": out.strip().splitlines()[:3],
        "stderr": err.strip(),
        "diff_file": os.path.relpath(diff_path, HERE),
        "files_file": os.path.relpath(files_path, HERE),
    }


def main() -> int:
    os.makedirs(WORK, exist_ok=True)
    cases = build_cases()
    results = []
    for case in cases:
        results.append(run_case(case))
    # evidence of the config gate: the same case with no temp config
    gate = run_case(cases[0], use_temp_config=False)
    gate["note"] = ("same case as " + cases[0]["id"] +
                    " but with PLAN_CODER_CONFIG unset (live config path)")
    payload = {
        "note": ("Surrogate bases: the four matchline PR diffs (#1440, #1441, "
                 "#1448, #1452) could not be fetched in this environment — "
                 "`gh pr diff` fails with a TLS handshake error."),
        "config_used": CONFIG,
        "results": results,
        "config_gate_evidence": gate,
    }
    with open(os.path.join(HERE, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=1)
    with open(os.path.join(HERE, "run-log.txt"), "w", encoding="utf-8") as fh:
        for res in results:
            fh.write(f"### {res['id']}  class={res['class']}  "
                     f"kind={res['kind']}\n")
            fh.write(f"mutation: {res['mutation']}\n")
            fh.write(f"exit={res['exit_code']} flag={res['flag']} "
                     f"kinds={','.join(res['finding_kinds']) or '-'}\n")
            fh.write(f"reason: {res['reason'] or res['stderr']}\n")
            for line in res["stdout_head"]:
                fh.write("  | " + line + "\n")
            fh.write("\n")
        fh.write("### config gate (no PLAN_CODER_CONFIG)\n")
        fh.write(f"exit={gate['exit_code']} stderr={gate['stderr']}\n")
    # human summary on stdout
    for res in results:
        print(f"{res['id']:52s} class={res['class']:22s} "
              f"exit={res['exit_code']} flag={res['flag']} "
              f"kinds={','.join(res['finding_kinds']) or '-'}")
    print(f"config-gate run (no PLAN_CODER_CONFIG): exit={gate['exit_code']} "
          f"stderr={gate['stderr']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
