"""Conformance tests for the "list-filter-priority" functionality of the taskman module."""


def test_priority_filter(run):
    """# priority-filter"""
    run("add", "Low one", "--priority", "low")
    run("add", "Normal one")
    run("add", "High one", "--priority", "high")

    low = run("list", "--priority", "low")
    assert low.returncode == 0
    assert low.out_lines == ["1. [open] Low one | priority=low | due=-"]

    normal = run("list", "--priority", "normal")
    assert normal.returncode == 0
    assert normal.out_lines == ["2. [open] Normal one | priority=normal | due=-"]

    high = run("list", "--priority", "high")
    assert high.returncode == 0
    assert high.out_lines == ["3. [open] High one | priority=high | due=-"]


def test_high_priority_only(run):
    """# high-priority-only"""
    run("add", "Low one", "--priority", "low")
    run("add", "High one", "--priority", "high")

    result = run("list", "--priority", "high")
    assert result.returncode == 0
    assert result.out_lines == ["2. [open] High one | priority=high | due=-"]
