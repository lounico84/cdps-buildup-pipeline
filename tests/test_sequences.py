"""Tests für die Ballbesitze: Wie weit kommt ein Ballbesitz ab Zone 1?"""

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


@pytest.mark.parametrize("first_action, start_type", [
    ("GOAL_KICK", "Abstoss"), ("THROW_IN", "Einwurf"), ("CORNER", "Freistoss / Ecke"),
    ("INTERCEPTION", "Nach Ballgewinn"), ("DRIBBLE", "Aus dem Spiel"),
])
def test_start_type(first_action, start_type):
    """Der Starttyp kommt aus der ersten eigenen Aktion des Ballbesitzes (Zuordnung in config.py)."""
    events = prepare_events(make_events({"actionType": first_action}, {}))
    assert build_sequences(events).iloc[0].startType == start_type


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
