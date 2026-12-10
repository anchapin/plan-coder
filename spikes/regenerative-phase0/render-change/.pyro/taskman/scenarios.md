# Conformance test scenarios for the taskman module

Every scenario below is covered by a conformance test in `plain_module/tests/`.
The scenario ids marked as coming from `tests/taskman/<func-id>.plain` are the
scenarios declared by the conformance/acceptance test files of the module; they
are covered exactly as if they had come from the spec itself.

## entry-point

* **no-arguments-usage** - Running :TaskManagerApp: with no arguments prints a usage message listing every command to standard error and exits with status code 2.
  * Covered by `plain_module/tests/test_entry_point.py::test_no_arguments_usage`.
* **unknown-command-usage** - Running :TaskManagerApp: with an unknown command prints the same usage message to standard error and exits with status code 2.
  * Covered by `plain_module/tests/test_entry_point.py::test_unknown_command_usage` and `::test_unknown_command_prints_the_same_usage_message`.

## add-task

* **add-prints-confirmation** - A successful add prints "Added task <identifier>: <title>" to standard output and exits with status code 0.
  * Covered by `plain_module/tests/test_add_task.py::test_add_prints_confirmation`.
* **add-stores-tag** (conformance scenario from `tests/taskman/add-task.plain`) - Adding a :Task: with "--tag TEXT" stores TEXT as the :Task: tag, and "show" displays it on the tag line.
  * Covered by `plain_module/tests/test_add_task.py::test_add_stores_tag` and `::test_add_without_tag_stores_an_empty_tag`.
* **add-rejects-invalid-input** - An add with an empty title, an unknown priority, or a malformed due date prints an error message to standard error, exits with status code 1, and stores nothing.
  * Covered by `plain_module/tests/test_add_task.py::test_add_rejects_invalid_input`.
* **sequential-identifiers** (acceptance scenario from `tests/taskman/add-task.plain`) - Adding a :Task: titled "Write report" and then a second :Task: titled "Book flight" assigns identifiers 1 and 2 in that order.
  * Covered by `plain_module/tests/test_add_task.py::test_sequential_identifiers`.
* **invalid-adds-store-nothing** (acceptance scenario from `tests/taskman/add-task.plain`) - Adding a :Task: with an empty title fails with status code 1, and a subsequent list shows no tasks; adding a :Task: with the malformed due date "2026-13-40" also fails with status code 1.
  * Covered by `plain_module/tests/test_add_task.py::test_invalid_adds_store_nothing`.

## persistence

* **changes-survive-exit** - Every :Task: added, changed, or removed is persisted in the :TaskStore: before the invocation exits, and a later invocation sees the same identifiers and field values.
  * Covered by `plain_module/tests/test_persistence.py::test_changes_survive_exit`.
* **fields-survive-round-trip** (acceptance scenario from `tests/taskman/persistence.plain`) - Adding a :Task: with notes, a high priority, and a due date in one invocation and then showing it in a separate later invocation displays the same notes, priority, and due date.
  * Covered by `plain_module/tests/test_persistence.py::test_fields_survive_round_trip`.

## list-tasks

* **list-line-format** - Each displayed :Task: occupies one line in the form "<identifier>. [<status>] <title> | priority=<priority> | due=<due date or ->", ordered by identifier ascending.
  * Covered by `plain_module/tests/test_list_tasks.py::test_list_line_format` and `::test_list_is_ordered_by_identifier_ascending`.
* **empty-store-list** - When the store is empty, "list" prints nothing and exits with status code 0.
  * Covered by `plain_module/tests/test_list_tasks.py::test_empty_store_list`.

## list-filter-status

* **status-filter** - "--status open" displays only uncompleted entries, "--status done" displays only completed entries, and "--status all" displays every entry.
  * Covered by `plain_module/tests/test_list_filter_status.py::test_status_filter`.
* **open-and-done-split** (acceptance scenario from `tests/taskman/list-filter-status.plain`) - Adding two tasks, completing the first, and running "list --status open" displays only the second task, while "list --status done" displays only the first.
  * Covered by `plain_module/tests/test_list_filter_status.py::test_open_and_done_split`.

## list-filter-priority

* **priority-filter** - "--priority P" displays only entries whose priority is P.
  * Covered by `plain_module/tests/test_list_filter_priority.py::test_priority_filter`.
* **high-priority-only** (acceptance scenario from `tests/taskman/list-filter-priority.plain`) - Adding one low priority task and one high priority task and running "list --priority high" displays only the high priority task.
  * Covered by `plain_module/tests/test_list_filter_priority.py::test_high_priority_only`.

