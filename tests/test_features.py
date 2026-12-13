"""Tests für die Merkmale pro Event: Zone, Passrichtung, Passlänge und Ausgang des Passes."""

import pytest

from conftest import make_events
from src.config import LONG_PASS_MIN, PRESSURE_THRESHOLD, SHORT_PASS_MAX
from src.preprocessing.prepare import prepare_events


@pytest.mark.parametrize("position, zone", [
    ("OWN_BOX", 1), ("FIRST_THIRD", 1), ("MIDDLE_THIRD", 2), ("FINAL_THIRD", 3), ("OPPONENT_BOX", 3),
])
def test_zone_from_start_pitch_position(position, zone):
    """Impect-Spielfeldbereiche werden den Zonen 1, 2 und 3 zugeordnet."""
    events = prepare_events(make_events({"startPitchPosition": position}))
    assert events.startZone.iloc[0] == zone


@pytest.mark.parametrize("angle, direction", [
    (0, "vorwärts"), (350, "vorwärts"), (180, "rückwärts"), (90, "seitlich"), (270, "seitlich"),
])
def test_pass_direction_from_angle(angle, direction):
    """0 und 350 Grad sind vorwärts, 180 rückwärts, 90 (links) und 270 (rechts) seitlich."""
    events = prepare_events(make_events({"passAngle": angle}))
    assert events.passDirection.iloc[0] == direction


@pytest.mark.parametrize("distance, category", [
    (SHORT_PASS_MAX - 5, "Kurzer Pass"),
    ((SHORT_PASS_MAX + LONG_PASS_MIN) / 2, "Mittlerer Pass"),
    (LONG_PASS_MIN + 5, "Langer Ball"),
])
def test_pass_length_category(distance, category):
    """Passlänge ergibt kurzen Pass, mittleren Pass oder langen Ball (Grenzen aus config.py)."""
    events = prepare_events(make_events({"passDistance": distance}))
    assert events.actionCategory.iloc[0] == category


def test_pass_outcome():
    """Ausgang aus Ergebnis, Empfänger und nächstem Event: Annahme mit und ohne Druck, Gegner, Aus, Block."""
    events = prepare_events(make_events(
        # 1. Pass kommt an, Annahme ohne Druck
        {"result": "SUCCESS"},
        {"actionType": "RECEPTION", "result": None, "pressure": PRESSURE_THRESHOLD - 10},
        # 2. Pass kommt an, Annahme unter Druck
        {"result": "SUCCESS"},
        {"actionType": "RECEPTION", "result": None, "pressure": PRESSURE_THRESHOLD + 10},
        # 3. Pass geht zum Gegner
        {"result": "FAIL", "passReceiverType": "OPPONENT"},
        {"actionType": "INTERCEPTION", "result": None, "squadId": 2, "squadName": "Team B"},
        # 4. Pass geht ins Aus
        {"result": "FAIL", "passReceiverType": None},
        {"actionType": "OUT", "result": None},
        # 5. Pass wird geblockt
        {"result": "FAIL", "passReceiverType": None},
        {"actionType": "BLOCK", "result": None, "squadId": 2, "squadName": "Team B"},
    ))
    outcomes = events[events.actionType == "PASS"].passOutcome.tolist()
    assert outcomes == ["angekommen", "angekommen unter Druck", "beim Gegner", "ins Aus / Abseits", "geblockt / umkämpft"]
