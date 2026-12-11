# Consumer map — issue #211 Phase 0 (Git refs as the plan-coder state store)

Every consumer of `workers.json` / `shepherd.json` in **this** tree
(`main` @ `45a28df`), with the adapter cost of serving it from a
dedicated Git ref instead of the file.

Method: enumerate with grep over the whole worktree, then read each hit.
Commands used (run from the worktree root):

```
grep -rn "workers.json\|shepherd.json\|state_write\|\.statebak" \
    --include="*.py" --include="*.md" --include="*.sh" --include="*.json" .
grep -rln "workers\.json\|shepherd\.json" bin/ tests/ prompts/ docs/ adapters/
grep -rn "state_dir\|state\.dir" bin/*.py
grep -n "pending_trigger" bin/ prompts/ docs/ adapters/
```

Two of the files named in the issue text **do not exist in this tree**
and are therefore not consumers here:

| Named in the issue | Present? | Evidence |
|---|---|---|
| `bin/flightdeck.py` | **no** | `ls bin/flightdeck.py` → "No such file or directory"; `bin/schema_inventory_phase0.py:525` already records that it "does not exist in this tree" |
| `bin/leviathan_refresh.py` | **no** | `ls bin/leviathan_refresh.py` → "No such file or directory"; `grep -rn leviathan` finds no such file (only `docs/METRICS.md` prose about a `flightdeck.py` that is also absent) |

`bin/flagcheck.py` is likewise absent (it lives on a separate branch,
`fix/flagcheck-phase1-163`, not on `main`).

## A. Writers (the state files' only sanctioned mutators today)

| # | Consumer | How it writes today | Load/write sites | Adapter cost under refs |
|---|---|---|---|---|
| W1 | **Supervisor prompt** (`prompts/backlog-supervisor.md:14,16,42,43`) | Stages the full new state to `<file>.new` with its file tools, then runs `python3 {{skill.dir}}/bin/state_write.py commit <file>.new <file>`. Writes `workers.json` (per worker) and, in step 7, `shepherd.json` (`tracked_prs`). | 2 files, 1 commit command, 2 instruction sites (`:14` read, `:16` write rule) | **Shim, drop-in.** A `state_ref.py commit <staging> <name>` with `state_write.py`'s CLI shape and exit codes (`0` ok / `1` refused / `2` unreadable) replaces the command verbatim; only the prompt's *read* instruction (`:14` "Read it at the start") must point at a shim `read` command, because the file would no longer exist on disk. Instruction edit, no logic change. |
| W2 | **Shepherd prompt** (`prompts/pr-shepherd.md:9,29,31`) | Same pattern for `shepherd.json`, including the `pending_trigger` marker write in step 4. | 1 file, 1 commit command, 2 instruction sites | **Shim, drop-in**, same as W1. The `pending_trigger` write is an ordinary commit of a full document — no special case. |
| W3 | **Main agent trigger relay** (`prompts/pr-shepherd.md:31,34`; `docs/task-register.md:31`) | The shepherd writes `pending_trigger`; the main agent *clears* it after `cron.run` returns ("only the session that verified the supervisor idle clears `pending_trigger`"). The clearing session is a different actor from the writer. | 1 write, by the main agent | **Shim, drop-in.** The exactly-once rule is an actor-level protocol, not a store property: the CAS pin makes the relay's clear *fail loudly* if the shepherd wrote in between, which is strictly more information than today's silent overwrite. No rewrite of the rule itself. |
| W4 | **`bin/state_write.py`** itself | The atomic-write machinery: parse + shape check the staging bytes, copy the live file to `<dest>.statebak-<UTC>` (newest `--keep` kept), write a temp file, fsync, `os.replace`, fsync the dir, prune old backups. | 1 file | **Replaced, not extended.** The refs design retires the backup rotation (history is the backup) and the `os.replace` dance (a ref update is atomic). But **not** the shape check: Git has no notion of the state schema, so `_shepherd_shape_error`/`_workers_shape_error` must be *re-implemented at the ref-write call site* — measured in the prototype's `shape-validation-not-retired` check: `git update-ref` accepted a wrong-shaped payload, while `state_write.py`'s `commit()` is what refuses it. The validation logic is reusable; only its call site moves. |

## B. Readers (read-only consumers of the state files)

