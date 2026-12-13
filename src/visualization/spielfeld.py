"""Leeres Spielfeld mit Plotly: Linien, Zonen und Beschriftung der Tore.

Die Spielfeld-Masse kommen aus mplsoccer (pitch_type="impect"), passend zu den adjCoordinates von Impect.
"""

import numpy as np
import plotly.graph_objects as go
from mplsoccer import Pitch

from src.config import SIDE_EDGE, ZONE_EDGES
from src.visualization.style import BLUE, FONT, INK, INK_SECONDARY, MUTED, PITCH_LINES, SURFACE

# Masse des Impect-Spielfelds (Ursprung in der Mitte, 105 x 68 m)
DIM = Pitch(pitch_type="impect").dim

# Felder für Heatmap und Passströme: 6 in der Länge (2 pro Zone), 3 in der Breite (rechts, Mitte, links).
# Gleiche Seitengrenze wie überall (config.SIDE_EDGE)
X_EDGES = np.linspace(DIM.left, DIM.right, 7)
Y_EDGES = np.array([DIM.bottom, -SIDE_EDGE, SIDE_EDGE, DIM.top])

# Namen der Streifen in der Breite von unten nach oben (oben = links aus Sicht des Teams mit Ball)
Y_NAMES = ["rechts", "Mitte", "links"]


def line(x0: float, y0: float, x1: float, y1: float) -> dict:
    """Eine gerade Spielfeldlinie als Plotly-Form."""
    return dict(type="line", x0=x0, y0=y0, x1=x1, y1=y1, line=dict(color=PITCH_LINES, width=1.5), layer="above")


def rect(x0: float, y0: float, x1: float, y1: float) -> dict:
    """Ein Rechteck (Strafraum, Torraum, Tor) als Plotly-Form."""
    return dict(type="rect", x0=x0, y0=y0, x1=x1, y1=y1, line=dict(color=PITCH_LINES, width=1.5), layer="above")


def penalty_arc(side: int) -> dict:
    """Teilkreis vor dem Strafraum (gleicher Radius wie der Mittelkreis), side = -1 links, 1 rechts."""
    radius = DIM.circle_diameter / 2
    spot = side * DIM.penalty_right
    angles = np.linspace(-np.pi / 2, np.pi / 2, 60)
    x = spot - side * radius * np.cos(angles)
    y = radius * np.sin(angles)

    # Nur der Teil ausserhalb des Strafraums
    outside = np.abs(x) < DIM.penalty_area_right
    path = "M " + " L ".join(f"{a:.2f},{b:.2f}" for a, b in zip(x[outside], y[outside]))
    return dict(type="path", path=path, line=dict(color=PITCH_LINES, width=1.5), layer="above")


def pitch_figure(height: int = 560) -> go.Figure:
    """Leeres Impect-Spielfeld als Plotly-Grafik."""
    r = DIM.circle_diameter / 2
    shapes = [
        # Aussenlinien und Mittellinie
        rect(DIM.left, DIM.bottom, DIM.right, DIM.top),
        line(0, DIM.bottom, 0, DIM.top),
        # Mittelkreis
        dict(type="circle", x0=-r, y0=-r, x1=r, y1=r, line=dict(color=PITCH_LINES, width=1.5), layer="above"),
    ]

    # Strafräume, Torräume, Tore und Teilkreise auf beiden Seiten
    for side in (-1, 1):
        edge = side * DIM.right
        shapes += [
            rect(edge, DIM.penalty_area_bottom, side * DIM.penalty_area_right, DIM.penalty_area_top),
            rect(edge, DIM.six_yard_bottom, side * DIM.six_yard_right, DIM.six_yard_top),
            rect(edge, DIM.goal_bottom, edge + side * DIM.goal_length, DIM.goal_top),
            penalty_arc(side),
        ]

    fig = go.Figure()
    fig.update_layout(
        shapes=shapes,
        height=height,
        plot_bgcolor=SURFACE,
        paper_bgcolor=SURFACE,
        font=dict(family=FONT, color=INK),
        margin=dict(l=10, r=10, t=90, b=10),
        # Gleicher Massstab in x und y, Achsen ausblenden. constrain="domain": bei anderer Fenstergrösse
        # wird die Zeichenfläche angepasst, nicht der Ausschnitt (sonst wird das Feld winzig)
        # Links und rechts etwas mehr Platz für die Beschriftung der Tore
        xaxis=dict(range=[DIM.left - 8, DIM.right + 8], visible=False, constrain="domain"),
        yaxis=dict(range=[DIM.bottom - 3, DIM.top + 3], visible=False, scaleanchor="x", scaleratio=1, constrain="domain"),
    )
    return fig


def add_teams(fig: go.Figure, squad: str, opponent: str) -> None:
    """Neben den Toren beschriften, wessen Tor es ist: eigenes Tor links, Tor des Gegners rechts."""
    style = dict(xref="x", yref="y", y=0, showarrow=False, font=dict(size=12, color=INK_SECONDARY))
    fig.add_annotation(x=DIM.left - 4.5, text=f"{squad}<br>eigenes Tor", textangle=-90, **style)
    fig.add_annotation(x=DIM.right + 4.5, text=f"{opponent}<br>Tor des Gegners", textangle=90, **style)


def add_zone_lines(fig: go.Figure) -> None:
    """Zonengrenzen als feine blaue Linien, Zonen unter dem Feld beschriftet."""
    for x in ZONE_EDGES[1:3]:
        fig.add_shape(type="line", x0=x, x1=x, y0=DIM.bottom, y1=DIM.top, line=dict(color=BLUE, width=1), opacity=0.35)
    for zone in range(3):
        center = (ZONE_EDGES[zone] + ZONE_EDGES[zone + 1]) / 2
        fig.add_annotation(x=center, y=DIM.bottom - 1.5, text=f"Zone {zone + 1}", showarrow=False, yanchor="top",
                           font=dict(size=11, color=MUTED))


def zone_of(x: float) -> int:
    """Zone 1/2/3 aus der x-Koordinate (Grenzen aus config.ZONE_EDGES)."""
    return int(np.digitize(x, ZONE_EDGES[1:3])) + 1
