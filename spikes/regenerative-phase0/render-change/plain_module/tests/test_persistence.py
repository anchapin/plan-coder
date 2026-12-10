"""Conformance tests for the "persistence" functionality of the taskman module."""


def test_changes_survive_exit(run):
    """# changes-survive-exit"""
    added = run("add", "Write report")
    assert added.returncode == 0
    assert added.stdout == "Added task 1: Write report\n"

    # A later, separate invocation sees the earlier task with the same identifier.
    listed = run("list")
    assert listed.returncode == 0
    assert listed.stdout == "1. [open] Write report | priority=normal | due=-\n"

    completed = run("done", "1")
    assert completed.returncode == 0

    listed_done = run("list")
    assert listed_done.stdout == "1. [done] Write report | priority=normal | due=-\n"

    removed = run("remove", "1")
    assert removed.returncode == 0

    listed_empty = run("list")
    assert listed_empty.returncode == 0
    assert listed_empty.stdout == ""


def test_fields_survive_round_trip(run):
    """# fields-survive-round-trip"""
    added = run(
        "add",
        "Call the client",
        "--notes",
        "Call the client",
        "--priority",
        "high",
        "--due",
        "2026-03-01",
    )
    assert added.returncode == 0

    # A separate later invocation shows the same field values.
    shown = run("show", "1")
    assert shown.returncode == 0
    assert shown.stdout.splitlines() == [
        "id: 1",
        "title: Call the client",
        "notes: Call the client",
        "priority: high",
        "due: 2026-03-01",
        "status: open",
        "tag: -",
    ]