| # | Consumer | How it reads today | Load sites | Adapter cost under refs |
|---|---|---|---|---|
| R1 | **`bin/dashboard.py`** | `read_json(workers_path)` / `read_json(shepherd_path)` — one local `read_json` helper (`:163`) that returns `None` on a missing/broken file, so the dashboard degrades rather than crashes. | 2 load sites (`:288-289` in `build_live_view`, `:691-692` in `build_pulse`); both go through the single local `read_json` | **One-line change.** Replace the body of `read_json` (or add a `state_ref.read_json(path)` that shells out to `git cat-file`) — but the shim must preserve the *tolerant* contract (missing ref → `None`, not an exception), because the dashboard renders an empty panel for a missing state file. |
| R2 | **`bin/plan_coder.py`** (manager CLI) | Same shape: a local `read_json` (`:239` area) over `workers_path` / `shepherd_path` (`:280-281`). | 1 load site, 1 helper | **One-line change**, same tolerant contract (`read_json(path) or {}` at `:239`). |
| R3 | **`bin/flagbatch.py`** | `with open(os.path.join(state_dir, "shepherd.json")) as fh: json.load(fh)` (`:294`) — **not** tolerant: a missing file raises. | 1 load site | **One-line change** to a shim read; the missing-file behaviour changes from "raise" to whatever the shim does, so the shim must raise on a missing ref to preserve semantics. |
| R4 | **`bin/doctor.py`** | Walks `STATE_FILES` (`:62`, includes `workers.json`/`shepherd.json`), `json.load`s each (`:265`-ish) and counts `<name>.statebak-*` backups (`:237-244`) for a note. | 1 loop + 1 backup counter | **Small change, 2 parts.** The parse loop becomes a shim read; the `.statebak-*` counter becomes meaningless and must be replaced by a ref-history counter (e.g. `git rev-list --count <ref>`). This is the one consumer whose *logic* (not just its load site) changes — a shim can cover it, but it is not free. |
| R5 | **`bin/transcript_search.py`** | Only mentions `"shepherd.json"` as a *boilerplate marker string* (`:98`) for transcript triage — it never opens the file. | 0 | **No change** (string literal only). |
| R6 | **`bin/prompt_check.py`, `bin/prompt_check_supervisor.py`** | Grep the *prompt templates* for phrases, e.g. `"state_write.py commit"` (`:129`) and `"direct_state_write"` (`:228`). They read the prompt, not the state file. | 0 | **No change to the state store**, but the *prompt text* must keep satisfying these checks — a Phase 1 that renames the commit command has to update the phrase list in lockstep. This is a coupling to record, not a rewrite. |
| R7 | **`bin/schema_inventory_phase0.py`** | Catalogs the artifacts and their producers (`:339-360`), including the string "written through bin/state_write.py commit". | 0 (metadata) | **No change** to the store; same coupling as R6 (a metadata string). |
| R8 | **`bin/shepherd_ledger.py`** | Appends to `shepherd_ledger.jsonl` (`:220`), a *different* file: append-only JSONL, never touched by `state_write.py`. | 0 | **Out of scope.** An append-only ledger is the wrong shape for a ref-per-write store; a refs design does not change it. |
| R9 | **`bin/recovery.py`, `bin/attention.py`, `bin/metrics_rollup.py`, `bin/experiments.py`, `bin/goldfish.py`, `bin/jittest.py`** | All read the **JSONL ledgers** (`worker_ledger.jsonl`, `shepherd_ledger.jsonl`) or other files, never `workers.json`/`shepherd.json`. | 0 | **No change** — verified by the grep over `state_dir` in `bin/*.py`. |

## C. Test-suite coupling (not runtime consumers, but they will fail on a cutover)

| Consumer | Evidence | Adapter cost |
|---|---|---|
| `tests/test_state_write.py` | Asserts the shape refusal and the `.statebak-*` rotation against `bin/state_write.py`. | The test file's subject changes; a Phase 1 needs the equivalent assertions against the shim. |
| `tests/test_dashboard.py`, `tests/test_dashboard_v2.py`, `tests/test_plan_coder_cli.py`, `tests/test_flagbatch.py`, `tests/test_doctor.py` | Build fixture state dirs on disk (`tests/fixtures/dashboard_live`, `dashboard_state`, `dashboard_v2_state`) and read them through the readers. | Fixtures must be written *through the shim* (or the readers must keep a file fallback). This is the largest hidden cost of the cutover: **the fixture-based tests are the real consumer map**, and they all assume files on disk. |
| `tests/test_prompt_check.py` | Asserts the prompt phrase list (`state_write.py commit`). | Same lockstep coupling as R6. |

## D. Summary: is every consumer served by a shim rather than a rewrite?

- **Writers (4):** W1–W3 are served by a drop-in CLI shim with the same
  shape and exit codes as `state_write.py`; W4 *is* the machinery being
  replaced, and its shape-validation logic is reused, not re-invented.
- **Readers (9):** R1, R2, R3 are one-line load-site changes; R4 needs a
  backup-counter → ref-history-counter swap; R5–R9 need no change at
  all. **No reader needs a logic rewrite** — the two that do (R1/R2's
  *tolerance* semantics and R3's *raise* semantics) are contract
  details a shim can carry, not new logic.
- **The real cost is not in the consumers — it is the state dir's
  physical shape.** Today the state dir is a directory of files that
  anything can `open()`. Under a full cutover it becomes a Git repo
  whose contents are reachable only through the shim. That is why the
  fixture-based tests in §C, and the two prompt readers in W1/W2, are
  the places where a Phase 1 proposal has to spend its budget.

**Verdict on this bar: MET.** Every consumer has a shim path; none
needs a rewrite. The bar is met *for a full cutover* — see REPORT.md
for why the hybrid (refs for writers, files kept for readers) is
excluded.
