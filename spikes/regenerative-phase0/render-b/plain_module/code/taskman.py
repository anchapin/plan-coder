"""taskman - a command-line task manager with JSON persistence.

Entry point: ``python3 taskman.py <command> [arguments]``.

Only the Python standard library is used.
"""

from __future__ import annotations

import json
import os
import re
import sys
from datetime import date

STORE_FILENAME = "tasks.json"

PRIORITIES = ("low", "normal", "high")
DEFAULT_PRIORITY = "normal"
STATUSES = ("open", "done", "all")

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

USAGE = """Usage: python3 taskman.py <command> [arguments]

Commands:
  add "TITLE" [--notes TEXT] [--priority low|normal|high] [--due YYYY-MM-DD]
  list [--status open|done|all] [--priority low|normal|high] [--due-before YYYY-MM-DD] [--overdue]
  done <identifier>
  reopen <identifier>
  remove <identifier>
  show <identifier>
"""


class UserError(Exception):
    """An error caused by the user input; reported on stderr with exit code 1."""


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------

def parse_due_date(text):
    """Parse a strict ISO 8601 calendar date (YYYY-MM-DD).

    Returns a ``datetime.date`` or ``None`` when no due date was given.
    Raises :class:`UserError` for a malformed date.
    """
    if text is None:
        return None
    if not _DATE_RE.match(text):
        raise UserError(
            "invalid due date %r: expected a date in YYYY-MM-DD format" % (text,)
        )
    try:
        return date(int(text[0:4]), int(text[5:7]), int(text[8:10]))
    except ValueError:
        raise UserError("invalid due date %r: not a real calendar date" % (text,))


def format_due(task):
    """The due date of a task as it is displayed, or ``-`` when there is none."""
    due = task.get("due")
    return due if due else "-"


def status_of(task):
    """``open`` for an uncompleted task, ``done`` for a completed one."""
    return "done" if task.get("completed") else "open"


def format_list_line(task):
    """One display line for a task: ``<id>. [<status>] <title> | priority=<p> | due=<d>``."""
    return "%d. [%s] %s | priority=%s | due=%s" % (
        task["id"],
        status_of(task),
        task["title"],
        task["priority"],
        format_due(task),
    )


def parse_identifier(text):
    """Parse a task identifier given on the command line."""
    try:
        return int(text)
    except (TypeError, ValueError):
        raise UserError("invalid task identifier %r" % (text,))


def _split_option(arg):
    """Split ``--name=value`` into ``("--name", "value", True)``."""
    if arg.startswith("--") and "=" in arg:
        name, _, value = arg.partition("=")
        return name, value, True
    return arg, None, False


def parse_options(args, valued, flags):
    """Parse command options.

    ``valued`` maps an option name to its destination key, ``flags`` maps an
    option name to its destination key for valueless switches. Unknown options
    and missing option values raise :class:`UserError`.
    """
    options = {}
    index = 0
    while index < len(args):
        arg = args[index]
        name, value, has_inline_value = _split_option(arg)
        if name in valued:
            if has_inline_value:
                options[valued[name]] = value
            else:
                index += 1
                if index >= len(args):
                    raise UserError("option %s requires a value" % (name,))
                options[valued[name]] = args[index]
        elif name in flags:
            if has_inline_value:
                raise UserError("option %s does not take a value" % (name,))
            options[flags[name]] = True
        else:
            raise UserError("unknown option %s" % (name,))
        index += 1
    return options


# --------------------------------------------------------------------------
# store
# --------------------------------------------------------------------------

class TaskStore:
    """The JSON file ``tasks.json`` in the current working directory."""

    def __init__(self, path=None):
        self.path = path or os.path.join(os.getcwd(), STORE_FILENAME)
        self._tasks = []
        self._next_id = 1
        self._load()

    # -- persistence -------------------------------------------------------
    def _load(self):
        if not os.path.exists(self.path):
            self._tasks = []
            self._next_id = 1
            self.save()
            return
        try:
            with open(self.path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, ValueError):
            data = None
        if not isinstance(data, dict):
            data = {}
        tasks = data.get("tasks")
        self._tasks = [t for t in tasks if isinstance(t, dict)] if isinstance(tasks, list) else []
        next_id = data.get("next_id")
        if not isinstance(next_id, int):
            next_id = (max([t["id"] for t in self._tasks if isinstance(t.get("id"), int)], default=0)) + 1
        self._next_id = next_id

    def save(self):
        """Write the whole store back to disk."""
        payload = {"next_id": self._next_id, "tasks": self._tasks}
        with open(self.path, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, sort_keys=True)
            handle.write("\n")

    # -- queries -----------------------------------------------------------
    def tasks(self):
        """All tasks, ordered by identifier ascending."""
        return sorted(self._tasks, key=lambda task: task["id"])

    def find(self, identifier):
        """The task with the given identifier or ``None``."""
        for task in self._tasks:
            if task["id"] == identifier:
                return task
        return None

    # -- mutations ---------------------------------------------------------
    def add(self, title, notes="", priority=DEFAULT_PRIORITY, due=None):
        """Create a task with the next never-reused identifier and persist it."""
        task = {
            "id": self._next_id,
            "title": title,
            "notes": notes,
            "priority": priority,
            "due": due,
            "completed": False,
        }
        self._next_id += 1
        self._tasks.append(task)
        self.save()
        return task

    def remove(self, task):
        """Delete a task and persist the store."""
        self._tasks = [t for t in self._tasks if t["id"] != task["id"]]
        self.save()


