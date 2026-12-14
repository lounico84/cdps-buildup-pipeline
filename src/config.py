"""Alle Werte mit fussballerischer Bedeutung an einem Ort.

Werte mit dem Hinweis VORSCHLAG sind noch mit dem FC St. Gallen abzustimmen.
"""

from pathlib import Path

import numpy as np

# ---------- Ordner ----------

ROOT = Path(__file__).resolve().parents[1]
DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"
# Mannschaft, die das Dashboard beim Start zeigt (Ordnername in data/processed; fehlt er, die erste)
DEFAULT_TEAM = "FC_St._Gallen_1879_U21"


# ---------- Spielfeld und Zonen ----------

# Spielfeld 105 x 68 m, Ursprung in der Mitte. Jedes Team spielt von links (eigenes Tor) nach rechts
PITCH_X_MIN = -52.5
PITCH_X_MAX = 52.5
PITCH_Y_MAX = 34

# Impect-Spielfeldbereiche zusammengefasst zu Zone 1 (eigenes Drittel), 2 (Mittelfeld) und 3 (Angriffsdrittel)
ZONES = {
    "OWN_BOX": 1,
    "FIRST_THIRD": 1,
    "MIDDLE_THIRD": 2,
    "FINAL_THIRD": 3,
    "OPPONENT_BOX": 3,
}

# Grenzen der Zonen auf der x-Achse in Metern (Feld in Drittel zu 35 m)
ZONE_EDGES = [PITCH_X_MIN, -17.5, 17.5, PITCH_X_MAX]


# ---------- Seiten ----------

# Grenze zwischen Mitte und Seite in Metern von der Mittelachse (positives y = links aus Sicht des Teams mit Ball).
# Gleiche Grenze wie die Impect-Bahn CENTER (geprüft mit den Daten: CENTER reicht von -9.1 bis 9.1 m).
# Halbräume (bis 20.2 m) und Flügel zählen zusammen als links bzw. rechts
SIDE_EDGE = 9.15

# Bereich und Mitte jeder Seite auf der y-Achse (für Grafiken)
SIDE_BANDS = {"links": (SIDE_EDGE, PITCH_Y_MAX), "Mitte": (-SIDE_EDGE, SIDE_EDGE), "rechts": (-PITCH_Y_MAX, -SIDE_EDGE)}
SIDE_CENTERS = {side: (low + high) / 2 for side, (low, high) in SIDE_BANDS.items()}


# ---------- Druck ----------

# Impect-Druck geht von 0 (kein Druck) bis 100 (keine Ballkontrolle). Ab diesem Wert gilt eine Aktion als "unter Druck"
PRESSURE_THRESHOLD = 30

# Druckstufen für die Grafiken (Druck in 10er-Schritten). Untere Grenze gehört zur Stufe, obere nicht
PRESSURE_BINS = [0, 10, PRESSURE_THRESHOLD, 60, 101]
PRESSURE_LABELS = ["kein (0)", "wenig (10-20)", "mittel (30-50)", "hoch (60+)"]


# ---------- Pässe ----------

# Passlängen in Metern: kurz unter SHORT_PASS_MAX, lang ab LONG_PASS_MIN, dazwischen mittel
SHORT_PASS_MAX = 15
LONG_PASS_MIN = 30

# Diese Impect-Passarten heissen unter LONG_PASS_MIN "Hoher Ball" (ab LONG_PASS_MIN sind sie ein langer Ball)
HIGH_PASS_ACTIONS = ["CHIPPED_PASS", "DIAGONAL_PASS", "SHORT_AERIAL_PASS", "HIGH_CROSS"]

# Arten von Aktionen nach vorne, in dieser Reihenfolge in Tabellen
ACTION_CATEGORIES = ["Kurzer Pass", "Mittlerer Pass", "Hoher Ball", "Langer Ball", "Dribbling"]

# Standards, die wie ein Pass nach Länge eingeteilt werden und als Versuch aus Zone 1 zählen
# (z. B. ein langer Abstoss direkt in Zone 2). Ecken starten nie in Zone 1
SET_PIECE_PASSES = ["GOAL_KICK", "FREE_KICK", "THROW_IN"]

# Passlängen-Stufen für die Grafik "Erfolg nach Passlänge"
LENGTH_BINS = [0, 10, 20, LONG_PASS_MIN, 40, np.inf]
LENGTH_LABELS = ["unter 10 m", "10-20 m", "20-30 m", "30-40 m", "40 m und mehr"]

# Passwinkel von Impect: 0 Grad = vorwärts, 90 = links, 180 = rückwärts, 270 = rechts.
# Vorwärts bzw. rückwärts, wenn der Pass höchstens so viele Grad von dieser Richtung abweicht, sonst seitlich
FORWARD_MAX_DEG = 45

