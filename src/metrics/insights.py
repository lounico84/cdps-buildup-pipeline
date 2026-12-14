"""Ziele und automatische Aussagen pro Dashboard-Seite: Was wollen wir erreichen, und wo stehen wir?

- ..._sentence: ein Satz, der die Frage einer Seite beantwortet (bei zu wenigen Daten ein Hinweis)
- ..._goals und ..._insights: Vergleich mit den Zielen aus config.GOALS (Vorschlag, mit dem FC St. Gallen
  abzustimmen) und Aussagen aus den Daten, für den Kasten auf den Analyse-Seiten
"""

import pandas as pd

from src.config import (
    GOALS, HIGH_PRESS_METRES, LENGTH_BINS, LENGTH_LABELS, LONG_PASS_MIN, MIN_MATCHES, MIN_PASSES, PRESSURE_THRESHOLD,
)
from src.metrics.buildup import PHASE_LABELS
from src.metrics.passes import success_by
from src.metrics.season import THEM, US, team_rates

# Unter so vielen Ballbesitzen oder Pässen wird keine Aussage gemacht
MIN_COUNT = MIN_PASSES


def goal_line(label: str, value: float, goal: float, n: int, counted: str, at_most: bool = False) -> str:
    """Ein Satz zum Ziel, z. B. "❌ Zone 2 erreicht: 59 % von 703 Ballbesitzen ab Zone 1. Ziel mindestens 65 %:
    es fehlen 6 Prozentpunkte."

    counted: was gezählt wird, im Dativ (z. B. "Ballbesitzen ab Zone 1").
    at_most: True, wenn der Wert höchstens so gross sein soll (z. B. Anteil Pässe in roten Passarten).
    """
    target = f"Ziel {'höchstens' if at_most else 'mindestens'} {goal:.0f}\u00a0%"
    if n < MIN_COUNT:
        return f"⚪ **{label}**: nur {n} {counted}, zu wenige für eine Aussage ({target})."
    start = f"**{label}**: {value:.0f}\u00a0% von {n} {counted}. {target}:"
    if value <= goal if at_most else value >= goal:
        return f"✅ {start} erreicht."
    if at_most:
        return f"❌ {start} {value - goal:.0f} Prozentpunkte zu viel."
    return f"❌ {start} es fehlen {goal - value:.0f} Prozentpunkte."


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


def buildup_goals(sequences: pd.DataFrame, squad: str) -> list[str]:
    """Ziele: Anteil der Ballbesitze ab Zone 1, die Zone 2 und Zone 3 erreichen."""
    zone1 = sequences[(sequences.squadName == squad) & (sequences.startZone == 1)]
    n = len(zone1)
    return [
        goal_line("Zone 2 erreicht", percent(zone1.reachedZone2), GOALS["zone2_reached"], n, "Ballbesitzen ab Zone 1"),
        goal_line("Zone 3 erreicht", percent(zone1.reachedZone3), GOALS["zone3_reached"], n, "Ballbesitzen ab Zone 1"),
    ]


# ---------- Ballbesitz-Definition ----------

def possession_insights(controlled: pd.DataFrame, squad: str) -> tuple[list[str], list[str]]:
    """Ziel und Aussagen zum kontrollierten Aufbau. Erwartet Ballbesitze mit add_control()."""
    zone1 = controlled[(controlled.squadName == squad) & (controlled.startZone == 1)]
    n = len(zone1)
    shares = zone1.zone1Outcome.value_counts(normalize=True) * 100
    goals = [goal_line("Kontrollierter Aufbau", shares.get("Kontrollierter Aufbau", 0.0), GOALS["controlled_buildup"],
                       n, "Ballbesitzen ab Zone 1")]

    facts = []
    if n >= MIN_COUNT:
        facts.append(
            f"Von {n} Ballbesitzen ab Zone 1 bleiben **{shares.get('Bleibt in Zone 1', 0):.0f}\u00a0%** in Zone 1, "
            f"**{shares.get('Raumgewinn ohne Kontrolle', 0):.0f}\u00a0%** kommen weiter, ohne die neue Zone zu kontrollieren, "
            f"und **{shares.get('Kontrollierter Aufbau', 0):.0f}\u00a0%** sind ein kontrollierter Aufbau."
        )
    return goals, facts


