import numpy as np
import pandas as pd

from src.config import LONG_PASS_ACTIONS, LONG_PASS_MIN, SHORT_PASS_MAX, SIDES


def add_action_features(events: pd.DataFrame) -> pd.DataFrame:
    """Aktionstyp (kurz / mittel / lang / Dribbling) und Seite für jedes Event ergänzen."""
    events = events.copy()

    # Welche Art von Pass oder Dribbling?
    is_pass = events.actionType == "PASS"
    is_long = is_pass & (events.action.isin(LONG_PASS_ACTIONS) | (events.passDistance >= LONG_PASS_MIN))
    is_short = is_pass & ~is_long & (events.passDistance < SHORT_PASS_MAX)
    is_medium = is_pass & ~is_long & ~is_short
    is_dribble = events.actionType == "DRIBBLE"

    # Bedingungen der Reihe nach prüfen, alles andere bleibt leer
    events["actionCategory"] = np.select(
        [is_long, is_short, is_medium, is_dribble],
        ["Langer Ball", "Kurzer Pass", "Mittlerer Pass", "Dribbling"],
        default=None,
    )

    # Seite am Start und am Ende der Aktion
    events["startSide"] = events.startLane.map(SIDES)
    events["endSide"] = events.endLane.map(SIDES)

    return events
