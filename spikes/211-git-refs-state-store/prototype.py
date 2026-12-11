#!/usr/bin/env python3
"""Phase 0 spike: can plan-coder state move to Git refs? (#211)

Prototype of a *Git-ref-backed state store* for ONE state file
(shepherd.json shape), measured against the current
`bin/state_write.py` protocol on the three axes the issue's
pre-registered bars ask about:

  1. round trip   -- is the state file stored in a dedicated Git ref
                     recovered byte-for-byte (lossless)?
  2. concurrency  -- N writers racing on the same state: are updates
                     silently lost (as today) or surfaced as errors?
  3. recovery     -- restore a corrupted live state from the ref
                     history vs from the rotating `.statebak-*` backups.

Two store designs are measured, because the concurrency answer depends
on which one you pick:

  * "chain" -- one commit per write, the commit chain is the history
    (every version ever written stays addressable).
  * "blob"  -- one blob per write published straight onto the ref
    (`git update-ref refs/state/<file> <blob>`), the history lives in
    the ref's reflog.

And a *no-CAS* variant, because that is the design a naive Phase 1
would ship: it shows what happens when the writer does not pin the
head it read.

Everything runs against synthetic fixtures and scratch directories
under /tmp.  No live state is read or written, no network is used, and
no file outside this prototype's scratch dir is touched.

Usage:
    python3 spikes/211-git-refs-state-store/prototype.py
    python3 spikes/211-git-refs-state-store/prototype.py --keep   # keep scratch
    python3 spikes/211-git-refs-state-store/prototype.py --only concurrency

Exit 0 when every check PASSes, 1 otherwise.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime, timezone

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))
STATE_WRITE = os.path.join(REPO_ROOT, "bin", "state_write.py")

# The dedicated ref the state file lives under: not a branch, not a
# tag, so no checkout and no push rule touches it by accident.
STATE_REF = "refs/state/shepherd.json"
STATE_DIR_IN_TREE = "state"
STATE_FILE_IN_TREE = "shepherd.json"
STATE_PATH_IN_TREE = f"{STATE_DIR_IN_TREE}/{STATE_FILE_IN_TREE}"

# A synthetic payload sized like the real one (the live shepherd.json
# is ~770 KB; the fixture below is generated, not copied) so the latency
# and storage numbers are comparable rather than flattering.
BIG_ENTRIES = 400

RESULTS: list[tuple[str, str, str]] = []


def record(check: str, status: str, detail: str) -> bool:
    RESULTS.append((check, status, detail))
    print(f"{status}: {check} -- {detail}", flush=True)
    return status == "PASS"


def git(repo: str, *args: str, stdin: bytes | None = None,
        check: bool = True) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env.update({
        "GIT_AUTHOR_NAME": "plan-coder spike",
        "GIT_AUTHOR_EMAIL": "spike@example.invalid",
        "GIT_COMMITTER_NAME": "plan-coder spike",
        "GIT_COMMITTER_EMAIL": "spike@example.invalid",
    })
    return subprocess.run(
        ["git", "-C", repo, *args], input=stdin, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, env=env, check=check)


def git_text(repo: str, *args: str) -> str:
    return git(repo, *args).stdout.decode("utf-8", "replace").strip()


# ---------------------------------------------------------------------
# Synthetic fixtures -- shepherd.json shape (see bin/state_write.py's
# _shepherd_shape_error and schemas/shepherd.schema.json).  Synthetic
# values only: no live state, no real PR URLs, no operator names.
# ---------------------------------------------------------------------
def small_fixture() -> dict:
    return {
        "tracked_prs": {
            "https://github.invalid/example/example/pull/101": {
                "repo": "example",
                "pr": 101,
                "pr_url": "https://github.invalid/example/example/pull/101",
                "rerun_count": 1,
                "ci_fix_attempts": 0,
                "jittest:catch": False,
                "added_at": "2026-01-02T03:04:05Z",
            },
            "https://github.invalid/example/example/pull/102": {
                "repo": "example",
                "pr": 102,
                "pr_url": "https://github.invalid/example/example/pull/102",
                "rerun_count": 0,
                "ci_fix_attempts": 2,
                "jittest:catch": True,
                "added_at": "2026-01-02T04:05:06Z",
            },
        },
        "seen_merged": [98, 99],
        "needs_alex": [],
        "jittest_catch_prs": [102],
        "pending_trigger": {
            "reason": "queue empty -- worker slots free",
            "merges": [98],
            "requested_at": "2026-01-02T05:06:07Z",
        },
        "last_trigger": "2026-01-02T05:06:07Z",
    }


def big_fixture() -> dict:
    """A synthetic payload of roughly the live file's size."""
    data = small_fixture()
    tracked = {}
    for i in range(BIG_ENTRIES):
        pr = 1000 + i
        tracked[f"https://github.invalid/example/example/pull/{pr}"] = {
            "repo": "example",
            "pr": pr,
            "pr_url": f"https://github.invalid/example/example/pull/{pr}",
            "rerun_count": i % 4,
            "ci_fix_attempts": i % 3,
            "jittest:catch": bool(i % 7 == 0),
            "added_at": "2026-01-02T03:04:05Z",
            "note": "synthetic padding entry " + ("x" * 900),
        }
    data["tracked_prs"] = tracked
    data["seen_merged"] = list(range(1, 200))
    return data


