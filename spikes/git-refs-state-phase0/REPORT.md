# Issue #211 Phase 0: Git refs as the plan-coder state store

Verdict: **PROCEED** (narrow). All three pre-registered PROCEED conditions
are met on measured evidence, and none of the three KILL conditions
trigger. The margin is honest but thin: the incumbent has not failed
since its machinery landed on 2026-11-08, so what refs buy is conflict
visibility and unbounded, addressable recovery history, not a fix for an
active failure. Whether that trade is worth a migration is the Phase 1
decision. Details and caveats below; the bar-by-bar accounting is at the
end.

## Measurements and comparison (all against scratch state, never live)

Payload: a copy of the live shepherd.json (770,389 bytes) and
workers.json (578,183 bytes), taken read-only from the state dir.
Prototype: `refstate.py` in this folder (one JSON document per ref,
stored as a blob in a one-entry tree, one commit per write, writes
published with `git update-ref` compare-and-swap). Harness:
`experiments.py`; raw numbers in `results.json`.

| Test | Git refs (prototype) | Incumbent (state_write.py) |
|---|---|---|
| Round-trip fidelity | 10 writes each of shepherd.json and workers.json, every read-back sha256-identical to the bytes written. Lossless. | n/a (files are the bytes) |
| Write latency, median of 30, 770 KB payload | 142 ms | 121 ms (commit, incl. backup copy and fsync) |
| Read latency, median of 30 | 28 ms (a git subprocess per read) | 0.2 ms (in-process file read) |
| Concurrent writers: 4 processes x 25 read-modify-write increments of one counter, 100 expected | CAS, no retry: 25 landed, final counter 25, **0 silently lost**, 75 conflicts surfaced as errors. CAS + actor retry: final counter **100, 0 lost**, 235 conflicts retried. No CAS pin (writer does not pin the head it read): final 65, **35 silently lost**. | Final counter 25, **75 silently lost**, 0 conflicts surfaced. One committer also died on a spurious state_write exit 2 (see below). |
| Recovery after a bad write (12 good writes, then a valid-JSON-but-wrong 13th) | Previous version restored by writing the HEAD~1 blob as a new commit, 197 ms. **13 versions addressable** (every write ever made); the bad write stays in history for forensics. | Previous version restored by copying the newest .statebak, 3 ms. **5 versions addressable** (the --keep cap); older versions are pruned away. |
| Storage growth | 64 writes of 0.6 to 0.8 MB payloads: 9.8 MB loose (about 154 KB per write), 0.54 MB after `git gc` (about 8.5 KB per write). | Steady state: live files (1.35 MB) plus 5 backups per file (about 6.7 MB), roughly 8 MB total, no growth. |

Two findings deserve emphasis:

1. **The CAS pin is the whole mechanism.** Refs without a pinned
   expected head still clobber silently (35 of 100 increments lost),
   because the writer's content is based on its own stale read. With
   the pin, a lost race becomes a loud ConflictError at commit time and
   nothing is silently lost; with a retry loop that re-reads and
   re-applies, the stress test loses nothing at all. Any Phase 1 design
   that skips the pin is not safer than files and should not ship.
2. **The incumbent has a live concurrency wart of its own.** Under
   concurrent committers, state_write.py can fail a commit with exit 2,
   "file not found" on a .statebak path: two committers in the same
   second race the backup naming and pruning in `_prune_backups`. A
   dedicated repro (4 writers, plain counter) aborted one writer at
   iteration 1 this way and finished at 27 of 100. Today's cycles are
   mostly serialized by the cron schedule, so this is latent, not
   routine, but it is real and it is in the backup machinery, not the
   atomic replace.

Latency is a wash where it matters: writes are at parity, and the
28 ms subprocess read happens a handful of times per 30-minute cycle.
Growth is the real operational cost: at an estimated 75 state writes
per day across both files, loose objects grow about 11.5 MB per day
and git's auto-gc threshold (roughly 6,700 loose objects) would not
trigger until about 1 GB had accumulated, so a scheduled gc is
mandatory. Packed growth after gc is about 0.6 MB per day.

## Consumer map

Writers all funnel through the state_write.py CLI today, which is what
makes a shim possible at all.

| Consumer | How it touches workers.json / shepherd.json today | Cost under refs |
|---|---|---|
| Supervisor (prompt) | Writes both files via `state_write.py commit <file>.new <file>`; reads both with file tools at cycle start and during collection. | Writer: drop-in shim, identical CLI (smoke-tested, byte-identical round-trip). Reader: prompt template read instructions point at a shim `read` command instead of the file. Instruction edits, no logic change. |
| Shepherd (prompt) | Same pattern for shepherd.json, including the pending_trigger marker write. | Same as supervisor. |
| Main agent trigger relay | Reads `pending_trigger` from shepherd.json; clears it via a state_write commit after running the supervisor. | Same as shepherd. |
| flightdeck.py | Opens both files at one load site (`build_board`). | One load-site change to a shared read helper. |
| flagbatch.py | Opens shepherd.json at one load site. | Same one-line change. |
| Leviathan corpus refresh | **Not a consumer of these files.** It copies the five JSONL ledgers and the transcripts only (verified in bin/leviathan_refresh.py). The issue text assumed otherwise. | No change. |
| flagcheck.py | **Not a consumer of shepherd.json.** It reads flag_resolutions.json and live GitHub state. | No change. |
| The JSONL ledgers | Append-only, never touched by state_write.py. | Out of scope; a refs design does not change them. |

