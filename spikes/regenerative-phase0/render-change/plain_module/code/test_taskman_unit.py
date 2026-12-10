"""Unit tests for the :TaskManagerApp: implementation.

These are :UnitTests: for the individual functions of taskman.py; they are run
from the code folder with "python3 -m pytest".
"""

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import taskman  # noqa: E402


def test_parse_options_splits_values_flags_and_positionals():
    values, flags, positional = taskman.parse_options(
        ["Task", "--notes", "n", "--overdue", "--priority=high"],
        value_options=("--notes", "--priority"),
        flag_options=("--overdue",),
    )
    assert values == {"--notes": "n", "--priority": "high"}
    assert flags == {"--overdue"}
    assert positional == ["Task"]


def test_parse_options_rejects_unknown_option():
    with pytest.raises(taskman.AppError):
        taskman.parse_options(["--bogus"], value_options=(), flag_options=())


def test_parse_options_rejects_missing_value():
    with pytest.raises(taskman.AppError):
        taskman.parse_options(["--notes"], value_options=("--notes",))


def test_parse_date_accepts_iso_date():
    assert taskman.parse_date("2026-03-01", "--due") == taskman.datetime(2026, 3, 1).date()


@pytest.mark.parametrize("text", ["2026-13-40", "2026-3-1", "not-a-date", "20260301"])
def test_parse_date_rejects_malformed_dates(text):
    with pytest.raises(taskman.AppError):
        taskman.parse_date(text, "--due")


def test_format_list_line():
    task = {
        "id": 7,
        "title": "Write report",
        "notes": "",
        "priority": "normal",
        "due": None,
        "completed": False,
    }
    assert taskman.format_list_line(task) == "7. [open] Write report | priority=normal | due=-"


def test_format_list_line_done_with_due():
    task = {
        "id": 2,
        "title": "Book flight",
        "notes": "",
        "priority": "high",
        "due": "2026-12-31",
        "completed": True,
    }
    assert (
        taskman.format_list_line(task)
        == "2. [done] Book flight | priority=high | due=2026-12-31"
    )


def test_format_show_lines_has_seven_lines_in_order():
    task = {
        "id": 1,
        "title": "Call the client",
        "notes": "Call the client",
        "priority": "high",
        "due": "2026-03-01",
        "completed": False,
        "tag": "urgent",
    }
    assert taskman.format_show_lines(task) == [
        "id: 1",
        "title: Call the client",
        "notes: Call the client",
        "priority: high",
        "due: 2026-03-01",
        "status: open",
        "tag: urgent",
    ]


def test_format_show_lines_shows_an_empty_tag_as_dash():
    task = {
        "id": 3,
        "title": "Write report",
        "notes": "",
        "priority": "normal",
        "due": None,
        "completed": True,
        "tag": "",
    }
    assert taskman.format_show_lines(task)[-1] == "tag: -"


def test_normalize_task_defaults_an_empty_tag():
    normalized = taskman.normalize_task(
        {"id": 5, "title": "Write report", "notes": "", "priority": "normal"}
    )
    assert normalized["tag"] == ""


def test_empty_store_has_next_identifier_one():
    store = taskman.empty_store()
    assert store["next_id"] == 1
    assert store["tasks"] == []


def test_load_store_creates_empty_store_when_missing(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    store = taskman.load_store()
    assert store["tasks"] == []
    assert os.path.exists(tmp_path / "tasks.json")


def test_store_round_trip(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    store = taskman.empty_store()
    store["tasks"].append(
        {
            "id": 1,
            "title": "Write report",
            "notes": "n",
            "priority": "high",
            "due": "2026-01-01",
            "completed": True,
            "tag": "work",
        }
    )
    store["next_id"] = 2
    taskman.save_store(store)
    reloaded = taskman.load_store()
    assert reloaded["tasks"] == store["tasks"]
    assert reloaded["next_id"] == 2


def test_find_task_returns_none_for_unknown_identifier():
    store = taskman.empty_store()
    assert taskman.find_task(store, 42) is None


def test_parse_identifier_rejects_non_numeric():
    with pytest.raises(taskman.AppError):
        taskman.parse_identifier(["abc"], "show")


def test_parse_identifier_requires_an_argument():
    with pytest.raises(taskman.AppError):
        taskman.parse_identifier([], "done")


def test_main_without_arguments_prints_usage_to_stderr(capsys):
    code = taskman.main([])
    captured = capsys.readouterr()
    assert code == 2
    assert captured.out == ""
    assert "usage" in captured.err.lower()
    for command in taskman.COMMANDS:
        assert command in captured.err


def test_main_with_unknown_command_prints_usage_to_stderr(capsys):
    code = taskman.main(["bogus"])
    captured = capsys.readouterr()
    assert code == 2
    assert captured.out == ""
    assert "usage" in captured.err.lower()


def test_main_add_then_list(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert taskman.main(["add", "Write report"]) == 0
    capsys.readouterr()
    assert taskman.main(["list"]) == 0
    out = capsys.readouterr().out
    assert out == "1. [open] Write report | priority=normal | due=-\n"


def test_main_add_with_tag_then_show(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert taskman.main(["add", "Write report", "--tag", "urgent"]) == 0
    capsys.readouterr()
    assert taskman.main(["show", "1"]) == 0
    out = capsys.readouterr().out
    assert out.splitlines() == [
        "id: 1",
        "title: Write report",
        "notes: ",
        "priority: normal",
        "due: -",
        "status: open",
        "tag: urgent",
    ]


def test_main_add_rejects_empty_title(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert taskman.main(["add", ""]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.strip() != ""


def test_main_done_rejects_unknown_identifier(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert taskman.main(["done", "99"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.strip() != ""
