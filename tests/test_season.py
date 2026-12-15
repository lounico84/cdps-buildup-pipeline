"""Tests für die Kennzahlen des Trainer-Dashboards: wir gegenüber Gegner, Szenen, hohes Pressing, Texte."""

import pandas as pd
import pytest

from src.config import HIGH_PRESS_METRES, MIN_PASSES
from src.helpers import direction_text, percent_text
from src.metrics.insights import high_press_sentence, season_sentence
from src.metrics.scenes import DANGER, LOSS_ZONE1, SCENE_TYPES, ZONE3_SHOT, scene_list
from src.metrics.season import THEM, US, season_table, team_rates

MATCHES = pd.DataFrame({"Spiel": [1, 2], "Datum": ["2026-08-01", "2026-08-08"], "Gegner": ["Team B", "Team C"],
                        "Ort": ["Heim", "Auswärts"], "Resultat": ["1:0", "0:2"], "Ausgang": ["Sieg", "Niederlage"]})


def sequence(**values) -> dict:
    """Ein Ballbesitz von Team A ab Zone 1 ohne Besonderheiten, mit einzelnen Werten überschrieben."""
    base = dict(matchId=1, sequenceIndex=1, squadName="Team A", startZone=1, reachedZone2=False, reachedZone3=False,
                startType="Abstoss", startPeriod=1, startMinute=10, endPeriod=1, endMinute=11, lastPlayer="Spieler",
                lastAction="PASS", lastZone=1, lastPressure=0.0, lastUnderPressure=False, hasShot=False,
                endsWithLoss=False, dangerousLoss=False)
    return {**base, **values}


def test_team_rates_us_against_opponent():
    """Anteil Zone 2 / Zone 3 und Ballverluste in Zone 1 unter Druck, getrennt für uns und den Gegner."""
    sequences = pd.DataFrame([
        sequence(reachedZone2=True, reachedZone3=True),
        sequence(sequenceIndex=2, reachedZone2=True),
        sequence(sequenceIndex=3, endsWithLoss=True, lastUnderPressure=True),
        sequence(sequenceIndex=4, squadName="Team B"),
    ])
    rates = team_rates(sequences, "Team A")
    assert rates[US]["n"] == 3 and rates[US]["zone2"] == pytest.approx(2 / 3) and rates[US]["zone3"] == pytest.approx(1 / 3)
    assert rates[US]["losses"] == 1 and rates[US]["losses_per_game"] == 1
    assert rates[THEM]["n"] == 1 and rates[THEM]["zone3"] == 0


def test_season_table_one_row_per_match():
    """Pro Spiel eine Zeile in der Reihenfolge der Daten, mit Resultat und Anteilen in Prozent."""
    sequences = pd.DataFrame([sequence(matchId=2, reachedZone2=True), sequence(matchId=1)])
    table = season_table(sequences, MATCHES, "Team A")
    assert table.Spiel.tolist() == [1, 2]
    assert table.zone2.tolist() == [0, 100]
    assert table.Ausgang.tolist() == ["Sieg", "Niederlage"]


def test_scene_list_types_and_order():
    """Gefährlicher Ballverlust (Minute am Ende) und Zone 1 bis Zone 3 mit Abschluss (Minute am Start)."""
    sequences = pd.DataFrame([
        sequence(endsWithLoss=True, dangerousLoss=True, lastUnderPressure=True, lastZone=2, endMinute=30),
        sequence(sequenceIndex=2, reachedZone2=True, reachedZone3=True, hasShot=True, startMinute=20, lastZone=3),
        # Zone 3 ohne Abschluss: keine Szene
        sequence(sequenceIndex=3, reachedZone2=True, reachedZone3=True, startMinute=25, lastZone=3),
        # Ballverlust unter Druck in Zone 1, nicht gefährlich: nur wenn diese Art gewählt ist
        sequence(sequenceIndex=4, endsWithLoss=True, lastUnderPressure=True, endMinute=40),
    ])
    scenes = scene_list(sequences, MATCHES, "Team A", [DANGER, ZONE3_SHOT])
    assert scenes.Szene.tolist() == [ZONE3_SHOT, DANGER]
    assert scenes.Minute.tolist() == [20, 30]
    assert scene_list(sequences, MATCHES, "Team A", [LOSS_ZONE1]).Minute.tolist() == [40]


