"""Tests für die Merkmale pro Event: Zone, Passrichtung, Passlänge und Ausgang des Passes."""

import pytest

from conftest import make_events
from src.config import LONG_PASS_MIN, PRESSURE_THRESHOLD, SHORT_PASS_MAX, SIDE_EDGE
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


@pytest.mark.parametrize("distance, category", [
    (SHORT_PASS_MAX - 5, "Hoher Ball"), (LONG_PASS_MIN - 5, "Hoher Ball"), (LONG_PASS_MIN + 5, "Langer Ball"),
])
def test_high_pass_only_below_long_pass_min(distance, category):
    """Ein gechippter Ball ist unter LONG_PASS_MIN ein hoher Ball, erst ab LONG_PASS_MIN ein langer Ball."""
    events = prepare_events(make_events({"action": "CHIPPED_PASS", "passDistance": distance}))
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
        # 6. Impect NEUTRAL: Ball umkämpft, danach hat ihn ein Mitspieler
        {"result": "NEUTRAL"},
        {"actionType": "RECEPTION", "result": None},
    ))
    outcomes = events[events.actionType == "PASS"].passOutcome.tolist()
    assert outcomes == ["angekommen", "angekommen unter Druck", "beim Gegner", "ins Aus / Abseits",
                        "geblockt / umkämpft", "geblockt / umkämpft"]


def test_arrived_is_pass_success():
    """Angekommen (mit oder ohne Druck) gilt genau dann, wenn Impect SUCCESS meldet, auch bei NEUTRAL mit Mitspieler."""
    events = prepare_events(make_events(
        {"result": "SUCCESS"}, {"actionType": "RECEPTION", "result": None},
        {"result": "NEUTRAL"}, {"actionType": "RECEPTION", "result": None},
        {"result": "FAIL", "passReceiverType": "OPPONENT"},
    ))
    passes = events[events.actionType == "PASS"]
    arrived = passes.passOutcome.isin(["angekommen", "angekommen unter Druck"])
    assert arrived.tolist() == passes.passSuccess.astype(bool).tolist() == [True, False, False]


@pytest.mark.parametrize("y, in_possession, side", [
    (SIDE_EDGE + 1, True, "links"), (0.0, True, "Mitte"), (-SIDE_EDGE - 1, True, "rechts"),
    # Team ohne Ball: Impect spiegelt die Koordinaten, die Seite gilt aus Sicht des Teams mit Ball
    (SIDE_EDGE + 1, False, "rechts"),
])
def test_side_from_y(y, in_possession, side):
    """Seite aus der y-Koordinate mit der Grenze aus config.py, immer aus Sicht des Teams mit Ball."""
    squad = {} if in_possession else {"squadId": 2, "squadName": "Team B"}
    events = prepare_events(make_events({"startAdjCoordinatesY": y, **squad}))
    assert events.startSide.iloc[0] == side
