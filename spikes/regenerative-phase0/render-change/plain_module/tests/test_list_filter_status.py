"""Conformance tests for the "list-filter-status" functionality of the taskman module."""


def test_status_filter(run):
    """# status-filter"""
    run("add", "First")
    run("add", "Second")
    run("done", "1")

    opened = run("list", "--status", "open")
    assert opened.returncode == 0
    assert opened.out_lines == ["2. [open] Second | priority=normal | due=-"]

    done = run("list", "--status", "done")
    assert done.returncode == 0
    assert done.out_lines == ["1. [done] First | priority=normal | due=-"]

    everything = run("list", "--status", "all")
    assert everything.returncode == 0
    assert everything.out_lines == [
        "1. [done] First | priority=normal | due=-",
        "2. [open] Second | priority=normal | due=-",
    ]


def test_open_and_done_split(run):
    """# open-and-done-split"""
    run("add", "First")
    run("add", "Second")
    assert run("done", "1").returncode == 0

    opened = run("list", "--status", "open")
    assert opened.out_lines == ["2. [open] Second | priority=normal | due=-"]

    done = run("list", "--status", "done")
    assert done.out_lines == ["1. [done] First | priority=normal | due=-"]