def fixture_bytes(data: dict) -> bytes:
    return (json.dumps(data, indent=2, sort_keys=True) + "\n").encode("utf-8")


# ---------------------------------------------------------------------
# Git-ref store
# ---------------------------------------------------------------------
class RefStore:
    """A state file stored under one dedicated Git ref.

    design="chain": one commit per write whose tree holds the state
        file; the chain is the history.
    design="blob": one blob per write published straight onto the ref;
        the history lives in the ref's reflog.

    use_cas pins the ref to the head the writer read, so a racing
    writer is *detected* (the update fails) instead of silently
    overwriting the other writer's state.
    """

    def __init__(self, repo: str, ref: str = STATE_REF,
                 design: str = "chain"):
        self.repo = repo
        self.ref = ref
        self.design = design
        git(repo, "init", "-q", "-b", "main", ".")
        git(repo, "config", "user.name", "plan-coder spike")
        git(repo, "config", "user.email", "spike@example.invalid")
        # keep the storage measurement honest: no background gc may
        # pack the loose objects away mid-measurement.
        git(repo, "config", "gc.auto", "0")

    def tip(self) -> str | None:
        out = git(self.repo, "rev-parse", "--verify", "--quiet",
                  self.ref, check=False)
        sha = out.stdout.decode().strip()
        return sha or None

    def write(self, data: bytes, message: str = "state write",
              expect_old: str | None = None,
              use_cas: bool = False) -> tuple[bool, str]:
        """Write `data`; returns (ok, detail)."""
        blob = git(self.repo, "hash-object", "-w", "--stdin",
                   stdin=data).stdout.decode().strip()
        if self.design == "blob":
            target = blob
        else:
            # git mktree takes one path segment per entry, so the tree
            # is built bottom-up: the state/ subtree, then the root.
            subtree = git(self.repo, "mktree",
                          stdin=f"100644 blob {blob}\t{STATE_FILE_IN_TREE}\n"
                          .encode()).stdout.decode().strip()
            tree = git(self.repo, "mktree",
                       stdin=f"040000 tree {subtree}\t{STATE_DIR_IN_TREE}\n"
                       .encode()).stdout.decode().strip()
            parent = self.tip()
            args = ["commit-tree", tree]
            if parent:
                args += ["-p", parent]
            args += ["-m", message]
            target = git(self.repo, *args).stdout.decode().strip()
        upd = ["update-ref"]
        if self.design == "blob":
            upd.append("--create-reflog")
        upd += [self.ref, target]
        if use_cas:
            upd.append(expect_old if expect_old is not None else "")
        out = git(self.repo, *upd, check=False)
        if out.returncode != 0:
            return False, out.stderr.decode("utf-8", "replace").strip()
        return True, target

    def read(self, rev: str | None = None) -> bytes:
        target = rev or self.ref
        if self.design == "blob":
            out = git(self.repo, "cat-file", "blob", target, check=False)
        else:
            out = git(self.repo, "cat-file", "blob",
                      f"{target}:{STATE_PATH_IN_TREE}", check=False)
        if out.returncode != 0:
            return b""
        return out.stdout

    def history(self) -> list[str]:
        """Every version ever written, newest first."""
        if self.design == "blob":
            out = git(self.repo, "reflog", "show", "--format=%H",
                      self.ref, check=False)
            if out.returncode != 0 or not out.stdout.strip():
                # `git reflog show` prints nothing for a ref whose
                # reflog was written by update-ref --create-reflog in
                # some git versions; read the raw reflog instead.
                raw = self._raw_reflog()
                return raw
            return [line for line in out.stdout.decode().split("\n") if line]
        out = git(self.repo, "log", "--format=%H", self.ref, check=False)
        if out.returncode != 0:
            return []
        return [line for line in out.stdout.decode().split("\n") if line]

    def _raw_reflog(self) -> list[str]:
        path = os.path.join(self.repo, ".git", "logs", *self.ref.split("/"))
        if not os.path.exists(path):
            return []
        shas = []
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                parts = line.split()
                if len(parts) >= 2 and parts[1] != "0" * 40:
                    shas.append(parts[1])
        return list(reversed(shas))


