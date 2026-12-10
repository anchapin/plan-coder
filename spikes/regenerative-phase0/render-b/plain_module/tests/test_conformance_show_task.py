"""Conformance tests for showing a single task."""


def test_show_six_lines(run):
    # scenario: show-six-lines
    assert run("add", "Call the client", "--notes", "Call the client",
                "--priority", "high", "--due", "2026-03-01").returncode == 0

    result = run("show", "1")
    assert result.returncode == 0
    assert result.out_lines == [
        "id: 1",
        "title: Call the client",
        "notes: Call the client",
        "priority: high",
        "due: 2026-03-01",
        "status: open",
    ]
    assert len(result.out_lines) == 6


def test_show_rejects_unknown(run):
    # scenario: show-rejects-unknown
    result = run("show", "42")
    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr.strip() != ""


def test_show_all_fields(run):
    # scenario: show-all-fields
    assert run("add", "Call the client", "--notes", "Call the client",
                "--priority", "high", "--due", "2026-03-01").returncode == 0

    result = run("show", "1")
    assert result.returncode == 0
    assert result.out_lines == [
        "id: 1",
        "title: Call the client",
        "notes: Call the client",
        "priority: high",
        "due: 2026-03-01",
        "status: open",
    ]
