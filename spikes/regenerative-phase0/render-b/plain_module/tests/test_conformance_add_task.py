"""Conformance tests for adding tasks."""


def test_add_prints_confirmation(run):
    # scenario: add-prints-confirmation
    result = run("add", "Write report")
    assert result.returncode == 0
    assert result.stdout == "Added task 1: Write report\n"
    assert result.stderr == ""


def test_add_rejects_invalid_input(run):
    # scenario: add-rejects-invalid-input
    for args in (
        ("add", ""),
        ("add", "   "),
        ("add", "Task", "--priority", "urgent"),
        ("add", "Task", "--due", "2026-13-40"),
    ):
        result = run(*args)
        assert result.returncode == 1, args
        assert result.stdout == "", args
        assert result.stderr.strip() != "", args

    listing = run("list")
    assert listing.returncode == 0
    assert listing.stdout == ""


def test_sequential_identifiers(run):
    # scenario: sequential-identifiers
    first = run("add", "Write report")
    assert first.returncode == 0
    assert first.stdout == "Added task 1: Write report\n"

    second = run("add", "Book flight")
    assert second.returncode == 0
    assert second.stdout == "Added task 2: Book flight\n"

    listing = run("list")
    assert listing.out_lines == [
        "1. [open] Write report | priority=normal | due=-",
        "2. [open] Book flight | priority=normal | due=-",
    ]


def test_invalid_adds_store_nothing(run):
    # scenario: invalid-adds-store-nothing
    empty = run("add", "")
    assert empty.returncode == 1
    assert empty.stderr.strip() != ""

    listing = run("list")
    assert listing.returncode == 0
    assert listing.stdout == ""

    malformed = run("add", "Task", "--due", "2026-13-40")
    assert malformed.returncode == 1
    assert malformed.stderr.strip() != ""

    listing = run("list")
    assert listing.returncode == 0
    assert listing.stdout == ""
