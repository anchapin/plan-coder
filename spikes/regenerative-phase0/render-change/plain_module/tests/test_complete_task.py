"""Conformance tests for the "complete-task" functionality of the taskman module."""


def test_done_prints_confirmation(run):
    """# done-prints-confirmation"""
    run("add", "Write report")

    result = run("done", "1")
    assert result.returncode == 0
    assert result.stdout == "Completed task 1: Write report\n"
    assert result.stderr == ""

    listed = run("list")
    assert listed.out_lines == ["1. [done] Write report | priority=normal | due=-"]


def test_done_rejects_unknown_or_done(run):
    """# done-rejects-unknown-or-done"""
    unknown = run("done", "99")
    assert unknown.returncode == 1
    assert unknown.stdout == ""
    assert unknown.stderr.strip() != ""

    run("add", "Write report")
    assert run("done", "1").returncode == 0

    already_done = run("done", "1")
    assert already_done.returncode == 1
    assert already_done.stdout == ""
    assert already_done.stderr.strip() != ""

    # Nothing changed.
    listed = run("list")
    assert listed.out_lines == ["1. [done] Write report | priority=normal | due=-"]


def test_complete_then_list_done(run):
    """# complete-then-list-done"""
    run("add", "Write report")
    assert run("done", "1").returncode == 0

    listed = run("list", "--status", "done")
    assert listed.returncode == 0
    assert listed.out_lines == ["1. [done] Write report | priority=normal | due=-"]

    second = run("done", "1")
    assert second.returncode == 1
