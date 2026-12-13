from pathlib import Path

# Ordner
ROOT = Path(__file__).resolve().parents[1]
DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"

# Zonen
ZONES = {
    "OWN_BOX": 1,
    "FIRST_THIRD": 1,
    "MIDDLE_THIRD": 2,
    "FINAL_THIRD": 3,
    "OPPONENT_BOX": 3,
}

# Spielfeld 105 x 68 m
PITCH_X_MIN = -52.5

# pressure geht von 0 (kein Druck) bis 100 (keine Ballkontrolle).
PRESSURE_THRESHOLD = 30

# Kontrollierter Ballbesitz in einer Zone (Vorschlag, mit dem FC St. Gallen abstimmen):
# mindestens so viele aufeinanderfolgende erfolgreiche Pässe ab dieser Zone (0 = Zone nur erreicht)
POSSESSION_MIN_PASSES = 2
# optional zusätzlich: Ball nach Ankunft mindestens so viele Sekunden behalten (None = keine Bedingung)
POSSESSION_MIN_SECONDS = None

# Ziele pro Dashboard-Bereich in Prozent (VORSCHLAG, mit dem FC St. Gallen abstimmen).
# Gewählt knapp über den Werten der Saison 26/27, damit sie erreichbar sind, aber eine Verbesserung verlangen
GOALS = {
    # Überblick: Anteil Ballbesitze ab Zone 1, die Zone 2 bzw. Zone 3 erreichen (Saison: 59 % / 25 %)
    "zone2_reached": 65,
    "zone3_reached": 30,
    # Ballbesitz-Definition: Anteil "Kontrollierter Aufbau" ab Zone 1 (Saison mit Standard-Definition: 22 %)
    "controlled_buildup": 25,
    # Pässe: angekommen unter Druck (ab PRESSURE_THRESHOLD) und Vorwärtspässe aus Zone 1 (Saison: 69 % / 67 %)
    "success_under_pressure": 72,
    "forward_success_zone1": 70,
    # Ampel: höchstens so viele Prozent der Pässe in roten Kombinationen (Saison: 18 %)
    "red_share_max": 15,
}
