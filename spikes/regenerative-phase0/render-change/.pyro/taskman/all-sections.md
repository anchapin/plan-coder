***definitions***

- :Task: is a single tracked item of work.
  - Title (required, non-empty text)
  - Notes (optional text, empty when not given)
  - Priority (one of low, normal, high; normal when not given)
  - DueDate (optional calendar date in ISO 8601 format YYYY-MM-DD)
  - Completed flag (true or false; false when the :Task: is created)
  - Tag (optional text, empty when not given)
  - Identifier (unique integer assigned in creation order, starting at 1, never reused)

- :TaskStore: is the JSON file named tasks.json in the current working directory that persists every :Task: between invocations.

- :TaskManagerApp: is the command-line application that manages :Task: entries in a :TaskStore:.

***implementation reqs***

- :Implementation: is written in Python 3.12 using only the standard library, with no third-party dependencies.
- :TaskManagerApp: has its entry point in a file named taskman.py, invoked as "python3 taskman.py <command> [arguments]".
- :TaskStore: is created as an empty store on first use when tasks.json does not exist.
- :UnitTests: use the pytest framework and are run with the command "python3 -m pytest" from the code folder.

***test reqs***

- :ConformanceTests: use the pytest framework.
- :ConformanceTests: are run with the command "python3 -m pytest" against the tests folder.
- :ConformanceTests: must not access the network.
- :ConformanceTests: invoke :TaskManagerApp: through its command-line interface in a temporary working directory, so a real tasks.json is never touched.

***functional specs***

# entry-point
:TaskManagerApp: has an entry point.
Running it with no arguments prints a usage message listing every command to standard error and exits with status code 2.
Running it with an unknown command prints the same usage message to standard error and exits with status code 2.

# add-task
A user can add a :Task: with the command "add".
The command form is: add "TITLE" [--notes TEXT] [--priority low|normal|high] [--due YYYY-MM-DD] [--tag TEXT].
A successful add prints "Added task <identifier>: <title>" to standard output and exits with status code 0.
An add with an empty title, an unknown priority, or a malformed due date prints an error message to standard error, exits with status code 1, and stores nothing.

# persistence
Every :Task: added, changed, or removed is persisted in the :TaskStore: before the invocation exits.
A later invocation reads the same :TaskStore: and sees every earlier change with the same identifiers and field values.

# list-tasks
The current :Task: entries are displayed with the command "list".
The command form is: list [--status open|done|all] [--priority low|normal|high] [--due-before YYYY-MM-DD] [--overdue].
Each displayed :Task: occupies one line in the form "<identifier>. [<status>] <title> | priority=<priority> | due=<due date or ->", where <status> is "open" for an uncompleted :Task: and "done" for a completed one.
Displayed entries are ordered by identifier ascending.
With no filters, every :Task: is displayed; when the store is empty, nothing is printed and the exit status code is 0.

# list-filter-status
The "list" command filters by completion status.
"--status open" displays only uncompleted entries, "--status done" displays only completed entries, and "--status all" displays every entry.

# list-filter-priority
The "list" command filters by priority.
"--priority P" displays only entries whose priority is P.

# list-filter-due
The "list" command filters by due date.
"--due-before DATE" displays only entries whose due date is on or before DATE; entries without a due date are excluded.
"--overdue" displays only uncompleted entries whose due date is before the current date.

# complete-task
A user can complete a :Task: with the command "done".
The command form is: done <identifier>.
A successful completion prints "Completed task <identifier>: <title>" to standard output, marks the :Task: completed, and exits with status code 0.
Completing an unknown identifier, or a :Task: that is already completed, prints an error message to standard error, exits with status code 1, and changes nothing.

# reopen-task
A user can reopen a :Task: with the command "reopen".
The command form is: reopen <identifier>.
A successful reopen prints "Reopened task <identifier>: <title>" to standard output, marks the :Task: uncompleted, and exits with status code 0.
Reopening an unknown identifier, or a :Task: that is not completed, prints an error message to standard error, exits with status code 1, and changes nothing.

# remove-task
A user can remove a :Task: with the command "remove".
The command form is: remove <identifier>.
A successful removal prints "Removed task <identifier>: <title>" to standard output, deletes the :Task:, and exits with status code 0.
Removing an unknown identifier prints an error message to standard error, exits with status code 1, and changes nothing.

# show-task
A user can inspect one :Task: with the command "show".
The command form is: show <identifier>.
The output is exactly seven lines, in this order: "id: <identifier>", "title: <title>", "notes: <notes>", "priority: <priority>", "due: <due date or ->", "status: <open or done>", "tag: <tag or ->".
Showing an unknown identifier prints an error message to standard error and exits with status code 1.
