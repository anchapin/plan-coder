#!/usr/bin/env python3
"""Tests for the Phase 0 `verified_by` existence check prototype.

Run:
    python3 -m pytest docs/spikes/verified-by-217/test_check_verified_by.py -q
"""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
CHECK = os.path.join(HERE, "check_verified_by.py")
INPUTS = os.path.join(HERE, "inputs")
FLUXION_LISTING = os.path.join(INPUTS, "fluxion-files.txt")
MATCHLINE_LISTING = os.path.join(INPUTS, "matchline-files.txt")

_spec = importlib.util.spec_from_file_location("check_verified_by", CHECK)
mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mod)


def write(tmp_path, text, name="bindings.txt"):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return str(p)


# ---------------------------------------------------------------- parsing

def test_parse_bindings_path_case_manual():
    text = (
        "# comment\n"
        "\n"
        "fluxion | fluxion/NR-01 | path:tests/all_tests/x.rs\n"
        "fluxion | fluxion/NR-03 | case:600\n"
        "matchline | matchline/NR-04 | manual\n"
    )
    bindings = mod.parse_bindings(text)
    assert [b["kind"] for b in bindings] == ["path", "case", "manual"]
    assert bindings[0]["target"] == "tests/all_tests/x.rs"
    assert bindings[1]["target"] == "600"
    assert bindings[2]["target"] == ""


def test_parse_bindings_rejects_wrong_field_count():
    with pytest.raises(mod.BindingError):
        mod.parse_bindings("fluxion | fluxion/NR-01\n")


def test_parse_bindings_rejects_unknown_kind():
    with pytest.raises(mod.BindingError):
        mod.parse_bindings("fluxion | fluxion/NR-01 | bogus:thing\n")


def test_parse_bindings_rejects_empty_field():
    with pytest.raises(mod.BindingError):
        mod.parse_bindings("fluxion | fluxion/NR-01 | path:\n")


# --------------------------------------------------------------- checking

def test_check_resolves_existing_path():
    listing = {"tests/a.py"}
    bindings = mod.parse_bindings("fluxion | L1 | path:tests/a.py\n")
    res = mod.check(bindings, {"fluxion": listing}, None)
    assert not res["missing"]
    assert len(res["resolved"]) == 1


def test_check_reports_missing_path_by_line_id():
    listing = {"tests/a.py"}
    bindings = mod.parse_bindings("fluxion | L1 | path:tests/nope.py\n")
    res = mod.check(bindings, {"fluxion": listing}, None)
    assert len(res["missing"]) == 1
    assert res["missing"][0]["line_id"] == "L1"
    assert res["missing"][0]["binding"] == "path:tests/nope.py"


def test_check_manual_is_never_missing():
    bindings = mod.parse_bindings("fluxion | L1 | manual\n")
    res = mod.check(bindings, {}, None)
    assert not res["missing"]
    assert len(res["manual"]) == 1


def test_check_case_evidence_found():
    listing = {"src/validation/ashrae140/case_600.rs"}
    bindings = mod.parse_bindings("fluxion | L1 | case:600\n")
    res = mod.check(bindings, {"fluxion": listing}, None)
    assert not res["missing"]
    assert res["resolved"][0]["evidence"].endswith("case_600.rs")


def test_case_witness_prefers_validation_path_over_diagram():
    listing = {
        "docs/architecture/topology/case-600.mmd",
        "src/validation/ashrae140/case_600.rs",
    }
    assert mod.case_evidenced("600", listing) == \
        "src/validation/ashrae140/case_600.rs"


def test_check_case_without_evidence_is_missing():
    bindings = mod.parse_bindings("fluxion | L1 | case:12345\n")
    res = mod.check(bindings, {"fluxion": {"a.rs"}}, None)
    assert len(res["missing"]) == 1


def test_check_without_listing_for_repo_is_error():
    bindings = mod.parse_bindings("fluxion | L1 | path:a.rs\n")
    with pytest.raises(mod.BindingError):
        mod.check(bindings, {}, None)


# ------------------------------------------------------- real input files

def test_supplied_listings_are_non_empty():
    assert len(mod.read_listing(FLUXION_LISTING)) > 100
    assert len(mod.read_listing(MATCHLINE_LISTING)) > 100


def test_extract_bindings_passes_plain_file_through():
    text = "fluxion | L1 | path:a.rs\n"
    assert mod.extract_bindings(text) == text


def test_extract_bindings_pulls_marked_block():
    text = ("prose\n<!-- BEGIN BINDINGS -->\nfluxion | L1 | path:a.rs\n"
            "<!-- END BINDINGS -->\nmore prose\n")
    body = mod.extract_bindings(text)
    assert "fluxion | L1 | path:a.rs" in body
    assert "more prose" not in body


def test_report_embedded_bindings_all_resolve():
    """The canonical bindings live in the report; they must all resolve."""
    report = os.path.join(os.path.dirname(HERE), "..",
                          "verified-by-bindings-phase0-report.md")
    report = os.path.normpath(report)
    assert os.path.isfile(report)
    with open(report, encoding="utf-8") as fh:
        bindings = mod.parse_bindings(mod.extract_bindings(fh.read()))
    assert bindings, "no bindings parsed from the report"
    res = mod.check(bindings,
                    {"fluxion": mod.read_listing(FLUXION_LISTING),
                     "matchline": mod.read_listing(MATCHLINE_LISTING)}, None)
    assert not res["missing"], res["missing"]
    assert len(res["manual"]) == 1


def test_supplied_listing_paths_are_real():
    fluxion = mod.read_listing(FLUXION_LISTING)
    matchline = mod.read_listing(MATCHLINE_LISTING)
    assert "tests/all_tests/energy_balance_residual_monitoring.rs" in fluxion
    assert "tests/test_roof_simplify.py" in matchline


# -------------------------------------------------------------- CLI level

def run_cli(args):
    return subprocess.run([sys.executable, CHECK, *args],
                          capture_output=True, text=True)


def test_cli_green(tmp_path):
    b = write(tmp_path,
              "fluxion | L1 | path:tests/all_tests/energy_balance_residual"
              "_monitoring.rs\n"
              "matchline | L1 | path:tests/test_roof_simplify.py\n")
    p = run_cli(["--bindings", b,
                 "--listing", f"fluxion={FLUXION_LISTING}",
                 "--listing", f"matchline={MATCHLINE_LISTING}"])
    assert p.returncode == 0, p.stdout + p.stderr
    assert "0 missing" in p.stdout


def test_cli_red_names_the_missing_binding(tmp_path):
    b = write(tmp_path,
              "fluxion | fluxion/L1 | path:tests/all_tests/does_not_exist.rs\n")
    p = run_cli(["--bindings", b,
                 "--listing", f"fluxion={FLUXION_LISTING}"])
    assert p.returncode == 1
    assert "MISSING" in p.stdout
    assert "fluxion/L1" in p.stdout
    assert "does_not_exist.rs" in p.stdout


def test_cli_usage_error_on_malformed_bindings(tmp_path):
    b = write(tmp_path, "not-a-binding\n")
    p = run_cli(["--bindings", b, "--listing", FLUXION_LISTING])
    assert p.returncode == 2


def test_cli_missing_bindings_file():
    p = run_cli(["--bindings", "/nonexistent/bindings.txt",
                 "--listing", FLUXION_LISTING])
    assert p.returncode == 2
