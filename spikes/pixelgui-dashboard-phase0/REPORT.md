# Phase 0 report: live terminal dashboard via pixelgui (#227)

Authorship note: the worker run (balanced, MiniMax-M2.7, 60/60 steps,
35,047 tokens out) built the prototype and the headless check but hit the
step cap before writing this report and before finishing a cleanup pass.
The supervisor completed the run at collection: two trivial fallout fixes
(below), all verification re-run by the supervisor, and this report
authored by the supervisor from that measured evidence. Nothing in the
numbers below is worker prose; every figure was reproduced at collection
on 2026-12-16.

## Verdict: No-go (as a surface to adopt now); prototype kept on this spike branch

Against the issue's pre-registered Go bar:

- Accuracy: **holds, after a supervisor fix.** As delivered, the prototype
  FAILED the hard bar: panel 1 (workers in flight) read 0 on any real
  state dir (details below). With the one-function fix, every spot check
  passes on the synthetic fixture and the snapshot over the live state
  dir is correct.
- Latency: **holds** for data-to-update latency (median 10.8 ms, max
  11.4 ms over 7 samples, bar is 2,000 ms). Terminal paint latency was
  not measured: proof gap, below.
- Side-by-side advantage: **unproven, not established.** The one concrete
  advantage this surface could claim over Dashboard v2 and
  FLIGHT_DECK.md is a live, auto-refreshing view inside the terminal
  session, next to the agents, with no browser and no regeneration step.
  That advantage only exists if the Kitty-protocol rendering actually
  works in a real terminal, and this VM has no Ghostty, WezTerm, or
  Kitty, so it was never exercised. An unproven advantage does not clear
  a pre-registered bar that asks for a named, concrete one.

So: No-go under the issue's own scoring. The existing dashboard stays the
only surface. The prototype stays on this branch for the day a
Kitty-protocol terminal is at hand; re-running the render check there is
a 10-minute job, not a new spike.

## What was built

`spikes/pixelgui-dashboard-phase0/` (all new, read-only, no harness
changes, no new storage):

- `src/aggregate.ts`: state-dir aggregation (workers in flight, PR
  funnel, cycle token burn over the same 2-hour window bucket
  `bin/dashboard.py` uses), ported from `bin/dashboard.py` semantics.
- `src/watch.ts`: state-file watcher (fs events plus a polling fallback
  on mtime/size signatures) that re-emits a snapshot on change.
- `src/panels.ts` + `src/app.ts`: panel text formatting shared by the
  check and the UI, and the pixel React tree (Box/Text) built from it.
- `src/main.ts`: entry point; renders via `createEngineRoot` from
  `@zenbu-labs/pixel/core`.
- `src/check.ts`: headless check (accuracy vs a synthetic fixture with
  known values, refresh latency, read-only proof).
- `sample-state/`: the synthetic fixture (4 workers, funnel and ledger
  rows with known totals).
- `package.json` pins `@zenbu-labs/pixel` to exactly 0.4.31 (the version
  current at mine time).

## Accuracy spot checks (supervisor re-run)

Command: `node src/check.ts` (node v24.22.1). Final result:
`# RESULT: PASS (0 failures)`.

| Displayed number | Source value | Match |
|---|---|---|
| Workers in flight: 2 | fixture workers.json: 2 entries with status working/collecting | yes |
| Tokens in flight: 3000 | 1000 + 2000 from the same 2 entries | yes |
| PR funnel open: 4 | fixture shepherd state + ledger rows | yes |
| PR funnel NEEDS ALEX: 1 | fixture needs_alex row | yes |
| PR funnel held: 1 | fixture merge_conflicts row | yes |
| PR funnel merged: 2 | fixture merge rows | yes |
| Burn runs: 3 | fixture worker ledger rows in window | yes |
| Burn tokens out: 600 / in: 6000 | sums over the same rows | yes |
| Displayed panel strings | `formatPanels` output equals the checked strings | yes |
| Read-only | state dir file hash+mtime+size identical before/after a run | yes |

