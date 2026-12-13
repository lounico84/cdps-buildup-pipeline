"""Tests für die Ballbesitze: Wie weit kommt ein Ballbesitz ab Zone 1?"""

from conftest import make_events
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
