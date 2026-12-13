import numpy as np
import pandas as pd

from src.config import PRESSURE_THRESHOLD

# Passwinkel von Impect: 0 Grad = nach vorne, 90 = nach links, 180 = zurück, 270 = nach rechts.
# Ein Pass gilt als vorwärts bzw. rückwärts, wenn er höchstens so viele Grad von der Richtung abweicht
FORWARD_MAX_DEG = 45

# Ein Pass geht zur Mitte bzw. nach aussen, wenn sich der Abstand zur Mittelachse um mindestens so viele Meter ändert
CENTER_TOLERANCE_M = 2


def add_pass_features(events: pd.DataFrame) -> pd.DataFrame:
    """Passrichtung (vorwärts / seitlich / rückwärts) und ob ein Pass zur Mitte oder nach aussen geht."""
    events = events.copy()
    is_pass = (events.actionType == "PASS") & events.passAngle.notna()
    angle = events.passAngle

    # Richtung aus dem Winkel: vorwärts um 0 Grad, rückwärts um 180 Grad, dazwischen seitlich
    forward = (angle <= FORWARD_MAX_DEG) | (angle >= 360 - FORWARD_MAX_DEG)
    backward = (angle >= 180 - FORWARD_MAX_DEG) & (angle <= 180 + FORWARD_MAX_DEG)
    events["passDirection"] = np.select(
        [is_pass & forward, is_pass & backward, is_pass],
        ["vorwärts", "rückwärts", "seitlich"],
        default=None,
    )

    # Zur Mitte oder nach aussen: Abstand zur Mittelachse (y = 0) vorher und nachher
    change = events.endAdjCoordinatesY.abs() - events.startAdjCoordinatesY.abs()
    has_end = is_pass & events.endAdjCoordinatesY.notna()
    events["passTowardCenter"] = np.select(
        [has_end & (change <= -CENTER_TOLERANCE_M), has_end & (change >= CENTER_TOLERANCE_M), has_end],
        ["zur Mitte", "nach aussen", "gleiche Breite"],
        default=None,
    )

    # Erfolgreich = beim Mitspieler angekommen (Impect: result SUCCESS)
    events["passSuccess"] = (events.result == "SUCCESS").where(is_pass)

    # Was passiert danach? Ausgang des Passes und Druck bei der Ballannahme
    events = add_pass_outcome(events, is_pass)
    return events


# Reihenfolge der Ausgänge (von gut nach schlecht), z. B. für Legenden
OUTCOMES = ["angekommen", "angekommen unter Druck", "geblockt / umkämpft", "ins Aus / Abseits", "beim Gegner", "unklar"]


def add_pass_outcome(events: pd.DataFrame, is_pass: pd.Series) -> pd.DataFrame:
    """Ausgang jedes Passes aus dem Ergebnis, dem Empfänger und dem nächsten Event im Spiel.

    - angekommen: beim Mitspieler, Annahme mit Druck unter der Schwelle (config.PRESSURE_THRESHOLD)
    - angekommen unter Druck: beim Mitspieler, Annahme unter Druck (oder Impect "NEUTRAL" mit Mitspieler)
    - beim Gegner: Gegner fängt ab oder sichert den Ball, auch wenn der Torhüter fängt
    - ins Aus / Abseits: nächstes Event ist "Aus" oder "Abseits"
    - geblockt / umkämpft: nächstes Event ist Block, Zweikampf, Foul oder Torhüter-Parade
    - unklar: alles andere (z. B. kein Videobild)
    """
    # Nächstes Event im selben Spiel (Events sind nach Spiel und Reihenfolge sortiert)
    following = events.groupby("matchId")[["actionType", "pressure"]].shift(-1)
    next_type = following.actionType

    # Druck bei der Ballannahme: nächstes Event ist die Annahme durch den Mitspieler
    received = is_pass & (events.result == "SUCCESS") & (next_type == "RECEPTION")
    events["receptionPressure"] = following.pressure.where(received)

    # Ausgang Schritt für Schritt bestimmen (die erste zutreffende Bedingung gilt)
    success = events.result == "SUCCESS"
    events["passOutcome"] = np.select(
        [
            is_pass & success & (events.receptionPressure >= PRESSURE_THRESHOLD),
            is_pass & success,
            is_pass & (events.result == "NEUTRAL") & (events.passReceiverType == "TEAMMATE"),
            is_pass & ((events.passReceiverType == "OPPONENT") | (next_type == "GK_CATCH")),
            is_pass & next_type.isin(["OUT", "OFFSIDE"]),
            is_pass & next_type.isin(["BLOCK", "GROUND_DUEL", "FOUL", "GK_SAVE"]),
            is_pass,
        ],
        ["angekommen unter Druck", "angekommen", "angekommen unter Druck", "beim Gegner",
         "ins Aus / Abseits", "geblockt / umkämpft", "unklar"],
        default=None,
    )
    return events
