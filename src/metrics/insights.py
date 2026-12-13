"""Ziele und automatische Aussagen pro Dashboard-Bereich: Was wollen wir erreichen, und wo stehen wir?

Jede Funktion gibt zwei Listen mit Sätzen zurück:
- goals: Vergleich mit den Zielen aus config.GOALS (Vorschlag, mit dem FC St. Gallen abzustimmen)
- facts: Aussagen, die direkt aus den Daten gelesen werden (nur wenn genug Daten vorhanden sind)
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


def goal_line(label: str, value: float, goal: float, n: int, at_most: bool = False) -> str:
    """Ein Satz zum Ziel: erreicht oder wie viele Prozentpunkte fehlen.

    at_most: True, wenn der Wert höchstens so gross sein soll (z. B. Anteil Pässe in roten Kombinationen).
    """
    if n < MIN_COUNT:
        return f"⚪ **{label}**: zu wenige Daten ({n}) für eine Aussage (Ziel {'höchstens' if at_most else 'mindestens'} {goal:.0f} %)."
    reached = value <= goal if at_most else value >= goal
    target = f"n={n}, Ziel {'höchstens' if at_most else 'mindestens'} {goal:.0f}\u00a0%"
    if reached:
        return f"✅ **{label}**: {value:.0f}\u00a0% ({target}), erreicht."
    return f"❌ **{label}**: {value:.0f}\u00a0% ({target}), noch {abs(value - goal):.0f} Prozentpunkte entfernt."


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


# ---------- Überblick ----------

def overview_insights(sequences: pd.DataFrame, squad: str) -> tuple[list[str], list[str]]:
    """Ziele und Aussagen zu: Wie weit kommen wir ab Zone 1? Offensiv gegenüber Transition? Über welche Seite?"""
    zone1 = sequences[(sequences.squadName == squad) & (sequences.startZone == 1)]
    n = len(zone1)
    goals = [
        goal_line("Ballbesitze ab Zone 1, die Zone 2 erreichen", percent(zone1.reachedZone2), GOALS["zone2_reached"], n),
        goal_line("Ballbesitze ab Zone 1, die Zone 3 erreichen", percent(zone1.reachedZone3), GOALS["zone3_reached"], n),
    ]

    facts = []
    # Phase: Offensiv (eigener Aufbau) gegenüber Transition (nach Ballgewinn)
    by_phase = zone1.groupby("phase").reachedZone3.agg(["mean", "size"])
    if {"IN_POSSESSION", "ATTACKING_TRANSITION"} <= set(by_phase.index) and by_phase.loc[
            ["IN_POSSESSION", "ATTACKING_TRANSITION"], "size"].min() >= MIN_COUNT:
        offensive, transition = by_phase.loc["IN_POSSESSION"], by_phase.loc["ATTACKING_TRANSITION"]
        facts.append(
            f"Im **{PHASE_LABELS['IN_POSSESSION']}spiel** kommen wir aus Zone 1 in {share(offensive['mean'])} der Fälle bis "
            f"in Zone 3, nach Ballgewinn (**{PHASE_LABELS['ATTACKING_TRANSITION']}**) in {share(transition['mean'])} "
            f"({int(offensive['size'])} bzw. {int(transition['size'])} Ballbesitze)."
        )

    # Seite des ersten Versuchs aus Zone 1: Wo kommen wir am häufigsten bis Zone 3?
    by_side = zone1.dropna(subset=["exitSide"]).groupby("exitSide").reachedZone3.agg(["mean", "size"])
    by_side = by_side[by_side["size"] >= MIN_COUNT].sort_values("mean", ascending=False)
    if len(by_side) >= 2:
        best, worst = by_side.index[0], by_side.index[-1]
        facts.append(
            f"Geht der erste Versuch aus Zone 1 über **{SIDE_WORDS[best]}**, erreichen wir am häufigsten Zone 3 "
            f"({share(by_side.loc[best, 'mean'])}, n={int(by_side.loc[best, 'size'])}), über **{SIDE_WORDS[worst]}** "
            f"am seltensten ({share(by_side.loc[worst, 'mean'])}, n={int(by_side.loc[worst, 'size'])})."
        )
    return goals, facts


# ---------- Ballbesitz-Definition ----------

def possession_insights(controlled: pd.DataFrame, squad: str) -> tuple[list[str], list[str]]:
    """Ziel und Aussagen zum kontrollierten Aufbau. Erwartet Ballbesitze mit add_control()."""
    zone1 = controlled[(controlled.squadName == squad) & (controlled.startZone == 1)]
    n = len(zone1)
    shares = zone1.zone1Outcome.value_counts(normalize=True) * 100
    goals = [goal_line("Kontrollierter Aufbau ab Zone 1", shares.get("Kontrollierter Aufbau", 0.0),
                       GOALS["controlled_buildup"], n)]

    facts = []
    if n >= MIN_COUNT:
        facts.append(
            f"Von {n} Ballbesitzen ab Zone 1 bleiben **{shares.get('Bleibt in Zone 1', 0):.0f}\u00a0%** in Zone 1, "
            f"**{shares.get('Raumgewinn ohne Kontrolle', 0):.0f}\u00a0%** gewinnen Raum, ohne die Zone zu kontrollieren, "
            f"und **{shares.get('Kontrollierter Aufbau', 0):.0f}\u00a0%** sind ein kontrollierter Aufbau."
        )
    return goals, facts


# ---------- Pässe ----------

def pass_insights(passes: pd.DataFrame) -> tuple[list[str], list[str]]:
    """Ziele und Aussagen zu Druck, Vorwärtspässen aus Zone 1 und Passlänge. Erwartet own_passes() ohne Filter."""
    pressured = passes[passes.pressure >= PRESSURE_THRESHOLD]
    free = passes[passes.pressure == 0]
    forward = passes[(passes.startZone == 1) & (passes.passDirection == "vorwärts")]
    goals = [
        goal_line(f"Pässe unter Druck (ab {PRESSURE_THRESHOLD}), die ankommen", percent(pressured.passSuccess),
                  GOALS["success_under_pressure"], len(pressured)),
        goal_line("Vorwärtspässe aus Zone 1, die ankommen", percent(forward.passSuccess),
                  GOALS["forward_success_zone1"], len(forward)),
    ]

    facts = []
    # Druck: wie viel schlechter unter Druck?
    if len(pressured) >= MIN_COUNT and len(free) >= MIN_COUNT:
        facts.append(
            f"Unter Druck kommen **{percent(pressured.passSuccess):.0f}\u00a0%** unserer Pässe an (n={len(pressured)}), "
            f"ganz ohne Druck **{percent(free.passSuccess):.0f}\u00a0%** (n={len(free)})."
        )

    # Passlänge: sicherste Stufe und lange Bälle (ab LONG_PASS_MIN)
    length = success_by(passes, "passDistance", LENGTH_BINS, LENGTH_LABELS)
    length = length[length["Pässe"] >= MIN_COUNT]
    long = passes[passes.passDistance >= LONG_PASS_MIN]
    if not length.empty and len(long) >= MIN_COUNT:
        best = length.loc[length["Erfolg (%)"].idxmax()]
        # "nur", wenn lange Bälle seltener ankommen als der Durchschnitt
        only = "nur " if percent(long.passSuccess) < percent(passes.passSuccess) else ""
        facts.append(
            f"Am sichersten sind Pässe von **{best.Stufe}** ({best['Erfolg (%)']:.0f}\u00a0% kommen an, n={best['Pässe']}). "
            f"Von den Pässen ab {LONG_PASS_MIN} m kommen {only}**{percent(long.passSuccess):.0f}\u00a0%** an "
            f"({len(long)} Pässe, {share(len(long) / len(passes))} aller Pässe)."
        )
    return goals, facts


# ---------- Ampel ----------

def light_insights(light: pd.DataFrame) -> tuple[list[str], list[str]]:
    """Ziel und Aussage: Wie viele unserer Pässe gehen in rote bzw. grüne Kombinationen? Erwartet pass_light()."""
    # Nur Kombinationen mit genug Pässen zählen (grau = zu wenige, dort gibt es weder grün noch rot)
    judged = light[light.Ampel != "grau"] if not light.empty else light
    if judged.empty:
        return [goal_line("Pässe in roten Kombinationen", 0, GOALS["red_share_max"], 0, at_most=True)], []

    total = light["Pässe"].sum()
    red = light.loc[light.Ampel == "rot", "Pässe"].sum() / total * 100
    green = light.loc[light.Ampel == "grün", "Pässe"].sum() / total * 100
    goals = [goal_line("Pässe in roten Kombinationen", red, GOALS["red_share_max"], int(judged["Pässe"].sum()),
                       at_most=True)]
    facts = [f"**{green:.0f}\u00a0%** unserer Pässe gehen in grüne Kombinationen (kommen öfter an), "
             f"**{red:.0f}\u00a0%** in rote (kommen seltener an). Gezählt sind {int(total)} Pässe."]
    return goals, facts


# ---------- Auf einen Blick ----------

def key_sentences(sequences: pd.DataFrame, season: pd.DataFrame, squad: str, single_match: bool) -> list[str]:
    """Genau drei Kernaussagen: Wie weit kommen wir? Wie oft verlieren wir den Ball unter Druck? Offensiv gegenüber
    Transition. Verglichen mit dem Gegner, bei einem einzelnen Spiel zusätzlich mit der Saison."""
    rates, season_rates = team_rates(sequences, squad), team_rates(season, squad)
    us, them = rates[US], rates[THEM]
    opponent = "der Gegner" if single_match else "unsere Gegner"

    # 1. Wie weit kommen wir ab Zone 1?
    first = (f"Aus Zone 1 kommen wir in **{share(us['zone3'])}** der Ballbesitze bis Zone 3 (n={us['n']}), "
             f"{opponent} in {share(them['zone3'])} (n={them['n']}).")
    if single_match:
        first += f" Saisonschnitt: {share(season_rates[US]['zone3'])}."

    # 2. Ballverluste in Zone 1 unter Druck
    if single_match:
        second = (f"In Zone 1 verlieren wir unter Druck **{us['losses']}** Bälle, der Gegner {them['losses']} "
                  f"(Saisonschnitt: {season_rates[US]['losses_per_game']:.1f} pro Spiel).")
    else:
        second = (f"In Zone 1 verlieren wir unter Druck **{us['losses_per_game']:.1f}** Bälle pro Spiel, "
                  f"unsere Gegner {them['losses_per_game']:.1f} ({us['games']} Spiel{'e' if us['games'] != 1 else ''}).")

    # 3. Offensiv (eigener Aufbau) gegenüber Transition (nach Ballgewinn)
    zone1 = sequences[(sequences.squadName == squad) & (sequences.startZone == 1)]
    offensive = zone1[zone1.phase == "IN_POSSESSION"]
    transition = zone1[zone1.phase == "ATTACKING_TRANSITION"]
    if min(len(offensive), len(transition)) >= MIN_COUNT:
        third = (f"Im **Offensivspiel** kommen wir aus Zone 1 in {share(offensive.reachedZone3.mean())} bis Zone 3 "
                 f"(n={len(offensive)}), nach Ballgewinn (**Transition**) in {share(transition.reachedZone3.mean())} "
                 f"(n={len(transition)}).")
    else:
        third = (f"Für den Vergleich Offensiv gegenüber Transition gibt es zu wenige Ballbesitze ab Zone 1 "
                 f"(n={len(offensive)} bzw. {len(transition)}, nötig sind je {MIN_COUNT}).")
    return [first, second, third]


# ---------- Gegnerdruck ----------

def high_press_sentence(season: pd.DataFrame, pressure: pd.DataFrame, squad: str) -> str | None:
    """Satz: Gegen hoch pressende Gegner kommen wir in X % bis Zone 3, sonst in Y %.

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
    return (f"Gegen hoch pressende Gegner ({n_high} Spiele) kommen wir aus Zone 1 in "
            f"**{share(high.reachedZone3.mean())}** der Ballbesitze bis Zone 3 (n={len(high)}), "
            f"sonst in **{share(other.reachedZone3.mean())}** (n={len(other)}, {n_other} Spiele).")
