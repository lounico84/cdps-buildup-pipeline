"""Tests für die Kennzahlen: Unsicherheitsbereich einer Erfolgsquote (Wilson)."""

import math

import pandas as pd
import pytest

from src.metrics.passes import light_sentences, wilson_interval


def test_wilson_interval_known_value():
    """8 von 10 Pässen angekommen: Bereich etwa 49 % bis 94 % (bekannter Wert der Wilson-Methode)."""
    low, high = wilson_interval(8, 10)
    assert low == pytest.approx(0.490, abs=0.001)
    assert high == pytest.approx(0.943, abs=0.001)


def test_wilson_interval_without_passes():
    """Ohne Pässe gibt es keinen Bereich: beide Grenzen sind NaN."""
    low, high = wilson_interval(0, 0)
    assert math.isnan(low) and math.isnan(high)


def test_light_sentence_names_both_counts():
    """Der Satz nennt die Pässe der Passart und alle Pässe der Vergleichsgruppe (gleiche Zone, gleiche Richtung)."""
    light = pd.DataFrame({
        "Zone": [2, 2, 2], "Richtung": ["vorwärts"] * 3, "Kategorie": ["nach aussen", "zur Mitte", "gleiche Breite"],
        "Pässe": [318, 279, 204], "Erfolg (%)": [70.8, 60.9, 54.9], "Vergleich (%)": [63.3] * 3,
        "Ampel": ["grün", "gelb", "rot"],
    })
    sentences = light_sentences(light).Satz.tolist()
    assert len(sentences) == 2
    assert "71\u00a0% von 318 Pässen, bei allen 801 Vorwärtspässen in Zone 2 sind es 63\u00a0%" in sentences[0]
