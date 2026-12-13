"""Kleine Hilfsfunktionen, die an mehreren Stellen gebraucht werden (Pipeline, Grafiken, Dashboard)."""

import pandas as pd


def opponent_name(data: pd.DataFrame, squad: str) -> str:
    """Name des Gegners, wenn es genau einen gibt (Einzelspiel), sonst "Gegner"."""
    others = set(data.squadName.dropna()) - {squad}
    return others.pop() if len(others) == 1 else "Gegner"


def minute(seconds: float) -> int:
    """Spielminute aus gameTimeInSec (Impect: 2. Halbzeit startet bei 10'000 s, Verlängerung bei 20'000 / 30'000 s)."""
    start = {0: 0, 1: 45, 2: 90, 3: 105}.get(int(seconds // 10_000), 0)
    return start + int(seconds % 10_000 // 60) + 1


def percent_text(value: float) -> str:
    """Anteil 0-1 als Text, z. B. 0.36 -> "36 %". Ohne Daten (NaN) "keine Daten" statt "nan %"."""
    if pd.isna(value):
        return "keine Daten"
    return f"{value * 100:.0f} %"


# Richtungen in Worten, im Gegenuhrzeigersinn ab 0 Grad (vorwärts), je 45 Grad
DIRECTION_NAMES = ["vorwärts", "vorwärts links", "nach links", "rückwärts links",
                   "rückwärts", "rückwärts rechts", "nach rechts", "vorwärts rechts"]


def direction_text(angle: float) -> str:
    """Passwinkel von Impect (0 = vorwärts, 90 = links) in Worten, z. B. 30 -> "vorwärts links"."""
    return DIRECTION_NAMES[int((angle % 360 + 22.5) // 45) % 8]
