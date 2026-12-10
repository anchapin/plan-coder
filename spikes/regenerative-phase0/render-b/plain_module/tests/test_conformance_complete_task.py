"""Conformance tests for completing tasks."""


def test_done_prints_confirmation(run):
    # scenario: done-prints-confirmation
    assert run("add", "Write report").returncode == 0

    result = run("done", "1")
    assert result.returncode == 0
    assert result.stdout == "Completed task 1: Write report\n"
    assert result.stderr == ""

    listing = run("list")
    assert listing.out_lines == ["1. [done] Write report | priority=normal | due=-"]


def test_done_rejects_unknown_or_done(run):
    # scenario: done-rejects-unknown-or-done
    unknown = run("done", "42")
    assert unknown.returncode == 1
    assert unknown.stdout == ""
    assert unknown.stderr.strip() != ""

    assert run("add", "Write report").returncode == 0
    assert run("done", "1").returncode == 0

    already = run("done", "1")
    assert already.returncode == 1
    assert already.stdout == ""
    assert already.stderr.strip() != ""

    listing = run("list", "--status", "done")
    assert listing.out_lines == ["1. [done] Write report | priority=normal | due=-"]


def test_complete_then_list_done(run):
    # scenario: complete-then-list-done
    assert run("add", "Write report").returncode == 0

    completed = run("done", "1")
    assert completed.returncode == 0
    assert completed.stdout == "Completed task 1: Write report\n"

    listing = run("list", "--status", "done")
    assert listing.returncode == 0
    assert listing.out_lines == ["1. [done] Write report | priority=normal | due=-"]

    again = run("done", "1")
    assert again.returncode == 1
    assert again.stderr.strip() != ""
