"""Szenen zum Anschauen im Video: gefährliche Ballverluste und Wege von Zone 1 bis zum Abschluss."""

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

# Arten von Szenen (Filter im Dashboard), die ersten zwei sind vorgewählt
DANGER = "Gefährlicher Ballverlust"
ZONE3_SHOT = "Von Zone 1 bis Zone 3 mit Abschluss"
LOSS_ZONE1 = "Ballverlust unter Druck in Zone 1"
SCENE_TYPES = [DANGER, ZONE3_SHOT, LOSS_ZONE1]
DEFAULT_SCENES = [DANGER, ZONE3_SHOT]

COLUMNS = ["Szene", "Spiel", "Halbzeit", "Minute", "Start des Ballbesitzes", "Spieler", "Aktion", "Zone", "Druck",
           "Ergebnis"]


def pressured_losses(sequences: pd.DataFrame, zones: tuple[int, ...] = (1,)) -> pd.Series:
    """True für Ballbesitze, die in diesen Zonen unter Druck mit Ballverlust enden."""
    return sequences.endsWithLoss & sequences.lastZone.isin(zones) & sequences.lastUnderPressure


def match_labels(matches: pd.DataFrame) -> dict[int, str]:
    """Kurzer Name pro Spiel, z. B. "08.08. FC Locarno (3:2)"."""
    return {int(row.Spiel): f"{row.Datum[8:10]}.{row.Datum[5:7]}. {row.Gegner} ({row.Resultat})"
            for row in matches.sort_values("Datum").itertuples()}


def scenes_of_type(own: pd.DataFrame, scene: str) -> pd.DataFrame:
    """Ballbesitze einer Art von Szene, mit Halbzeit, Minute und Ergebnis.

    Ballverluste: Minute = Ende des Ballbesitzes. Zone 1 bis Zone 3: Minute = Start des Ballbesitzes.
    """
    if scene == DANGER:
        rows = own[own.dangerousLoss & pressured_losses(own, tuple(SCENE_LOSS_ZONES))]
    elif scene == LOSS_ZONE1:
        rows = own[pressured_losses(own, (1,))]
    else:
        rows = own[(own.startZone == 1) & own.reachedZone3 & own.hasShot]

    if scene == ZONE3_SHOT:
        return rows.assign(Szene=scene, Halbzeit=rows.startPeriod, Minute=rows.startMinute, Ergebnis="Abschluss")
    return rows.assign(Szene=scene, Halbzeit=rows.endPeriod, Minute=rows.endMinute, Ergebnis="Ballverlust")


def scene_list(sequences: pd.DataFrame, matches: pd.DataFrame, squad: str, types: list[str]) -> pd.DataFrame:
    """Eine Zeile pro Szene, sortiert nach Spiel und Minute. Passt ein Ballbesitz zu mehreren gewählten Arten,
    zählt die erste in SCENE_TYPES (z. B. gefährlicher Ballverlust vor Ballverlust in Zone 1)."""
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
        **{"Start des Ballbesitzes": pd.Categorical(scenes.startType, START_TYPE_ORDER)},
        Spieler=scenes.lastPlayer,
        Aktion=scenes.lastAction.map(ACTION_NAMES).fillna(scenes.lastAction),
        Zone=scenes.lastZone,
        Druck=scenes.lastPressure.round(0).astype("Int64"),
        order=scenes.matchId.map(order),
    )
    scenes = scenes.sort_values(["order", "Halbzeit", "Minute"])
    return scenes[COLUMNS].reset_index(drop=True)
