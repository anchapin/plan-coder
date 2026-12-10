# Render Report - taskman.plain (Render A)

## Pyro version (Step 0)

```
current: 0.4.0
latest: unknown
status: unknown
```

Python tool settled on: `python3` (Python 3.12.3), resolved with
`python3 .agents/skills/render-spec/scripts/check_version.py check`.

## Files created

| Path | Purpose |
|------|---------|
| `.pyro/render-plan.md` | Render plan for the module |
| `.pyro/dependencies.md` | Implementation/test dependency lists and their verification |
| `.pyro/taskman/all-sections.md` | Output of `plain_sections.py all taskman.plain` |
| `.pyro/taskman/scenarios.md` | Exhaustive conformance scenarios (spec + `tests/taskman/*.plain`) |
| `.pyro/taskman/impl-reqs.md` | Implementation requirements (verbatim) with checked boxes |
| `.pyro/taskman/test-reqs.md` | Test requirements (verbatim) with checked boxes |
| `plain_module/code/taskman.py` | Implementation of the :TaskManagerApp: (entry point) |
| `plain_module/code/test_taskman_unit.py` | :UnitTests: (pytest), run from the code folder |
| `plain_module/tests/conftest.py` | Fixtures for the :ConformanceTests: (temporary cwd, CLI runner) |
| `plain_module/tests/test_entry_point.py` | Conformance tests for `entry-point` |
| `plain_module/tests/test_add_task.py` | Conformance tests for `add-task` |
| `plain_module/tests/test_persistence.py` | Conformance tests for `persistence` |
| `plain_module/tests/test_list_tasks.py` | Conformance tests for `list-tasks` |
| `plain_module/tests/test_list_filter_status.py` | Conformance tests for `list-filter-status` |
| `plain_module/tests/test_list_filter_priority.py` | Conformance tests for `list-filter-priority` |
| `plain_module/tests/test_list_filter_due.py` | Conformance tests for `list-filter-due` |
| `plain_module/tests/test_complete_task.py` | Conformance tests for `complete-task` |
| `plain_module/tests/test_reopen_task.py` | Conformance tests for `reopen-task` |
| `plain_module/tests/test_remove_task.py` | Conformance tests for `remove-task` |
| `plain_module/tests/test_show_task.py` | Conformance tests for `show-task` |
| `dist/taskman.py` | Copy of the implementation (Step 5) |
| `dist/test_taskman_unit.py` | Copy of the unit tests (Step 5, copy of the whole code folder) |
| `RENDER_REPORT.md` | This report |

Nothing outside `plain_module/`, `.pyro/`, `dist/` and this report was created or
modified. `taskman.plain`, `tests/`, `config.yaml`, `test_scripts/` and `.agents/`
are untouched.

## Test commands run and results

All runs used the prepared virtualenv
(`/home/hatch/workspace/regenerative-phase0-scratch/venv/bin/python`, pytest 9.2.0),
because the system `python3` has no pytest.

| Command | Result |
|---------|--------|
| `/home/hatch/workspace/regenerative-phase0-scratch/venv/bin/python -m pytest plain_module/tests -q` | 34 passed, 0 failed (6.80s) |
| `/home/hatch/workspace/regenerative-phase0-scratch/venv/bin/python -m pytest plain_module/code -q` | 22 passed, 0 failed (0.07s) |
| `cd plain_module/code && .../venv/bin/python -m pytest -q` (unit tests from the code folder, as the impl-req states) | 22 passed, 0 failed (0.27s) |
| `PATH=<venv>/bin:$PATH sh test_scripts/run_unittests_python.sh` | 22 passed, 0 failed |
| `PATH=<venv>/bin:$PATH sh test_scripts/run_conformance_tests_python.sh` | 34 passed, 0 failed |

The implementation itself was additionally exercised with plain `python3` (no
venv, standard library only) in a scratch directory:

```
$ python3 plain_module/code/taskman.py add "Write report" --priority high --due 2026-03-01
Added task 1: Write report
$ python3 plain_module/code/taskman.py list
1. [open] Write report | priority=high | due=2026-03-01
$ python3 plain_module/code/taskman.py show 1
id: 1
title: Write report
notes:
priority: high
due: 2026-03-01
status: open
$ python3 plain_module/code/taskman.py            # no arguments
usage: taskman.py <command> [arguments]
...
$ echo $?
2
```

