"""Tests für die Kennzahlen: Unsicherheitsbereich (Wilson), Ampel-Satz und Pässe aus Zone 1."""

import math

import pandas as pd
import pytest

from src.metrics.insights import MIN_COUNT, pass_metrics, zone_pass_sentence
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


def zone1_passes(stay: int, zone2: int, zone3: int) -> pd.DataFrame:
    """Pässe aus Zone 1: so viele bleiben in Zone 1, gehen in Zone 2 (die Hälfte kommt an) und in Zone 3 (keiner)."""
    rows = ([{"endZone": 1, "passSuccess": True, "passDistance": 10.0}] * stay
            + [{"endZone": 2, "passSuccess": i % 2 == 0, "passDistance": 25.0} for i in range(zone2)]
            + [{"endZone": 3, "passSuccess": False, "passDistance": 50.0}] * zone3)
    return pd.DataFrame(rows)


def test_zone_pass_sentence_shares_and_success():
    """Der Satz nennt pro Zielzone den Anteil der Pässe und wie viele davon ankommen."""
    sentence = zone_pass_sentence(zone1_passes(stay=60, zone2=30, zone3=10), 1)
    assert sentence == ("Von 100 Pässen aus Zone 1 enden **60\u00a0%** in Zone 1 (100\u00a0% kommen an), "
                        "**30\u00a0%** in Zone 2 (50\u00a0% kommen an) und "
                        "**10\u00a0%** in Zone 3 (0\u00a0% kommen an).")

    # Zielzonen ohne Pässe fehlen im Satz
    assert "in Zone 3" not in zone_pass_sentence(zone1_passes(stay=60, zone2=30, zone3=0), 1)

    # Zu wenige Pässe: nur ein Hinweis
    assert "zu wenige" in zone_pass_sentence(zone1_passes(stay=MIN_COUNT - 1, zone2=0, zone3=0), 1)


def test_pass_metrics_zone2_zone3_long():
    """Drei Kennzahlen: angekommen in Zone 2, direkt in Zone 3 und lange Bälle (hier nur die Pässe in Zone 3)."""
    metrics = pass_metrics(zone1_passes(stay=60, zone2=30, zone3=10))
    assert [(label, value, n) for label, value, n in metrics] == [
        ("In Zone 2", 50.0, 30), ("In Zone 3", 0.0, 10), ("Lange Bälle", 0.0, 10),
    ]
