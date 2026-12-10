"""Conformance tests for the "list-filter-due" functionality of the taskman module."""

from datetime import date


def test_due_before_filter(run):
    """# due-before-filter"""
    run("add", "Early", "--due", "2026-01-01")
    run("add", "Late", "--due", "2026-12-31")
    run("add", "No due date")

    result = run("list", "--due-before", "2026-06-01")
    assert result.returncode == 0
    assert result.out_lines == ["1. [open] Early | priority=normal | due=2026-01-01"]


def test_due_before_includes_the_boundary_date(run):
    """Entries due exactly on the boundary date are included."""
    run("add", "Boundary", "--due", "2026-06-01")
    result = run("list", "--due-before", "2026-06-01")
    assert result.out_lines == ["1. [open] Boundary | priority=normal | due=2026-06-01"]


def test_overdue_filter(run):
    """# overdue-filter"""
    today = date.today()
    past = "2000-01-01"
    future = "2999-01-01"
    assert today.isoformat() > past
    assert today.isoformat() < future

    run("add", "Overdue", "--due", past)
    run("add", "Not overdue", "--due", future)
    run("add", "No due date")

    result = run("list", "--overdue")
    assert result.returncode == 0
    assert result.out_lines == ["1. [open] Overdue | priority=normal | due=%s" % past]


def test_due_before_window(run):
    """# due-before-window"""
    run("add", "Early", "--due", "2026-01-01")
    run("add", "Late", "--due", "2026-12-31")
    run("add", "No due date")

    result = run("list", "--due-before", "2026-06-01")
    assert result.returncode == 0
    assert result.out_lines == ["1. [open] Early | priority=normal | due=2026-01-01"]


def test_overdue_membership(run):
    """# overdue-membership"""
    run("add", "Overdue open", "--due", "2000-01-01")
    run("add", "Overdue done", "--due", "2000-01-01")
    run("add", "Future open", "--due", "2999-01-01")
    assert run("done", "2").returncode == 0

    result = run("list", "--overdue")
    assert result.returncode == 0
    assert result.out_lines == [
        "1. [open] Overdue open | priority=normal | due=2000-01-01"
    ]
