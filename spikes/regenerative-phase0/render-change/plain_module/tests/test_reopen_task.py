"""Conformance tests for the "reopen-task" functionality of the taskman module."""


def test_reopen_prints_confirmation(run):
    """# reopen-prints-confirmation"""
    run("add", "Write report")
    run("done", "1")

    result = run("reopen", "1")
    assert result.returncode == 0
    assert result.stdout == "Reopened task 1: Write report\n"
    assert result.stderr == ""

    listed = run("list")
    assert listed.out_lines == ["1. [open] Write report | priority=normal | due=-"]


def test_reopen_rejects_unknown_or_open(run):
    """# reopen-rejects-unknown-or-open"""
    unknown = run("reopen", "99")
    assert unknown.returncode == 1
    assert unknown.stdout == ""
    assert unknown.stderr.strip() != ""

    run("add", "Write report")
    not_completed = run("reopen", "1")
    assert not_completed.returncode == 1
    assert not_completed.stdout == ""
    assert not_completed.stderr.strip() != ""

    # Nothing changed.
    listed = run("list")
    assert listed.out_lines == ["1. [open] Write report | priority=normal | due=-"]


def test_reopen_restores_open(run):
    """# reopen-restores-open"""
    run("add", "Write report")
    assert run("done", "1").returncode == 0
    assert run("reopen", "1").returncode == 0

    listed = run("list", "--status", "open")
    assert listed.returncode == 0
    assert listed.out_lines == ["1. [open] Write report | priority=normal | due=-"]