No consumer needs a logic rewrite. The two code readers change one
load site each; the prompt consumers change read instructions in the
templates (the same class of edit the weekly tune pass already makes).

## Sync story

There is no sync to preserve: the state dir is not a git repository
and lives on one VM's disk. A dedicated **local** state repo (for
example `<state dir>/state.git`) keeps exactly that failure domain:
same disk, same host, no network or auth in the commit path. Two
constraints follow for any Phase 1 proposal:

- State refs must never be pushed to the public plan-coder repository.
  shepherd.json carries operational detail (tracked PRs, operator
  flags, decision notes); publishing it would be a new exposure, and
  coupling state writes to a network push would add a failure mode
  worse than the one being replaced, which is a KILL condition.
- A remote, if one is ever added, is a backup target only, synced out
  of band, never in the commit path.

## What refs do not fix

Actor-level read-modify-write staleness is unchanged. Two cycles that
both read version N and each write a full replacement state still
overwrite each other in intent; refs make the second write either fail
loudly (pinned CAS, shim default) or land with the overwritten version
preserved and recoverable in history. Transactional merging of two
actors' edits is a protocol change in the prompts, not a property of
the store, and Phase 0 does not claim it.

A hybrid design (refs for writers, materialized files kept for
readers) would keep the atomic-write machinery alive alongside the new
store and would trip the KILL clause about added complexity without
retiring the machinery. The PROCEED below is for a full cutover only:
shim replaces state_write.py, history replaces backup rotation,
readers read through the shim.

## Bar-by-bar accounting

PROCEED conditions (all three required):

1. **Prototype round-trips the state file losslessly.** Met. sha256
   identical on every read-back for both real payloads, 10 writes
   each, plus a CLI shim smoke test on the full 770,389-byte file.
2. **Concurrent-write behavior at least as safe as the current
   protocol.** Met, and safer at the store level. Incumbent under
   contention: 75 of 100 updates silently lost, no signal, plus a
   spurious exit-2 failure mode in its backup pruning. Refs with the
   CAS pin: 0 updates silently lost; losses become visible conflicts
   (75 surfaced), and 0 lost at all with an actor retry loop.
3. **Every consumer served by an adapter shim rather than a rewrite.**
   Met. Writers take a drop-in CLI shim; two bin tools change one load
   site each; prompt consumers take template instruction edits; two
   assumed consumers (Leviathan, flagcheck) are not consumers.

KILL conditions (any one kills):

- **Refs add latency or operational complexity without retiring the
  atomic-write machinery.** Not triggered. Write latency is at parity
  (142 ms vs 121 ms). Complexity does grow (one local repo, a
  mandatory gc cadence), but the design retires state_write.py
  wholesale: the shim replaces it, and ref history replaces the backup
  rotation. The validate-then-publish discipline survives by design;
  the per-file backup machinery does not.
- **Concurrent writers can silently clobber each other.** Not
  triggered at the store level, on measurement: with the pin, silent
  loss was 0 of 100, versus 75 of 100 for the incumbent. (Without the
  pin it still happens, 35 of 100, which is why the pin is a hard
  requirement, not an option.)
- **The sync story creates a new failure mode worse than the one it
  replaces.** Not triggered, provided the Phase 1 constraints above
  hold: local-only repo, no remote in the commit path, nothing pushed
  to the public repo.

## Recommendation

PROCEED to a Phase 1 proposal. The proposal should specify: the local
state repo location and layout, refstate promoted into bin/ as the
state_write replacement (same CLI, plus `read`), the CAS pin as
mandatory, prompt template edits for every read site, the
flightdeck/flagbatch loader change, a daily gc in an existing cadence,
and a shadow period where the shim dual-writes refs and files with
automatic fallback before the files are retired. It should also state
plainly what this buys (conflict visibility, unbounded addressable
history, one store for both files) against what it costs (a repo to
maintain, a gc cadence, a one-time cutover of every state touchpoint),
so the migration decision is made on the measured numbers above.

## Artifacts

- `refstate.py`: the prototype store and state_write-shaped shim.
- `experiments.py`: the measurement harness (worker source embedded).
- `results.json`: raw output of the run reported here.
- Scratch repos and payload copies were kept outside this worktree
  (under ~/workspace/fixtrees/git-refs-scratch/) and are not committed.
