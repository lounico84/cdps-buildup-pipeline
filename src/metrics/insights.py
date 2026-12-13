"""Ziele und automatische Aussagen pro Dashboard-Bereich: Was wollen wir erreichen, und wo stehen wir?

Jede Funktion gibt zwei Listen mit Sätzen zurück:
- goals: Vergleich mit den Zielen aus config.GOALS (Vorschlag, mit dem FC St. Gallen abzustimmen)
- facts: Aussagen, die direkt aus den Daten gelesen werden (nur wenn genug Daten vorhanden sind)
"""

import pandas as pd

from src.config import GOALS, LENGTH_BINS, LENGTH_LABELS, LONG_PASS_MIN, MIN_PASSES, PRESSURE_THRESHOLD
from src.metrics.buildup import PHASE_LABELS
from src.metrics.passes import success_by

# Unter so vielen Ballbesitzen oder Pässen wird keine Aussage gemacht
MIN_COUNT = MIN_PASSES


def goal_line(label: str, value: float, goal: float, n: int, at_most: bool = False) -> str:
    """Ein Satz zum Ziel: erreicht oder wie viele Prozentpunkte fehlen.

    at_most: True, wenn der Wert höchstens so gross sein soll (z. B. Anteil Pässe in roten Kombinationen).
    """
    if n < MIN_COUNT:
        return f"⚪ **{label}**: zu wenige Daten ({n}) für eine Aussage (Ziel {'höchstens' if at_most else 'mindestens'} {goal:.0f} %)."
    reached = value <= goal if at_most else value >= goal
    target = f"Ziel {'höchstens' if at_most else 'mindestens'} {goal:.0f}\u00a0%"
    if reached:
        return f"✅ **{label}**: {value:.0f}\u00a0% ({target}), erreicht."
    return f"❌ **{label}**: {value:.0f}\u00a0% ({target}), noch {abs(value - goal):.0f} Prozentpunkte entfernt."


def share(value: float) -> str:
    """Anteil 0-1 als Text, z. B. 0.36 -> "36 %" (geschütztes Leerzeichen, damit nicht umbricht)."""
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
            f"({share(by_side.loc[best, 'mean'])}), über **{SIDE_WORDS[worst]}** am seltensten ({share(by_side.loc[worst, 'mean'])})."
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
            f"Unter Druck kommen **{percent(pressured.passSuccess):.0f}\u00a0%** unserer Pässe an, "
            f"ganz ohne Druck **{percent(free.passSuccess):.0f}\u00a0%**."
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
            f"Am sichersten sind Pässe von **{best.Stufe}** ({best['Erfolg (%)']:.0f}\u00a0% kommen an). "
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
             f"**{red:.0f}\u00a0%** in rote (kommen seltener an)."]
    return goals, facts
