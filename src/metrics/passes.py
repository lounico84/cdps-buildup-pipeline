"""Erfolg von Pässen: Erfolgsquote mit Unsicherheitsbereich (Wilson) pro Stufe, z. B. nach Druck oder Länge,
und ob der nächste Pass des Empfängers ankommt."""

import numpy as np
import pandas as pd

# z-Wert für ein 95 %-Konfidenzintervall
Z = 1.96


def wilson_interval(successes: int, n: int, z: float = Z) -> tuple[float, float]:
    """95 %-Konfidenzintervall für eine Erfolgsquote (Wilson-Methode, auch bei kleinen n stabil)."""
    if n == 0:
        return np.nan, np.nan
    p = successes / n
    center = (p + z**2 / (2 * n)) / (1 + z**2 / n)
    half = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / (1 + z**2 / n)
    return center - half, center + half


def might_be_chance(successes1: int, n1: int, successes2: int, n2: int) -> bool:
    """Kann der Unterschied zwischen zwei Quoten Zufall sein?

    95 %-Intervall der Differenz nach Newcombe, gebaut aus den zwei Wilson-Intervallen. Enthält es 0, ja.
    """
    p1, p2 = successes1 / n1, successes2 / n2
    low1, high1 = wilson_interval(successes1, n1)
    low2, high2 = wilson_interval(successes2, n2)
    # Untere und obere Grenze der Differenz p1 - p2
    low = p1 - p2 - np.sqrt((p1 - low1) ** 2 + (high2 - p2) ** 2)
    high = p1 - p2 + np.sqrt((high1 - p1) ** 2 + (p2 - low2) ** 2)
    return bool(low <= 0 <= high)


# ---------- Erfolg nach Druck und Länge ----------

# Stufen für Druck und Passlänge (PRESSURE_BINS, LENGTH_BINS) stehen in config.py


def success_by(passes: pd.DataFrame, column: str, bins: list[float], labels: list[str],
               success: str = "passSuccess") -> pd.DataFrame:
    """Erfolgsquote mit 95 %-Intervall pro Stufe einer Zahl (z. B. Druck oder Passlänge).

    column: Spalte, die in Stufen eingeteilt wird. success: Spalte mit True/False (fehlende Werte zählen nicht).
    """
    data = passes[passes[column].notna() & passes[success].notna()]
    groups = pd.cut(data[column], bins=bins, labels=labels, right=False)

    rows = []
    for label in labels:
        part = data[groups == label]
        n, successes = len(part), int(part[success].astype(bool).sum())
        low, high = wilson_interval(successes, n)
        rows.append({"Stufe": label, "Pässe": n,
                     "Erfolg (%)": round(successes / n * 100, 1) if n else np.nan,
                     "von (%)": round(low * 100, 1) if n else np.nan,
                     "bis (%)": round(high * 100, 1) if n else np.nan})
    return pd.DataFrame(rows)


def add_receiver_next_pass(events: pd.DataFrame) -> pd.DataFrame:
    """Für jeden angekommenen Pass: Kommt der nächste Pass des Empfängers an?

    Empfänger = Spieler der Ballannahme (RECEPTION) direkt nach dem Pass.
    Gezählt wird nur, wenn der Empfänger im selben Ballbesitz selbst den nächsten Pass des Teams spielt.
    Verliert er den Ball vorher (Dribbling, Zweikampf) oder schiesst, bleibt der Wert leer.
    """
    events = events.copy()

    # Empfänger: Spieler des nächsten Events (nur wenn es die Annahme ist, siehe receptionPressure)
    receiver = events.groupby("matchId").playerName.shift(-1).where(events.receptionPressure.notna())

    # Nächster Pass im selben Ballbesitz: Pässe pro Spiel und Ballbesitz um eins verschieben
    passes = events[events.actionType == "PASS"]
    following = passes.groupby(["matchId", "sequenceIndex"])[["playerName", "passSuccess"]].shift(-1)

    # Nur wenn der nächste Pass vom Empfänger kommt
    same_player = following.playerName == receiver.loc[passes.index]
    events["receiverNextPassSuccess"] = following.passSuccess.where(same_player)
    return events
