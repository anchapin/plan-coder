"""Conformance tests for the list command's priority filter."""


def test_priority_filter(run):
    # scenario: priority-filter
    assert run("add", "Low task", "--priority", "low").returncode == 0
    assert run("add", "High task", "--priority", "high").returncode == 0

    result = run("list", "--priority", "high")
    assert result.returncode == 0
    assert result.out_lines == ["2. [open] High task | priority=high | due=-"]


def test_high_priority_only(run):
    # scenario: high-priority-only
    assert run("add", "Low task", "--priority", "low").returncode == 0
    assert run("add", "High task", "--priority", "high").returncode == 0

    result = run("list", "--priority", "high")
    assert result.returncode == 0
    assert result.stdout == "2. [open] High task | priority=high | due=-\n"
