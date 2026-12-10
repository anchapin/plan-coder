# Render Report — taskman.plain (Render B)

## Step 0 — tool versions

- Python: `python3` (3.12) — resolved with
  `python3 ".agents/skills/render-spec/scripts/check_version.py" check`
- Pyro version line (verbatim output of that command):

```
current: 0.4.0
latest: unknown
status: unknown
```

- No "update-available" warning applies (status was `unknown`, not `update-available`).

## Files created

Implementation and tests:

- `plain_module/code/taskman.py` — the :TaskManagerApp: entry point (Python 3.12, standard library only).
- `plain_module/code/test_taskman_unit.py` — :UnitTests: (pytest).
- `plain_module/tests/conftest.py` — shared fixtures (runs the CLI in a temporary working directory).
- `plain_module/tests/test_conformance_entry_point.py`
- `plain_module/tests/test_conformance_add_task.py`
- `plain_module/tests/test_conformance_persistence.py`
- `plain_module/tests/test_conformance_list_tasks.py`
- `plain_module/tests/test_conformance_list_filter_status.py`
- `plain_module/tests/test_conformance_list_filter_priority.py`
- `plain_module/tests/test_conformance_list_filter_due.py`
- `plain_module/tests/test_conformance_complete_task.py`
- `plain_module/tests/test_conformance_reopen_task.py`
- `plain_module/tests/test_conformance_remove_task.py`
- `plain_module/tests/test_conformance_show_task.py`

Render artifacts:

- `.pyro/render-plan.md`
- `.pyro/dependencies.md`
- `.pyro/taskman/scenarios.md` — all scenarios of `tests/taskman/*.plain` (30 in total)
- `.pyro/taskman/impl-reqs.md` — verbatim requirements with verification checkboxes
- `.pyro/taskman/test-reqs.md` — verbatim requirements with verification checkboxes
- `.pyro/taskman/specs-all.md` — output of `plain_sections.py all taskman.plain`

Distribution copy (Step 5, `copy_folder.py plain_module/code dist`):

- `dist/taskman.py`
- `dist/test_taskman_unit.py`

Nothing under `taskman.plain`, `tests/`, `config.yaml`, `test_scripts/` or `.agents/` was modified.

## Test commands and results

All runs used the prepared virtualenv
`/home/hatch/workspace/regenerative-phase0-scratch/venv/bin/python`.

| Command | Result |
|---|---|
| `venv/bin/python -m pytest plain_module/tests -q` | **30 passed**, 0 failed (3.72 s) |
| `venv/bin/python -m pytest plain_module/code -q` | **21 passed**, 0 failed (0.05 s) |
| `cd plain_module/code && venv/bin/python -m pytest -q` | **21 passed**, 0 failed |
| `cd plain_module/tests && venv/bin/python -m pytest -q` | **30 passed**, 0 failed |

Manual smoke test of the built program (plain system `python3`, no pytest):
`dist/taskman.py add|list|done|show|remove|reopen` all behave as specified; no-argument
invocation prints the usage message on stderr and exits with 2.

Run commands for the reader:

```
# conformance tests
venv/bin/python -m pytest plain_module/tests -q
# unit tests
venv/bin/python -m pytest plain_module/code -q
# run the application
python3 dist/taskman.py <command> [arguments]
```

## Per-scenario coverage table

Every scenario heading in `tests/taskman/*.plain` (30 scenarios) is reproduced in
`.pyro/taskman/scenarios.md` and is covered by an implemented conformance test
(the test that carries it is named in the last column). All of them pass.

