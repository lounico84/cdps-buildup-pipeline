"""Grafiken zum Spielaufbau auf dem Spielfeld: Wo spielen wir, wie weit kommen wir ab Zone 1, über welche Seite?"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from src.config import SIDE_CENTERS, SIDE_EDGE, ZONE_EDGES
from src.helpers import opponent_name
from src.metrics.buildup import PHASE_LABELS
from src.visualization.spielfeld import (
    DIM, X_EDGES, Y_EDGES, Y_NAMES, add_teams, add_zone_lines, pitch_figure, zone_of,
)
from src.visualization.style import BLUE, GREENS, INK, INK_SECONDARY, MUTED, SURFACE, title_layout


def plot_activity_heatmap(events: pd.DataFrame, squad: str, opacity: float = 0.85, passes_only: bool = False) -> go.Figure:
    """Grüne Heatmap: Wo spielt das Team mit Ball? Je häufiger ein Feld bespielt wird, desto dunkler grün."""
    # Aktionen des Teams mit Ball (optional nur Pässe), Startpunkt der Aktion
    own = events[(events.squadName == squad) & events.inPossession & events.startAdjCoordinatesX.notna()]
    if passes_only:
        own = own[own.actionType == "PASS"]

    # Anzahl Aktionen pro Feld (Zeilen = Breite, Spalten = Länge)
    counts, _, _ = np.histogram2d(own.startAdjCoordinatesY, own.startAdjCoordinatesX, bins=[Y_EDGES, X_EDGES])
    shares = counts / counts.sum() if counts.sum() else counts

    # Text für den Tooltip pro Feld
    x_centers = (X_EDGES[:-1] + X_EDGES[1:]) / 2
    hover = [[f"Zone {zone_of(x)} | {Y_NAMES[row]}<br>{int(counts[row, col])} Aktionen | {shares[row, col]:.0%}"
              for col, x in enumerate(x_centers)] for row in range(len(Y_NAMES))]

    # Heatmap auf dem Spielfeld, Anteil als Zahl in jedem Feld.
    # x und y als Feldgrenzen (ein Wert mehr als Felder), weil die Streifen verschieden breit sind
    fig = pitch_figure()
    fig.add_trace(go.Heatmap(
        x=X_EDGES, y=Y_EDGES, z=shares,
        colorscale=GREENS, zmin=0, opacity=opacity,
        xgap=3, ygap=3, showscale=False,
        text=hover, hovertemplate="%{text}<extra></extra>",
        texttemplate="%{z:.0%}", textfont=dict(size=13),
    ))
    add_teams(fig, squad, opponent_name(events, squad))

    # Titel
    what = "Pässe" if passes_only else "Ballaktionen"
    fig.update_layout(title=title_layout("Wo spielen wir?", f"{squad} | {len(own)} {what} | Anteil pro Feld | Spielrichtung →"))
    return fig


def plot_buildup_phase(sequences: pd.DataFrame, squad: str, phase: str) -> go.Figure:
    """Spielaufbau ab Zone 1 in einer Phase (z. B. IN_POSSESSION): Wie viele Ballbesitze erreichen Zone 2 und Zone 3?

    Pro Zone ein Balken, der von unten wächst: Höhe = Anteil der Ballbesitze ab Zone 1, die diese Zone erreichen.
    """
    zone1 = sequences[(sequences.squadName == squad) & (sequences.startZone == 1) & (sequences.phase == phase)]

    # Spielfeld mit Zonen und Titel
    fig = pitch_figure(height=430)
    add_zone_lines(fig)
    add_teams(fig, squad, opponent_name(sequences, squad))
    fig.update_layout(title=title_layout(PHASE_LABELS[phase], f"{len(zone1)} Ballbesitze ab Zone 1 | Spielrichtung →", 16))
    if zone1.empty:
        fig.add_annotation(x=0, y=0, text="Keine Ballbesitze", showarrow=False, font=dict(size=14, color=MUTED))
        return fig

    # Anteil und Anzahl pro Zone: alle starten in Zone 1
    counts = [len(zone1), int(zone1.reachedZone2.sum()), int(zone1.reachedZone3.sum())]
    captions = ["starten hier", "erreichen Zone 2", "erreichen Zone 3"]
    baseline = -31
    centers, hover = [], []
    for zone, (count, caption) in enumerate(zip(counts, captions)):
        # Balken in der Zone: Höhe = Anteil
        share = count / len(zone1)
        left, right = ZONE_EDGES[zone] + 4, ZONE_EDGES[zone + 1] - 4
        top = baseline + max(48 * share, 0.5)
        fig.add_shape(type="rect", x0=left, x1=right, y0=baseline, y1=top, fillcolor=BLUE, line=dict(width=0))

        # Zahl gross und Beschriftung klein über dem Balken.
        # Hintergrund in Flächenfarbe, damit keine Spielfeldlinie durch die Zahl läuft
        center = (left + right) / 2
        fig.add_annotation(x=center, y=top + 1, text=f"<b>{share:.0%}</b><br><span style='font-size:11px;"
                           f"color:{INK_SECONDARY}'>{caption}</span>", showarrow=False, yanchor="bottom",
                           font=dict(size=20, color=INK), bgcolor=SURFACE)
        centers.append((center, (baseline + top) / 2))
        hover.append(f"{PHASE_LABELS[phase]} | Zone {zone + 1}<br>{share:.0%} {caption}<br>"
                     f"{count} von {len(zone1)} Ballbesitzen")

    # Unsichtbare Punkte in den Balken für den Tooltip
    fig.add_trace(go.Scatter(x=[c[0] for c in centers], y=[c[1] for c in centers], mode="markers", text=hover,
                             hovertemplate="%{text}<extra></extra>", marker=dict(size=60, opacity=0, symbol="square"),
                             showlegend=False))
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
    fig = pitch_figure(height=430)
    add_zone_lines(fig)
    add_teams(fig, squad, opponent_name(sequences, squad))
    info = f"{len(data)} Ballbesitze | {int(data[side_col].isna().sum())} {missing} | Spielrichtung →"
    fig.update_layout(title=title_layout(title, info, 16))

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
        success, zone3 = part[success_col].astype("boolean").mean(), part.reachedZone3.mean()
        fig.add_annotation(
            x=x_start, y=y + 2, xanchor="left", yanchor="bottom", showarrow=False, align="left",
            text=f"<b>{side.capitalize()}: {len(part)} Versuche | {share:.0%}</b><br>"
                 f"<span style='font-size:11px;color:{INK_SECONDARY}'>{success:.0%} klappen | "
                 f"{zone3:.0%} danach in Zone 3</span>",
            font=dict(size=12, color=INK), bgcolor=SURFACE,
        )

        # Tooltip mit allen Details (bei Zone 1 auch, wie viele direkt in Zone 3 gehen)
        details = [f"{success:.0%} klappen", f"{zone3:.0%} danach in Zone 3"]
        if direct_col:
            details.insert(0, f"{int(part[direct_col].astype('boolean').sum())} direkt in Zone 3")
        points.append(((x_start + x_end) / 2, y))
        hover.append(f"{title} | {side}<br>{len(part)} Versuche ({share:.0%} aller Versuche)<br>" + "<br>".join(details))

    # Unsichtbare Punkte auf den Pfeilen für den Tooltip
    if points:
        fig.add_trace(go.Scatter(x=[p[0] for p in points], y=[p[1] for p in points], mode="markers", text=hover,
                                 hovertemplate="%{text}<extra></extra>", marker=dict(size=40, opacity=0),
                                 showlegend=False))
    return fig
