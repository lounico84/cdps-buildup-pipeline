"""Automatische Aussagen pro Dashboard-Seite: ein Satz, der die Frage einer Seite beantwortet.

Bei zu wenigen Daten gibt es statt einer Aussage einen Hinweis.
"""

import pandas as pd

from src.config import HIGH_PRESS_METRES, LONG_PASS_MIN, MIN_MATCHES, MIN_PASSES
from src.metrics.buildup import after_regain
from src.metrics.passes import might_be_chance

# Unter so vielen Ballbesitzen oder Pässen wird keine Aussage gemacht
MIN_COUNT = MIN_PASSES

# Zusatz am Ende eines Vergleichssatzes, wenn der Unterschied Zufall sein kann (Regel in might_be_chance)
CHANCE_NOTE = " Der Unterschied kann Zufall sein."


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


# ---------- Übersicht ----------

def overview_sentence(rates: dict) -> str:
    """Satz: Wie viele unserer Ballbesitze ab Zone 1 kommen in Zone 2 oder weiter und bis Zone 3? Erwartet team_rates()."""
    if rates["n"] < MIN_COUNT:
        return f"Für eine Aussage gibt es zu wenige Ballbesitze ab Zone 1: {rates['n']}, nötig sind {MIN_COUNT}."
    return (f"Von {rates['n']} Ballbesitzen ab Zone 1 kommen **{share(rates['zone2'])}** in Zone 2 oder weiter und "
            f"**{share(rates['zone3'])}** bis Zone 3.")


# ---------- Spielaufbau ----------

def start_sentence(sequences: pd.DataFrame, squad: str) -> str:
    """Satz: geordneter Start gegenüber Start nach Ballgewinn, Anteil bis Zone 3 (Trennung in after_regain)."""
    zone1 = sequences[(sequences.squadName == squad) & (sequences.startZone == 1)]
    regain = after_regain(zone1)
    ordered, transition = zone1[~regain], zone1[regain]
    if min(len(ordered), len(transition)) < MIN_COUNT:
        return (f"Für den Vergleich geordneter Start gegenüber Ballgewinn gibt es zu wenige Ballbesitze ab Zone 1: "
                f"{len(ordered)} mit geordnetem Start und {len(transition)} nach Ballgewinn, nötig sind je {MIN_COUNT}.")
    sentence = (f"Bei **geordnetem Start** kommen {share(ordered.reachedZone3.mean())} von {len(ordered)} Ballbesitzen "
                f"ab Zone 1 bis Zone 3, **nach Ballgewinn** {share(transition.reachedZone3.mean())} von "
                f"{len(transition)}.")
    # Zusatz, wenn der Unterschied Zufall sein kann
    chance = might_be_chance(ordered.reachedZone3.sum(), len(ordered), transition.reachedZone3.sum(), len(transition))
    return sentence + (CHANCE_NOTE if chance else "")


def patience_sentence(sequences: pd.DataFrame, squad: str) -> str:
    """Satz: Zone 3 erreicht mit 3 oder mehr Pässen in Zone 1 vor dem ersten Versuch gegenüber keinem Pass."""
    zone1 = sequences[(sequences.squadName == squad) & (sequences.startZone == 1)]
    # Pässe in Zone 1 vor dem ersten Versuch (ohne Versuch leer, zählt in keiner Gruppe)
    patient = zone1[zone1.passesBeforeExit >= 3]
    direct = zone1[zone1.passesBeforeExit == 0]
    if min(len(patient), len(direct)) < MIN_COUNT:
        return (f"Für den Vergleich geduldiger gegenüber direktem Aufbau gibt es zu wenige Ballbesitze ab Zone 1: "
                f"{len(patient)} mit 3 oder mehr Pässen und {len(direct)} ohne Pass vor dem ersten Versuch, "
                f"nötig sind je {MIN_COUNT}.")
    sentence = (f"Mit **3 oder mehr Pässen** in Zone 1 vor dem ersten Versuch nach vorne kommen "
                f"{share(patient.reachedZone3.mean())} von {len(patient)} Ballbesitzen bis Zone 3, **ohne Pass** "
                f"{share(direct.reachedZone3.mean())} von {len(direct)}.")
    # Zusatz, wenn der Unterschied Zufall sein kann
    chance = might_be_chance(patient.reachedZone3.sum(), len(patient), direct.reachedZone3.sum(), len(direct))
    return sentence + (CHANCE_NOTE if chance else "")


