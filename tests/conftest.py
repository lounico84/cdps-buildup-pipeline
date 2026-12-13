"""Gemeinsame Hilfen für die Tests: Projektordner im Suchpfad und kleine, von Hand gebaute Events."""

import sys
from pathlib import Path

import pandas as pd

# Projektordner zum Suchpfad hinzufügen, damit "from src..." auch mit dem Befehl "pytest" funktioniert
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.features.actions import add_action_features  # noqa: E402
from src.features.passes import add_pass_features  # noqa: E402
from src.features.zones import add_zone_features  # noqa: E402
from src.preprocessing.clean import clean_events  # noqa: E402

# Standardwerte für ein Event: Team A hat den Ball, Pass in Zone 1 ohne Druck
DEFAULTS = {
    "matchId": 1,
    "periodId": 1,
    "sequenceIndex": 1,
    "squadId": 1,
    "squadName": "Team A",
    "attackingSquadId": 1,
    "attackingSquadName": "Team A",
    "playerName": "Spieler",
    "phase": "IN_POSSESSION",
    "actionType": "PASS",
    "action": "LOW_PASS",
    "result": "SUCCESS",
    "startAdjCoordinatesX": -40.0,
    "startAdjCoordinatesY": 0.0,
    "startPitchPosition": "FIRST_THIRD",
    "endAdjCoordinatesX": -30.0,
    "endAdjCoordinatesY": 0.0,
    "endPitchPosition": "FIRST_THIRD",
    "passDistance": 10.0,
    "passAngle": 0.0,
    "passReceiverType": "TEAMMATE",
    "pressure": 0.0,
}


def make_events(*rows: dict) -> pd.DataFrame:
    """Events aus wenigen Angaben bauen: fehlende Werte kommen aus DEFAULTS, Reihenfolge = Reihenfolge der Zeilen."""
    events = [{**DEFAULTS, "eventNumber": i + 1, "gameTimeInSec": 10.0 * i, **row} for i, row in enumerate(rows)]
    return pd.DataFrame(events)


def prepare(raw: pd.DataFrame) -> pd.DataFrame:
    """Gleiche Aufbereitung wie in der Pipeline: bereinigen, Zonen, Aktionen, Pässe."""
    return add_pass_features(add_action_features(add_zone_features(clean_events(raw))))
