#!/usr/bin/env python3
"""Command-line task manager with JSON persistence, filtering, and due-date handling.

Entry point: ``python3 taskman.py <command> [arguments]``.

Only the Python standard library is used.
"""

import json
import os
import re
import sys
from datetime import date, datetime

STORE_NAME = "tasks.json"
PRIORITIES = ("low", "normal", "high")
STATUS_FILTERS = ("open", "done", "all")
COMMANDS = ("add", "list", "done", "reopen", "remove", "show")

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

USAGE = """usage: taskman.py <command> [arguments]

commands:
  add "TITLE" [--notes TEXT] [--priority low|normal|high] [--due YYYY-MM-DD] [--tag TEXT]
  list [--status open|done|all] [--priority low|normal|high] [--due-before YYYY-MM-DD] [--overdue]
  done <identifier>
  reopen <identifier>
  remove <identifier>
  show <identifier>
"""


class AppError(Exception):
    """A user error: a message goes to standard error and the exit code is 1."""


# ---------------------------------------------------------------- store


def store_path(directory=None):
    """Path of the :TaskStore: file inside *directory* (default: current directory)."""
    return os.path.join(directory or os.getcwd(), STORE_NAME)


def empty_store():
    """A fresh, empty :TaskStore:."""
    return {"next_id": 1, "tasks": []}


def save_store(store, path=None):
    """Write *store* to the :TaskStore: file."""
    path = path or store_path()
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(store, handle, indent=2, sort_keys=False)
        handle.write("\n")
    return path


def load_store(path=None):
    """Read the :TaskStore:, creating it as an empty store when it does not exist."""
    path = path or store_path()
    if not os.path.exists(path):
        # The store is created as an empty store on first use.
        store = empty_store()
        save_store(store, path)
        return store
    try:
        with open(path, "r", encoding="utf-8") as handle:
            raw = json.load(handle)
    except (OSError, ValueError) as exc:
        raise AppError("cannot read task store %s: %s" % (path, exc))
    store = empty_store()
    if isinstance(raw, dict):
        tasks = raw.get("tasks") or []
        next_id = raw.get("next_id", 1)
    elif isinstance(raw, list):
        tasks = raw
        next_id = 1
    else:
        raise AppError("task store %s is malformed" % path)
    for item in tasks:
        store["tasks"].append(normalize_task(item))
    highest = max([task["id"] for task in store["tasks"]], default=0)
    store["next_id"] = max(int(next_id), highest + 1)
    return store


def normalize_task(item):
    """Normalize a stored task mapping into the canonical task shape."""
    if not isinstance(item, dict):
        raise AppError("task store contains a malformed task")
    due = item.get("due")
    return {
        "id": int(item.get("id", 0)),
        "title": str(item.get("title", "")),
        "notes": str(item.get("notes", "") or ""),
        "priority": str(item.get("priority", "normal")),
        "due": str(due) if due else None,
        "completed": bool(item.get("completed", False)),
        "tag": str(item.get("tag", "") or ""),
    }


def find_task(store, identifier):
    """The task with *identifier*, or None."""
    for task in store["tasks"]:
        if task["id"] == identifier:
            return task
    return None


# ------------------------------------------------------------ arguments


def parse_options(args, value_options=(), flag_options=()):
    """Split *args* into option values, option flags and positional arguments."""
    values = {}
    flags = set()
    positional = []
    index = 0
    while index < len(args):
        arg = args[index]
        if arg == "--":
            positional.extend(args[index + 1:])
            break
        if arg.startswith("--"):
            name, sep, inline = arg.partition("=")
            if name in flag_options:
                if sep:
                    raise AppError("option %s does not take a value" % name)
                flags.add(name)
                index += 1
                continue
            if name in value_options:
                if sep:
                    value = inline
                else:
                    if index + 1 >= len(args):
                        raise AppError("option %s requires a value" % name)
                    value = args[index + 1]
                    index += 1
                values[name] = value
                index += 1
                continue
            raise AppError("unknown option: %s" % name)
        positional.append(arg)
        index += 1
    return values, flags, positional


def parse_date(text, option):
    """Parse an ISO 8601 (YYYY-MM-DD) date, raising :class:`AppError` when malformed."""
    if not DATE_RE.match(text):
        raise AppError("invalid date for %s: %s (expected YYYY-MM-DD)" % (option, text))
    try:
        return datetime.strptime(text, "%Y-%m-%d").date()
    except ValueError:
        raise AppError("invalid date for %s: %s (expected YYYY-MM-DD)" % (option, text))


def parse_identifier(args, command):
    """The single task identifier given to *command*."""
    if not args:
        raise AppError("%s requires a task identifier" % command)
    if len(args) > 1:
        raise AppError("%s takes exactly one task identifier" % command)
    text = args[0]
    try:
        identifier = int(text)
    except (TypeError, ValueError):
        raise AppError("invalid task identifier: %s" % text)
    if identifier < 1:
        raise AppError("invalid task identifier: %s" % text)
    return identifier


# ------------------------------------------------------------ formatting


def task_status(task):
    """The display status of *task*: "open" or "done"."""
    return "done" if task["completed"] else "open"


def format_list_line(task):
    """The one-line representation used by the "list" command."""
    return "%d. [%s] %s | priority=%s | due=%s" % (
        task["id"],
        task_status(task),
        task["title"],
        task["priority"],
        task["due"] or "-",
    )


