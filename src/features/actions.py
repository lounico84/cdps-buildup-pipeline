import numpy as np
import pandas as pd

from src.config import LONG_PASS_ACTIONS, LONG_PASS_MIN, SET_PIECE_PASSES, SHORT_PASS_MAX, SIDE_EDGE


def side_of(y: pd.Series, in_possession: pd.Series) -> pd.Series:
    """Seite links / Mitte / rechts aus der y-Koordinate, immer aus Sicht des Teams mit Ball.

    Impect spiegelt die Koordinaten für das Team ohne Ball, deshalb wird y dort umgedreht.
    """
    y = y.where(in_possession, -y)
    sides = np.select([y > SIDE_EDGE, y < -SIDE_EDGE, y.notna()], ["links", "rechts", "Mitte"], default=None)
    return pd.Series(sides, index=y.index)


def add_action_features(events: pd.DataFrame) -> pd.DataFrame:
    """Aktionstyp (kurz / mittel / lang / Dribbling) und Seite für jedes Event ergänzen."""
    events = events.copy()

    # Welche Art von Pass oder Dribbling? Abstoss, Freistoss und Einwurf zählen wie ein Pass
    is_pass = events.actionType.isin(["PASS", *SET_PIECE_PASSES])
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

    # Seite am Start und am Ende der Aktion (Grenze aus config.SIDE_EDGE)
    events["startSide"] = side_of(events.startAdjCoordinatesY, events.inPossession)
    events["endSide"] = side_of(events.endAdjCoordinatesY, events.inPossession)

    return events
