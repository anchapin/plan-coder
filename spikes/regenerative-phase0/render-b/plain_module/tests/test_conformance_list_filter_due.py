"""Conformance tests for the list command's due date filters."""

from datetime import date, timedelta


def test_due_before_filter(run):
    # scenario: due-before-filter
    assert run("add", "Early", "--due", "2026-01-01").returncode == 0
    assert run("add", "Late", "--due", "2026-12-31").returncode == 0
    assert run("add", "No due date").returncode == 0

    result = run("list", "--due-before", "2026-06-01")
    assert result.returncode == 0
    assert result.out_lines == ["1. [open] Early | priority=normal | due=2026-01-01"]


def test_overdue_filter(run):
    # scenario: overdue-filter
    yesterday = date.today() - timedelta(days=1)
    tomorrow = date.today() + timedelta(days=1)

    assert run("add", "Past", "--due", yesterday.isoformat()).returncode == 0
    assert run("add", "Future", "--due", tomorrow.isoformat()).returncode == 0

    result = run("list", "--overdue")
    assert result.returncode == 0
    assert result.out_lines == ["1. [open] Past | priority=normal | due=%s" % yesterday.isoformat()]


def test_due_before_window(run):
    # scenario: due-before-window
    assert run("add", "Early", "--due", "2026-01-01").returncode == 0
    assert run("add", "Late", "--due", "2026-12-31").returncode == 0
    assert run("add", "No due date").returncode == 0

    result = run("list", "--due-before", "2026-06-01")
    assert result.returncode == 0
    assert result.stdout == "1. [open] Early | priority=normal | due=2026-01-01\n"


def test_overdue_membership(run):
    # scenario: overdue-membership
    assert run("add", "Old open", "--due", "2000-01-01").returncode == 0
    assert run("add", "Old done", "--due", "2000-01-01").returncode == 0
    assert run("add", "Far future", "--due", "2999-01-01").returncode == 0
    assert run("done", "2").returncode == 0

    result = run("list", "--overdue")
    assert result.returncode == 0
    assert result.out_lines == ["1. [open] Old open | priority=normal | due=2000-01-01"]