# ---------- Pässe ----------

def pass_metrics(passes: pd.DataFrame) -> list[tuple[str, float, int, float | None]]:
    """Drei Kennzahlen für die Pässe: (Text, Anteil angekommen in %, Anzahl Pässe, Ziel in % oder None).

    Erwartet own_passes() ohne Filter.
    """
    pressured = passes[passes.pressure >= PRESSURE_THRESHOLD]
    forward = passes[(passes.startZone == 1) & (passes.passDirection == "vorwärts")]
    return [
        ("Alle Pässe", percent(passes.passSuccess), len(passes), None),
        (f"Unter Druck (ab {PRESSURE_THRESHOLD})", percent(pressured.passSuccess), len(pressured),
         GOALS["success_under_pressure"]),
        ("Vorwärts aus Zone 1", percent(forward.passSuccess), len(forward), GOALS["forward_success_zone1"]),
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

def light_insights(light: pd.DataFrame) -> tuple[list[str], list[str]]:
    """Ziel und Aussage: Wie viele unserer Pässe gehören zu roten bzw. grünen Passarten? Erwartet pass_light()."""
    # Ohne Passart mit genug Pässen (grau = zu wenige) gibt es weder grün noch rot: keine Aussage
    judged = light[light.Ampel != "grau"] if not light.empty else light
    if judged.empty:
        return [goal_line("Pässe in roten Passarten", 0, GOALS["red_share_max"], 0, "Pässen", at_most=True)], []

    total = int(light["Pässe"].sum())
    red = light.loc[light.Ampel == "rot", "Pässe"].sum() / total * 100
    green = light.loc[light.Ampel == "grün", "Pässe"].sum() / total * 100
    goals = [goal_line("Pässe in roten Passarten", red, GOALS["red_share_max"], total, "Pässen", at_most=True)]
    facts = [f"Von {total} Pässen gehören **{green:.0f}\u00a0%** zu grünen Passarten (kommen öfter an als üblich) "
             f"und **{red:.0f}\u00a0%** zu roten (kommen seltener an)."]
    return goals, facts


# ---------- Übersicht ----------

def overview_sentence(sequences: pd.DataFrame, season: pd.DataFrame, squad: str, single_match: bool) -> str:
    """Satz: Wie oft kommen wir aus Zone 1 bis Zone 3, verglichen mit dem Gegner (bei einem Spiel auch mit der Saison)?"""
    rates = team_rates(sequences, squad)
    us, them = rates[US], rates[THEM]
    opponent = "beim Gegner" if single_match else "bei unseren Gegnern"
    sentence = (f"Von {us['n']} Ballbesitzen ab Zone 1 kommen **{share(us['zone3'])}** bis Zone 3, "
                f"{opponent} sind es {share(them['zone3'])} von {them['n']}.")
    if single_match:
        whole = team_rates(season, squad)[US]
        sentence += f" Über die ganze Saison sind es bei uns {share(whole['zone3'])} von {whole['n']}."
    return sentence


# ---------- Saisonverlauf ----------

def season_sentence(table: pd.DataFrame) -> str:
    """Satz: In wie vielen Spielen erreichen wir das Ziel Zone 3, gegen wen am besten und am schlechtesten?

    Erwartet season_table(). Spiele mit weniger als MIN_COUNT Ballbesitzen ab Zone 1 zählen nicht.
    """
    enough = table[table.n >= MIN_COUNT]
    if len(enough) < 2:
        return (f"Für einen Vergleich gibt es zu wenige Spiele mit mindestens {MIN_COUNT} Ballbesitzen ab Zone 1 "
                "(nötig sind 2).")
    goal = GOALS["zone3_reached"]
    best, worst = enough.loc[enough.zone3.idxmax()], enough.loc[enough.zone3.idxmin()]
    reached = int((enough.zone3 >= goal).sum())
    return (f"In **{reached} von {len(enough)} Spielen** kommen mindestens {goal}\u00a0% der Ballbesitze ab Zone 1 "
            f"bis Zone 3 (Ziel). Am häufigsten gegen {best.Gegner} ({best.zone3:.0f}\u00a0% von {best.n} Ballbesitzen), "
            f"am seltensten gegen {worst.Gegner} ({worst.zone3:.0f}\u00a0% von {worst.n}).")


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
