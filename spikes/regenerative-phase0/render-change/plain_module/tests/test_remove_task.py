"""Conformance tests for the "remove-task" functionality of the taskman module."""


def test_remove_prints_confirmation(run):
    """# remove-prints-confirmation"""
    run("add", "Write report")

    result = run("remove", "1")
    assert result.returncode == 0
    assert result.stdout == "Removed task 1: Write report\n"
    assert result.stderr == ""

    listed = run("list")
    assert listed.stdout == ""


def test_remove_rejects_unknown(run):
    """# remove-rejects-unknown"""
    result = run("remove", "99")
    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr.strip() != ""

    run("add", "Write report")
    listed = run("list")
    assert listed.out_lines == ["1. [open] Write report | priority=normal | due=-"]


def test_remove_then_list(run):
    """# remove-then-list"""
    run("add", "First")
    run("add", "Second")

    removed = run("remove", "1")
    assert removed.returncode == 0
    assert removed.stdout == "Removed task 1: First\n"

    listed = run("list")
    assert listed.returncode == 0
    assert listed.out_lines == ["2. [open] Second | priority=normal | due=-"]

    again = run("remove", "1")
    assert again.returncode == 1
    assert again.stdout == ""
    assert again.stderr.strip() != ""
