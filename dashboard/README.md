# Live terminal dashboard (ratatui)

A small standalone Rust program that renders a live, read-only view of the
plan-coder harness state dir in the terminal. It is the ratatui rescope of
the pixelgui dashboard spike (#227, PR #228): the same three panels and the
same facts, on a renderer whose output is verifiable headlessly.

## Run

```bash
cargo run --release -- <state-dir>
# or: PLAN_CODER_STATE_DIR=<state-dir> cargo run --release
# or with no argument: defaults to
# ~/workspace/goals/token-plan-coding-manager-setup/hidden_files
```

Deployment values belong in `config/deployment.local.json`, not in this
tool; pass the state dir explicitly when yours differs. Press `q` to quit.

The display refreshes when a state file changes: the program polls the
files' mtimes every 250 ms, reloads, and redraws.

## Panels and where every figure comes from

- **Workers in flight**: `workers.json` entries with status `working` or
  `collecting` (the same IN_FLIGHT_STATUSES as `bin/dashboard.py`), shown
  as repo, issue, status, and branch.
- **PR funnel**: `shepherd.json` `tracked_prs` count (open tracked),
  `needs_alex` count (flagged NEEDS ALEX), `seen_merged` count (merged
  total). Held-coverage is not a `shepherd.json` field: a tracked PR
  counts as held when its most recent `shepherd_ledger.jsonl` row's
  outcome starts with `held:` (the shepherd's codecov/patch hold rows).
  Merged last 7d counts distinct PRs in `shepherd_ledger.jsonl` rows with
  action `merged` or `merged_by_shepherd` within 7 days of the newest
  shepherd-ledger timestamp.
- **Token burn**: `worker_ledger.jsonl` `tokens_out` summed over three
  windows anchored on the newest worker-ledger timestamp: trailing 2 hours
  (the supervisor cycle approximation `bin/dashboard.py` uses and labels),
  the anchor's UTC calendar day, and trailing 7 days (with the run count).

No figure is shown that the state files cannot supply. In particular there
is no per-cycle merged count from `shepherd.json` alone, because
`seen_merged` carries no timestamps; the 7-day merged figure comes from
the shepherd ledger instead, and is labeled that way.

## Tests

```bash
cargo test
```

- `tests/accuracy.rs` recomputes every displayed figure independently
  from the committed synthetic fixture state dir
  (`tests/fixtures/state/`, modeled on the real schemas, no real state or
  ledger contents) and compares against the aggregation.
- `tests/snapshot.rs` renders all three panels from the fixture through
  ratatui's TestBackend and compares the frame content.

## Measurements

```bash
cargo run --release --example measure -- tests/fixtures/state
```

Prints startup (load plus first TestBackend frame), peak RSS, and refresh
latency (change on disk to detected, reloaded, and redrawn). TestBackend
timing is headless; a real terminal adds its own draw time.
