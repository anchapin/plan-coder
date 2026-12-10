"""Conformance tests for reopening tasks."""


def test_reopen_prints_confirmation(run):
    # scenario: reopen-prints-confirmation
    assert run("add", "Write report").returncode == 0
    assert run("done", "1").returncode == 0

    result = run("reopen", "1")
    assert result.returncode == 0
    assert result.stdout == "Reopened task 1: Write report\n"
    assert result.stderr == ""

    listing = run("list")
    assert listing.out_lines == ["1. [open] Write report | priority=normal | due=-"]


def test_reopen_rejects_unknown_or_open(run):
    # scenario: reopen-rejects-unknown-or-open
    unknown = run("reopen", "42")
    assert unknown.returncode == 1
    assert unknown.stdout == ""
    assert unknown.stderr.strip() != ""

    assert run("add", "Write report").returncode == 0

    not_completed = run("reopen", "1")
    assert not_completed.returncode == 1
    assert not_completed.stdout == ""
    assert not_completed.stderr.strip() != ""

    listing = run("list", "--status", "open")
    assert listing.out_lines == ["1. [open] Write report | priority=normal | due=-"]


def test_reopen_restores_open(run):
    # scenario: reopen-restores-open
    assert run("add", "Write report").returncode == 0
    assert run("done", "1").returncode == 0
    assert run("reopen", "1").returncode == 0

    listing = run("list", "--status", "open")
    assert listing.returncode == 0
    assert listing.out_lines == ["1. [open] Write report | priority=normal | due=-"]
