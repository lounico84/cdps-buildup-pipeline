"""Tests für die Kennzahlen: Unsicherheitsbereich (Wilson), Pässe aus Zone 1, geduldiger Aufbau und Start."""

import math

import pandas as pd
import pytest

from src.metrics.buildup import after_regain
from src.metrics.insights import MIN_COUNT, pass_metrics, patience_sentence, start_sentence, zone_pass_sentence
from src.metrics.passes import might_be_chance, wilson_interval


def test_wilson_interval_known_value():
    """8 von 10 Pässen angekommen: Bereich etwa 49 % bis 94 % (bekannter Wert der Wilson-Methode)."""
    low, high = wilson_interval(8, 10)
    assert low == pytest.approx(0.490, abs=0.001)
    assert high == pytest.approx(0.943, abs=0.001)


def test_wilson_interval_without_passes():
    """Ohne Pässe gibt es keinen Bereich: beide Grenzen sind NaN."""
    low, high = wilson_interval(0, 0)
    assert math.isnan(low) and math.isnan(high)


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


def zone1_sequences(passes: int, count: int, reached: int, match_id: int = 1) -> list[dict]:
    """So viele Ballbesitze ab Zone 1 mit gleich vielen Pässen vor dem ersten Versuch, davon reached bis Zone 3."""
    return [{"matchId": match_id, "sequenceIndex": i, "squadName": "Team A", "startZone": 1, "phase": "IN_POSSESSION",
             "passesBeforeExit": passes, "exitSuccess": True, "exitDirectToZone3": False, "reachedZone3": i < reached}
            for i in range(count)]


def test_patience_sentence_patient_against_direct():
    """Der Satz vergleicht 3 oder mehr Pässe vor dem ersten Versuch mit keinem Pass, auch über mehrere Spiele."""
    # Geduldig: 40 Ballbesitze in zwei Spielen, 20 bis Zone 3. Direkt: 50, davon 10 bis Zone 3
    sequences = pd.DataFrame(zone1_sequences(3, 20, 12, match_id=1) + zone1_sequences(5, 20, 8, match_id=2)
                             + zone1_sequences(0, 50, 10) + zone1_sequences(1, 10, 10))
    sentence = patience_sentence(sequences, "Team A")
    assert sentence == ("Mit **3 oder mehr Pässen** in Zone 1 vor dem ersten Versuch nach vorne kommen 50\u00a0% von "
                        "40 Ballbesitzen bis Zone 3, **ohne Pass** 20\u00a0% von 50.")

    # Zu wenige Ballbesitze in einer Gruppe: nur ein Hinweis mit beiden Anzahlen
    few = pd.DataFrame(zone1_sequences(3, MIN_COUNT - 1, 5) + zone1_sequences(0, 50, 10))
    assert "zu wenige" in patience_sentence(few, "Team A")
    assert f"{MIN_COUNT - 1} mit 3 oder mehr Pässen und 50 ohne Pass" in patience_sentence(few, "Team A")


def test_after_regain_only_start_type_counts():
    """Nach Ballgewinn hängt nur am Start des Ballbesitzes, nicht an der Impect-Phase."""
    sequences = pd.DataFrame({"startType": ["Nach Ballgewinn", "Abstoss", "Einwurf"],
                              "phase": ["IN_POSSESSION", "ATTACKING_TRANSITION", "IN_POSSESSION"]})
    assert after_regain(sequences).tolist() == [True, False, False]


def test_start_sentence_ordered_against_regain():
    """Der Satz vergleicht geordneten Start mit Start nach Ballgewinn, unter MIN_COUNT pro Gruppe nur ein Hinweis."""
    rows = ([{"squadName": "Team A", "startZone": 1, "startType": "Abstoss", "reachedZone3": i < 12} for i in range(40)]
            + [{"squadName": "Team A", "startZone": 1, "startType": "Nach Ballgewinn", "reachedZone3": i < 10}
               for i in range(50)]
            # Start in Zone 2 zählt nicht
            + [{"squadName": "Team A", "startZone": 2, "startType": "Abstoss", "reachedZone3": True}])
    sequences = pd.DataFrame(rows)
    # 30 % gegenüber 20 % bei 40 und 50 Ballbesitzen: der Unterschied kann Zufall sein
    assert start_sentence(sequences, "Team A") == ("Bei **geordnetem Start** kommen 30\u00a0% von 40 Ballbesitzen ab "
                                                   "Zone 1 bis Zone 3, **nach Ballgewinn** 20\u00a0% von 50. "
                                                   "Der Unterschied kann Zufall sein.")
    few = sequences[(sequences.startType == "Abstoss")].head(MIN_COUNT - 1)
    assert "zu wenige" in start_sentence(pd.concat([few, sequences[sequences.startType != "Abstoss"]]), "Team A")


def test_might_be_chance_newcombe():
    """Der Unterschied kann Zufall sein, wenn das Newcombe-Intervall der Differenz 0 enthält."""
    # Gleiche Quote: immer Zufall möglich
    assert might_be_chance(10, 50, 10, 50)
    # 30 % gegenüber 20 % bei 40 und 50: Intervall etwa -8 bis +28 Prozentpunkte, enthält 0
    assert might_be_chance(12, 40, 10, 50)
    # 60 % gegenüber 20 % bei je 100: klarer Unterschied, in beide Richtungen gleich
    assert not might_be_chance(60, 100, 20, 100)
    assert not might_be_chance(20, 100, 60, 100)
    # Grenzfall aus der Literatur (Newcombe 1998, Beispiel 56/70 gegen 48/80): Intervall 0.0524 bis 0.3339
    assert not might_be_chance(56, 70, 48, 80)