## Per-scenario coverage table

Every scenario id below is a `# <id>` heading from a file in `tests/taskman/`.
"Covered" means an implemented conformance test exercises that scenario;
"Passes" means it passes with the current implementation.

| File | Scenario id | Kind | Covered by | Passes |
|------|-------------|------|-----------|--------|
| entry-point.plain | no-arguments-usage | conformance | `test_entry_point.py::test_no_arguments_usage` | yes |
| entry-point.plain | unknown-command-usage | conformance | `test_entry_point.py::test_unknown_command_usage`, `::test_unknown_command_prints_the_same_usage_message` | yes |
| add-task.plain | add-prints-confirmation | conformance | `test_add_task.py::test_add_prints_confirmation` | yes |
| add-task.plain | add-rejects-invalid-input | conformance | `test_add_task.py::test_add_rejects_invalid_input` | yes |
| add-task.plain | sequential-identifiers | acceptance | `test_add_task.py::test_sequential_identifiers` | yes |
| add-task.plain | invalid-adds-store-nothing | acceptance | `test_add_task.py::test_invalid_adds_store_nothing` | yes |
| persistence.plain | changes-survive-exit | conformance | `test_persistence.py::test_changes_survive_exit` | yes |
| persistence.plain | fields-survive-round-trip | acceptance | `test_persistence.py::test_fields_survive_round_trip` | yes |
| list-tasks.plain | list-line-format | conformance | `test_list_tasks.py::test_list_line_format`, `::test_list_is_ordered_by_identifier_ascending` | yes |
| list-tasks.plain | empty-store-list | conformance | `test_list_tasks.py::test_empty_store_list` | yes |
| list-filter-status.plain | status-filter | conformance | `test_list_filter_status.py::test_status_filter` | yes |
| list-filter-status.plain | open-and-done-split | acceptance | `test_list_filter_status.py::test_open_and_done_split` | yes |
| list-filter-priority.plain | priority-filter | conformance | `test_list_filter_priority.py::test_priority_filter` | yes |
| list-filter-priority.plain | high-priority-only | acceptance | `test_list_filter_priority.py::test_high_priority_only` | yes |
| list-filter-due.plain | due-before-filter | conformance | `test_list_filter_due.py::test_due_before_filter`, `::test_due_before_includes_the_boundary_date` | yes |
| list-filter-due.plain | overdue-filter | conformance | `test_list_filter_due.py::test_overdue_filter` | yes |
| list-filter-due.plain | due-before-window | acceptance | `test_list_filter_due.py::test_due_before_window` | yes |
| list-filter-due.plain | overdue-membership | acceptance | `test_list_filter_due.py::test_overdue_membership` | yes |
| complete-task.plain | done-prints-confirmation | conformance | `test_complete_task.py::test_done_prints_confirmation` | yes |
| complete-task.plain | done-rejects-unknown-or-done | conformance | `test_complete_task.py::test_done_rejects_unknown_or_done` | yes |
| complete-task.plain | complete-then-list-done | acceptance | `test_complete_task.py::test_complete_then_list_done` | yes |
| reopen-task.plain | reopen-prints-confirmation | conformance | `test_reopen_task.py::test_reopen_prints_confirmation` | yes |
| reopen-task.plain | reopen-rejects-unknown-or-open | conformance | `test_reopen_task.py::test_reopen_rejects_unknown_or_open` | yes |
| reopen-task.plain | reopen-restores-open | acceptance | `test_reopen_task.py::test_reopen_restores_open` | yes |
| remove-task.plain | remove-prints-confirmation | conformance | `test_remove_task.py::test_remove_prints_confirmation` | yes |
| remove-task.plain | remove-rejects-unknown | conformance | `test_remove_task.py::test_remove_rejects_unknown` | yes |
| remove-task.plain | remove-then-list | acceptance | `test_remove_task.py::test_remove_then_list` | yes |
| show-task.plain | show-six-lines | conformance | `test_show_task.py::test_show_six_lines` | yes |
| show-task.plain | show-rejects-unknown | conformance | `test_show_task.py::test_show_rejects_unknown` | yes |
| show-task.plain | show-all-fields | acceptance | `test_show_task.py::test_show_all_fields` | yes |

