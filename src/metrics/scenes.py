"""Szenen zum Anschauen im Video: Wege von Zone 1 bis Zone 3 und gefährliche Ballverluste."""

import pandas as pd

from src.config import SCENE_LOSS_ZONES, START_TYPE_ORDER

# Impect-Aktionen in Wörtern für die Tabelle
ACTION_NAMES = {
    "PASS": "Pass",
    "DRIBBLE": "Dribbling",
    "RECEPTION": "Ballannahme",
    "SHOT": "Abschluss",
    "GOAL": "Tor",
    "FOUL": "Foul",
    "CLEARANCE": "Befreiungsschlag",
    "BLOCK": "Block",
    "GOAL_KICK": "Abstoss",
    "FREE_KICK": "Freistoss",
    "THROW_IN": "Einwurf",
    "CORNER": "Ecke",
    "LOOSE_BALL_REGAIN": "Ballgewinn",
    "INTERCEPTION": "Abgefangener Ball",
    "GROUND_DUEL": "Zweikampf",
    "GK_CATCH": "Torhüter fängt",
    "GK_SAVE": "Torhüter-Parade",
}

# Arten von Szenen (Filter im Dashboard), nur die erste ist vorgewählt
ZONE3 = "Von Zone 1 bis Zone 3"
DANGER = "Gefährlicher Ballverlust"
LOSS_ZONE1 = "Ballverlust unter Druck in Zone 1"
SCENE_TYPES = [ZONE3, DANGER, LOSS_ZONE1]
DEFAULT_SCENES = [ZONE3]

COLUMNS = ["Szene", "Spiel", "Halbzeit", "Minute", "Start des Ballbesitzes", "Erster Versuch", "Spieler", "Aktion",
           "Zone", "Druck", "Ergebnis"]


def pressured_losses(sequences: pd.DataFrame, zones: tuple[int, ...] = (1,)) -> pd.Series:
    """True für Ballbesitze, die in diesen Zonen unter Druck mit Ballverlust enden."""
    return sequences.endsWithLoss & sequences.lastZone.isin(zones) & sequences.lastUnderPressure


def match_labels(matches: pd.DataFrame, with_result: bool = True) -> dict[int, str]:
    """Kurzer Name pro Spiel, z. B. "08.08. FC Locarno (3:2)", ohne Resultat "08.08. FC Locarno"."""
    return {int(row.Spiel): f"{row.Datum[8:10]}.{row.Datum[5:7]}. {row.Gegner}"
                            + (f" ({row.Resultat})" if with_result else "")
            for row in matches.sort_values("Datum").itertuples()}


def scenes_of_type(own: pd.DataFrame, scene: str) -> pd.DataFrame:
    """Ballbesitze einer Art von Szene, mit Halbzeit, Minute und Ergebnis.

    Ballverluste: Minute = Ende des Ballbesitzes. Zone 1 bis Zone 3: Minute = Start des Ballbesitzes.
    """
    # Zone 1 bis Zone 3: Ergebnis Abschluss, sonst Ballverlust, sonst Unterbruch (z. B. eigener Einwurf danach)
    if scene == ZONE3:
        rows = own[(own.startZone == 1) & own.reachedZone3]
        result = rows.hasShot.map({True: "Abschluss", False: "Ballverlust"}).where(
            rows.hasShot | rows.endsWithLoss, "Unterbruch")
        return rows.assign(Szene=scene, Halbzeit=rows.startPeriod, Minute=rows.startMinute, Ergebnis=result)

    # Ballverluste: gefährlich (Zone 1 oder 2 mit Gegnerabschluss) oder unter Druck in Zone 1
    if scene == DANGER:
        rows = own[own.dangerousLoss & pressured_losses(own, tuple(SCENE_LOSS_ZONES))]
    else:
        rows = own[pressured_losses(own, (1,))]
    return rows.assign(Szene=scene, Halbzeit=rows.endPeriod, Minute=rows.endMinute, Ergebnis="Ballverlust")


def scene_list(sequences: pd.DataFrame, matches: pd.DataFrame, squad: str, types: list[str]) -> pd.DataFrame:
    """Eine Zeile pro Szene, sortiert nach Spiel und Minute. Passt ein Ballbesitz zu mehreren gewählten Arten,
    zählt die erste in SCENE_TYPES (z. B. Zone 1 bis Zone 3 vor gefährlichem Ballverlust)."""
    own = sequences[sequences.squadName == squad]

    # Gewählte Arten der Reihe nach, jeder Ballbesitz nur einmal
    chosen = [scenes_of_type(own, scene) for scene in SCENE_TYPES if scene in types]
    if not chosen:
        return pd.DataFrame(columns=COLUMNS)
    scenes = pd.concat(chosen).drop_duplicates(["matchId", "sequenceIndex"])
    if scenes.empty:
        return pd.DataFrame(columns=COLUMNS)

    # Spalten in Wörtern, Sortierung nach Spiel (Datum) und Zeit
    labels = match_labels(matches)
    order = {match: i for i, match in enumerate(labels)}
    scenes = scenes.assign(
        Spiel=scenes.matchId.map(labels),
        **{"Start des Ballbesitzes": pd.Categorical(scenes.startType, START_TYPE_ORDER),
           # Erster Versuch aus Zone 1 nach vorne (leer ohne Versuch)
           "Erster Versuch": scenes.exitCategory},
        Spieler=scenes.lastPlayer,
        Aktion=scenes.lastAction.map(ACTION_NAMES).fillna(scenes.lastAction),
        Zone=scenes.lastZone,
        Druck=scenes.lastPressure.round(0).astype("Int64"),
        order=scenes.matchId.map(order),
    )
    scenes = scenes.sort_values(["order", "Halbzeit", "Minute"])
    return scenes[COLUMNS].reset_index(drop=True)