Live-state spot check (supervisor, same aggregation over the real state
dir `~/workspace/goals/token-plan-coding-manager-setup/hidden_files` at
collection time): window 2026-12-17T00:00-02:00Z, workers in flight 1
(plan-coder#227, status collecting: this very run being collected),
funnel open 1 / held 1 / NEEDS ALEX 0 / merged 0, burn 0 rows in window.
The in-flight row is exactly right, which is the check the delivered
code failed (next section).

### The accuracy failure as delivered, and the fix

First supervisor re-run of the check: `FAIL (3 failures)`, all in panel
1: `workers in flight: actual=0 expected=2`, `tokens in flight:
actual=0 expected=3000`, displayed worker rows `(no workers in flight)`.
Root cause: the TypeScript port of `dashboard.py`'s `worker_entries`
looked only for a nested `workers` key and dropped the Python version's
fallback to the top-level dict (`bin/dashboard.py` lines 202-221: when
`workers.get("workers")` is not a dict/list, `raw = workers`). The real
`workers.json` is flat, keyed by worker slot, so panel 1 would have
shown 0 workers on every real state dir: a dashboard that misreports the
queue, which the issue calls worse than none. Supervisor fix in
`src/aggregate.ts` `workerEntries`: fall back to the top-level object
when the `workers` key is absent or not an object, mirroring
`dashboard.py`. Also deleted a dead duplicate `runOne` function in
`src/check.ts` (the worker's own unfinished cleanup; it was the only
`tsc --noEmit` error, TS2345 at check.ts:182). After both fixes: check
PASS (0 failures), `npx tsc --noEmit` clean.

## Refresh latency

Method: the watcher polls/compares state-file signatures; the check
appends a ledger row to a mutable copy of the fixture and times until
the watcher emits a snapshot whose burn total includes the new row
(data-to-update latency, not paint). 7 samples: 11.4, 10.9, 10.8, 10.7,
10.8, 10.5, 10.7 ms; median 10.8 ms, max 11.4 ms, both far under the
2,000 ms bar.

proof gap: Kitty-protocol terminal rendering (Ghostty/WezTerm/Kitty)
was not exercised: no such terminal exists on this VM, so no paint
latency, frame, or visual-correctness claim is made anywhere in this
report. The pixel native binding (28 MB `.node`) does load headlessly
and the React tree builds, which is all that was verified.

## Side-by-side, per panel

- Workers in flight: Dashboard v2 (`bin/dashboard.py`) shows the same
  rows in a static HTML page generated on demand; FLIGHT_DECK.md shows
  the same state regenerated per cycle. The prototype would show them
  live in-terminal. No new information in any of the three.
- PR funnel: identical counts available from Dashboard v2's metrics
  panels and the flight deck's Needs-operator section. No new
  information.
- Cycle token burn: identical totals from `bin/trace_summary.py` /
  Dashboard v2. No new information.

The only differentiator is presentation (live, in-terminal, no browser,
no regeneration), and it is exactly the part that could not be verified
here. On information content, this shows nothing new.

## Pinned version / API breakage

- `@zenbu-labs/pixel` pinned to exactly 0.4.31; `@zenbu-labs/pixel-native-linux-x64`
  also 0.4.31; react 19.2.9; typescript 5.9.3; node v24.22.1.
- Breakage hit: the package's main entry (`dist/index.js`) `require`s
  `electron`, which cannot install in this environment. The prototype
  imports the `@zenbu-labs/pixel/core` subpath instead (documented in
  `src/main.ts`). For a pre-1.0 package this is the expected class of
  friction, and it means any future adoption tracks a moving API.
- npm install succeeded on the first attempt (registry reachable from
  this VM); node_modules is gitignored and not part of the diff.

## Keeper idea (independent of the verdict)

pixelgui's agent-friendly devtools shape (a live element-tree and style
inspector inside the terminal UI) remains worth remembering for any
future agent-facing terminal UI: an agent that can inspect the tree it
is rendering can debug its own UI the way it debugs code, instead of
screenshotting and guessing. That idea survives this No-go.

## Verification commands and results (all supervisor re-runs)

- `node src/check.ts`: first run FAIL (3 failures, panel 1, above);
  after the two supervisor fixes, `# RESULT: PASS (0 failures)`.
- `npx tsc --noEmit` in the spike folder: 1 error before the cleanup
  (TS2345, dead `runOne`), clean after.
- Real-state snapshot via `buildSnapshot` over the live state dir:
  correct in-flight row (this run, collecting), quoted above.
- Repo tests: `python3 -m pytest` is not available on this VM (CI
  installs pytest 9.1.1 and runs the full suite; that is the full-suite
  evidence). The relevant subset ran locally via unittest:
  `python3 -m unittest tests.test_dashboard tests.test_dashboard_v2`
  -> Ran 31 tests, OK. This spike adds no Python, so no other repo test
  surface is touched.
- `git status --porcelain` at collection: changes only under
  `spikes/pixelgui-dashboard-phase0/` (node_modules excluded by the
  folder .gitignore).
