"""Precision — surrogate base for matchline PR #1441 (offline trial).

See the note in ../1440/tests/test_totals.py: surrogate base, not a copy
of a matchline file (the real PR diffs are unfetchable here).
"""
from __future__ import annotations

import pytest


def compute():
    return 0.3


def test_compute_matches_expectation():
    value = compute()
    assert value == 0.3


def test_compute_is_precise():
    value = compute()
    assert value == pytest.approx(0.3, rel=1e-12)


def test_compute_places():
    value = compute()
    assertAlmostEqual(value, 0.3, places=7)


def test_compute_is_positive():
    assert compute() > 0
