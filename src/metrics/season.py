"""Kennzahlen für den Trainer: wir gegenüber den Gegnern, Verlauf über die Saison, Starttyp und Gegnerdruck."""

import numpy as np
import pandas as pd

from src.config import START_TYPE_ORDER
from src.metrics.scenes import match_labels, pressured_losses

# Namen der zwei Seiten im Vergleich
US, THEM = "wir", "Gegner"


def team_rates(sequences: pd.DataFrame, squad: str) -> dict[str, dict]:
    """Pro Seite (wir / Gegner): Ballbesitze ab Zone 1, Anteil Zone 2 und 3, Ballverluste in Zone 1 unter Druck.

    Anteile sind 0-1 (NaN ohne Ballbesitze), Ballverluste als Anzahl und pro Spiel.
    """
    rates = {}
    for side, data in [(US, sequences[sequences.squadName == squad]), (THEM, sequences[sequences.squadName != squad])]:
        zone1 = data[data.startZone == 1]
        games = max(data.matchId.nunique(), 1)
        losses = int(pressured_losses(data).sum())
        rates[side] = {
            "n": len(zone1),
            "zone2": zone1.reachedZone2.mean() if len(zone1) else np.nan,
            "zone3": zone1.reachedZone3.mean() if len(zone1) else np.nan,
            "losses": losses,
            "games": games,
            "losses_per_game": losses / games,
        }
    return rates


def season_table(sequences: pd.DataFrame, matches: pd.DataFrame, squad: str) -> pd.DataFrame:
    """Eine Zeile pro Spiel (nach Datum): Gegner, Resultat, Ballbesitze ab Zone 1, Anteil Zone 2 und Zone 3 in %."""
    zone1 = sequences[(sequences.squadName == squad) & (sequences.startZone == 1)]
    per_match = zone1.groupby("matchId").agg(n=("sequenceIndex", "size"), zone2=("reachedZone2", "mean"),
                                             zone3=("reachedZone3", "mean"))
    # Gleicher Indexname wie in der Spielliste, sonst geht "Spiel" verloren, wenn nicht alle Spiele Daten haben
    per_match = per_match.rename_axis("Spiel")
    table = matches.set_index("Spiel").join(per_match, how="inner").sort_values("Datum").reset_index()
    table[["zone2", "zone3"]] = table[["zone2", "zone3"]].astype(float) * 100
    table["Label"] = table.Spiel.map(match_labels(matches))
    return table


def start_type_table(sequences: pd.DataFrame, squad: str) -> pd.DataFrame:
    """Pro Starttyp und Seite (wir / Gegner): Ballbesitze ab Zone 1 und Anteil Zone 2 / Zone 3 in %."""
    zone1 = sequences[sequences.startZone == 1]
    zone1 = zone1.assign(Seite=np.where(zone1.squadName == squad, US, THEM))
    table = zone1.groupby(["startType", "Seite"]).agg(n=("sequenceIndex", "size"), zone2=("reachedZone2", "mean"),
                                                     zone3=("reachedZone3", "mean")).reset_index()
    table[["zone2", "zone3"]] = table[["zone2", "zone3"]].astype(float) * 100
    # Feste Reihenfolge der Starttypen
    table["startType"] = pd.Categorical(table.startType, START_TYPE_ORDER)
    return table.sort_values(["startType", "Seite"])


def pressure_by_match(events: pd.DataFrame, matches: pd.DataFrame, squad: str) -> pd.DataFrame:
    """Pro Spiel: Wo setzt uns der Gegner unter Druck? Anzahl Aktionen unter Druck, Median in Metern vom
    eigenen Tor und Anteil in Zone 1 (%)."""
    pressured = events[(events.squadName == squad) & events.underPressure & events.metresFromOwnGoal.notna()]
    per_match = pressured.groupby("matchId").agg(
        n=("metresFromOwnGoal", "size"),
        median=("metresFromOwnGoal", "median"),
        zone1=("startZone", lambda z: (z == 1).mean() * 100),
    ).rename_axis("Spiel")
    table = matches.set_index("Spiel").join(per_match, how="inner").sort_values("Datum").reset_index()
    table["Label"] = table.Spiel.map(match_labels(matches))
    return table
