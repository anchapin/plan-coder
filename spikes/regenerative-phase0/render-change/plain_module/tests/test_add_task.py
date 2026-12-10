"""Conformance tests for the "add-task" functionality of the taskman module."""

import json
import os


def _tasks(store_path):
    if not os.path.exists(store_path):
        return []
    with open(store_path, "r", encoding="utf-8") as handle:
        raw = json.load(handle)
    if isinstance(raw, dict):
        return raw.get("tasks", [])
    return raw


def test_add_prints_confirmation(run):
    """# add-prints-confirmation"""
    result = run("add", "Write report")
    assert result.returncode == 0
    assert result.stdout == "Added task 1: Write report\n"
    assert result.stderr == ""


def test_add_with_options(run, store):
    """The optional fields are accepted and stored."""
    result = run(
        "add",
        "Call the client",
        "--notes",
        "Call the client",
        "--priority",
        "high",
        "--due",
        "2026-03-01",
    )
    assert result.returncode == 0
    assert result.stdout == "Added task 1: Call the client\n"
    tasks = _tasks(store)
    assert len(tasks) == 1
    assert tasks[0]["notes"] == "Call the client"
    assert tasks[0]["priority"] == "high"
    assert tasks[0]["due"] == "2026-03-01"
    assert tasks[0]["completed"] is False
    assert tasks[0]["tag"] == ""


def test_add_stores_tag(run, store):
    """# add-stores-tag"""
    result = run("add", "Write report", "--tag", "urgent")
    assert result.returncode == 0
    assert result.stdout == "Added task 1: Write report\n"

    tasks = _tasks(store)
    assert len(tasks) == 1
    assert tasks[0]["tag"] == "urgent"

    shown = run("show", "1")
    assert shown.returncode == 0
    assert shown.out_lines[-1] == "tag: urgent"
    assert "tag: urgent" in shown.out_lines


def test_add_without_tag_stores_an_empty_tag(run, store):
    """A task added without "--tag" has an empty tag, shown as "-"."""
    result = run("add", "Write report")
    assert result.returncode == 0

    tasks = _tasks(store)
    assert tasks[0]["tag"] == ""

    shown = run("show", "1")
    assert shown.out_lines[-1] == "tag: -"


def test_add_rejects_invalid_input(run, store):
    """# add-rejects-invalid-input"""
    empty_title = run("add", "")
    assert empty_title.returncode == 1
    assert empty_title.stdout == ""
    assert empty_title.stderr.strip() != ""

    unknown_priority = run("add", "Some task", "--priority", "urgent")
    assert unknown_priority.returncode == 1
    assert unknown_priority.stdout == ""
    assert unknown_priority.stderr.strip() != ""

    malformed_due = run("add", "Some task", "--due", "2026-13-40")
    assert malformed_due.returncode == 1
    assert malformed_due.stdout == ""
    assert malformed_due.stderr.strip() != ""

    assert _tasks(store) == []


def test_sequential_identifiers(run):
    """# sequential-identifiers"""
    first = run("add", "Write report")
    second = run("add", "Book flight")
    assert first.returncode == 0
    assert second.returncode == 0
    assert first.stdout == "Added task 1: Write report\n"
    assert second.stdout == "Added task 2: Book flight\n"


def test_invalid_adds_store_nothing(run):
    """# invalid-adds-store-nothing"""
    invalid = run("add", "")
    assert invalid.returncode == 1

    listed = run("list")
    assert listed.returncode == 0
    assert listed.stdout == ""

    malformed = run("add", "Some task", "--due", "2026-13-40")
    assert malformed.returncode == 1

    listed_again = run("list")
    assert listed_again.returncode == 0
    assert listed_again.stdout == ""
