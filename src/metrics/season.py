"""Kennzahlen für den Trainer: unser Weg von Zone 1 nach vorne, Verlauf über die Saison, Starttyp und Gegnerdruck."""

import numpy as np
import pandas as pd

from src.config import PRESSURE_TIME_BINS, PRESSURE_TIME_LABELS, START_TYPE_ORDER
from src.metrics.buildup import after_regain
from src.metrics.scenes import match_labels

# Namen der zwei Seiten in der Tabelle zum Starttyp
US, THEM = "wir", "Gegner"


def team_rates(sequences: pd.DataFrame, squad: str) -> dict:
    """Unsere Ballbesitze ab Zone 1: Anzahl, wie viele Zone 2 und Zone 3 erreichen, und Anteile 0-1 (NaN ohne Daten)."""
    zone1 = sequences[(sequences.squadName == squad) & (sequences.startZone == 1)]
    n, zone2, zone3 = len(zone1), int(zone1.reachedZone2.sum()), int(zone1.reachedZone3.sum())
    return {
        "n": n,
        "zone2_n": zone2,
        "zone3_n": zone3,
        "zone2": zone2 / n if n else np.nan,
        "zone3": zone3 / n if n else np.nan,
    }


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
    """Pro Spiel: Wo setzt uns der Gegner unter Druck? Anzahl Aktionen unter Druck und Median in Metern vom eigenen Tor."""
    pressured = events[(events.squadName == squad) & events.underPressure & events.metresFromOwnGoal.notna()]
    per_match = pressured.groupby("matchId").agg(
        n=("metresFromOwnGoal", "size"),
        median=("metresFromOwnGoal", "median"),
    ).rename_axis("Spiel")
    table = matches.set_index("Spiel").join(per_match, how="inner").sort_values("Datum").reset_index()
    # Ohne Resultat, damit die Beschriftung in der schmalen Grafik nicht abgeschnitten wird
    table["Label"] = table.Spiel.map(match_labels(matches, with_result=False))
    return table


def pressure_time_base(sequences: pd.DataFrame, squad: str) -> pd.DataFrame:
    """Grundlage für den ersten Druck: unsere Ballbesitze ab Zone 1, ohne Start nach Ballgewinn.

    Nach einem Ballgewinn zählt schon die Balleroberung als Druck, darum fallen diese Ballbesitze weg.
    """
    return sequences[(sequences.squadName == squad) & (sequences.startZone == 1) & ~after_regain(sequences)]


def pressure_time_table(base: pd.DataFrame) -> pd.DataFrame:
    """Wann kommt der erste Druck? Anzahl und Anteil (%) pro Stufe in Sekunden, "Kein Druck" zuletzt.

    Erwartet pressure_time_base().
    """
    stages = pd.cut(base.firstPressureSec, bins=PRESSURE_TIME_BINS, labels=PRESSURE_TIME_LABELS, right=False)
    counts = stages.value_counts(sort=False).reindex(PRESSURE_TIME_LABELS).tolist() + [int(base.firstPressureSec.isna().sum())]
    table = pd.DataFrame({"Stufe": PRESSURE_TIME_LABELS + ["Kein Druck"], "n": counts})
    table["Anteil (%)"] = table.n / max(len(base), 1) * 100
    return table
