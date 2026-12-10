"""Conformance tests for removing tasks."""


def test_remove_prints_confirmation(run):
    # scenario: remove-prints-confirmation
    assert run("add", "Write report").returncode == 0

    result = run("remove", "1")
    assert result.returncode == 0
    assert result.stdout == "Removed task 1: Write report\n"
    assert result.stderr == ""

    listing = run("list")
    assert listing.stdout == ""


def test_remove_rejects_unknown(run):
    # scenario: remove-rejects-unknown
    result = run("remove", "42")
    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr.strip() != ""

    assert run("add", "Write report").returncode == 0
    listing = run("list")
    assert listing.out_lines == ["1. [open] Write report | priority=normal | due=-"]


def test_remove_then_list(run):
    # scenario: remove-then-list
    assert run("add", "First").returncode == 0
    assert run("add", "Second").returncode == 0

    removed = run("remove", "1")
    assert removed.returncode == 0
    assert removed.stdout == "Removed task 1: First\n"

    listing = run("list")
    assert listing.returncode == 0
    assert listing.out_lines == ["2. [open] Second | priority=normal | due=-"]

    again = run("remove", "1")
    assert again.returncode == 1
    assert again.stderr.strip() != ""
