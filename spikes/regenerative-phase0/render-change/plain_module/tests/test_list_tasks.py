"""Conformance tests for the "list-tasks" functionality of the taskman module."""


def test_list_line_format(run):
    """# list-line-format"""
    run("add", "Write report")
    run("add", "Book flight", "--priority", "high", "--due", "2026-12-31")
    run("done", "2")

    result = run("list")
    assert result.returncode == 0
    assert result.out_lines == [
        "1. [open] Write report | priority=normal | due=-",
        "2. [done] Book flight | priority=high | due=2026-12-31",
    ]


def test_list_is_ordered_by_identifier_ascending(run):
    """Displayed entries are ordered by identifier ascending."""
    for title in ("First", "Second", "Third"):
        run("add", title)
    result = run("list")
    identifiers = [int(line.split(".", 1)[0]) for line in result.out_lines]
    assert identifiers == sorted(identifiers)
    assert identifiers == [1, 2, 3]


def test_empty_store_list(run):
    """# empty-store-list"""
    result = run("list")
    assert result.returncode == 0
    assert result.stdout == ""
    assert result.stderr == ""
