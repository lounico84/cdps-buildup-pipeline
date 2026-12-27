"""Tests für die Ballbesitze: Wie weit kommt ein Ballbesitz ab Zone 1?"""

import pandas as pd
import pytest

from conftest import make_events
from src.config import LONG_PASS_MIN, PRESSURE_THRESHOLD
from src.events.sequences import build_sequences
from src.preprocessing.prepare import prepare_events


def test_sequence_from_zone1_to_zone3():
    """Ein Ballbesitz, der in Zone 1 startet und mit Pässen in Zone 3 ankommt, erreicht Zone 2 und Zone 3."""
    events = prepare_events(make_events(
        # Pass von Zone 1 in Zone 2
        {"startPitchPosition": "FIRST_THIRD", "endPitchPosition": "MIDDLE_THIRD"},
        # Pass von Zone 2 in Zone 3
        {"startPitchPosition": "MIDDLE_THIRD", "endPitchPosition": "FINAL_THIRD"},
    ))
    sequence = build_sequences(events).iloc[0]
    assert sequence.startZone == 1
    assert sequence.reachedZone2 and sequence.reachedZone3


def test_sequence_staying_in_zone1():
    """Ein Ballbesitz, der Zone 1 nicht verlässt, erreicht weder Zone 2 noch Zone 3."""
    events = prepare_events(make_events({}, {}))
    sequence = build_sequences(events).iloc[0]
    assert not sequence.reachedZone2 and not sequence.reachedZone3


def test_goal_kick_counts_as_exit_attempt():
    """Ein langer Abstoss aus Zone 1 direkt in Zone 3 zählt als Langer Ball und als erster Versuch aus Zone 1."""
    events = prepare_events(make_events(
        {"actionType": "GOAL_KICK", "action": "GOAL_KICK", "passDistance": LONG_PASS_MIN + 20,
         "startPitchPosition": "OWN_BOX", "endPitchPosition": "FINAL_THIRD"},
    ))
    assert events.actionCategory.iloc[0] == "Langer Ball"
    sequence = build_sequences(events).iloc[0]
    assert sequence.exitCategory == "Langer Ball"
    assert sequence.exitDirectToZone3


def test_first_pressure_seconds():
    """Sekunden vom Start des Ballbesitzes bis zur ersten eigenen Aktion unter Druck, leer ohne Druck."""
    # Aktionen alle 10 Sekunden: erst ohne Druck, dann zweimal unter Druck. Der erste Druck zählt
    events = prepare_events(make_events({}, {"pressure": PRESSURE_THRESHOLD}, {"pressure": 100.0}))
    assert build_sequences(events).iloc[0].firstPressureSec == 10

    # Ohne Druck bleibt der Wert leer
    events = prepare_events(make_events({}, {}))
    assert pd.isna(build_sequences(events).iloc[0].firstPressureSec)


@pytest.mark.parametrize("first_action, start_type", [
    ("GOAL_KICK", "Abstoss"), ("THROW_IN", "Einwurf"), ("CORNER", "Freistoss / Ecke"),
    ("INTERCEPTION", "Nach Ballgewinn"), ("DRIBBLE", "Aus dem Spiel"),
])
def test_start_type(first_action, start_type):
    """Der Starttyp kommt aus der ersten eigenen Aktion des Ballbesitzes (Zuordnung in config.py)."""
    events = prepare_events(make_events({"actionType": first_action}, {}))
    assert build_sequences(events).iloc[0].startType == start_type


TEAM_B = {"squadId": 2, "squadName": "Team B", "attackingSquadId": 2, "attackingSquadName": "Team B"}


@pytest.mark.parametrize("event_before, start_type", [
    # Unser Torhüter fängt den Ball, der Fang gehört noch zum Ballbesitz von Team B
    ({"actionType": "GK_CATCH", "attackingSquadId": 2, "attackingSquadName": "Team B"}, "Torhüter (aus der Hand)"),
    # Fehlpass von Team B
    ({"result": "FAIL", **TEAM_B}, "Nach Ballgewinn"),
    # Eigener Ballbesitz davor (Impect beginnt einen neuen Ballbesitz)
    ({}, "Aus dem Spiel"),
])
def test_start_type_from_event_before(event_before, start_type):
    """Ist die erste eigene Aktion kein Standard und kein Ballgewinn, zählt das Event direkt davor."""
    events = prepare_events(make_events(event_before, {"sequenceIndex": 2, "actionType": "DRIBBLE"}))
    sequences = build_sequences(events)
    second = sequences[sequences.sequenceIndex == 2].iloc[0]
    assert second.startType == start_type


def test_dangerous_ball_loss():
    """Gefährlich ist ein Ballverlust, wenn der Gegner danach bis Zone 3 kommt oder abschliesst."""
    events = prepare_events(make_events(
        # Team A verliert den Ball zweimal
        {}, {"result": "FAIL"},
        # Team B kommt beim ersten Mal nur bis Zone 2 (eigenes Drittel bis Mittelfeld)
        {"sequenceIndex": 2, "endPitchPosition": "MIDDLE_THIRD", "endAdjCoordinatesX": 0.0, **TEAM_B},
        {"sequenceIndex": 3}, {"sequenceIndex": 3, "result": "FAIL"},
        # Beim zweiten Mal schliesst Team B ab
        {"sequenceIndex": 4, "actionType": "SHOT", "result": "FAIL", **TEAM_B},
    ))
    team_a = build_sequences(events).query("squadName == 'Team A'")
    assert team_a.endsWithLoss.tolist() == [True, True]
    assert team_a.dangerousLoss.tolist() == [False, True]


def test_scene_columns_and_ball_loss():
    """Ende des Ballbesitzes: letzter Spieler, Zone, Druck, Minute und Ballverlust (Gegner hat danach den Ball)."""
    team_b = {"squadId": 2, "squadName": "Team B", "attackingSquadId": 2, "attackingSquadName": "Team B"}
    events = prepare_events(make_events(
        # Team A in der 2. Halbzeit (Impect: ab 10'000 s): Fehlpass unter Druck in Zone 1, danach "Aus"
        {"periodId": 2, "gameTimeInSec": 10_000.0},
        {"periodId": 2, "gameTimeInSec": 10_130.0, "playerName": "Verteidiger", "result": "FAIL",
         "passReceiverType": None, "pressure": PRESSURE_THRESHOLD + 10},
        {"periodId": 2, "gameTimeInSec": 10_131.0, "actionType": "OUT", "result": None, "playerName": "Verteidiger"},
        # Team B hat danach den Ball
        {"periodId": 2, "gameTimeInSec": 10_140.0, "sequenceIndex": 2, **team_b},
    ))
    first = build_sequences(events).iloc[0]
    assert (first.startPeriod, first.startMinute, first.endMinute) == (2, 46, 48)
    assert (first.lastPlayer, first.lastAction, first.lastZone) == ("Verteidiger", "PASS", 1)
    assert first.lastUnderPressure and first.endsWithLoss


def test_no_ball_loss_after_shot():
    """Ein Ballbesitz mit Abschluss endet nicht mit Ballverlust, auch wenn danach der Gegner den Ball hat."""
    team_b = {"squadId": 2, "squadName": "Team B", "attackingSquadId": 2, "attackingSquadName": "Team B"}
    events = prepare_events(make_events(
        {}, {"actionType": "SHOT", "result": "FAIL"}, {"sequenceIndex": 2, **team_b},
    ))
    assert not build_sequences(events).iloc[0].endsWithLoss
