"""Alle Werte aus config.py mit einem Satz Erklärung, als Tabelle für die Seite "Definitionen und Glossar"."""

import pandas as pd

from src import config


def fmt(values) -> str:
    """Wert aus der Config lesbar machen (Listen mit Komma, Zuordnungen als "a: b")."""
    if isinstance(values, dict):
        return ", ".join(f"{key}: {value}" for key, value in values.items())
    if isinstance(values, (list, tuple)):
        return ", ".join(str(value) for value in values)
    return str(values)


def definitions_table() -> pd.DataFrame:
    """Name, Wert und Erklärung jeder Definition (Werte live aus config.py)."""
    rows = [
        ("Zonen", "ZONE_EDGES", config.ZONE_EDGES,
         "Feld in Drittel: Zone 1 = eigenes Drittel, Zone 2 = Mittelfeld, Zone 3 = Angriffsdrittel (Meter ab Mitte)."),
        ("Zonen", "ZONES", config.ZONES, "Welche Impect-Spielfeldbereiche zu welcher Zone gehören."),
        ("Seiten", "SIDE_EDGE", config.SIDE_EDGE,
         "Ab so vielen Metern neben der Mittelachse ist es links oder rechts, sonst Mitte (wie die Impect-Bahn CENTER)."),
        ("Druck", "PRESSURE_THRESHOLD", config.PRESSURE_THRESHOLD,
         "Ab diesem Impect-Druck (0 bis 100) gilt eine Aktion als unter Druck."),
        ("Druck", "PRESSURE_BINS", config.PRESSURE_BINS, "Stufen für die Grafiken Erfolg nach Druck."),
        ("Gegnerdruck", "HIGH_PRESS_METRES", config.HIGH_PRESS_METRES,
         "Ein Gegner presst hoch, wenn er uns im Median näher als so viele Meter am eigenen Tor unter Druck setzt."),
        ("Pässe", "SHORT_PASS_MAX", config.SHORT_PASS_MAX, "Pässe unter so vielen Metern sind kurze Pässe."),
        ("Pässe", "LONG_PASS_MIN", config.LONG_PASS_MIN, "Pässe ab so vielen Metern sind lange Bälle."),
        ("Pässe", "HIGH_PASS_ACTIONS", config.HIGH_PASS_ACTIONS,
         "Diese Impect-Passarten heissen unter LONG_PASS_MIN hoher Ball, ab LONG_PASS_MIN langer Ball."),
        ("Pässe", "SET_PIECE_PASSES", config.SET_PIECE_PASSES,
         "Standards, die wie ein Pass nach Länge eingeteilt werden und als Versuch aus Zone 1 zählen."),
        ("Pässe", "LENGTH_BINS", config.LENGTH_BINS, "Stufen für die Grafik Erfolg nach Passlänge."),
        ("Pässe", "FORWARD_MAX_DEG", config.FORWARD_MAX_DEG,
         "Ein Pass ist vorwärts bzw. rückwärts, wenn er höchstens so viele Grad von dieser Richtung abweicht."),
        ("Pässe", "CENTER_TOLERANCE_M", config.CENTER_TOLERANCE_M,
         "Zur Mitte bzw. nach aussen, wenn sich der Abstand zur Mittelachse um mindestens so viele Meter ändert."),
        ("Ballbesitz", "START_TYPES", config.START_TYPES, "Wie ein Ballbesitz beginnt: erste eigene Aktion."),
        ("Ballbesitz", "KEEPER_CATCH", config.KEEPER_CATCH,
         f"Sonst zählt das Event davor: Fang unseres Torhüters = \"{config.START_TYPE_KEEPER}\", Ball beim Gegner = "
         f"\"{config.START_TYPE_REGAIN}\", alles andere = \"{config.START_TYPE_OTHER}\"."),
        ("Ballbesitz", "SHOT_ACTIONS", config.SHOT_ACTIONS,
         "Ballverlust = danach hat der Gegner den Ball, ausser der Ballbesitz hatte eine dieser Aktionen (Abschluss)."),
        ("Ballbesitz", "FOLLOW_UP_EVENTS", config.FOLLOW_UP_EVENTS,
         "Folge-Events, die nicht als letzte Aktion zählen (dann zählt die Aktion davor)."),
        ("Ballbesitz", "POSSESSION_MIN_PASSES", config.POSSESSION_MIN_PASSES,
         "Kontrolle einer Zone: so viele aufeinanderfolgende angekommene Pässe ab dieser Zone (Vorschlag)."),
        ("Ballbesitz", "POSSESSION_MIN_SECONDS", config.POSSESSION_MIN_SECONDS,
         "Optional: so viele Sekunden mit Ball nach Ankunft in der Zone (None = keine Bedingung)."),
        ("Szenen", "SCENE_LOSS_ZONES", config.SCENE_LOSS_ZONES,
         "Gefährliche Ballverluste in der Szenenliste: nur in diesen Zonen und unter Druck."),
        ("Statistik", "MIN_PASSES", config.MIN_PASSES,
         "Unter so vielen Pässen oder Ballbesitzen gibt es keine Aussage (grau oder \"zu wenige Daten\")."),
        ("Statistik", "MIN_MATCHES", config.MIN_MATCHES, "So viele Spiele braucht jede Gruppe für einen Vergleich."),
    ]
    # Ziele (Vorschlag) einzeln aufführen
    rows += [("Ziele", f"GOALS[\"{key}\"]", value,
              "Ziel in Prozent (Vorschlag, mit dem FC St. Gallen abzustimmen). Im Dashboard in der Seitenleiste änderbar.")
             for key, value in config.GOALS.items()]
    return pd.DataFrame([(group, name, fmt(value), text) for group, name, value, text in rows],
                        columns=["Bereich", "Name in config.py", "Wert", "Erklärung"])
