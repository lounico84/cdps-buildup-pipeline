"""Szenen zum Anschauen im Video: Ballverluste unter Druck und Ballbesitze von Zone 1 bis Zone 3."""

import pandas as pd

from src.config import START_TYPE_ORDER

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

# Arten von Szenen (Filter im Dashboard)
LOSS = "Ballverlust unter Druck"
ZONE3 = "Von Zone 1 bis Zone 3"
SCENE_TYPES = [LOSS, ZONE3]


def pressured_losses(sequences: pd.DataFrame, zones: tuple[int, ...] = (1,)) -> pd.Series:
    """True für Ballbesitze, die in diesen Zonen unter Druck mit Ballverlust enden."""
    return sequences.endsWithLoss & sequences.lastZone.isin(zones) & sequences.lastUnderPressure


def match_labels(matches: pd.DataFrame) -> dict[int, str]:
    """Kurzer Name pro Spiel, z. B. "08.08. FC Locarno (3:2)"."""
    return {int(row.Spiel): f"{row.Datum[8:10]}.{row.Datum[5:7]}. {row.Gegner} ({row.Resultat})"
            for row in matches.sort_values("Datum").itertuples()}


def scene_list(sequences: pd.DataFrame, matches: pd.DataFrame, squad: str) -> pd.DataFrame:
    """Eine Zeile pro Szene, sortiert nach Spiel und Minute.

    Ballverlust: in Zone 1 oder 2 unter Druck, Minute = Ende des Ballbesitzes.
    Von Zone 1 bis Zone 3: Ballbesitz startet in Zone 1 und erreicht Zone 3, Minute = Start des Ballbesitzes.
    """
    own = sequences[sequences.squadName == squad]

    # Die zwei Arten von Szenen mit ihrer Minute und Halbzeit
    losses = own[pressured_losses(own, (1, 2))].assign(Szene=LOSS, Halbzeit=lambda d: d.endPeriod,
                                                          Minute=lambda d: d.endMinute, Ergebnis="Ballverlust")
    zone3 = own[(own.startZone == 1) & own.reachedZone3].assign(
        Szene=ZONE3, Halbzeit=lambda d: d.startPeriod, Minute=lambda d: d.startMinute,
        Ergebnis=lambda d: d.hasShot.map({True: "Zone 3 mit Abschluss", False: "Zone 3 erreicht"}))
    scenes = pd.concat([losses, zone3])
    if scenes.empty:
        return pd.DataFrame(columns=["Szene", "Spiel", "Halbzeit", "Minute", "Start des Ballbesitzes", "Spieler",
                                     "Aktion", "Zone", "Druck", "Ergebnis"])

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
    return scenes[["Szene", "Spiel", "Halbzeit", "Minute", "Start des Ballbesitzes", "Spieler", "Aktion", "Zone",
                   "Druck", "Ergebnis"]].reset_index(drop=True)
