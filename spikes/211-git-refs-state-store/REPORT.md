# Issue #211 Phase 0 — can plan-coder state move to Git refs?

**Verdict: PROCEED (narrow), for a Phase 1 proposal only.** All three
pre-registered PROCEED conditions are met on measured evidence, and none
of the three KILL conditions fires *for a full cutover*. The margin is
honest but thin, and the verdict carries three hard conditions that a
Phase 1 proposal must satisfy (see [Conditions](#conditions-a-phase-1-proposal-must-meet)).

The incumbent (`bin/state_write.py`) has **not** failed since its
machinery landed on 2026-11-08. What refs buy is *conflict visibility*
and *unbounded, addressable recovery history* — not a fix for an active
failure. Whether that trade is worth a migration is the Phase 1
decision, not this spike's.

Everything below was measured against synthetic fixtures and scratch
directories under `/tmp`. **No live state was read or written, no
network was used, and no file outside `spikes/211-git-refs-state-store/`
was modified.**

---

## 1. What was built

| File | What it is |
|---|---|
| `spikes/211-git-refs-state-store/prototype.py` | The runnable prototype + measurement harness. 14 checks, each printing `PASS`/`FAIL`. |
| `spikes/211-git-refs-state-store/CONSUMER-MAP.md` | Every consumer of `workers.json` / `shepherd.json` in this tree, with its adapter cost. |
| `spikes/211-git-refs-state-store/REPORT.md` | This file. |

Two store designs are measured, because the concurrency answer depends
on which one you pick:

* **`chain`** — one commit per write, the commit chain is the history
  (`hash-object` → `mktree` → `commit-tree` → `update-ref`).
* **`blob`** — one blob per write published straight onto the ref
  (`hash-object` → `update-ref --create-reflog`); the history lives in
  the ref's reflog.

And a **no-CAS** variant of each, because a naive Phase 1 would ship
without pinning the head the writer read. The measurements below show
that variant is the *only* thing that could trip a KILL bar.

The fixture is a synthetic `shepherd.json`-shaped document
(`tracked_prs` / `seen_merged` / `needs_alex` / `jittest_catch_prs` /
`pending_trigger` / `last_trigger`), in two sizes: a small one (909 B)
and a large one (498 327 B, generated to be comparable to the live
file's size so latency and storage numbers are not flattering).

---

## 2. Round trip — lossless (PROCEED condition 1)

**Command**

```
python3 spikes/211-git-refs-state-store/prototype.py --only roundtrip
```

**Output**

```
PASS: round-trip-chain-small -- 909 bytes written to chain ref, read back 909 bytes; bytes_identical=True sha256_identical=True json_equal=True
PASS: round-trip-chain-big -- 498327 bytes written to chain ref, read back 498327 bytes; bytes_identical=True sha256_identical=True json_equal=True
PASS: round-trip-blob-small -- 909 bytes written to blob ref, read back 909 bytes; bytes_identical=True sha256_identical=True json_equal=True
PASS: round-trip-blob-big -- 498327 bytes written to blob ref, read back 498327 bytes; bytes_identical=True sha256_identical=True json_equal=True
```

Every write is recovered byte-for-byte: the bytes are identical, the
sha256 is identical, and the parsed JSON equals the input, for both
designs and both payload sizes. **PROCEED condition 1: MET.**

---

## 3. Concurrency — at least as safe as the incumbent (PROCEED condition 2)

**Command**

```
python3 spikes/211-git-refs-state-store/prototype.py --only concurrency
```

**Output**

```
PASS: concurrency-refs-cas -- 4 writers x 25 read-modify-write steps: final counter=100 of 100 expected; silently_lost=0; conflicts_surfaced=248
PASS: concurrency-refs-no-cas -- same stress without the CAS pin: final counter=25 of 100; silently_lost=75; conflicts_surfaced=0
PASS: concurrency-state-write-incumbent -- same stress on bin/state_write.py: final counter=27 of 100; silently_lost=72; commit_failures=1
```

The stress is 4 threads each doing 25 read-modify-write increments of
one counter — 100 expected increments. "Silently lost" means the writer
was *told the write succeeded* and the increment is not in the final
state: the failure mode that costs the operator a worker's status.

| Store | Final counter | Silently lost | Conflicts surfaced |
|---|---|---|---|
| refs **with** the CAS pin | **100 / 100** | **0** | 248 |
| refs **without** the CAS pin | 25 / 100 | **75** | 0 |
| `bin/state_write.py` (incumbent) | 27 / 100 | **72** | 0 |

Two findings, and they are the whole story of this spike:

1. **The CAS pin is the mechanism, not Git.** A ref update without a
   pinned expected head loses 75 of 100 updates silently — *worse* than
   the incumbent's 72, and it trips the KILL clause "concurrent writers
   can silently clobber each other". With the pin
   (`git update-ref <ref> <new> <old>`, which fails when the ref moved),
   a lost race becomes a **loud** failure at commit time and nothing is
   silently lost. **Any Phase 1 design that skips the pin is not safer
   than files and must not ship.**
2. **The incumbent has a live concurrency wart of its own.** Under
   contention `state_write.py` can fail a commit outright. Reproduced
   independently of the prototype harness:

   ```
   commit failures: 1
     writer 1 iter 11 rc 2 stderr: state_write: file not found: None
   final counter: 25 of 100
   ```

   Exit 2 with `file not found: None` — that is `shutil.copy2` racing
   the backup-name suffixing/pruning in `_prune_backups` (two commits
   inside one second pick the same `.statebak-<UTC>` name). The failure
   is in the *backup* machinery, not in the atomic replace. Today's
   cycles are mostly serialized by the cron schedule, so this is latent
   rather than routine — but it is real, and it means the incumbent is
   **not** a zero-loss baseline.

**PROCEED condition 2: MET — with the CAS pin as a condition of the
design.** Without it, this bar fails.

---

## 4. Recovery — refs vs `.statebak` backups

**Command**

```
python3 spikes/211-git-refs-state-store/prototype.py --only recovery
```

**Output**

```
PASS: recovery-from-ref-history-chain -- live state corrupted to 0 bytes; restored 902 bytes from the ref; identical_to_last_good=True; versions_addressable=12 (of 12 written); every_version_readable_back=12
PASS: recovery-from-ref-history-blob -- live state corrupted to 0 bytes; restored 902 bytes from the ref; identical_to_last_good=True; versions_addressable=12 (of 12 written); every_version_readable_back=12
PASS: recovery-from-statebak-backups -- live state corrupted to 0 bytes; newest backup 'shepherd.json.statebak-20261211T225944Z' restored 902 bytes; is_previous_version=True; versions_addressable=5 (of 12 written; older ones pruned by --keep 5)
```

The corruption is the real one: the live file truncated to 0 bytes, as
happened to `shepherd.json` on 2026-10-26 and to `workers.json` on
2026-10-23.

| | Restore the last good version | Versions still addressable |
|---|---|---|
| refs (`chain` or `blob`) | yes, from the ref tip | **12 of 12** — every version ever written |
| `.statebak` backups | yes, from the newest backup | **5 of 12** — older ones pruned by `--keep 5` |

Both restore the last good version. The difference is depth: the ref
history keeps *every* version, so an operator who notices the
corruption hours later can still get the state as it was at any
earlier point; the rotating backup keeps only the last five, and the
older ones are **gone**. The `.statebak` rotation also has to be paid
for in disk: five copies of a 487 KB file is ~2.4 MB per state file.

The ref design also makes a bad write *forensic* rather than merely
reverted: the wrong-shaped write stays in history.

---

## 5. Latency and storage cost

**Command**

```
python3 spikes/211-git-refs-state-store/prototype.py --only latency
```

**Output**

```
PASS: latency -- payload 487 KB, n=30; median write: state_write.py=63 ms, refs-chain=164 ms, refs-blob=52 ms; median read: file=0.06 ms, refs-chain=27 ms, refs-blob=26 ms
PASS: storage-growth -- per write: refs-chain=12 KB loose (12 KB packed after gc), refs-blob=12 KB loose (9 KB packed after gc); incumbent steady state is the live file plus 5 rotating backups (2433 KB of backups for one file)
```

* **Write latency.** The `blob` design (52 ms) is *faster* than the
  incumbent (63 ms) — it is two Git plumbing calls against
  `state_write.py`'s copy + fsync + `os.replace` + fsync. The `chain`
  design (164 ms) is ~2.6× slower, because a commit is four calls plus
  a commit object. If Phase 1 wants write parity, the `blob` design is
  the one to take; if it wants per-version history with commit metadata,
  it takes `chain` and pays 100 ms.
* **Read latency.** 26–27 ms per read against 0.06 ms for a file read.
  A read is one `git cat-file` subprocess. This is the real cost of the
  design, and it is paid by *every* reader (dashboard, plan_coder,
  flagbatch, doctor). A handful of reads per 30-minute cycle is
  immaterial; a read-per-row would not be.
* **Storage.** 12 KB loose per write for both designs — Git's delta
  compression against the previous version does the work that
  `.statebak`'s five full copies do, and does it better. Packed after
  `gc`: 12 KB (chain) / 9 KB (blob) per version. The growth is
  **unbounded** (every version is kept), so a scheduled `gc` is
  mandatory in any Phase 1 — git's auto-gc threshold would not fire
  until roughly 1 GB of loose objects had accumulated.

---

## 6. Does the ref store retire the atomic-write machinery?

**Command**

```
python3 spikes/211-git-refs-state-store/prototype.py --only validation
```

**Output**

```
PASS: shape-validation-not-retired -- git accepted a wrong-shaped payload (ok=True); bin/state_write.py validate on the same payload: rc=0 (0 = it only checks JSON parses; the shape check lives in commit(), not validate()) -- so the shape refusal would have to be re-implemented at the ref-write call site, not retired
```

Git has **no notion of the state schema**: `git update-ref` accepted
`{"tracked_prs": "not-a-list"}`, which `state_write.py commit()` would
have refused (its `commit()`, not its `validate()`, that carries the
shape check — hence `validate`'s rc=0).

So the honest accounting of what a ref store retires:

| `state_write.py` responsibility | Retired by refs? |
|---|---|
| temp file + fsync + `os.replace` (atomic replace) | **Yes** — a ref update is atomic. |
| rotating `.statebak-*` backups | **Yes** — the ref history *is* the backup, and a better one (§4). |
| staging file (agent writes `<file>.new`, commit moves it) | **Yes** — the shim takes the bytes directly. |
| JSON parse check | No — must be re-implemented at the ref-write call site. |
| **shape check** (`_workers_shape_error` / `_shepherd_shape_error`) | **No** — must be re-implemented at the ref-write call site. |

The last two rows are the honest catch in the "refs retire the
atomic-write machinery" claim: the *mechanics* are retired, but the
*validation* is not — it has to move, not disappear. The logic is
reusable (`bin/state_write.py`'s `shape_error()` is a pure function of
the parsed data and the destination name), so this is a call-site move,
not a re-invention. **A design that ships the ref store without the
shape check would be strictly less safe than the incumbent.**

---

## 7. The adapter shim

**Command**

```
python3 spikes/211-git-refs-state-store/prototype.py --only shim
```

**Output**

```
PASS: adapter-shim -- shim write 1 ok=True (d53a21d580fa), shim write 2 ok=True (36d4a7bff360); reader got 498327 bytes back, identical=True; the on-disk file is NOT materialised (unchanged=True) -- every reader must go through the shim
```

The last clause is the load-bearing one: the shim does **not** keep a
materialized file. That is what makes this a cutover rather than a
hybrid, and it is why the KILL clause about "complexity without
retiring the machinery" is not tripped.

---

## 8. Consumer map

Full detail, with per-consumer adapter cost and the grep commands used
to enumerate them, is in [`CONSUMER-MAP.md`](CONSUMER-MAP.md). Summary:

| | Consumers | Adapter cost |
|---|---|---|
| **Writers** | supervisor prompt, shepherd prompt, main-agent `pending_trigger` relay | **Drop-in CLI shim** with `state_write.py`'s CLI shape and exit codes (`0`/`1`/`2`); the prompts' *read* instructions change (the file no longer exists) — an instruction edit, not a logic change. |
| **`bin/state_write.py` itself** | — | Replaced. Mechanics retired; shape validation re-used at the new call site. |
| **Readers** | `bin/dashboard.py` (2 load sites), `bin/plan_coder.py` (1), `bin/flagbatch.py` (1), `bin/doctor.py` (1 loop + a backup counter) | `dashboard`/`plan_coder`/`flagbatch`: **one-line load-site change**, preserving each one's tolerance contract (dashboard/plan_coder tolerate a missing file; flagbatch raises). `doctor`: the `.statebak-*` counter becomes a ref-history counter — the only consumer whose *logic* changes. |
| **Not consumers** | `bin/transcript_search.py` (string literal only), `bin/prompt_check*.py` (grep the prompts), `bin/schema_inventory_phase0.py` (metadata), `bin/shepherd_ledger.py` (a different file: append-only JSONL), `bin/recovery.py` / `attention.py` / `metrics_rollup.py` / `experiments.py` / `goldfish.py` / `jittest.py` (all read the JSONL ledgers) | No change. |

**Two corrections to the issue's premises** (both verified in this
tree, `main` @ `45a28df`):

* `bin/flightdeck.py` **does not exist** in this tree — `ls
  bin/flightdeck.py` → "No such file or directory". `bin/schema_inventory_phase0.py:525`
  already records this. (The issue's consumer list assumed it was a
  reader; it is not, because it is not there.)
* `bin/leviathan_refresh.py` **does not exist** either — same check.
  `grep -rn leviathan` finds no such file.

Neither is a consumer to serve, so the shim bar is unaffected; but a
Phase 1 proposal that copies the issue's consumer list would be
planning against two files that are not in the tree.

**PROCEED condition 3: MET.** Every consumer is served by an adapter
shim or a one-line load-site change; **no consumer needs a rewrite.**

The hidden cost is not in the consumers — it is that the state dir
stops being "a directory of files anything can `open()`" and becomes a
Git repo reachable only through the shim. That is why the
fixture-based tests (`tests/fixtures/dashboard_live`, `dashboard_state`,
`dashboard_v2_state`) and the two prompt readers are where a Phase 1
proposal must spend its budget.

---

## 9. The sync story (KILL condition 3)

There is **no sync to preserve**: the state dir is not a git repository
and lives on one VM's disk. So the question "which remote, which repo"
has a defensible answer today, and it is *none*:

* A dedicated **local** state repo (e.g. `<state dir>/state.git`) keeps
  exactly the current failure domain — same disk, same host, **no
  network and no auth in the commit path**. This is the design the
  prototype measures, and it is what makes the design "no worse than
  the one it replaces".
* Two constraints follow for any Phase 1 proposal:
  1. **State refs must never be pushed to the public plan-coder
     repository.** `shepherd.json` carries tracked PRs, operator flags
     and decision notes; publishing it would be a new exposure, and
     coupling a state write to a network push would add a failure mode
     worse than the one being replaced — a KILL condition on its own.
     Note the repo's own publish gate, `bin/sync_public.py`, pushes
     `origin main` and scans the public tree for internal identifiers;
     state refs under `refs/state/` are not on `main`, but a Phase 1
     must add an explicit guard rather than rely on that.
  2. **A remote, if one is ever added, is a backup target only**,
     synced out of band, never in the commit path.

**KILL condition 3: does not fire** — because the design deliberately
has no remote. The failure mode it introduces (a local repo that can
be corrupted, or whose history grows unbounded) is not worse than
"a file that can be truncated and whose backups are pruned".

---

## 10. Bar-by-bar accounting

### PROCEED conditions (all three required)

| # | Condition | Verdict | Evidence |
|---|---|---|---|
| 1 | Prototype round-trips the state file losslessly | **MET** | §2: bytes, sha256 and parsed JSON identical, both designs, both sizes |
| 2 | Concurrent-write behavior at least as safe as the current protocol | **MET** | §3: 0 of 100 silently lost with the CAS pin vs 72 of 100 for the incumbent; the pin is a condition of the design |
| 3 | Every consumer served by an adapter shim rather than a rewrite | **MET** | §8 + `CONSUMER-MAP.md`: 3 writer shims, 4 one-line reader changes, 1 logic change (doctor's counter), no rewrites |

### KILL conditions (any one blocks)

| # | Condition | Verdict | Evidence |
|---|---|---|---|
| 1 | Refs add latency or operational complexity **without retiring** the atomic-write machinery | **Does not fire** — for a *full cutover* | §5: write latency at parity or better (blob 52 ms vs 63 ms); read latency +26 ms, paid a handful of times per cycle. §6: the atomic replace, the backup rotation and the staging file are all retired. **A hybrid (refs for writers, files kept for readers) would trip this clause** — it keeps both stores — so the hybrid is excluded from this verdict. |
| 2 | Concurrent writers can silently clobber each other | **Does not fire** — with the CAS pin | §3: 0 of 100 silently lost with the pin. **Without the pin it fires hard** (75 of 100 lost), which is why the pin is a hard condition below. |
| 3 | The sync story creates a new failure mode worse than the one it replaces | **Does not fire** | §9: no remote at all; same disk, same host, no network or auth in the commit path |

---

## 11. Conditions a Phase 1 proposal must meet

1. **The CAS pin is mandatory.** `git update-ref <ref> <new> <old>` with
   the head the writer actually read, and the shim must surface a
   conflict as a *distinct, loud* failure — not a retry that hides it,
   and not a fallback to a plain overwrite. Without this the design is
   *less* safe than the incumbent and must not ship (§3).
2. **The shape check moves, it does not disappear.** The shim must call
   `bin/state_write.py`'s `shape_error()` (or an exact copy of it) before
   publishing to the ref. Git will not do this for us (§6).
3. **Full cutover, no hybrid, local-only repo, never pushed.** A
   dedicated local state repo, no remote in the commit path, and an
   explicit guard that state refs are never pushed (§9, §10).

## 12. What refs do *not* fix

Actor-level read-modify-write staleness is unchanged. Two cycles that
both read version N and each write a full replacement state still
overwrite each other *in intent*; refs make the second write either
fail loudly (pinned CAS, the shim's default) or land with the
overwritten version preserved and recoverable in history. Transactional
merging of two actors' edits is a **protocol change in the prompts**,
not a property of the store, and this spike does not claim it.

## 13. Other costs a Phase 1 must budget for

* **Unbounded history** → a scheduled `git gc` is mandatory (§5).
* **Read latency** +26 ms per read, paid by every reader (§5).
* **The fixture-based tests** are the real consumer map: every
  `tests/fixtures/dashboard*` state dir must be written *through* the
  shim, or the readers must keep a file fallback (§8).
* **The prompt phrase lists** in `bin/prompt_check.py` (`"state_write.py
  commit"`) and `bin/prompt_check_supervisor.py` must change in
  lockstep with the prompt templates, or `tests/test_prompt_check.py`
  fails (§8, R6/R7).
* **`bin/doctor.py`'s `.statebak-*` counter** becomes a ref-history
  counter (§8, R4).

---

## 14. Commands run, and the repo test suite

### The prototype

```
$ python3 spikes/211-git-refs-state-store/prototype.py
scratch: /tmp/plan-coder-211-o4cm7dot
started: 2026-12-11T22:58:08.920416+00:00
PASS: round-trip-chain-small -- 909 bytes written to chain ref, read back 909 bytes; bytes_identical=True sha256_identical=True json_equal=True
PASS: round-trip-chain-big -- 498327 bytes written to chain ref, read back 498327 bytes; bytes_identical=True sha256_identical=True json_equal=True
PASS: round-trip-blob-small -- 909 bytes written to blob ref, read back 909 bytes; bytes_identical=True sha256_identical=True json_equal=True
PASS: round-trip-blob-big -- 498327 bytes written to blob ref, read back 498327 bytes; bytes_identical=True sha256_identical=True json_equal=True
PASS: concurrency-refs-cas -- 4 writers x 25 read-modify-write steps: final counter=100 of 100 expected; silently_lost=0; conflicts_surfaced=248
PASS: concurrency-refs-no-cas -- same stress without the CAS pin: final counter=25 of 100; silently_lost=75; conflicts_surfaced=0
PASS: concurrency-state-write-incumbent -- same stress on bin/state_write.py: final counter=27 of 100; silently_lost=72; commit_failures=1
PASS: recovery-from-ref-history-chain -- live state corrupted to 0 bytes; restored 902 bytes from the ref; identical_to_last_good=True; versions_addressable=12 (of 12 written); every_version_readable_back=12
PASS: recovery-from-ref-history-blob -- live state corrupted to 0 bytes; restored 902 bytes from the ref; identical_to_last_good=True; versions_addressable=12 (of 12 written); every_version_readable_back=12
PASS: recovery-from-statebak-backups -- live state corrupted to 0 bytes; newest backup 'shepherd.json.statebak-20261211T225944Z' restored 902 bytes; is_previous_version=True; versions_addressable=5 (of 12 written; older ones pruned by --keep 5)
PASS: latency -- payload 487 KB, n=30; median write: state_write.py=63 ms, refs-chain=164 ms, refs-blob=52 ms; median read: file=0.06 ms, refs-chain=27 ms, refs-blob=26 ms
PASS: storage-growth -- per write: refs-chain=12 KB loose (12 KB packed after gc), refs-blob=12 KB loose (9 KB packed after gc); incumbent steady state is the live file plus 5 rotating backups (2433 KB of backups for one file)
PASS: shape-validation-not-retired -- git accepted a wrong-shaped payload (ok=True); bin/state_write.py validate on the same payload: rc=0 (0 = it only checks JSON parses; the shape check lives in commit(), not validate()) -- so the shape refusal would have to be re-implemented at the ref-write call site, not retired
PASS: adapter-shim -- shim write 1 ok=True (d53a21d580fa), shim write 2 ok=True (36d4a7bff360); reader got 498327 bytes back, identical=True; the on-disk file is NOT materialised (unchanged=True) -- every reader must go through the shim
---
PASS round-trip-chain-small
PASS round-trip-chain-big
PASS round-trip-blob-small
PASS round-trip-blob-big
PASS concurrency-refs-cas
PASS concurrency-refs-no-cas
PASS concurrency-state-write-incumbent
PASS recovery-from-ref-history-chain
PASS recovery-from-ref-history-blob
PASS recovery-from-statebak-backups
PASS latency
PASS storage-growth
PASS shape-validation-not-retired
PASS adapter-shim
14/14 checks PASS
```

(The scratch directory is created under `/tmp` and deleted at the end;
`--keep` preserves it. Nothing outside `/tmp` and this spike folder is
written.)

### The repo test suite

This spike adds **no code outside `spikes/211-git-refs-state-store/`** —
it is a new, self-contained folder containing a prototype and two
Markdown documents. No `bin/`, `tests/`, `prompts/`, `config/`, `docs/`
or `adapters/` file is touched, so the suite is expected to be
unaffected. It was run anyway:

```
$ python3 -m pytest tests/ -q
2 failed, 874 passed, 2 skipped, 130 subtests passed in 83.76s (0:01:23)
FAILED tests/test_playbook.py::TestMatch::test_failure_class_and_path_match
FAILED tests/test_playbook.py::TestMatch::test_keyword_match
```

**The two failures are pre-existing, not caused by this spike.** Proven
by the stale-test protocol — `git stash -u` (which removes the untracked
spike folder), re-run, `git stash pop`:

```
$ git stash -u
Saved working directory and index state WIP on worker/211-git-refs-state-store: 45a28df Merge pull request #209 ...
$ python3 -m pytest tests/test_playbook.py -q
FAILED tests/test_playbook.py::TestMatch::test_failure_class_and_path_match
FAILED tests/test_playbook.py::TestMatch::test_keyword_match - AssertionError...
2 failed, 10 passed in 0.70s
$ git stash pop
```

The same two tests fail with the spike folder removed, so they fail on
the base commit `45a28df` as well. **This spike introduces no test
regression.**

### Lint

`ruff` is **not installed in this environment** (`ruff: not found`;
`python3 -m ruff` → "No module named ruff"), and the environment brief
forbids installing toolchains or packages, so `ruff check
--output-format=json spikes/211-git-refs-state-store/` could not be
run. As the available substitute, the prototype was byte-compiled and
scanned for unused imports:

```
$ python3 -m py_compile spikes/211-git-refs-state-store/prototype.py
COMPILE OK
import scan done
```

(no unused imports; `from __future__ import annotations` is the only
name the crude scanner flags, and it is required by the file's own
`str | None` annotations at runtime under Python 3.9).

---

## 15. Summary

**PROCEED (narrow), to a Phase 1 proposal only** — and only with the
three conditions in §11: a mandatory CAS pin, the shape check moved
(not dropped) to the ref-write call site, and a full cutover to a
local-only state repo that is never pushed.

The evidence for the narrowness: the incumbent has not failed since
2026-11-08, so this is a trade of a real (if latent) concurrency wart
in the backup machinery for conflict visibility and unbounded recovery
history — not a fix for an active incident. The read-latency and
unbounded-growth costs, and the fixture-based test surface, are where a
Phase 1 proposal must spend its budget.
