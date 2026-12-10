"""Conformance tests for the "show-task" functionality of the taskman module."""


def test_show_six_lines(run):
    """# show-six-lines"""
    run("add", "Write report")

    result = run("show", "1")
    assert result.returncode == 0
    assert result.out_lines == [
        "id: 1",
        "title: Write report",
        "notes: ",
        "priority: normal",
        "due: -",
        "status: open",
        "tag: -",
    ]
    assert len(result.out_lines) == 7


def test_show_rejects_unknown(run):
    """# show-rejects-unknown"""
    result = run("show", "99")
    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr.strip() != ""


def test_show_all_fields(run):
    """# show-all-fields"""
    run(
        "add",
        "Call the client",
        "--notes",
        "Call the client",
        "--priority",
        "high",
        "--due",
        "2026-03-01",
    )

    result = run("show", "1")
    assert result.returncode == 0
    assert result.out_lines == [
        "id: 1",
        "title: Call the client",
        "notes: Call the client",
        "priority: high",
        "due: 2026-03-01",
        "status: open",
        "tag: -",
    ]
