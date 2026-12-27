"""Grafiken zum Spielaufbau auf dem Spielfeld: Wo kommen wir unter Druck, und über welche Seite kommen wir nach
vorne?"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from src.config import PITCH_X_MIN, PITCH_Y_MAX, SIDE_CENTERS, SIDE_EDGE
from src.helpers import opponent_name, percent_text
from src.visualization.pitch import (
    DIM, X_EDGES, Y_EDGES, Y_NAMES, add_teams, add_zone_lines, pitch_figure, zone_of,
)
from src.visualization.style import (
    BLUE, HALF_PITCH_HEIGHT, INK, INK_SECONDARY, ORANGES, PITCH_HEIGHT, SURFACE, apply_layout,
)

# Breite der Streifen für den Untertitel der Heatmaps (die Mitte ist schmaler als die Seiten)
STRIPE_WIDTHS = f"Seiten je {PITCH_Y_MAX - SIDE_EDGE:.0f} m, Mitte {2 * SIDE_EDGE:.0f} m breit"


def field_heatmap(actions: pd.DataFrame, colorscale: list, opacity: float, what: str) -> go.Figure:
    """Spielfeld mit Anteil der Aktionen pro Feld (6 in der Länge, 3 in der Breite) als Heatmap."""
    # Anzahl Aktionen pro Feld (Zeilen = Breite, Spalten = Länge)
    counts, _, _ = np.histogram2d(actions.startAdjCoordinatesY, actions.startAdjCoordinatesX, bins=[Y_EDGES, X_EDGES])
    shares = counts / counts.sum() if counts.sum() else counts

    # Text für den Tooltip pro Feld
    x_centers = (X_EDGES[:-1] + X_EDGES[1:]) / 2
    hover = [[f"Zone {zone_of(x)} | {Y_NAMES[row]}<br>{int(counts[row, col])} {what} | {percent_text(shares[row, col])}"
              for col, x in enumerate(x_centers)] for row in range(len(Y_NAMES))]

    # Heatmap auf dem Spielfeld, Anteil in Prozent als Zahl in jedem Feld (z. B. "12 %").
    # x und y als Feldgrenzen (ein Wert mehr als Felder), weil die Streifen verschieden breit sind
    fig = pitch_figure()
    fig.add_trace(go.Heatmap(
        x=X_EDGES, y=Y_EDGES, z=shares * 100,
        colorscale=colorscale, zmin=0, opacity=opacity,
        xgap=3, ygap=3, showscale=False,
        text=hover, hovertemplate="%{text}<extra></extra>",
        texttemplate="%{z:.0f} %", textfont=dict(size=13),
    ))
    return fig


def plot_pressure_heatmap(events: pd.DataFrame, squad: str) -> go.Figure:
    """Orange Heatmap: Wo setzt uns der Gegner unter Druck? Dazu eine Linie beim Median (Meter vom eigenen Tor)."""
    # Eigene Aktionen unter Druck
    pressured = events[(events.squadName == squad) & events.underPressure & events.startAdjCoordinatesX.notna()]
    fig = field_heatmap(pressured, ORANGES, 0.9, "Aktionen unter Druck")
    add_teams(fig, squad, opponent_name(events, squad))
    apply_layout(fig, "Wo setzt uns der Gegner unter Druck?",
                 f"{squad} | {len(pressured)} eigene Aktionen unter Druck | Anteil pro Feld<br>{STRIPE_WIDTHS} | "
                 "Spielrichtung →", PITCH_HEIGHT)
    if pressured.empty:
        return fig

    # Linie beim Median: Die Hälfte des Drucks kommt näher am eigenen Tor.
    # In jedem Streifen eine Lücke in der Mitte, damit die Linie keine Zahl kreuzt
    median = float(pressured.metresFromOwnGoal.median())
    x = PITCH_X_MIN + median
    for bottom, top in zip(Y_EDGES[:-1], Y_EDGES[1:]):
        middle = (bottom + top) / 2
        fig.add_shape(type="line", x0=x, x1=x, y0=bottom, y1=middle - 3, line=dict(color=INK, width=2, dash="dash"))
        fig.add_shape(type="line", x0=x, x1=x, y0=middle + 3, y1=top, line=dict(color=INK, width=2, dash="dash"))
    fig.add_annotation(x=x, y=DIM.top, text=f"<b>Median: {median:.0f} m vom eigenen Tor</b>", showarrow=False,
                       yanchor="bottom", font=dict(size=12, color=INK), bgcolor=SURFACE)
    return fig


def plot_side_panel(sequences: pd.DataFrame, squad: str, step: str) -> go.Figure:
    """Links / Mitte / rechts für einen Schritt: step = "zone1" (raus aus Zone 1) oder "zone2" (von Zone 2 in Zone 3).

    Ein Pfeil pro Seite (Seite = wo der Versuch startet): Dicke = Anteil der Versuche, Text = Anzahl und Erfolg.
    Im Tooltip zusätzlich, wie viele Versuche aus Zone 1 direkt in Zone 3 gehen.
    """
    # Welche Ballbesitze und Spalten gehören zu diesem Schritt?
    own = sequences[sequences.squadName == squad]
    if step == "zone1":
        data, side_col, success_col, direct_col = own[own.startZone == 1], "exitSide", "exitSuccess", "exitDirectToZone3"
        x_start, x_end, title, missing = -46, -21, "Raus aus Zone 1", "ohne Versuch nach vorne"
    else:
        data, side_col, success_col, direct_col = own[own.inZone2], "zone3EntrySide", "zone3EntrySuccess", None
        x_start, x_end, title, missing = -4, 21, "Von Zone 2 in Zone 3", "ohne Versuch in Zone 3"

    # Spielfeld mit Zonen und Titel
    fig = pitch_figure()
    add_zone_lines(fig)
    add_teams(fig, squad, opponent_name(sequences, squad))
    # "ohne Versuch" auf eigener Zeile, damit in schmalen Spalten nichts abgeschnitten wird
    info = f"{len(data)} Ballbesitze | Spielrichtung →<br>{int(data[side_col].isna().sum())} {missing}"
    apply_layout(fig, title, info, HALF_PITCH_HEIGHT)

    # Seiten mit feinen Linien trennen (beschriftet wird die Seite direkt im Text beim Pfeil)
    for y in (SIDE_EDGE, -SIDE_EDGE):
        fig.add_shape(type="line", x0=DIM.left, x1=DIM.right, y0=y, y1=y, line=dict(color=BLUE, width=1), opacity=0.2)

    # Nur Ballbesitze mit Versuch
    attempts = data[data[side_col].notna()]
    points, hover = [], []
    for side, y in SIDE_CENTERS.items():
        part = attempts[attempts[side_col] == side]
        if part.empty:
            continue

        # Pfeil: je mehr Versuche über diese Seite, desto dicker
        share = len(part) / len(attempts)
        fig.add_annotation(x=x_end, y=y, ax=x_start, ay=y, xref="x", yref="y", axref="x", ayref="y", showarrow=True,
                           arrowhead=2, arrowsize=0.7, arrowwidth=2 + 16 * share, arrowcolor=BLUE, text="")

        # Text über dem Pfeil (zwei kurze Zeilen, passt auch in schmale Spalten): Seite und Anzahl fett, Erfolg klein.
        # Hintergrund in Flächenfarbe, damit keine Spielfeldlinie durch den Text läuft
        success = percent_text(part[success_col].astype("boolean").mean())
        zone3 = percent_text(part.reachedZone3.mean())
        fig.add_annotation(
            x=x_start, y=y + 2, xanchor="left", yanchor="bottom", showarrow=False, align="left",
            text=f"<b>{side.capitalize()}: {len(part)} Versuche | {percent_text(share)}</b><br>"
                 f"<span style='font-size:11px;color:{INK_SECONDARY}'>{success} klappen | "
                 f"{zone3} danach in Zone 3</span>",
            font=dict(size=12, color=INK), bgcolor=SURFACE,
        )

        # Tooltip mit allen Details (bei Zone 1 auch, wie viele direkt in Zone 3 gehen)
        details = [f"{success} klappen", f"{zone3} danach in Zone 3"]
        if direct_col:
            details.insert(0, f"{int(part[direct_col].astype('boolean').sum())} direkt in Zone 3")
        points.append(((x_start + x_end) / 2, y))
        hover.append(f"{title} | {side}<br>{len(part)} Versuche ({percent_text(share)} aller Versuche)<br>" + "<br>".join(details))

    # Unsichtbare Punkte auf den Pfeilen für den Tooltip
    if points:
        fig.add_trace(go.Scatter(x=[p[0] for p in points], y=[p[1] for p in points], mode="markers", text=hover,
                                 hovertemplate="%{text}<extra></extra>", marker=dict(size=40, opacity=0),
                                 showlegend=False))
    return fig
