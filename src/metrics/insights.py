"""Automatische Aussagen pro Dashboard-Seite: ein Satz, der die Frage einer Seite beantwortet.

Bei zu wenigen Daten gibt es statt einer Aussage einen Hinweis.
"""

import pandas as pd

from src.config import (
    HIGH_PRESS_METRES, LENGTH_BINS, LENGTH_LABELS, LONG_PASS_MIN, MIN_MATCHES, MIN_PASSES, PRESSURE_THRESHOLD,
)
from src.metrics.buildup import PHASE_LABELS
from src.metrics.passes import success_by

# Unter so vielen Ballbesitzen oder Pässen wird keine Aussage gemacht
MIN_COUNT = MIN_PASSES


def share(value: float) -> str:
    """Anteil 0-1 als Text, z. B. 0.36 -> "36 %" (geschütztes Leerzeichen, damit nicht umbricht)."""
    if pd.isna(value):
        return "keine Daten"
    return f"{value * 100:.0f}\u00a0%"


# Seite mit Artikel für die Sätze ("über die Mitte", "über links")
SIDE_WORDS = {"links": "links", "rechts": "rechts", "Mitte": "die Mitte"}


def percent(series: pd.Series) -> float:
    """Anteil True in Prozent (fehlende Werte zählen nicht)."""
    return float(series.dropna().astype(float).mean() * 100)


# ---------- Spielaufbau ----------

def phase_sentence(sequences: pd.DataFrame, squad: str) -> str:
    """Satz: Offensiv (eigener Aufbau) gegenüber Transition (nach Ballgewinn), Anteil bis Zone 3."""
    zone1 = sequences[(sequences.squadName == squad) & (sequences.startZone == 1)]
    offensive = zone1[zone1.phase == "IN_POSSESSION"]
    transition = zone1[zone1.phase == "ATTACKING_TRANSITION"]
    if min(len(offensive), len(transition)) < MIN_COUNT:
        return (f"Für den Vergleich Offensiv gegenüber Transition gibt es zu wenige Ballbesitze ab Zone 1: "
                f"{len(offensive)} im Offensivspiel und {len(transition)} nach Ballgewinn, nötig sind je {MIN_COUNT}.")
    return (f"Im **{PHASE_LABELS['IN_POSSESSION']}spiel** kommen {share(offensive.reachedZone3.mean())} von "
            f"{len(offensive)} Ballbesitzen ab Zone 1 bis Zone 3, nach Ballgewinn "
            f"(**{PHASE_LABELS['ATTACKING_TRANSITION']}**) {share(transition.reachedZone3.mean())} von {len(transition)}.")


def side_sentence(sequences: pd.DataFrame, squad: str) -> str:
    """Satz: Über welche Seite des ersten Versuchs aus Zone 1 erreichen wir am häufigsten Zone 3?"""
    zone1 = sequences[(sequences.squadName == squad) & (sequences.startZone == 1)]
    by_side = zone1.dropna(subset=["exitSide"]).groupby("exitSide").reachedZone3.agg(["mean", "size"])
    by_side = by_side[by_side["size"] >= MIN_COUNT].sort_values("mean", ascending=False)
    if len(by_side) < 2:
        return (f"Für einen Vergleich der Seiten gibt es zu wenige Ballbesitze ab Zone 1: nötig sind {MIN_COUNT} "
                "pro Seite.")
    best, worst = by_side.index[0], by_side.index[-1]
    return (f"Geht der erste Versuch aus Zone 1 über **{SIDE_WORDS[best]}**, kommen {share(by_side.loc[best, 'mean'])} "
            f"von {int(by_side.loc[best, 'size'])} Ballbesitzen bis Zone 3 (am meisten), über **{SIDE_WORDS[worst]}** "
            f"{share(by_side.loc[worst, 'mean'])} von {int(by_side.loc[worst, 'size'])} (am wenigsten).")


# ---------- Ballbesitz-Definition ----------

def possession_sentence(controlled: pd.DataFrame, squad: str) -> str:
    """Satz: Wie viele Ballbesitze ab Zone 1 bleiben, kommen weiter oder sind ein kontrollierter Aufbau?

    Erwartet Ballbesitze mit add_control().
    """
    zone1 = controlled[(controlled.squadName == squad) & (controlled.startZone == 1)]
    n = len(zone1)
    if n < MIN_COUNT:
        return f"Für eine Aussage gibt es zu wenige Ballbesitze ab Zone 1 (nötig sind {MIN_COUNT})."
    shares = zone1.zone1Outcome.value_counts(normalize=True) * 100
    return (f"Von {n} Ballbesitzen ab Zone 1 bleiben **{shares.get('Bleibt in Zone 1', 0):.0f}\u00a0%** in Zone 1, "
            f"**{shares.get('Raumgewinn ohne Kontrolle', 0):.0f}\u00a0%** kommen weiter, ohne die neue Zone zu "
            f"kontrollieren, und **{shares.get('Kontrollierter Aufbau', 0):.0f}\u00a0%** sind ein "
            "kontrollierter Aufbau.")


# ---------- Pässe ----------