## list-filter-due

* **due-before-filter** - "list --due-before DATE" displays only entries whose due date is on or before DATE; entries without a due date are excluded.
  * Covered by `plain_module/tests/test_list_filter_due.py::test_due_before_filter` and `::test_due_before_includes_the_boundary_date`.
* **overdue-filter** - "list --overdue" displays only uncompleted entries whose due date is before the current date.
  * Covered by `plain_module/tests/test_list_filter_due.py::test_overdue_filter`.
* **due-before-window** (acceptance scenario from `tests/taskman/list-filter-due.plain`) - Adding tasks due 2026-01-01, due 2026-12-31, and with no due date, then running "list --due-before 2026-06-01", displays only the task due 2026-01-01.
  * Covered by `plain_module/tests/test_list_filter_due.py::test_due_before_window`.
* **overdue-membership** (acceptance scenario from `tests/taskman/list-filter-due.plain`) - An uncompleted task due 2000-01-01 is displayed by "list --overdue", while a completed task due 2000-01-01 and an uncompleted task due 2999-01-01 are not.
  * Covered by `plain_module/tests/test_list_filter_due.py::test_overdue_membership`.

## complete-task

* **done-prints-confirmation** - Completing a :Task: prints "Completed task <identifier>: <title>", marks it completed, and exits with status code 0.
  * Covered by `plain_module/tests/test_complete_task.py::test_done_prints_confirmation`.
* **done-rejects-unknown-or-done** - Completing an unknown identifier, or a :Task: that is already completed, prints an error to standard error, exits with status code 1, and changes nothing.
  * Covered by `plain_module/tests/test_complete_task.py::test_done_rejects_unknown_or_done`.
* **complete-then-list-done** (acceptance scenario from `tests/taskman/complete-task.plain`) - Adding a task, completing it, and running "list --status done" displays it; completing it a second time fails with status code 1.
  * Covered by `plain_module/tests/test_complete_task.py::test_complete_then_list_done`.

## reopen-task

* **reopen-prints-confirmation** - Reopening a :Task: prints "Reopened task <identifier>: <title>", marks it uncompleted, and exits with status code 0.
  * Covered by `plain_module/tests/test_reopen_task.py::test_reopen_prints_confirmation`.
* **reopen-rejects-unknown-or-open** - Reopening an unknown identifier, or a :Task: that is not completed, prints an error to standard error, exits with status code 1, and changes nothing.
  * Covered by `plain_module/tests/test_reopen_task.py::test_reopen_rejects_unknown_or_open`.
* **reopen-restores-open** (acceptance scenario from `tests/taskman/reopen-task.plain`) - Adding a task, completing it, reopening it, and running "list --status open" displays it as open.
  * Covered by `plain_module/tests/test_reopen_task.py::test_reopen_restores_open`.

## remove-task

* **remove-prints-confirmation** - Removing a :Task: prints "Removed task <identifier>: <title>", deletes it, and exits with status code 0.
  * Covered by `plain_module/tests/test_remove_task.py::test_remove_prints_confirmation`.
* **remove-rejects-unknown** - Removing an unknown identifier prints an error to standard error, exits with status code 1, and changes nothing.
  * Covered by `plain_module/tests/test_remove_task.py::test_remove_rejects_unknown`.
* **remove-then-list** (acceptance scenario from `tests/taskman/remove-task.plain`) - Adding two tasks, removing the first, and running "list" displays only the second task; removing the first identifier again fails with status code 1.
  * Covered by `plain_module/tests/test_remove_task.py::test_remove_then_list`.

## show-task

* **show-six-lines** - "show <identifier>" prints exactly seven lines, in this order: "id: <identifier>", "title: <title>", "notes: <notes>", "priority: <priority>", "due: <due date or ->", "status: <open or done>", "tag: <tag or ->".
  * Covered by `plain_module/tests/test_show_task.py::test_show_six_lines`.
* **show-rejects-unknown** - Showing an unknown identifier prints an error message to standard error and exits with status code 1.
  * Covered by `plain_module/tests/test_show_task.py::test_show_rejects_unknown`.
* **show-all-fields** (acceptance scenario from `tests/taskman/show-task.plain`) - Adding a task with notes "Call the client", priority high, and due date 2026-03-01, then running "show 1", prints all seven lines with those values, status open, and an empty tag shown as "-".
  * Covered by `plain_module/tests/test_show_task.py::test_show_all_fields`.
