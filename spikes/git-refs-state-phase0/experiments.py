#!/usr/bin/env python3
"""Phase 0 experiments for issue #211: Git refs vs state_write.py.

Runs five measurements against scratch state only and writes results.json:

1. round-trip   : write the real shepherd.json payload (plus workers.json)
                  through a ref N times with small mutations; sha256 of
                  every read-back must equal the bytes written.
2. latency      : median single write / read latency, refs vs
                  state_write.py commit, same payload.
3. concurrency  : W writer processes x K read-modify-write increments of
                  one counter key. Four modes:
                    file          : incumbent protocol (read file, stage,
                                    state_write.py commit)
                    refs-naive    : read ref, write with no CAS
                    refs-cas      : read ref, write with CAS, conflicts
                                    counted, no retry (the drop-in shim's
                                    guarantee: fail visible, never silent)
                    refs-cas-retry: CAS, and on conflict the actor re-reads
                                    and re-applies its increment (what a
                                    transaction-aware writer could do)
4. recovery     : 12 successive writes, then a bad 13th write (valid JSON,
                  wrong content). How many prior versions can each store
                  restore, and what does the restore take?
5. growth       : .git size after the accumulated writes, loose and after
                  `git gc`, extrapolated to a day of shepherd cadence.

Usage: python3 experiments.py --scratch DIR --payload-shepherd F \
           --payload-workers F --state-write ~/workspace/skills/plan-coder/bin/state_write.py \
           --out results.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import statistics
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import refstate  # noqa: E402

WORKER_SRC = r'''
import json, os, random, subprocess, sys, time
sys.path.insert(0, os.environ["SPIKE_DIR"])
import refstate

mode = sys.argv[1]; target = sys.argv[2]; k = int(sys.argv[3])
state_write = os.environ["STATE_WRITE"]
random.seed(os.getpid())

def jitter():
    time.sleep(random.uniform(0.002, 0.015))

conflicts = 0; lock_errors = 0; done = 0
for _ in range(k):
    if mode == "file":
        with open(target, "rb") as fh:
            data = json.loads(fh.read())
        data["counter"] = data.get("counter", 0) + 1
        staging = target + f".new-{os.getpid()}"
        with open(staging, "w") as fh:
            json.dump(data, fh)
        jitter()
        subprocess.run([sys.executable, state_write, "commit", staging, target],
                       check=True, capture_output=True)
        os.remove(staging)
        done += 1
    elif mode.startswith("refs"):
        repo, name = target.split("::", 1)
        while True:
            h, raw = refstate.read_with_head(repo, name)
            data = json.loads(raw) if raw else {}
            data["counter"] = data.get("counter", 0) + 1
            jitter()
            try:
                if mode == "refs-naive":
                    refstate.write(repo, name, json.dumps(data).encode())
                else:
                    refstate.write(repo, name, json.dumps(data).encode(),
                                   expect=h if h is not None else "")
                done += 1
                break
            except refstate.ConflictError:
                conflicts += 1
                if mode == "refs-cas":
                    break  # fail visible; the increment is dropped loudly
                # refs-cas-retry: loop re-reads and re-applies
            except RuntimeError as exc:
                if "lock" in str(exc).lower():
                    lock_errors += 1
                    if mode == "refs-naive":
                        break
                    continue
                raise
print(json.dumps({"done": done, "conflicts": conflicts,
                  "lock_errors": lock_errors}))
'''


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def fresh_repo(path: str) -> str:
    if os.path.exists(path):
        shutil.rmtree(path)
    subprocess.run(["git", "init", "--quiet", path], check=True)
    return path


def dir_size(path: str) -> int:
    total = 0
    for root, _dirs, files in os.walk(path):
        for f in files:
            total += os.path.getsize(os.path.join(root, f))
    return total


def exp_roundtrip(repo: str, payloads: dict) -> dict:
    out = {}
    for name, raw in payloads.items():
        ok = True
        data = json.loads(raw)
        for i in range(10):
            data["roundtrip_probe"] = i
            blob = json.dumps(data, indent=1, sort_keys=True).encode()
            refstate.write(repo, name, blob, message=f"roundtrip {i}")
            back = refstate.read(repo, name)
            if sha(back) != sha(blob):
                ok = False
        out[name] = {"bytes": len(raw), "writes": 10, "lossless": ok}
    return out


def exp_latency(repo: str, scratch: str, payload: bytes,
                state_write: str) -> dict:
    name = "latency.json"
    ref_w, ref_r, file_w, file_r = [], [], [], []
    dest = os.path.join(scratch, "latency-file.json")
    staging = dest + ".new"
    data = json.loads(payload)
    for i in range(30):
        data["latency_probe"] = i
        blob = json.dumps(data, indent=1, sort_keys=True).encode()
        t0 = time.perf_counter()
        refstate.write(repo, name, blob)
        ref_w.append(time.perf_counter() - t0)
        t0 = time.perf_counter()
        refstate.read(repo, name)
        ref_r.append(time.perf_counter() - t0)
        with open(staging, "wb") as fh:
            fh.write(blob)
        t0 = time.perf_counter()
        subprocess.run([sys.executable, state_write, "commit", staging, dest],
                       check=True, capture_output=True)
        file_w.append(time.perf_counter() - t0)
        t0 = time.perf_counter()
        with open(dest, "rb") as fh:
            fh.read()
        file_r.append(time.perf_counter() - t0)
    med = lambda xs: round(statistics.median(xs) * 1000, 2)  # noqa: E731
    return {"payload_bytes": len(payload), "iterations": 30,
            "refs_write_ms": med(ref_w), "refs_read_ms": med(ref_r),
            "file_commit_ms": med(file_w), "file_read_ms": med(file_r)}


def exp_concurrency(scratch: str, state_write: str,
                    workers: int = 4, per_worker: int = 25) -> dict:
    env = dict(os.environ, SPIKE_DIR=HERE, STATE_WRITE=state_write)
    results = {}
    for mode in ("file", "refs-naive", "refs-cas", "refs-cas-retry"):
        if mode == "file":
            target = os.path.join(scratch, f"conc-{mode}.json")
            with open(target, "w") as fh:
                json.dump({"counter": 0}, fh)
        else:
            repo = fresh_repo(os.path.join(scratch, f"conc-{mode}"))
            refstate.write(repo, "conc.json", b'{"counter": 0}')
            target = f"{repo}::conc.json"
        procs = [subprocess.Popen(
            [sys.executable, "-c", WORKER_SRC, mode, target, str(per_worker)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            env=env) for _ in range(workers)]
        agg = {"done": 0, "conflicts": 0, "lock_errors": 0}
        for p in procs:
            out, err = p.communicate()
            if p.returncode != 0:
                agg["worker_error"] = err.strip()[-300:]
            else:
                row = json.loads(out.strip().splitlines()[-1])
                for key in ("done", "conflicts", "lock_errors"):
                    agg[key] += row[key]
        if mode == "file":
            with open(target) as fh:
                final = json.load(fh)["counter"]
        else:
            repo, name = target.split("::", 1)
            final = json.loads(refstate.read(repo, name))["counter"]
        expected = workers * per_worker
        results[mode] = {**agg, "expected": expected, "final_counter": final,
                         "lost_updates": expected - final}
    return results


def exp_recovery(repo: str, scratch: str, payload: bytes,
                 state_write: str) -> dict:
    # refs side: 12 good writes, then a bad 13th (valid JSON, wrong content)
    name = "recovery.json"
    base = json.loads(payload)
    for i in range(12):
        base["recovery_marker"] = i
        refstate.write(repo, name,
                       json.dumps(base, indent=1, sort_keys=True).encode(),
                       message=f"good write {i}")
    bad = json.dumps({"tracked_prs": [], "recovery_marker": "BAD"}).encode()
    refstate.write(repo, name, bad, message="bad write")
    hist = refstate.history(repo, name)
    t0 = time.perf_counter()
    prev = hist[1]  # the commit before the bad write
    prev_head = refstate.head(repo, name)
    blob = refstate.read(repo, name, at=prev)
    refstate.write(repo, name, blob, message="restore pre-bad version")
    refs_restore_ms = round((time.perf_counter() - t0) * 1000, 2)
    restored = json.loads(refstate.read(repo, name))
    refs_ok = restored.get("recovery_marker") == 11
    refs_depth = len(hist)  # every version ever written stays addressable

    # file side: same sequence through state_write.py (keep default 5)
    dest = os.path.join(scratch, "recovery-file.json")
    staging = dest + ".new"
    for i in range(12):
        base["recovery_marker"] = i
        with open(staging, "wb") as fh:
            fh.write(json.dumps(base, indent=1, sort_keys=True).encode())
        subprocess.run([sys.executable, state_write, "commit", staging, dest],
                       check=True, capture_output=True)
    with open(staging, "wb") as fh:
        fh.write(bad)
    subprocess.run([sys.executable, state_write, "commit", staging, dest],
                   check=True, capture_output=True)
    backups = sorted(f for f in os.listdir(scratch)
                     if f.startswith("recovery-file.json.statebak-"))
    t0 = time.perf_counter()
    shutil.copy2(os.path.join(scratch, backups[-1]), dest)
    file_restore_ms = round((time.perf_counter() - t0) * 1000, 2)
    with open(dest) as fh:
        file_ok = json.load(fh).get("recovery_marker") == 11
    return {"writes_before_bad": 12,
            "refs": {"restored_previous": refs_ok,
                     "restore_ms": refs_restore_ms,
                     "versions_addressable": refs_depth,
                     "note": "restore = write blob of HEAD~1 as a new commit; "
                             "history keeps the bad write too, for forensics"},
            "file": {"restored_previous": file_ok,
                     "restore_ms": file_restore_ms,
                     "backups_kept": len(backups),
                     "versions_addressable": len(backups),
                     "note": "restore = copy newest .statebak over dest; "
                             "depth capped by --keep (default 5)"}}


def exp_growth(repo: str) -> dict:
    git_dir = os.path.join(repo, ".git")
    loose = dir_size(git_dir)
    subprocess.run(["git", "-C", repo, "gc", "--quiet"], check=True)
    packed = dir_size(git_dir)
    return {"repo": repo, "size_loose_bytes": loose,
            "size_after_gc_bytes": packed}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scratch", required=True)
    ap.add_argument("--payload-shepherd", required=True)
    ap.add_argument("--payload-workers", required=True)
    ap.add_argument("--state-write", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    os.makedirs(args.scratch, exist_ok=True)
    with open(args.payload_shepherd, "rb") as fh:
        shepherd = fh.read()
    with open(args.payload_workers, "rb") as fh:
        workers = fh.read()

    results = {}
    repo = fresh_repo(os.path.join(args.scratch, "main-repo"))
    results["roundtrip"] = exp_roundtrip(
        repo, {"shepherd.json": shepherd, "workers.json": workers})
    results["latency"] = exp_latency(repo, args.scratch, shepherd,
                                      args.state_write)
    results["concurrency"] = exp_concurrency(args.scratch, args.state_write)
    results["recovery"] = exp_recovery(repo, args.scratch, shepherd,
                                        args.state_write)
    # growth measured on the main repo after roundtrip+latency+recovery
    # writes (10+10 roundtrip, 30 latency, 14 recovery = 64 writes of
    # ~0.6-0.8 MB payloads)
    results["growth"] = exp_growth(repo)
    results["growth"]["writes_accumulated"] = 64

    with open(args.out, "w") as fh:
        json.dump(results, fh, indent=1)
    print(json.dumps(results, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