def pass_metrics(passes: pd.DataFrame) -> list[tuple[str, float, int]]:
    """Drei Kennzahlen für die Pässe: (Text, Anteil angekommen in %, Anzahl Pässe).

    Erwartet own_passes() ohne Filter.
    """
    pressured = passes[passes.pressure >= PRESSURE_THRESHOLD]
    forward = passes[(passes.startZone == 1) & (passes.passDirection == "vorwärts")]
    return [
        ("Alle Pässe", percent(passes.passSuccess), len(passes)),
        (f"Unter Druck (ab {PRESSURE_THRESHOLD})", percent(pressured.passSuccess), len(pressured)),
        ("Vorwärts aus Zone 1", percent(forward.passSuccess), len(forward)),
    ]


def length_sentence(passes: pd.DataFrame) -> str:
    """Satz: Welche Passlänge ist am sichersten, und wie oft kommen lange Bälle an? Erwartet own_passes()."""
    length = success_by(passes, "passDistance", LENGTH_BINS, LENGTH_LABELS)
    length = length[length["Pässe"] >= MIN_COUNT]
    long = passes[passes.passDistance >= LONG_PASS_MIN]
    if length.empty or len(long) < MIN_COUNT:
        return f"Für eine Aussage zur Passlänge gibt es zu wenige Pässe (nötig sind {MIN_COUNT})."
    best = length.loc[length["Erfolg (%)"].idxmax()]
    # "nur", wenn lange Bälle seltener ankommen als der Durchschnitt
    only = "nur " if percent(long.passSuccess) < percent(passes.passSuccess) else ""
    return (f"Am sichersten sind Pässe von **{best.Stufe}**: {best['Erfolg (%)']:.0f}\u00a0% von {best['Pässe']} kommen an. "
            f"Von {len(long)} Pässen ab {LONG_PASS_MIN} m kommen {only}**{percent(long.passSuccess):.0f}\u00a0%** an.")


# ---------- Ampel ----------

def light_sentence(light: pd.DataFrame) -> str:
    """Satz: Wie viele unserer Pässe gehören zu roten bzw. grünen Passarten? Erwartet pass_light()."""
    # Ohne Passart mit genug Pässen (grau = zu wenige) gibt es weder grün noch rot: keine Aussage
    judged = light[light.Ampel != "grau"] if not light.empty else light
    if judged.empty:
        return f"Für die Ampel gibt es zu wenige Pässe (nötig sind {MIN_COUNT} pro Passart)."
    total = int(light["Pässe"].sum())
    red = light.loc[light.Ampel == "rot", "Pässe"].sum() / total * 100
    green = light.loc[light.Ampel == "grün", "Pässe"].sum() / total * 100
    return (f"Von {total} Pässen gehören **{green:.0f}\u00a0%** zu grünen Passarten (kommen öfter an als üblich) "
            f"und **{red:.0f}\u00a0%** zu roten (kommen seltener an).")


# ---------- Saisonverlauf ----------

def season_sentence(table: pd.DataFrame) -> str:
    """Satz: Gegen wen kommen wir am häufigsten und am seltensten bis Zone 3?

    Erwartet season_table(). Spiele mit weniger als MIN_COUNT Ballbesitzen ab Zone 1 zählen nicht.
    """
    enough = table[table.n >= MIN_COUNT]
    if len(enough) < 2:
        return (f"Für einen Vergleich gibt es zu wenige Spiele mit mindestens {MIN_COUNT} Ballbesitzen ab Zone 1 "
                "(nötig sind 2).")
    best, worst = enough.loc[enough.zone3.idxmax()], enough.loc[enough.zone3.idxmin()]
    return (f"Am häufigsten kommen wir gegen **{best.Gegner}** bis Zone 3 ({best.zone3:.0f}\u00a0% von {best.n} "
            f"Ballbesitzen ab Zone 1), am seltensten gegen **{worst.Gegner}** "
            f"({worst.zone3:.0f}\u00a0% von {worst.n}).")


# ---------- Gegnerdruck ----------

def high_press_sentence(season: pd.DataFrame, pressure: pd.DataFrame, squad: str) -> str | None:
    """Satz: In den Spielen gegen hoch pressende Gegner kommen X % bis Zone 3, in den anderen Spielen Y %.

    Hoch pressend = Druck im Median näher als HIGH_PRESS_METRES am eigenen Tor. Erwartet pressure_by_match().
    None, wenn eine Gruppe zu wenige Spiele (MIN_MATCHES) oder Ballbesitze (MIN_COUNT) hat.
    """
    high_matches = set(pressure.loc[pressure["median"] < HIGH_PRESS_METRES, "Spiel"])
    zone1 = season[(season.squadName == squad) & (season.startZone == 1)]
    high, other = zone1[zone1.matchId.isin(high_matches)], zone1[~zone1.matchId.isin(high_matches)]

    # Genug Spiele und Ballbesitze in beiden Gruppen?
    n_high = len(high_matches)
    n_other = pressure.Spiel.nunique() - n_high
    if min(n_high, n_other) < MIN_MATCHES or min(len(high), len(other)) < MIN_COUNT:
        return None
    return (f"In den {n_high} Spielen gegen hoch pressende Gegner kommen **{share(high.reachedZone3.mean())}** von "
            f"{len(high)} Ballbesitzen ab Zone 1 bis Zone 3, in den {n_other} anderen Spielen "
            f"**{share(other.reachedZone3.mean())}** von {len(other)}.")
