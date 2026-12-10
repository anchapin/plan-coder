"""Conformance tests for the list command's status filter."""


def test_status_filter(run):
    # scenario: status-filter
    assert run("add", "First").returncode == 0
    assert run("add", "Second").returncode == 0
    assert run("done", "1").returncode == 0

    open_only = run("list", "--status", "open")
    assert open_only.returncode == 0
    assert open_only.out_lines == ["2. [open] Second | priority=normal | due=-"]

    done_only = run("list", "--status", "done")
    assert done_only.returncode == 0
    assert done_only.out_lines == ["1. [done] First | priority=normal | due=-"]

    all_entries = run("list", "--status", "all")
    assert all_entries.returncode == 0
    assert all_entries.out_lines == [
        "1. [done] First | priority=normal | due=-",
        "2. [open] Second | priority=normal | due=-",
    ]


def test_open_and_done_split(run):
    # scenario: open-and-done-split
    assert run("add", "First").returncode == 0
    assert run("add", "Second").returncode == 0
    assert run("done", "1").returncode == 0

    open_only = run("list", "--status", "open")
    assert open_only.out_lines == ["2. [open] Second | priority=normal | due=-"]

    done_only = run("list", "--status", "done")
    assert done_only.out_lines == ["1. [done] First | priority=normal | due=-"]