# Zur Mitte bzw. nach aussen, wenn sich der Abstand zur Mittelachse um mindestens so viele Meter ändert
CENTER_TOLERANCE_M = 2


# ---------- Ballbesitz: Start und Ende ----------

# Namen der Starttypen im Dashboard
START_TYPE_KEEPER = "Torhüter (aus der Hand)"
START_TYPE_REGAIN = "Nach Ballgewinn"
START_TYPE_OTHER = "Aus dem Spiel"

# Wie beginnt ein Ballbesitz? 1. Erste eigene Aktion (Impect actionType):
START_TYPES = {
    "GOAL_KICK": "Abstoss",
    "THROW_IN": "Einwurf",
    "FREE_KICK": "Freistoss / Ecke",
    "CORNER": "Freistoss / Ecke",
    "GK_CATCH": START_TYPE_KEEPER,
    "LOOSE_BALL_REGAIN": START_TYPE_REGAIN,
    "INTERCEPTION": START_TYPE_REGAIN,
    "GROUND_DUEL": START_TYPE_REGAIN,
    "CLEARANCE": START_TYPE_REGAIN,
    "BLOCK": START_TYPE_REGAIN,
}
# 2. Sonst das Event direkt davor: Fängt dort unser Torhüter den Ball, ist es START_TYPE_KEEPER
# (der Fang gehört bei Impect zum Ballbesitz des Gegners). Hatte dort der Gegner den Ball, ist es START_TYPE_REGAIN.
# Alles andere (z. B. neuer Ballbesitz nach eigenem Ballbesitz, Anstoss) ist START_TYPE_OTHER
KEEPER_CATCH = "GK_CATCH"

# Reihenfolge der Starttypen für Filter und Grafiken
START_TYPE_ORDER = ["Abstoss", START_TYPE_KEEPER, "Einwurf", "Freistoss / Ecke", START_TYPE_REGAIN, START_TYPE_OTHER]

# Ein Ballbesitz endet mit Ballverlust, wenn danach (gleiche Halbzeit) der Gegner den Ball hat.
# Ausnahme: Der Ballbesitz hatte einen Abschluss (diese Aktionen)
SHOT_ACTIONS = ["SHOT", "GOAL"]

# Folge-Events, die keine eigene Aktion sind: Für die letzte Aktion zählt die Aktion davor (z. B. der Pass ins Aus)
FOLLOW_UP_EVENTS = ["OUT", "OFFSIDE"]


# ---------- Szenen (VORSCHLAG) ----------

# Gefährliche Ballverluste in der Szenenliste: nur in diesen Zonen und unter Druck (FC St. Gallen U21: etwa 13 pro
# Spiel, nur Zone 1: etwa 6)
SCENE_LOSS_ZONES = [1, 2]


# ---------- Statistik ----------

# Mindestanzahl Pässe oder Ballbesitze für eine Aussage (darunter: grau bzw. "zu wenige Daten")
MIN_PASSES = 30

# Für einen Vergleich zwischen Gruppen von Spielen (z. B. hoch pressende Gegner): mindestens so viele Spiele pro Gruppe
MIN_MATCHES = 2


# ---------- Gegnerdruck (VORSCHLAG) ----------

# Ein Gegner presst hoch, wenn er uns im Median näher als so viele Meter am eigenen Tor unter Druck setzt
# (52.5 m = Mittellinie: der Gegner presst vor allem in unserer Hälfte)
HIGH_PRESS_METRES = 52.5


# ---------- Ballbesitz-Definition (VORSCHLAG) ----------

# Kontrollierter Ballbesitz in einer Zone: mindestens so viele aufeinanderfolgende erfolgreiche Pässe
# ab dieser Zone (0 = Zone nur erreicht)
POSSESSION_MIN_PASSES = 2
# Optional zusätzlich: Ball nach Ankunft mindestens so viele Sekunden behalten (None = keine Bedingung)
POSSESSION_MIN_SECONDS = None


# ---------- Ziele in Prozent (VORSCHLAG) ----------

# Gewählt knapp über den Werten der Saison 26/27, damit sie erreichbar sind, aber eine Verbesserung verlangen
GOALS = {
    # Anteil Ballbesitze ab Zone 1, die Zone 2 bzw. Zone 3 erreichen (Saison: 59 % / 25 %)
    "zone2_reached": 65,
    "zone3_reached": 30,
    # Anteil "Kontrollierter Aufbau" ab Zone 1 (Saison mit Standard-Definition: 22 %)
    "controlled_buildup": 25,
    # Angekommen unter Druck (ab PRESSURE_THRESHOLD) und Vorwärtspässe aus Zone 1 (Saison: 69 % / 67 %)
    "success_under_pressure": 72,
    "forward_success_zone1": 70,
    # Höchstens so viele Prozent der Pässe in roten Kombinationen der Ampel (Saison: 18 %)
    "red_share_max": 15,
}
