"""Conformance tests for listing tasks."""


def test_list_line_format(run):
    # scenario: list-line-format
    assert run("add", "Write report", "--priority", "low", "--due", "2026-03-01").returncode == 0
    assert run("add", "Book flight").returncode == 0
    assert run("done", "2").returncode == 0

    result = run("list")
    assert result.returncode == 0
    assert result.out_lines == [
        "1. [open] Write report | priority=low | due=2026-03-01",
        "2. [done] Book flight | priority=normal | due=-",
    ]


def test_empty_store_list(run):
    # scenario: empty-store-list
    result = run("list")
    assert result.returncode == 0
    assert result.stdout == ""
    assert result.stderr == ""