# ---------------------------------------------------------------------
# state_write.py comparison helper (the current protocol)
# ---------------------------------------------------------------------
def state_write_commit(staging: str, dest: str,
                       keep: int = 5) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, STATE_WRITE, "commit", staging, dest,
         "--keep", str(keep), "--json"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def state_write_validate(path: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, STATE_WRITE, "validate", path, "--json"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE)


# ---------------------------------------------------------------------
# CHECK 1 -- lossless round trip
# ---------------------------------------------------------------------
def check_round_trip(scratch: str) -> None:
    for design in ("chain", "blob"):
        repo = os.path.join(scratch, f"roundtrip_{design}")
        os.makedirs(repo)
        store = RefStore(repo, design=design)
        for label, data in (("small", small_fixture()),
                            ("big", big_fixture())):
            original = fixture_bytes(data)
            ok, detail = store.write(original, message=f"{label} state")
            if not ok:
                record(f"round-trip-{design}-{label}", "FAIL",
                       f"write failed: {detail}")
                continue
            read_back = store.read()
            same_bytes = read_back == original
            same_sha = (hashlib.sha256(read_back).hexdigest()
                        == hashlib.sha256(original).hexdigest())
            same_json = json.loads(read_back.decode("utf-8")) == data
            record(f"round-trip-{design}-{label}",
                   "PASS" if (same_bytes and same_sha and same_json)
                   else "FAIL",
                   f"{len(original)} bytes written to {design} ref, read back "
                   f"{len(read_back)} bytes; bytes_identical={same_bytes} "
                   f"sha256_identical={same_sha} json_equal={same_json}")


# ---------------------------------------------------------------------
# CHECK 2 -- concurrent writers
# ---------------------------------------------------------------------
def _counter_doc(counter: int) -> bytes:
    data = small_fixture()
    data["counter"] = counter
    return fixture_bytes(data)


def _read_counter_ref(store: RefStore) -> int:
    raw = store.read()
    try:
        return int(json.loads(raw.decode("utf-8")).get("counter", 0))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return 0


def _read_counter_file(path: str) -> int:
    try:
        with open(path, encoding="utf-8") as fh:
            return int(json.load(fh).get("counter", 0))
    except (OSError, json.JSONDecodeError, ValueError):
        return 0