def format_show_lines(task):
    """The seven lines printed by the "show" command."""
    return [
        "id: %d" % task["id"],
        "title: %s" % task["title"],
        "notes: %s" % task["notes"],
        "priority: %s" % task["priority"],
        "due: %s" % (task["due"] or "-"),
        "status: %s" % task_status(task),
        "tag: %s" % (task.get("tag") or "-"),
    ]


# ------------------------------------------------------------- commands


def command_add(args):
    """Add a task; returns the exit code."""
    values, _flags, positional = parse_options(
        args, value_options=("--notes", "--priority", "--due", "--tag")
    )
    if not positional:
        raise AppError("add requires a title")
    if len(positional) > 1:
        raise AppError("add takes exactly one title")
    title = positional[0]
    if not title.strip():
        raise AppError("task title must not be empty")
    notes = values.get("--notes", "")
    priority = values.get("--priority", "normal")
    if priority not in PRIORITIES:
        raise AppError(
            "unknown priority: %s (expected one of %s)" % (priority, ", ".join(PRIORITIES))
        )
    due = values.get("--due")
    if due is not None:
        parse_date(due, "--due")
        due = due.strip()
    tag = values.get("--tag", "")
    store = load_store()
    identifier = store["next_id"]
    store["next_id"] = identifier + 1
    store["tasks"].append(
        {
            "id": identifier,
            "title": title,
            "notes": notes,
            "priority": priority,
            "due": due,
            "completed": False,
            "tag": tag,
        }
    )
    save_store(store)
    print("Added task %d: %s" % (identifier, title))
    return 0


def command_list(args):
    """List tasks, honouring the optional filters."""
    values, flags, positional = parse_options(
        args,
        value_options=("--status", "--priority", "--due-before"),
        flag_options=("--overdue",),
    )
    if positional:
        raise AppError("list takes no positional arguments")
    status = values.get("--status", "all")
    if status not in STATUS_FILTERS:
        raise AppError(
            "unknown status: %s (expected one of %s)" % (status, ", ".join(STATUS_FILTERS))
        )
    priority = values.get("--priority")
    if priority is not None and priority not in PRIORITIES:
        raise AppError(
            "unknown priority: %s (expected one of %s)" % (priority, ", ".join(PRIORITIES))
        )
    due_before = values.get("--due-before")
    if due_before is not None:
        due_before = parse_date(due_before, "--due-before")
    overdue = "--overdue" in flags
    today = date.today()
    store = load_store()

    tasks = sorted(store["tasks"], key=lambda task: task["id"])
    for task in tasks:
        if status == "open" and task["completed"]:
            continue
        if status == "done" and not task["completed"]:
            continue
        if priority is not None and task["priority"] != priority:
            continue
        if due_before is not None:
            if task["due"] is None:
                continue
            if parse_date(task["due"], "due") > due_before:
                continue
        if overdue:
            if task["completed"] or task["due"] is None:
                continue
            if parse_date(task["due"], "due") >= today:
                continue
        print(format_list_line(task))
    save_store(store)
    return 0


def command_done(args):
    """Mark a task completed."""
    identifier = parse_identifier(args, "done")
    store = load_store()
    task = find_task(store, identifier)
    if task is None:
        raise AppError("no task with identifier %d" % identifier)
    if task["completed"]:
        raise AppError("task %d is already completed" % identifier)
    task["completed"] = True
    save_store(store)
    print("Completed task %d: %s" % (identifier, task["title"]))
    return 0


def command_reopen(args):
    """Mark a task uncompleted."""
    identifier = parse_identifier(args, "reopen")
    store = load_store()
    task = find_task(store, identifier)
    if task is None:
        raise AppError("no task with identifier %d" % identifier)
    if not task["completed"]:
        raise AppError("task %d is not completed" % identifier)
    task["completed"] = False
    save_store(store)
    print("Reopened task %d: %s" % (identifier, task["title"]))
    return 0


def command_remove(args):
    """Delete a task."""
    identifier = parse_identifier(args, "remove")
    store = load_store()
    task = find_task(store, identifier)
    if task is None:
        raise AppError("no task with identifier %d" % identifier)
    store["tasks"] = [item for item in store["tasks"] if item["id"] != identifier]
    save_store(store)
    print("Removed task %d: %s" % (identifier, task["title"]))
    return 0


def command_show(args):
    """Print the seven detail lines of a task."""
    identifier = parse_identifier(args, "show")
    store = load_store()
    task = find_task(store, identifier)
    if task is None:
        raise AppError("no task with identifier %d" % identifier)
    for line in format_show_lines(task):
        print(line)
    save_store(store)
    return 0


HANDLERS = {
    "add": command_add,
    "list": command_list,
    "done": command_done,
    "reopen": command_reopen,
    "remove": command_remove,
    "show": command_show,
}


# ----------------------------------------------------------------- main


def main(argv=None):
    """Run the :TaskManagerApp:; returns the process exit code."""
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        sys.stderr.write(USAGE)
        return 2
    command = argv[0]
    if command not in HANDLERS:
        sys.stderr.write(USAGE)
        return 2
    try:
        code = HANDLERS[command](argv[1:])
    except AppError as exc:
        sys.stderr.write("Error: %s\n" % exc)
        return 1
    return code


if __name__ == "__main__":
    sys.exit(main())
