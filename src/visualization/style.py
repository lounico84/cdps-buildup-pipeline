"""Farben, Schrift und Titel für alle Grafiken an einem Ort."""

# ---------- Grundfarben ----------

# Ruhige Fläche, dunkle Schrift, graue Nebenschrift
SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK_SECONDARY = "#52514e"
MUTED = "#898781"

# Spielfeldlinien und Gitter in Diagrammen
PITCH_LINES = "#c3c2b7"
GRID = "#e6e5e0"

# Ein Blau für die Daten, grau für Werte mit zu wenigen Daten
BLUE = "#2a78d6"
GREY = "#d6d4cd"

# Dunkles Blau für die zweite Linie (Zone 3) neben BLUE (Zone 2)
DARK_BLUE = "#0d366b"

# Gegner immer in einem dunkleren Grau (gut sichtbar neben unserem Blau)
OPPONENT = "#9a9891"

# Schrift: Systemschrift
FONT = "Helvetica Neue, Helvetica, Arial, sans-serif"


# ---------- Farbskalen (immer ein Farbton von hell nach dunkel) ----------

# Grün: je häufiger ein Feld bespielt wird, desto dunkler (Heatmap "Wo spielen wir?")
GREENS = [[0, SURFACE], [0.25, "#c7e9c0"], [0.5, "#74c476"], [0.75, "#238b45"], [1, "#00441b"]]

# Blau: je mehr Pässe, desto dunkler (Passströme). Vier Stufen für die Pfeile, Skala für die Legende
FLOW_STEPS = ["#cde2fb", "#5598e7", "#256abf", "#0d366b"]
FLOW_BLUES = [[0, FLOW_STEPS[0]], [0.5, FLOW_STEPS[1]], [1, FLOW_STEPS[3]]]

# Blau: je mehr Pässe ankommen, desto dunkler (Richtungsrose)
SUCCESS_BLUES = [[0, "#dbe9fb"], [0.5, "#5598e7"], [1, "#0d366b"]]

# Orange: je häufiger wir dort unter Druck kommen, desto dunkler (Heatmap Gegnerdruck)
ORANGES = [[0, SURFACE], [0.25, "#fde0c5"], [0.5, "#f8a35c"], [0.75, "#dd6a1f"], [1, "#8a3a05"]]


# ---------- Bedeutungsfarben ----------

# Ausgang eines Passes: Farbe, Linie und Zeichen am Ziel (nicht nur die Farbe).
# Angekommen = durchgezogene Linie, alles andere gepunktet
OUTCOME_STYLE = {
    "angekommen": dict(color=BLUE, dash="solid", symbol="circle"),
    "angekommen unter Druck": dict(color="#eda100", dash="solid", symbol="diamond"),
    "beim Gegner": dict(color="#d03b3b", dash="dot", symbol="x"),
    "ins Aus / Abseits": dict(color=MUTED, dash="dot", symbol="square-open"),
    "geblockt / umkämpft": dict(color="#6250d6", dash="dot", symbol="triangle-up"),
    "unklar": dict(color=PITCH_LINES, dash="dot", symbol="circle-open"),
}

# Resultat eines Spiels: Farbe und Zeichen (nicht nur die Farbe)
RESULT_STYLE = {
    "Sieg": dict(color="#0ca30c", symbol="triangle-up"),
    "Unentschieden": dict(color=MUTED, symbol="circle"),
    "Niederlage": dict(color="#d03b3b", symbol="triangle-down"),
}

# Ampel mit Zeichen, damit die Bedeutung nicht nur an der Farbe hängt.
# Gelb (kein klarer Unterschied) bewusst hell, damit Grün und Rot hervorstechen
LIGHT_COLORS = {"grün": "#0ca30c", "gelb": "#fbe3a6", "rot": "#d03b3b", "grau": "#f0efec"}
LIGHT_SYMBOLS = {"grün": "▲", "gelb": "●", "rot": "▼", "grau": "○"}


# ---------- Titel ----------

def subtitle(text: str) -> str:
    """Grauer Untertitel unter dem fetten Titel (als Plotly-Text)."""
    return f"<span style='font-size:13px;color:{INK_SECONDARY}'>{text}</span>"


def title_layout(title: str, info: str, size: int = 18) -> dict:
    """Titel oben links: fett, darunter grauer Untertitel. Für fig.update_layout(title=...)."""
    return dict(text=f"<b>{title}</b><br>{subtitle(info)}", x=0.01, xanchor="left", font=dict(size=size))