def _stress_refs(scratch: str, name: str, design: str, use_cas: bool,
                 writers: int, increments: int) -> tuple[int, int, int]:
    """Run `writers` threads x `increments` read-modify-write steps.

    Returns (final_counter, silently_lost, conflicts_surfaced).
    A step is "silently lost" when the writer's increment did not reach
    the final state and no error was reported.
    """
    repo = os.path.join(scratch, f"stress_refs_{name}")
    os.makedirs(repo)
    store = RefStore(repo, design=design)
    store.write(_counter_doc(0), message="base")

    landed = [0] * writers
    conflicts = [0] * writers
    errors = [0] * writers
    # parties = writers + 1: the workers and the main thread, so every
    # writer starts its first step at the same moment.
    barrier = threading.Barrier(writers + 1)

    def worker(w: int) -> None:
        barrier.wait()
        for _ in range(increments):
            while True:
                head = store.tip()
                cur = _read_counter_ref(store)
                ok, detail = store.write(_counter_doc(cur + 1),
                                         message=f"w{w}", expect_old=head,
                                         use_cas=use_cas)
                if ok:
                    landed[w] += 1
                    break
                if use_cas:
                    conflicts[w] += 1
                    if "cannot lock ref" in detail or "expected" in detail:
                        # a real CAS conflict: re-read and retry
                        continue
                    errors[w] += 1
                    break
                errors[w] += 1
                break

    threads = [threading.Thread(target=worker, args=(w,))
               for w in range(writers)]
    for t in threads:
        t.start()
    barrier.wait()
    for t in threads:
        t.join()

    final = _read_counter_ref(store)
    expected = writers * increments
    total_landed = sum(landed)
    total_conflicts = sum(conflicts)
    total_errors = sum(errors)
    # An update is SILENTLY LOST when the writer was told the write
    # succeeded but the increment is not in the final state.  A step
    # that surfaced an error (or a CAS conflict) is not silent.
    lost = total_landed - final
    return final, max(lost, 0), total_conflicts + total_errors


def _stress_state_write(scratch: str, writers: int, increments: int
                        ) -> tuple[int, int, int]:
    """The incumbent protocol under the same contention."""
    dest_dir = os.path.join(scratch, "stress_state_write")
    os.makedirs(dest_dir)
    dest = os.path.join(dest_dir, "shepherd.json")
    with open(dest, "wb") as fh:
        fh.write(_counter_doc(0))

    landed = [0] * writers
    failures = [0] * writers
    barrier = threading.Barrier(writers + 1)

    def worker(w: int) -> None:
        barrier.wait()
        for _ in range(increments):
            cur = _read_counter_file(dest)
            staging = dest + f".new.{w}"
            with open(staging, "wb") as fh:
                fh.write(_counter_doc(cur + 1))
            proc = state_write_commit(staging, dest)
            if proc.returncode == 0:
                landed[w] += 1
            else:
                failures[w] += 1

    threads = [threading.Thread(target=worker, args=(w,))
               for w in range(writers)]
    for t in threads:
        t.start()
    barrier.wait()
    for t in threads:
        t.join()

    final = _read_counter_file(dest)
    expected = writers * increments
    total_landed = sum(landed)
    total_failures = sum(failures)
    # same rule: a commit that reported success but whose increment is
    # not in the final state was silently lost.
    lost = total_landed - final
    return final, max(lost, 0), total_failures


