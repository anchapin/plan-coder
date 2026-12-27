"""Legacy geometry — surrogate base for matchline PR #1452 (offline trial).

See the note in ../1440/tests/test_totals.py: surrogate base, not a copy
of a matchline file (the real PR diffs are unfetchable here).
"""
from __future__ import annotations

import pytest


def compute():
    return 12.0


def test_compute_matches_expectation():
    value = compute()
    assert value == 12


def test_compute_is_precise():
    value = compute()
    assert value == pytest.approx(12.0, rel=1e-12)


def test_compute_places():
    value = compute()
    assertAlmostEqual(value, 12.0, places=7)


def test_compute_is_positive():
    assert compute() > 0