# --------------------------------------------------------------------------
# commands
# --------------------------------------------------------------------------

def cmd_add(args, store):
    if not args or args[0].startswith("--"):
        raise UserError('the add command requires a title: add "TITLE"')
    title = args[0]
    options = parse_options(
        args[1:],
        valued={"--notes": "notes", "--priority": "priority", "--due": "due"},
        flags={},
    )
    if not title.strip():
        raise UserError("the task title must not be empty")
    priority = options.get("priority", DEFAULT_PRIORITY)
    if priority not in PRIORITIES:
        raise UserError(
            "invalid priority %r: expected one of %s" % (priority, ", ".join(PRIORITIES))
        )
    due = parse_due_date(options.get("due"))
    task = store.add(title=title, notes=options.get("notes", ""), priority=priority,
                     due=due.isoformat() if due else None)
    sys.stdout.write("Added task %d: %s\n" % (task["id"], task["title"]))
    return 0


def cmd_list(args, store):
    options = parse_options(
        args,
        valued={"--status": "status", "--priority": "priority", "--due-before": "due_before"},
        flags={"--overdue": "overdue"},
    )
    status = options.get("status", "all")
    if status not in STATUSES:
        raise UserError(
            "invalid status %r: expected one of %s" % (status, ", ".join(STATUSES))
        )
    priority = options.get("priority")
    if priority is not None and priority not in PRIORITIES:
        raise UserError(
            "invalid priority %r: expected one of %s" % (priority, ", ".join(PRIORITIES))
        )
    due_before = parse_due_date(options.get("due_before"))
    overdue = bool(options.get("overdue"))
    today = date.today()

    selected = []
    for task in store.tasks():
        if status == "open" and task.get("completed"):
            continue
        if status == "done" and not task.get("completed"):
            continue
        if priority is not None and task.get("priority") != priority:
            continue
        if due_before is not None:
            due = task.get("due")
            if not due or date.fromisoformat(due) > due_before:
                continue
        if overdue:
            due = task.get("due")
            if task.get("completed") or not due or date.fromisoformat(due) >= today:
                continue
        selected.append(task)

    out = "".join(format_list_line(task) + "\n" for task in selected)
    sys.stdout.write(out)
    return 0


def _require_task(store, args, action):
    if len(args) != 1:
        raise UserError("the %s command requires exactly one identifier" % (action,))
    identifier = parse_identifier(args[0])
    task = store.find(identifier)
    if task is None:
        raise UserError("no task with identifier %d" % (identifier,))
    return task


def cmd_done(args, store):
    task = _require_task(store, args, "done")
    if task.get("completed"):
        raise UserError("task %d is already completed" % (task["id"],))
    task["completed"] = True
    store.save()
    sys.stdout.write("Completed task %d: %s\n" % (task["id"], task["title"]))
    return 0


def cmd_reopen(args, store):
    task = _require_task(store, args, "reopen")
    if not task.get("completed"):
        raise UserError("task %d is not completed" % (task["id"],))
    task["completed"] = False
    store.save()
    sys.stdout.write("Reopened task %d: %s\n" % (task["id"], task["title"]))
    return 0


def cmd_remove(args, store):
    task = _require_task(store, args, "remove")
    store.remove(task)
    sys.stdout.write("Removed task %d: %s\n" % (task["id"], task["title"]))
    return 0


def cmd_show(args, store):
    task = _require_task(store, args, "show")
    lines = [
        "id: %d" % (task["id"],),
        "title: %s" % (task["title"],),
        "notes: %s" % (task.get("notes", "") or "",),
        "priority: %s" % (task.get("priority", DEFAULT_PRIORITY),),
        "due: %s" % (format_due(task),),
        "status: %s" % (status_of(task),),
    ]
    sys.stdout.write("".join(line + "\n" for line in lines))
    return 0


COMMANDS = {
    "add": cmd_add,
    "list": cmd_list,
    "done": cmd_done,
    "reopen": cmd_reopen,
    "remove": cmd_remove,
    "show": cmd_show,
}


def main(argv=None):
    """Run the command line application; returns the process exit code."""
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        sys.stderr.write(USAGE)
        return 2
    command = argv[0]
    handler = COMMANDS.get(command)
    if handler is None:
        sys.stderr.write(USAGE)
        return 2
    try:
        store = TaskStore()
        return handler(argv[1:], store)
    except UserError as error:
        sys.stderr.write("Error: %s\n" % (error,))
        return 1


if __name__ == "__main__":
    sys.exit(main())
