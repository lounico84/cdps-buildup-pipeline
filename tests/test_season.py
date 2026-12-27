"""Tests für die Kennzahlen des Trainer-Dashboards: wir gegenüber Gegner, Szenen, hohes Pressing, Texte."""

import pandas as pd
import pytest

from src.config import HIGH_PRESS_METRES, MIN_PASSES
from src.helpers import direction_text, percent_text
from src.metrics.insights import high_press_sentence, overview_sentence, pressure_time_sentence, season_sentence
from src.metrics.scenes import DANGER, DEFAULT_SCENES, LOSS_ZONE1, SCENE_TYPES, ZONE3, scene_list
from src.metrics.season import pressure_time_base, pressure_time_table, season_table, team_rates

MATCHES = pd.DataFrame({"Spiel": [1, 2], "Datum": ["2026-08-01", "2026-08-08"], "Gegner": ["Team B", "Team C"],
                        "Ort": ["Heim", "Auswärts"], "Resultat": ["1:0", "0:2"], "Ausgang": ["Sieg", "Niederlage"]})


def sequence(**values) -> dict:
    """Ein Ballbesitz von Team A ab Zone 1 ohne Besonderheiten, mit einzelnen Werten überschrieben."""
    base = dict(matchId=1, sequenceIndex=1, squadName="Team A", startZone=1, reachedZone2=False, reachedZone3=False,
                startType="Abstoss", startPeriod=1, startMinute=10, endPeriod=1, endMinute=11, lastPlayer="Spieler",
                lastAction="PASS", lastZone=1, lastPressure=0.0, lastUnderPressure=False, hasShot=False,
                endsWithLoss=False, dangerousLoss=False, exitCategory=None)
    return {**base, **values}


def test_team_rates_only_our_zone1():
    """Nur unsere Ballbesitze ab Zone 1: Anzahl und Anteil Zone 2 und Zone 3. Gegner und Start in Zone 2 zählen nicht."""
    sequences = pd.DataFrame([
        sequence(reachedZone2=True, reachedZone3=True),
        sequence(sequenceIndex=2, reachedZone2=True),
        sequence(sequenceIndex=3),
        sequence(sequenceIndex=4, squadName="Team B", reachedZone2=True),
        sequence(sequenceIndex=5, startZone=2, reachedZone2=True),
    ])
    rates = team_rates(sequences, "Team A")
    assert (rates["n"], rates["zone2_n"], rates["zone3_n"]) == (3, 2, 1)
    assert rates["zone2"] == pytest.approx(2 / 3) and rates["zone3"] == pytest.approx(1 / 3)


def test_overview_sentence_shares_and_hint():
    """Der Satz nennt die Anzahl und beide Anteile, bei zu wenigen Ballbesitzen nur einen Hinweis."""
    rates = {"n": 703, "zone2_n": 412, "zone3_n": 177, "zone2": 412 / 703, "zone3": 177 / 703}
    assert overview_sentence(rates) == ("Von 703 Ballbesitzen ab Zone 1 kommen **59\u00a0%** in Zone 2 oder weiter "
                                        "und **25\u00a0%** bis Zone 3.")
    assert "zu wenige" in overview_sentence({**rates, "n": MIN_PASSES - 1})


def test_season_table_one_row_per_match():
    """Pro Spiel eine Zeile in der Reihenfolge der Daten, mit Resultat und Anteilen in Prozent."""
    sequences = pd.DataFrame([sequence(matchId=2, reachedZone2=True), sequence(matchId=1)])
    table = season_table(sequences, MATCHES, "Team A")
    assert table.Spiel.tolist() == [1, 2]
    assert table.zone2.tolist() == [0, 100]
    assert table.Ausgang.tolist() == ["Sieg", "Niederlage"]


def test_scene_list_types_and_order():
    """Gefährlicher Ballverlust (Minute am Ende) und Zone 1 bis Zone 3 (Minute am Start)."""
    sequences = pd.DataFrame([
        sequence(endsWithLoss=True, dangerousLoss=True, lastUnderPressure=True, lastZone=2, endMinute=30),
        sequence(sequenceIndex=2, reachedZone2=True, reachedZone3=True, hasShot=True, startMinute=20, lastZone=3),
        # Ballverlust unter Druck in Zone 1, nicht gefährlich: nur wenn diese Art gewählt ist
        sequence(sequenceIndex=4, endsWithLoss=True, lastUnderPressure=True, endMinute=40),
    ])
    scenes = scene_list(sequences, MATCHES, "Team A", [DANGER, ZONE3])
    assert scenes.Szene.tolist() == [ZONE3, DANGER]
    assert scenes.Minute.tolist() == [20, 30]
    assert scene_list(sequences, MATCHES, "Team A", [LOSS_ZONE1]).Minute.tolist() == [40]


