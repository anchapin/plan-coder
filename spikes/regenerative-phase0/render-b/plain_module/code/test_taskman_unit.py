"""Unit tests for the taskman implementation (pytest)."""

import json
import os
import sys
from datetime import date

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import taskman  # noqa: E402


def test_parse_due_date_accepts_iso_date():
    assert taskman.parse_due_date("2026-03-01") == date(2026, 3, 1)


def test_parse_due_date_returns_none_without_value():
    assert taskman.parse_due_date(None) is None


@pytest.mark.parametrize("value", ["2026-13-40", "2026-02-30", "26-01-01", "20260101", "not-a-date"])
def test_parse_due_date_rejects_malformed_dates(value):
    with pytest.raises(taskman.UserError):
        taskman.parse_due_date(value)


def test_status_of_open_and_done():
    assert taskman.status_of({"completed": False}) == "open"
    assert taskman.status_of({"completed": True}) == "done"


def test_format_list_line():
    task = {"id": 3, "title": "Write report", "priority": "high",
            "due": "2026-01-01", "completed": False}
    assert taskman.format_list_line(task) == "3. [open] Write report | priority=high | due=2026-01-01"


def test_format_list_line_without_due_date():
    task = {"id": 1, "title": "Book flight", "priority": "normal",
            "due": None, "completed": True}
    assert taskman.format_list_line(task) == "1. [done] Book flight | priority=normal | due=-"


def test_parse_identifier():
    assert taskman.parse_identifier("12") == 12
    with pytest.raises(taskman.UserError):
        taskman.parse_identifier("abc")


def test_parse_options_reads_values_and_flags():
    options = taskman.parse_options(
        ["--status", "open", "--overdue", "--priority=high"],
        valued={"--status": "status", "--priority": "priority"},
        flags={"--overdue": "overdue"},
    )
    assert options == {"status": "open", "priority": "high", "overdue": True}


def test_parse_options_rejects_unknown_option():
    with pytest.raises(taskman.UserError):
        taskman.parse_options(["--nope"], valued={}, flags={})


def test_parse_options_rejects_missing_value():
    with pytest.raises(taskman.UserError):
        taskman.parse_options(["--notes"], valued={"--notes": "notes"}, flags={})


def test_store_is_created_empty_on_first_use(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    store = taskman.TaskStore()
    assert store.tasks() == []
    assert os.path.exists(tmp_path / "tasks.json")
    with open(tmp_path / "tasks.json", encoding="utf-8") as handle:
        assert json.load(handle)["tasks"] == []


def test_store_assigns_sequential_identifiers(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    store = taskman.TaskStore()
    first = store.add("Write report")
    second = store.add("Book flight")
    assert (first["id"], second["id"]) == (1, 2)
    assert first["completed"] is False
    assert first["priority"] == "normal"
    assert first["notes"] == ""


def test_store_never_reuses_identifiers(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    store = taskman.TaskStore()
    first = store.add("One")
    store.remove(first)
    second = store.add("Two")
    assert second["id"] == 2


def test_store_round_trips_all_fields(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    store = taskman.TaskStore()
    store.add("Call the client", notes="Call the client", priority="high", due="2026-03-01")
    reloaded = taskman.TaskStore()
    task = reloaded.find(1)
    assert task["title"] == "Call the client"
    assert task["notes"] == "Call the client"
    assert task["priority"] == "high"
    assert task["due"] == "2026-03-01"
    assert task["completed"] is False


def test_store_tasks_are_ordered_by_identifier(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    store = taskman.TaskStore()
    store.add("First")
    store.add("Second")
    store.add("Third")
    assert [task["id"] for task in store.tasks()] == [1, 2, 3]


def test_main_without_arguments_prints_usage(capsys):
    assert taskman.main([]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    for command in taskman.COMMANDS:
        assert command in captured.err


def test_main_with_unknown_command_prints_usage(capsys):
    assert taskman.main(["bogus"]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == taskman.USAGE
