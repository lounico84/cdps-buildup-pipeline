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