def test_zone3_scenes_result_and_first_attempt():
    """Von Zone 1 bis Zone 3 ist als einzige Art vorgewählt: alle Ballbesitze ab Zone 1, die Zone 3 erreichen,
    mit Ergebnis Abschluss, Ballverlust oder Unterbruch und dem ersten Versuch (leer ohne Versuch)."""
    zone3 = dict(reachedZone2=True, reachedZone3=True, lastZone=3)
    sequences = pd.DataFrame([
        sequence(**zone3, hasShot=True, exitCategory="Langer Ball", startMinute=10),
        sequence(**zone3, sequenceIndex=2, endsWithLoss=True, exitCategory="Kurzer Pass", startMinute=20),
        sequence(**zone3, sequenceIndex=3, startMinute=30),
        # Start in Zone 2 und Zone 3 nicht erreicht: keine Szene
        sequence(**zone3, sequenceIndex=4, startZone=2, startMinute=40),
        sequence(sequenceIndex=5, startMinute=50),
    ])
    assert DEFAULT_SCENES == [ZONE3]
    scenes = scene_list(sequences, MATCHES, "Team A", DEFAULT_SCENES)
    assert scenes.Ergebnis.tolist() == ["Abschluss", "Ballverlust", "Unterbruch"]
    assert scenes["Erster Versuch"].tolist()[:2] == ["Langer Ball", "Kurzer Pass"]
    assert pd.isna(scenes["Erster Versuch"].iloc[2])


def test_scene_counted_once():
    """Ein Ballbesitz erscheint nur einmal, als erste passende Art: gefährlicher Ballverlust vor Zone 1, und
    Zone 1 bis Zone 3 vor gefährlichem Ballverlust."""
    sequences = pd.DataFrame([sequence(endsWithLoss=True, dangerousLoss=True, lastUnderPressure=True)])
    assert scene_list(sequences, MATCHES, "Team A", SCENE_TYPES).Szene.tolist() == [DANGER]
    sequences = pd.DataFrame([sequence(reachedZone2=True, reachedZone3=True, endsWithLoss=True, dangerousLoss=True,
                                       lastUnderPressure=True, lastZone=2)])
    assert scene_list(sequences, MATCHES, "Team A", SCENE_TYPES).Szene.tolist() == [ZONE3]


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


def test_pressure_time_sentence_and_table():
    """Erster Druck: ohne Start nach Ballgewinn, Satz mit Anzahl und Median, Tabelle mit Stufen und "Kein Druck"."""
    sequences = pd.DataFrame(
        [sequence(sequenceIndex=i, firstPressureSec=4.0) for i in range(10)]
        + [sequence(sequenceIndex=10 + i, firstPressureSec=12.0) for i in range(11)]
        + [sequence(sequenceIndex=30 + i, firstPressureSec=float("nan")) for i in range(9)]
        # Nach Ballgewinn und Gegner zählen nicht
        + [sequence(sequenceIndex=50, startType="Nach Ballgewinn", firstPressureSec=1.0),
           sequence(sequenceIndex=51, squadName="Team B", firstPressureSec=1.0)]
    )
    base = pressure_time_base(sequences, "Team A")
    assert pressure_time_sentence(base) == ("In **21 von 30** Ballbesitzen ab Zone 1, die nicht nach einem Ballgewinn "
                                            "beginnen, kommen wir unter Druck, im Median nach **12.0 Sekunden**.")
    assert pressure_time_table(base).n.tolist() == [10, 0, 11, 0, 9]

    # Zu wenige Ballbesitze: nur ein Hinweis
    assert "zu wenige" in pressure_time_sentence(base.head(MIN_PASSES - 1))


def test_season_sentence_best_and_worst_match():
    """Der Satz zum Saisonverlauf nennt das beste und das schlechteste Spiel, aber nur mit genug Ballbesitzen."""
    sequences = pd.DataFrame([sequence(matchId=m, sequenceIndex=i, reachedZone3=m == 1 and i % 2 == 0)
                              for m in (1, 2) for i in range(MIN_PASSES)])
    sentence = season_sentence(season_table(sequences, MATCHES, "Team A"))
    assert "gegen **Team B** bis Zone 3 (50\u00a0% von 30 Ballbesitzen ab Zone 1)" in sentence
    assert "am seltensten gegen **Team C** (0\u00a0% von 30)" in sentence

    # Zu wenige Ballbesitze pro Spiel: nur ein Hinweis
    assert "zu wenige" in season_sentence(season_table(sequences.head(5), MATCHES, "Team A"))


@pytest.mark.parametrize("angle, text", [(0, "vorwärts"), (40, "vorwärts links"), (90, "nach links"),
                                          (180, "rückwärts"), (270, "nach rechts"), (350, "vorwärts")])
def test_direction_text(angle, text):
    """Passwinkel in Worten statt Grad (für die Tooltips im Trainer-Bereich)."""
    assert direction_text(angle) == text


def test_percent_text_without_data():
    """Ohne Daten steht "keine Daten" statt "nan %"."""
    assert percent_text(float("nan")) == "keine Daten"
    assert percent_text(0.256) == "26 %"