def test_scene_counted_once():
    """Ein gefährlicher Ballverlust in Zone 1 unter Druck erscheint nur einmal, als gefährlicher Ballverlust."""
    sequences = pd.DataFrame([sequence(endsWithLoss=True, dangerousLoss=True, lastUnderPressure=True)])
    assert scene_list(sequences, MATCHES, "Team A", SCENE_TYPES).Szene.tolist() == [DANGER]


def test_high_press_sentence_needs_enough_data():
    """Der Satz zum hohen Pressing erscheint nur mit genug Spielen und Ballbesitzen in beiden Gruppen."""
    pressure = pd.DataFrame({"Spiel": [1, 2], "median": [HIGH_PRESS_METRES - 5, HIGH_PRESS_METRES + 5]})
    few = pd.DataFrame([sequence(matchId=m, sequenceIndex=i) for m in (1, 2) for i in range(MIN_PASSES)])
    # Nur ein Spiel pro Gruppe: zu wenig für einen Vergleich
    assert high_press_sentence(few, pressure, "Team A") is None

    # Vier Spiele, je zwei pro Gruppe, genug Ballbesitze: Satz mit beiden Anteilen
    pressure = pd.DataFrame({"Spiel": [1, 2, 3, 4], "median": [40, 45, 60, 65]})
    many = pd.DataFrame([sequence(matchId=m, sequenceIndex=i, reachedZone3=m > 2)
                         for m in (1, 2, 3, 4) for i in range(MIN_PASSES)])
    sentence = high_press_sentence(many, pressure, "Team A")
    assert "In den 2 Spielen gegen hoch pressende Gegner" in sentence
    assert "**0\u00a0%** von 60 Ballbesitzen" in sentence and "**100\u00a0%** von 60" in sentence


def test_season_sentence_best_and_worst_match():
    """Der Satz zum Saisonverlauf nennt das beste und das schlechteste Spiel, aber nur mit genug Ballbesitzen."""
    sequences = pd.DataFrame([sequence(matchId=m, sequenceIndex=i, reachedZone3=m == 1 and i % 2 == 0)
                              for m in (1, 2) for i in range(MIN_PASSES)])
    sentence = season_sentence(season_table(sequences, MATCHES, "Team A"))
    assert "In **1 von 2 Spielen**" in sentence
    assert "Am häufigsten gegen Team B (50\u00a0% von 30 Ballbesitzen)" in sentence
    assert "am seltensten gegen Team C (0\u00a0% von 30)" in sentence

    # Zu wenige Ballbesitze pro Spiel: nur ein Hinweis
    assert "zu wenige" in season_sentence(season_table(sequences.head(5), MATCHES, "Team A"))


def test_season_sentence_uses_own_goal():
    """Ein eigenes Ziel aus dem Dashboard ändert den Satz: mit Ziel 60 % erreicht kein Spiel das Ziel."""
    sequences = pd.DataFrame([sequence(matchId=m, sequenceIndex=i, reachedZone3=m == 1 and i % 2 == 0)
                              for m in (1, 2) for i in range(MIN_PASSES)])
    sentence = season_sentence(season_table(sequences, MATCHES, "Team A"), {"zone3_reached": 60})
    assert "In **0 von 2 Spielen** kommen mindestens 60 %" in sentence


@pytest.mark.parametrize("angle, text", [(0, "vorwärts"), (40, "vorwärts links"), (90, "nach links"),
                                          (180, "rückwärts"), (270, "nach rechts"), (350, "vorwärts")])
def test_direction_text(angle, text):
    """Passwinkel in Worten statt Grad (für die Tooltips im Trainer-Bereich)."""
    assert direction_text(angle) == text


def test_percent_text_without_data():
    """Ohne Daten steht "keine Daten" statt "nan %"."""
    assert percent_text(float("nan")) == "keine Daten"
    assert percent_text(0.256) == "26 %"