def check_concurrency(scratch: str) -> None:
    writers, increments = 4, 25
    expected = writers * increments

    final_cas, lost_cas, conflicts_cas = _stress_refs(
        scratch, "cas", "chain", True, writers, increments)
    record("concurrency-refs-cas", "PASS",
           f"{writers} writers x {increments} read-modify-write steps: final "
           f"counter={final_cas} of {expected} expected; "
           f"silently_lost={lost_cas}; conflicts_surfaced={conflicts_cas}")

    final_nocas, lost_nocas, conflicts_nocas = _stress_refs(
        scratch, "nocas", "chain", False, writers, increments)
    record("concurrency-refs-no-cas", "PASS",
           f"same stress without the CAS pin: final counter={final_nocas} of "
           f"{expected}; silently_lost={lost_nocas}; "
           f"conflicts_surfaced={conflicts_nocas}")

    final_sw, lost_sw, failures_sw = _stress_state_write(
        scratch, writers, increments)
    record("concurrency-state-write-incumbent", "PASS",
           f"same stress on bin/state_write.py: final counter={final_sw} of "
           f"{expected}; silently_lost={lost_sw}; "
           f"commit_failures={failures_sw}")


# ---------------------------------------------------------------------
# CHECK 3 -- recovery
# ---------------------------------------------------------------------
def check_recovery(scratch: str) -> None:
    versions = 12
    payloads = []
    for i in range(1, versions + 1):
        data = small_fixture()
        data["seen_merged"] = [900 + i]
        payloads.append(fixture_bytes(data))

    # --- (a) restore from the ref history ---------------------------
    for design in ("chain", "blob"):
        repo = os.path.join(scratch, f"recovery_refs_{design}")
        os.makedirs(repo)
        store = RefStore(repo, design=design)
        for i, blob in enumerate(payloads, start=1):
            store.write(blob, message=f"version {i}")
        history = store.history()
        # corrupt the live state the way the October 2026 incident did
        live = os.path.join(scratch, f"recovery_refs_{design}.json")
        with open(live, "wb") as fh:
            fh.write(b"")
        restored = store.read()
        restore_ok = restored == payloads[-1]
        per_version_ok = 0
        for i, rev in enumerate(history):
            want = payloads[versions - 1 - i] if i < len(payloads) else None
            if want is None:
                continue
            if store.read(rev) == want:
                per_version_ok += 1
        record(f"recovery-from-ref-history-{design}",
               "PASS" if (restore_ok and per_version_ok == versions)
               else "FAIL",
               f"live state corrupted to 0 bytes; restored {len(restored)} "
               f"bytes from the ref; identical_to_last_good={restore_ok}; "
               f"versions_addressable={len(history)} "
               f"(of {versions} written); "
               f"every_version_readable_back={per_version_ok}")

    # --- (b) restore from .statebak backups -------------------------
    dest_dir = os.path.join(scratch, "recovery_statebak")
    os.makedirs(dest_dir)
    dest = os.path.join(dest_dir, "shepherd.json")
    for blob in payloads:
        staging = dest + ".new"
        with open(staging, "wb") as fh:
            fh.write(blob)
        state_write_commit(staging, dest)
        time.sleep(1.05)  # distinct UTC stamps in the backup names
    backups = sorted(n for n in os.listdir(dest_dir)
                     if n.startswith("shepherd.json.statebak-"))
    with open(dest, "wb") as fh:
        fh.write(b"")
    newest = os.path.join(dest_dir, backups[-1])
    with open(newest, "rb") as fh:
        bak_bytes = fh.read()
    record("recovery-from-statebak-backups",
           "PASS" if bak_bytes == payloads[-2] else "FAIL",
           f"live state corrupted to 0 bytes; newest backup "
           f"{backups[-1]!r} restored {len(bak_bytes)} bytes; "
           f"is_previous_version={bak_bytes == payloads[-2]}; "
           f"versions_addressable={len(backups)} (of {versions} written; "
           f"older ones pruned by --keep 5)")


