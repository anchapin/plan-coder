# Conformance test scenarios for module: taskman

Source of the module's AcceptanceTests: the plain-parser 0.2.0 dialect keeps test
scenarios out of the spec file. They live in `tests/taskman/<func-id>.plain`
(frontmatter names the module and func_id; scenarios are under `***conformance tests***`
and `***acceptance tests***` headings). Every scenario of every file in
`tests/taskman/*.plain` is reproduced below and is covered by the implemented
conformance tests in `plain_module/tests/`.

## entry-point (tests/taskman/entry-point.plain)

### conformance tests

- [x] # no-arguments-usage
  Running :TaskManagerApp: with no arguments prints a usage message listing every command.
  - The usage message goes to standard error.
  - :TaskManagerApp: exits with status code 2.
- [x] # unknown-command-usage
  Running :TaskManagerApp: with an unknown command prints the usage message.
  - The usage message goes to standard error.
  - :TaskManagerApp: exits with status code 2.

### acceptance tests

(none in this file)

## add-task (tests/taskman/add-task.plain)

### conformance tests

- [x] # add-prints-confirmation
  Adding a :Task: prints "Added task <identifier>: <title>" and exits with status code 0.
- [x] # add-rejects-invalid-input
  Adding a :Task: with an empty title, an unknown priority, or a malformed due date prints an error to standard error, exits with status code 1, and stores nothing.

### acceptance tests

- [x] # sequential-identifiers
  Adding a :Task: titled "Write report" and then adding a second :Task: titled "Book flight" assigns identifiers 1 and 2 in that order.
- [x] # invalid-adds-store-nothing
  Adding a :Task: with an empty title fails with status code 1, and a subsequent list shows no tasks; adding a :Task: with the malformed due date "2026-13-40" also fails with status code 1.

## persistence (tests/taskman/persistence.plain)

### conformance tests

- [x] # changes-survive-exit
  Every :Task: added, changed, or removed is persisted in the :TaskStore: before the invocation exits, and a later invocation sees the same identifiers and field values.

### acceptance tests

- [x] # fields-survive-round-trip
  Adding a :Task: with notes, a high priority, and a due date in one invocation and then showing it in a separate later invocation displays the same notes, priority, and due date that were given at creation.

## list-tasks (tests/taskman/list-tasks.plain)

### conformance tests

- [x] # list-line-format
  Each displayed :Task: occupies one line in the form "<identifier>. [<status>] <title> | priority=<priority> | due=<due date or ->", ordered by identifier ascending.
- [x] # empty-store-list
  When the store is empty, "list" prints nothing and exits with status code 0.

### acceptance tests

(none in this file)

## list-filter-status (tests/taskman/list-filter-status.plain)

### conformance tests

- [x] # status-filter
  "list --status open" displays only uncompleted entries, "list --status done" displays only completed entries, and "list --status all" displays every entry.

### acceptance tests

- [x] # open-and-done-split
  Adding two tasks, completing the first, and running "list --status open" displays only the second task, while "list --status done" displays only the first.

## list-filter-priority (tests/taskman/list-filter-priority.plain)

### conformance tests

- [x] # priority-filter
  "list --priority P" displays only entries whose priority is P.

### acceptance tests

- [x] # high-priority-only
  Adding one low priority task and one high priority task and running "list --priority high" displays only the high priority task.

## list-filter-due (tests/taskman/list-filter-due.plain)

### conformance tests

- [x] # due-before-filter
  "list --due-before DATE" displays only entries whose due date is on or before DATE; entries without a due date are excluded.
- [x] # overdue-filter
  "list --overdue" displays only uncompleted entries whose due date is before the current date.

### acceptance tests

- [x] # due-before-window
  Adding tasks due 2026-01-01, due 2026-12-31, and with no due date, then running "list --due-before 2026-06-01", displays only the task due 2026-01-01.
- [x] # overdue-membership
  An uncompleted task due 2000-01-01 is displayed by "list --overdue", while a completed task due 2000-01-01 and an uncompleted task due 2999-01-01 are not.

## complete-task (tests/taskman/complete-task.plain)

### conformance tests

- [x] # done-prints-confirmation
  Completing a :Task: prints "Completed task <identifier>: <title>", marks it completed, and exits with status code 0.
- [x] # done-rejects-unknown-or-done
  Completing an unknown identifier, or a :Task: that is already completed, prints an error to standard error, exits with status code 1, and changes nothing.

### acceptance tests

- [x] # complete-then-list-done
  Adding a task, completing it, and running "list --status done" displays it; completing it a second time fails with status code 1.

## reopen-task (tests/taskman/reopen-task.plain)

### conformance tests

- [x] # reopen-prints-confirmation
  Reopening a :Task: prints "Reopened task <identifier>: <title>", marks it uncompleted, and exits with status code 0.
- [x] # reopen-rejects-unknown-or-open
  Reopening an unknown identifier, or a :Task: that is not completed, prints an error to standard error, exits with status code 1, and changes nothing.

### acceptance tests

- [x] # reopen-restores-open
  Adding a task, completing it, reopening it, and running "list --status open" displays it as open.

## remove-task (tests/taskman/remove-task.plain)

### conformance tests

- [x] # remove-prints-confirmation
  Removing a :Task: prints "Removed task <identifier>: <title>", deletes it, and exits with status code 0.
- [x] # remove-rejects-unknown
  Removing an unknown identifier prints an error to standard error, exits with status code 1, and changes nothing.

### acceptance tests

- [x] # remove-then-list
  Adding two tasks, removing the first, and running "list" displays only the second task; removing the first identifier again fails with status code 1.

## show-task (tests/taskman/show-task.plain)

### conformance tests

- [x] # show-six-lines
  "show <identifier>" prints exactly six lines, in this order: "id: <identifier>", "title: <title>", "notes: <notes>", "priority: <priority>", "due: <due date or ->", "status: <open or done>".
- [x] # show-rejects-unknown
  Showing an unknown identifier prints an error message to standard error and exits with status code 1.

### acceptance tests

- [x] # show-all-fields
  Adding a task with notes "Call the client", priority high, and due date 2026-03-01, then running "show 1", prints all six lines with those values and status open.
