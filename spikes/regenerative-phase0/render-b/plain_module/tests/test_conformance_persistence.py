"""Conformance tests for the persistence of tasks in the task store."""


def test_changes_survive_exit(run):
    # scenario: changes-survive-exit
    added = run("add", "Write report", "--notes", "draft it", "--priority", "high",
                "--due", "2026-03-01")
    assert added.returncode == 0

    completed = run("done", "1")
    assert completed.returncode == 0

    second = run("add", "Book flight")
    assert second.returncode == 0
    assert second.stdout == "Added task 2: Book flight\n"

    removed = run("remove", "2")
    assert removed.returncode == 0

    listing = run("list")
    assert listing.out_lines == [
        "1. [done] Write report | priority=high | due=2026-03-01",
    ]

    shown = run("show", "1")
    assert shown.out_lines == [
        "id: 1",
        "title: Write report",
        "notes: draft it",
        "priority: high",
        "due: 2026-03-01",
        "status: done",
    ]


def test_fields_survive_round_trip(run):
    # scenario: fields-survive-round-trip
    added = run("add", "Call the client", "--notes", "Call the client",
                "--priority", "high", "--due", "2026-03-01")
    assert added.returncode == 0

    shown = run("show", "1")
    assert shown.returncode == 0
    assert shown.out_lines == [
        "id: 1",
        "title: Call the client",
        "notes: Call the client",
        "priority: high",
        "due: 2026-03-01",
        "status: open",
    ]