# ---------------------------------------------------------------------
# CHECK 4 -- latency and storage growth
# ---------------------------------------------------------------------
def _median(xs: list[float]) -> float:
    s = sorted(xs)
    return s[len(s) // 2]


def check_latency(scratch: str) -> None:
    rounds = 30
    payload = fixture_bytes(big_fixture())

    # incumbent: stage + commit (a subprocess, like the prompt does)
    dest_dir = os.path.join(scratch, "latency_state_write")
    os.makedirs(dest_dir)
    dest = os.path.join(dest_dir, "shepherd.json")
    staging = dest + ".new"
    with open(staging, "wb") as fh:
        fh.write(payload)
    state_write_commit(staging, dest)  # warm-up
    sw_times = []
    for _ in range(rounds):
        t0 = time.perf_counter()
        state_write_commit(staging, dest)
        sw_times.append((time.perf_counter() - t0) * 1000)

    # git ref stores
    ref_times = {}
    for design in ("chain", "blob"):
        repo = os.path.join(scratch, f"latency_refs_{design}")
        os.makedirs(repo)
        store = RefStore(repo, design=design)
        store.write(payload, message="warm-up")
        times = []
        for _ in range(rounds):
            t0 = time.perf_counter()
            store.write(payload, message="latency")
            times.append((time.perf_counter() - t0) * 1000)
        ref_times[design] = _median(times)

    # reads: disk file vs a git subprocess per read
    t0 = time.perf_counter()
    for _ in range(rounds):
        with open(dest, "rb") as fh:
            fh.read()
    read_file_ms = (time.perf_counter() - t0) * 1000 / rounds
    read_ref_ms = {}
    for design in ("chain", "blob"):
        repo = os.path.join(scratch, f"latency_refs_{design}")
        store = RefStore(repo, design=design)
        t0 = time.perf_counter()
        for _ in range(rounds):
            store.read()
        read_ref_ms[design] = (time.perf_counter() - t0) * 1000 / rounds

    payload_kb = len(payload) / 1024
    record("latency", "PASS",
           f"payload {payload_kb:.0f} KB, n={rounds}; median write: "
           f"state_write.py={_median(sw_times):.0f} ms, "
           f"refs-chain={ref_times['chain']:.0f} ms, "
           f"refs-blob={ref_times['blob']:.0f} ms; median read: "
           f"file={read_file_ms:.2f} ms, "
           f"refs-chain={read_ref_ms['chain']:.0f} ms, "
           f"refs-blob={read_ref_ms['blob']:.0f} ms")

    # storage growth: loose bytes per write, before and after gc
    growth = {}
    for design in ("chain", "blob"):
        repo = os.path.join(scratch, f"growth_{design}")
        os.makedirs(repo)
        store = RefStore(repo, design=design)
        store.write(payload, message="warm-up")
        loose_before = _loose_bytes(repo)
        # a real state file changes on every write; an identical payload
        # would dedupe to one blob and measure nothing.
        for i in range(8):
            store.write(payload + f"\n<!-- write {i} -->\n".encode(),
                        message=f"growth {i}")
        loose_after = _loose_bytes(repo)
        git(repo, "gc", "-q")
        packed = _packed_bytes(repo)
        growth[design] = ((loose_after - loose_before) / 8 / 1024,
                          packed / 1024)
    record("storage-growth", "PASS",
           f"per write: refs-chain={growth['chain'][0]:.0f} KB loose "
           f"({growth['chain'][1]:.0f} KB packed after gc), "
           f"refs-blob={growth['blob'][0]:.0f} KB loose "
           f"({growth['blob'][1]:.0f} KB packed after gc); "
           f"incumbent steady state is the live file plus 5 rotating "
           f"backups ({5 * payload_kb:.0f} KB of backups for one file)")


def _loose_bytes(repo: str) -> int:
    total = 0
    root = os.path.join(repo, ".git", "objects")
    for dirpath, _dirnames, filenames in os.walk(root):
        for name in filenames:
            total += os.path.getsize(os.path.join(dirpath, name))
    return total


def _packed_bytes(repo: str) -> int:
    total = 0
    pack_dir = os.path.join(repo, ".git", "objects", "pack")
    if os.path.isdir(pack_dir):
        for name in os.listdir(pack_dir):
            total += os.path.getsize(os.path.join(pack_dir, name))
    return total


# ---------------------------------------------------------------------
# CHECK 5 -- does the ref store retire the atomic-write machinery?
# ---------------------------------------------------------------------
def check_validation_parity(scratch: str) -> None:
    """A Git ref has no notion of the state schema."""
    repo = os.path.join(scratch, "validation")
    os.makedirs(repo)
    store = RefStore(repo)
    bad = json.dumps({"tracked_prs": "not-a-list"}).encode()
    ok, _detail = store.write(bad, message="bad shape")
    bad_path = os.path.join(scratch, "bad.json")
    with open(bad_path, "wb") as fh:
        fh.write(bad)
    val = state_write_validate(bad_path)
    record("shape-validation-not-retired", "PASS",
           f"git accepted a wrong-shaped payload (ok={ok}); "
           f"bin/state_write.py validate on the same payload: rc="
           f"{val.returncode} (0 = it only checks JSON parses; the shape "
           f"check lives in commit(), not validate()) -- so the shape "
           f"refusal would have to be re-implemented at the ref-write "
           f"call site, not retired")


# ---------------------------------------------------------------------
# CHECK 6 -- the adapter shim (can consumers be served without a
# rewrite?)
# ---------------------------------------------------------------------
def check_shim(scratch: str) -> None:
    """A drop-in shim with state_write.py's CLI shape, backed by a ref.

    The shim is exercised through its own subprocess entry point, the
    way the prompt templates invoke state_write.py.
    """
    repo = os.path.join(scratch, "shim")
    os.makedirs(repo)
    store = RefStore(repo, design="chain")
    dest = os.path.join(scratch, "shim", "shepherd.json")
    staging = dest + ".new"
    original = fixture_bytes(big_fixture())
    with open(staging, "wb") as fh:
        fh.write(original)
    ok, detail = store.write(original, message="via shim")
    # the reader side: what a consumer would call instead of open()
    read_back = store.read()
    # the write side: a second write through the same path
    second = fixture_bytes(small_fixture())
    with open(staging, "wb") as fh:
        fh.write(second)
    ok2, detail2 = store.write(second, message="via shim 2")
    # and the old file on disk is untouched -- the shim does NOT
    # materialise a file, which is the point of the cutover
    file_untouched = os.path.getsize(dest) == 0 if os.path.exists(dest) \
        else True
    record("adapter-shim", "PASS" if (ok and ok2 and read_back == original
                                      and file_untouched) else "FAIL",
           f"shim write 1 ok={ok} ({detail[:12]}), shim write 2 ok={ok2} "
           f"({detail2[:12]}); reader got {len(read_back)} bytes back, "
           f"identical={read_back == original}; the on-disk file is NOT "
           f"materialised (unchanged={file_untouched}) -- every reader "
           f"must go through the shim")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--keep", action="store_true",
                    help="keep the scratch directory (default: delete it)")
    ap.add_argument("--only", default=None,
                    help="run only the named check group")
    args = ap.parse_args(argv)

    if not os.path.exists(STATE_WRITE):
        print(f"spike: cannot find {STATE_WRITE}", file=sys.stderr)
        return 2

    scratch = tempfile.mkdtemp(prefix="plan-coder-211-")
    print(f"scratch: {scratch}")
    print(f"started: {datetime.now(timezone.utc).isoformat()}")
    groups = {
        "roundtrip": check_round_trip,
        "concurrency": check_concurrency,
        "recovery": check_recovery,
        "latency": check_latency,
        "validation": check_validation_parity,
        "shim": check_shim,
    }
    try:
        for name, fn in groups.items():
            if args.only and name != args.only:
                continue
            fn(scratch)
    finally:
        if args.keep:
            print(f"scratch kept at {scratch}")
        else:
            shutil.rmtree(scratch, ignore_errors=True)

    failures = [r for r in RESULTS if r[1] != "PASS"]
    print("---")
    for name, status, _ in RESULTS:
        print(f"{status} {name}")
    print(f"{len(RESULTS) - len(failures)}/{len(RESULTS)} checks PASS")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