Total: 30 scenarios (11 files), all covered, all passing.

## Requirements verification

### Implementation requirements (`.pyro/taskman/impl-reqs.md`)

- [x] Python 3.12, standard library only, no third-party dependencies - `plain_module/code/taskman.py` imports only `json`, `os`, `re`, `sys`, `datetime`; it runs under plain `python3` 3.12.3.
- [x] Entry point in `taskman.py`, invoked as `python3 taskman.py <command> [arguments]` - the file is `plain_module/code/taskman.py` (copied to `dist/taskman.py`); it has a `__main__` guard and a `main()` entry point.
- [x] `:TaskStore:` created as an empty store on first use when `tasks.json` does not exist - `load_store()` creates `tasks.json` with `{"next_id": 1, "tasks": []}` when the file is missing.
- [x] `:UnitTests:` use pytest and are run with `python3 -m pytest` from the code folder - `plain_module/code/test_taskman_unit.py`; verified with `cd plain_module/code && python -m pytest -q` (22 passed).

### Test requirements (`.pyro/taskman/test-reqs.md`)

- [x] `:ConformanceTests:` use the pytest framework - all 11 test modules in `plain_module/tests` are pytest modules.
- [x] Run with `python3 -m pytest` against the tests folder - verified (`python -m pytest plain_module/tests -q`, 34 passed; also via `test_scripts/run_conformance_tests_python.sh`).
- [x] Must not access the network - no test performs any network I/O; the app only touches the local filesystem.
- [x] Invoke `:TaskManagerApp:` through its CLI in a temporary working directory - `conftest.py` copies `taskman.py` into the pytest `tmp_path` and runs it with `cwd=tmp_path`, so no real `tasks.json` is ever touched.

## Ambiguities and the readings chosen

1. **No acceptance tests in the spec.** `plain_sections.py acc-tests taskman.plain` returns nothing
   (with the warning `no 'acceptance tests' in taskman.plain`), so the module's acceptance
   scenarios were taken from `tests/taskman/*.plain` as instructed: every `# <id>` heading in
   those files (both under `***conformance tests***` and `***acceptance tests***`) is listed in
   `.pyro/taskman/scenarios.md` and has a corresponding implemented conformance test.

2. **`notes:` line for a task without notes.** The spec fixes the show format as
   `"notes: <notes>"` and says notes are "empty when not given", so the literal rendering is
   `notes: ` (label, space, empty value). The implementation prints exactly that.

3. **Store file format.** The spec only says the store is "the JSON file named tasks.json".
   I used `{"next_id": <int>, "tasks": [ ... ]}` with each task holding
   `id`, `title`, `notes`, `priority`, `due` (`null` when absent) and `completed`.
   `next_id` is kept so identifiers are "never reused" even after a removal
   (e.g. removing task 1 and adding a new task yields identifier 2, not 1).

4. **Error message wording.** The spec only requires "an error message to standard error" with
   exit status 1. I used a single `Error: <detail>` line on standard error; no exact wording is
   asserted by the scenarios.

5. **Unknown command output.** "prints the same usage message" - the implementation prints exactly
   the same usage text as the no-arguments case (nothing else), so the two stderr streams are
   byte-identical.

6. **Invalid filter values for `list`** (e.g. `--status bogus`, `--priority urgent`) are not
   specified by the spec. Following the `add` precedent (unknown priority is an error with
   status 1), they print an error to standard error and exit with status code 1.

7. **`--due-before` boundary.** "on or before DATE" was read inclusively: a task due exactly on
   the boundary date is displayed.

8. **Malformed due date.** Only the strict `YYYY-MM-DD` calendar form is accepted; `2026-13-40`
   is rejected (invalid month and day), and so are `2026-3-1` and other non-canonical spellings.

## How to run the rendered module

```
cd plain_module/code        # or dist/
python3 taskman.py add "Write report" --priority high --due 2026-03-01
python3 taskman.py list --status open
python3 taskman.py done 1
python3 taskman.py show 1
```

Tests:

```
python -m pytest plain_module/tests -q    # conformance tests
python -m pytest plain_module/code -q     # unit tests
```