| Scenario id | Source file | Covered by | Passes |
|---|---|---|---|
| no-arguments-usage | tests/taskman/entry-point.plain | test_conformance_entry_point.py::test_no_arguments_prints_usage_to_stderr | yes |
| unknown-command-usage | tests/taskman/entry-point.plain | test_conformance_entry_point.py::test_unknown_command_prints_usage_to_stderr | yes |
| add-prints-confirmation | tests/taskman/add-task.plain | test_conformance_add_task.py::test_add_prints_confirmation | yes |
| add-rejects-invalid-input | tests/taskman/add-task.plain | test_conformance_add_task.py::test_add_rejects_invalid_input | yes |
| sequential-identifiers | tests/taskman/add-task.plain | test_conformance_add_task.py::test_sequential_identifiers | yes |
| invalid-adds-store-nothing | tests/taskman/add-task.plain | test_conformance_add_task.py::test_invalid_adds_store_nothing | yes |
| changes-survive-exit | tests/taskman/persistence.plain | test_conformance_persistence.py::test_changes_survive_exit | yes |
| fields-survive-round-trip | tests/taskman/persistence.plain | test_conformance_persistence.py::test_fields_survive_round_trip | yes |
| list-line-format | tests/taskman/list-tasks.plain | test_conformance_list_tasks.py::test_list_line_format | yes |
| empty-store-list | tests/taskman/list-tasks.plain | test_conformance_list_tasks.py::test_empty_store_list | yes |
| status-filter | tests/taskman/list-filter-status.plain | test_conformance_list_filter_status.py::test_status_filter | yes |
| open-and-done-split | tests/taskman/list-filter-status.plain | test_conformance_list_filter_status.py::test_open_and_done_split | yes |
| priority-filter | tests/taskman/list-filter-priority.plain | test_conformance_list_filter_priority.py::test_priority_filter | yes |
| high-priority-only | tests/taskman/list-filter-priority.plain | test_conformance_list_filter_priority.py::test_high_priority_only | yes |
| due-before-filter | tests/taskman/list-filter-due.plain | test_conformance_list_filter_due.py::test_due_before_filter | yes |
| overdue-filter | tests/taskman/list-filter-due.plain | test_conformance_list_filter_due.py::test_overdue_filter | yes |
| due-before-window | tests/taskman/list-filter-due.plain | test_conformance_list_filter_due.py::test_due_before_window | yes |
| overdue-membership | tests/taskman/list-filter-due.plain | test_conformance_list_filter_due.py::test_overdue_membership | yes |
| done-prints-confirmation | tests/taskman/complete-task.plain | test_conformance_complete_task.py::test_done_prints_confirmation | yes |
| done-rejects-unknown-or-done | tests/taskman/complete-task.plain | test_conformance_complete_task.py::test_done_rejects_unknown_or_done | yes |
| complete-then-list-done | tests/taskman/complete-task.plain | test_conformance_complete_task.py::test_complete_then_list_done | yes |
| reopen-prints-confirmation | tests/taskman/reopen-task.plain | test_conformance_reopen_task.py::test_reopen_prints_confirmation | yes |
| reopen-rejects-unknown-or-open | tests/taskman/reopen-task.plain | test_conformance_reopen_task.py::test_reopen_rejects_unknown_or_open | yes |
| reopen-restores-open | tests/taskman/reopen-task.plain | test_conformance_reopen_task.py::test_reopen_restores_open | yes |
| remove-prints-confirmation | tests/taskman/remove-task.plain | test_conformance_remove_task.py::test_remove_prints_confirmation | yes |
| remove-rejects-unknown | tests/taskman/remove-task.plain | test_conformance_remove_task.py::test_remove_rejects_unknown | yes |
| remove-then-list | tests/taskman/remove-task.plain | test_conformance_remove_task.py::test_remove_then_list | yes |
| show-six-lines | tests/taskman/show-task.plain | test_conformance_show_task.py::test_show_six_lines | yes |
| show-rejects-unknown | tests/taskman/show-task.plain | test_conformance_show_task.py::test_show_rejects_unknown | yes |
| show-all-fields | tests/taskman/show-task.plain | test_conformance_show_task.py::test_show_all_fields | yes |

Verification of completeness: the set of `# <id>` headings in `tests/taskman/*.plain`
(30 ids) was diffed against the scenario ids in `.pyro/taskman/scenarios.md` — identical;
and every id appears exactly once as a `scenario: <id>` marker in `plain_module/tests/`.

## Requirement verification

All 4 implementation requirements and all 4 test requirements are checked
(verified lists with checkboxes in `.pyro/taskman/impl-reqs.md` and
`.pyro/taskman/test-reqs.md`). No requirement was left unchecked.

## Ambiguities and the reading chosen

1. **Acceptance tests location (stack adaptation).** The installed plain-parser 0.2.0 keeps
   scenarios out of the spec file, so `plain_sections.py acc-tests taskman.plain` returned
   nothing (with the documented warning). The acceptance/conformance scenarios were taken
   verbatim from `tests/taskman/*.plain` (frontmatter `module: taskman`, `func_id: <id>`),
   one file per functional spec, and every scenario was copied into
   `.pyro/taskman/scenarios.md` and implemented as a pytest conformance test.
2. **`notes:` line for a task without notes.** The spec fixes the line as `"notes: <notes>"`;
   with an empty notes value the literal substitution yields `notes: ` (with a trailing
   space). Implemented literally; the notes value itself is always empty text.
3. **"Identifier … never reused".** Read literally: identifiers are handed out in creation
   order starting at 1 and a removed identifier is never given out again. The store therefore
   keeps a `next_id` counter next to the task list, so after removing task 1 the next added
   task gets identifier 2, not 1.
4. **"TaskStore is created as an empty store on first use".** Read as: the first command that
   touches the store (including a read-only `list`/`show`) creates an empty `tasks.json`.
   The JSON file holds `{"next_id": …, "tasks": [...]}`; only the task fields are specified
   by the spec, the counter is store metadata.
5. **Default `list` behaviour.** The spec says that with no filters every task is displayed;
   the default status filter was therefore implemented as `all`.
6. **Invalid filter values (`--status`, `--priority`, `--due-before`) and malformed
   identifiers.** The spec does not define them. They are treated as user errors: a message on
   stderr, exit code 1, and no state change (consistent with the error handling of `add`).
7. **Usage message content.** The spec only requires "a usage message listing every command".
   The message lists all six commands (`add`, `list`, `done`, `reopen`, `remove`, `show`) and
   is written to stderr with exit code 2, both for no arguments and for an unknown command.
8. **Empty title.** A title that is empty or only whitespace is rejected (exit code 1,
   nothing stored). A title is stored verbatim otherwise (leading/trailing spaces kept).
9. **"Overdue" semantics.** A task is overdue when it is uncompleted and its due date is
   strictly before the current date; a task due today is not overdue. Entries without a due
   date are never overdue and are excluded from `--due-before`.
10. **Due-date validation.** Strict `YYYY-MM-DD` with a real calendar date; `2026-13-40` and
    `2026-02-30` are rejected (exit code 1).
11. **`--notes` / `--priority` / `--due` with no value, and unknown options**, are user errors
    (exit code 1). Options may also be written as `--name=value`.
