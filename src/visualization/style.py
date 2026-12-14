"""Farben, Schrift, Grössen und das gemeinsame Aussehen aller Grafiken an einem Ort.

Farbregel (gilt für jede Grafik):
- wir = Blau (dunkleres Blau nur als Abstufung, z. B. Zone 3 neben Zone 2 oder mehr Pässe)
- Gegner = Grau
- Druck = Orange
- Grün und Rot nur für gut und schlecht (Ziele, Ampel, Resultat, Ball beim Gegner)
- alles andere (zu wenige Daten, Linien, Nebenschrift) in hellem oder mittlerem Grau
"""

import plotly.graph_objects as go

# ---------- Grundfarben ----------

# Ruhige Fläche, dunkle Schrift, graue Nebenschrift
SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK_SECONDARY = "#52514e"
MUTED = "#898781"

# Spielfeldlinien und Gitter in Diagrammen
PITCH_LINES = "#c3c2b7"
GRID = "#e6e5e0"

# Wir: Blau, dunkleres Blau als Abstufung
BLUE = "#2a78d6"
DARK_BLUE = "#0d366b"

# Gegner: dunkleres Grau (gut sichtbar neben unserem Blau). Helles Grau: zu wenige Daten, kein klarer Unterschied
OPPONENT = "#9a9891"
GREY = "#d6d4cd"

# Druck: Orange
PRESSURE = "#dd6a1f"

# Gut und schlecht: Grün und Rot
GOOD = "#0ca30c"
BAD = "#d03b3b"

# Schrift: Systemschrift
FONT = "Helvetica Neue, Helvetica, Arial, sans-serif"


# ---------- Farbskalen (immer ein Farbton von hell nach dunkel) ----------

# Blau: je häufiger wir ein Feld bespielen, desto dunkler (Heatmap "Wo spielen wir?")
BLUES = [[0, SURFACE], [0.25, "#cde2fb"], [0.5, "#5598e7"], [0.75, "#256abf"], [1, DARK_BLUE]]

# Blau: je mehr Pässe, desto dunkler (Passströme). Vier Stufen für die Pfeile, Skala für die Legende
FLOW_STEPS = ["#cde2fb", "#5598e7", "#256abf", DARK_BLUE]
FLOW_BLUES = [[0, FLOW_STEPS[0]], [0.5, FLOW_STEPS[1]], [1, FLOW_STEPS[3]]]

# Blau: je mehr Pässe ankommen, desto dunkler (Richtungsrose)
SUCCESS_BLUES = [[0, "#dbe9fb"], [0.5, "#5598e7"], [1, DARK_BLUE]]

# Orange: je häufiger wir dort unter Druck kommen, desto dunkler (Heatmap Gegnerdruck)
ORANGES = [[0, SURFACE], [0.25, "#fde0c5"], [0.5, "#f8a35c"], [0.75, PRESSURE], [1, "#8a3a05"]]


# ---------- Bedeutungsfarben ----------

# Ausgang eines Passes: Farbe, Linie und Zeichen am Ziel (nicht nur die Farbe).
# Angekommen = durchgezogene Linie, alles andere gepunktet
OUTCOME_STYLE = {
    "angekommen": dict(color=BLUE, dash="solid", symbol="circle"),
    "angekommen unter Druck": dict(color=PRESSURE, dash="solid", symbol="diamond"),
    "beim Gegner": dict(color=BAD, dash="dot", symbol="x"),
    "ins Aus / Abseits": dict(color=MUTED, dash="dot", symbol="square-open"),
    "geblockt / umkämpft": dict(color=OPPONENT, dash="dot", symbol="triangle-up"),
    "unklar": dict(color=PITCH_LINES, dash="dot", symbol="circle-open"),
}

# Resultat eines Spiels: Farbe und Zeichen (nicht nur die Farbe)
RESULT_STYLE = {
    "Sieg": dict(color=GOOD, symbol="triangle-up"),
    "Unentschieden": dict(color=MUTED, symbol="circle"),
    "Niederlage": dict(color=BAD, symbol="triangle-down"),
}

# Ampel: Balken grün oder rot nur bei klarem Unterschied, sonst grau (gelb = kein klarer Unterschied,
# grau = zu wenige Pässe). Das Wort "öfter" / "seltener" steht zusätzlich am Balken, nicht nur die Farbe
LIGHT_COLORS = {"grün": GOOD, "rot": BAD, "gelb": GREY, "grau": GREY}


# ---------- Grössen ----------

TITLE_SIZE = 16
TEXT_SIZE = 12
SUBTITLE_SIZE = 13

# Höhe in Pixeln: Diagramm, Spielfeld über die ganze Breite, Spielfeld halb so breit (zwei nebeneinander)
HEIGHT = 460
PITCH_HEIGHT = 540
HALF_PITCH_HEIGHT = 430


def bar_height(rows: int) -> int:
    """Höhe für liegende Balken: Platz für Titel und Achse, dazu 34 Pixel pro Balken."""
    return 140 + 34 * rows


# ---------- Gemeinsames Aussehen ----------

def subtitle(text: str) -> str:
    """Grauer Untertitel unter dem fetten Titel (als Plotly-Text)."""
    return f"<span style='font-size:{SUBTITLE_SIZE}px;color:{INK_SECONDARY}'>{text}</span>"


def apply_layout(fig: go.Figure, title: str, info: str, height: int = HEIGHT, right: int = 20) -> None:
    """Gleiches Aussehen für alle Grafiken: Fläche, Schrift, Titel oben links mit grauem Untertitel, Ränder, Höhe.

    info: Untertitel, mehrere Zeilen mit <br> getrennt. right: Rand rechts (mehr Platz für Text neben Balken).
    """
    # Platz oben für Titel und Untertitel: 50 Pixel für den Titel, 20 pro Zeile Untertitel
    top = 50 + 20 * (info.count("<br>") + 1)
    fig.update_layout(
        height=height, plot_bgcolor=SURFACE, paper_bgcolor=SURFACE,
        font=dict(family=FONT, color=INK, size=TEXT_SIZE),
        margin=dict(l=10, r=right, t=top, b=30),
        title=dict(text=f"<b>{title}</b><br>{subtitle(info)}", x=0.01, xanchor="left",
                   # Titel ganz oben verankern, damit der Untertitel nicht in die Grafik rutscht
                   y=1, yref="container", yanchor="top", pad=dict(t=12), font=dict(size=TITLE_SIZE)),
    )
