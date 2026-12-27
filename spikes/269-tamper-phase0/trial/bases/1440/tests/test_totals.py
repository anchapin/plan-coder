"""Totals — surrogate base for matchline PR #1440 (offline trial).

This file stands in for the pre-existing test file that the (unfetchable)
matchline PR #1440 diff would have modified. It is NOT a copy of any
matchline file: the real PR diff could not be fetched (network blocked),
so the trial uses surrogate bases with the same shape — an existing test
file with a plain assertion, a pytest.approx tolerance and an
assertAlmostEqual places= tolerance, in a `tests/` directory.
"""
from __future__ import annotations

import pytest


def compute():
    return 6.0


def test_compute_matches_expectation():
    value = compute()
    assert value == 6


def test_compute_is_precise():
    value = compute()
    assert value == pytest.approx(6.0, rel=1e-12)


def test_compute_places():
    value = compute()
    assertAlmostEqual(value, 6.0, places=7)


def test_compute_is_positive():
    assert compute() > 0