def side_sentence(sequences: pd.DataFrame, squad: str) -> str:
    """Satz: Über welche Seite des ersten Versuchs aus Zone 1 erreichen wir am häufigsten Zone 3?"""
    zone1 = sequences[(sequences.squadName == squad) & (sequences.startZone == 1)]
    by_side = zone1.dropna(subset=["exitSide"]).groupby("exitSide").reachedZone3.agg(["mean", "size", "sum"])
    by_side = by_side[by_side["size"] >= MIN_COUNT].sort_values("mean", ascending=False)
    if len(by_side) < 2:
        return (f"Für einen Vergleich der Seiten gibt es zu wenige Ballbesitze ab Zone 1: nötig sind {MIN_COUNT} "
                "pro Seite.")
    best, worst = by_side.index[0], by_side.index[-1]
    sentence = (f"Geht der erste Versuch aus Zone 1 über **{SIDE_WORDS[best]}**, kommen "
                f"{share(by_side.loc[best, 'mean'])} von {int(by_side.loc[best, 'size'])} Ballbesitzen bis Zone 3 "
                f"(am meisten), über **{SIDE_WORDS[worst]}** {share(by_side.loc[worst, 'mean'])} von "
                f"{int(by_side.loc[worst, 'size'])} (am wenigsten).")
    # Zusatz, wenn der Unterschied zwischen der besten und der schlechtesten Seite Zufall sein kann
    chance = might_be_chance(by_side.loc[best, "sum"], by_side.loc[best, "size"],
                             by_side.loc[worst, "sum"], by_side.loc[worst, "size"])
    return sentence + (CHANCE_NOTE if chance else "")


# ---------- Pässe ----------

def zone_pass_sentence(passes: pd.DataFrame, zone: int) -> str:
    """Satz: In welcher Zone enden die Pässe aus einer Zone, und wie viele davon kommen an?

    Erwartet own_passes(zones=[zone]). Zonen ohne Pässe werden nicht genannt.
    """
    n = len(passes)
    if n < MIN_COUNT:
        return f"Für eine Aussage gibt es zu wenige Pässe aus Zone {zone} (nötig sind {MIN_COUNT})."

    # Pro Zielzone: Anteil der Pässe und Anteil angekommen
    parts = []
    for end in [1, 2, 3]:
        ending = passes[passes.endZone == end]
        if len(ending):
            parts.append(f"**{share(len(ending) / n)}** in Zone {end} ({share(ending.passSuccess.mean())} kommen an)")

    # Teile mit Komma verbinden, den letzten mit "und"
    text = parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " und " + parts[-1]
    return f"Von {n} Pässen aus Zone {zone} enden {text}."


def pass_metrics(passes: pd.DataFrame) -> list[tuple[str, float, int]]:
    """Drei Kennzahlen für die Pässe aus einer Zone: (Text, Anteil angekommen in %, Anzahl Pässe).

    Angekommen in Zone 2, in Zone 3 und lange Bälle ab LONG_PASS_MIN Metern. Erwartet own_passes(zones=[...]).
    """
    zone2 = passes[passes.endZone == 2]
    zone3 = passes[passes.endZone == 3]
    long = passes[passes.passDistance >= LONG_PASS_MIN]
    return [
        ("In Zone 2", percent(zone2.passSuccess), len(zone2)),
        ("In Zone 3", percent(zone3.passSuccess), len(zone3)),
        ("Lange Bälle", percent(long.passSuccess), len(long)),
    ]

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

def pressure_time_sentence(base: pd.DataFrame) -> str:
    """Satz: In wie vielen Ballbesitzen kommen wir unter Druck, und nach wie vielen Sekunden (Median)?

    Erwartet pressure_time_base().
    """
    if len(base) < MIN_COUNT:
        return (f"Für eine Aussage zum ersten Druck gibt es zu wenige Ballbesitze ab Zone 1 ohne Ballgewinn: "
                f"{len(base)}, nötig sind {MIN_COUNT}.")
    seconds = base.firstPressureSec.dropna()
    if seconds.empty:
        return (f"In keinem von {len(base)} Ballbesitzen ab Zone 1, die nicht nach einem Ballgewinn beginnen, "
                f"kommen wir unter Druck.")
    return (f"In **{len(seconds)} von {len(base)}** Ballbesitzen ab Zone 1, die nicht nach einem Ballgewinn beginnen, "
            f"kommen wir unter Druck, im Median nach **{seconds.median():.1f} Sekunden**.")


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
    sentence = (f"In den {n_high} Spielen gegen hoch pressende Gegner kommen **{share(high.reachedZone3.mean())}** von "
                f"{len(high)} Ballbesitzen ab Zone 1 bis Zone 3, in den {n_other} anderen Spielen "
                f"**{share(other.reachedZone3.mean())}** von {len(other)}.")
    # Zusatz, wenn der Unterschied Zufall sein kann
    chance = might_be_chance(high.reachedZone3.sum(), len(high), other.reachedZone3.sum(), len(other))
    return sentence + (CHANCE_NOTE if chance else "")
