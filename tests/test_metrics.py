"""Tests für die Kennzahlen: Unsicherheitsbereich einer Erfolgsquote (Wilson)."""

import math

import pytest

from src.metrics.passes import wilson_interval


def test_wilson_interval_known_value():
    """8 von 10 Pässen angekommen: Bereich etwa 49 % bis 94 % (bekannter Wert der Wilson-Methode)."""
    low, high = wilson_interval(8, 10)
    assert low == pytest.approx(0.490, abs=0.001)
    assert high == pytest.approx(0.943, abs=0.001)


def test_wilson_interval_without_passes():
    """Ohne Pässe gibt es keinen Bereich: beide Grenzen sind NaN."""
    low, high = wilson_interval(0, 0)
    assert math.isnan(low) and math.isnan(high)
