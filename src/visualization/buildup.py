"""Grafiken zum Spielaufbau auf dem Spielfeld: Wo spielen wir, wo kommen wir unter Druck, wie weit kommen wir ab
Zone 1, über welche Seite?"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from src.config import PITCH_X_MIN, PITCH_Y_MAX, SIDE_CENTERS, SIDE_EDGE, ZONE_EDGES
from src.helpers import opponent_name, percent_text
from src.metrics.buildup import PHASE_LABELS
from src.visualization.pitch import (
    DIM, X_EDGES, Y_EDGES, Y_NAMES, add_teams, add_zone_lines, pitch_figure, zone_of,
)
from src.visualization.style import (
    BLUE, BLUES, HALF_PITCH_HEIGHT, INK, INK_SECONDARY, MUTED, OPPONENT, ORANGES, PITCH_HEIGHT, SURFACE, apply_layout,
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


def plot_activity_heatmap(events: pd.DataFrame, squad: str, opacity: float = 0.85, passes_only: bool = False) -> go.Figure:
    """Blaue Heatmap: Wo spielt das Team mit Ball? Je häufiger ein Feld bespielt wird, desto dunkler blau."""
    # Aktionen des Teams mit Ball (optional nur Pässe), Startpunkt der Aktion
    own = events[(events.squadName == squad) & events.inPossession & events.startAdjCoordinatesX.notna()]
    if passes_only:
        own = own[own.actionType == "PASS"]

    # Heatmap und Titel
    what = "Pässe" if passes_only else "Ballaktionen"
    fig = field_heatmap(own, BLUES, opacity, what)
    add_teams(fig, squad, opponent_name(events, squad))
    info = f"{squad} | {len(own)} {what} | Anteil pro Feld<br>{STRIPE_WIDTHS} | Spielrichtung →"
    apply_layout(fig, "Wo spielen wir?", info, PITCH_HEIGHT)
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


def zone_bar(fig: go.Figure, left: float, right: float, share: float, color: str, text: str, size: int) -> tuple:
    """Ein Balken in einer Zone, der von unten wächst, mit Text darüber. Gibt die Mitte für den Tooltip zurück."""
    baseline = -31
    top = baseline + max(48 * share, 0.5)
    fig.add_shape(type="rect", x0=left, x1=right, y0=baseline, y1=top, fillcolor=color, line=dict(width=0))
    # Hintergrund in Flächenfarbe, damit keine Spielfeldlinie durch die Zahl läuft
    fig.add_annotation(x=(left + right) / 2, y=top + 1, text=text, showarrow=False, yanchor="bottom",
                       font=dict(size=size, color=INK), bgcolor=SURFACE)
    return (left + right) / 2, (baseline + top) / 2


def plot_buildup_phase(sequences: pd.DataFrame, squad: str, phase: str) -> go.Figure:
    """Spielaufbau ab Zone 1 in einer Phase (z. B. IN_POSSESSION): Wie viele Ballbesitze erreichen Zone 2 und Zone 3?

    Pro Zone zwei Balken, die von unten wachsen: blau wir, grau der Gegner (gleiche Phase).
    Höhe = Anteil der Ballbesitze ab Zone 1, die diese Zone erreichen.
    """
    in_phase = sequences[(sequences.startZone == 1) & (sequences.phase == phase)]
    zone1, other = in_phase[in_phase.squadName == squad], in_phase[in_phase.squadName != squad]

    # Spielfeld mit Zonen und Titel
    fig = pitch_figure()
    add_zone_lines(fig)
    add_teams(fig, squad, opponent_name(sequences, squad))
    info = f"{len(zone1)} Ballbesitze ab Zone 1, Gegner {len(other)}<br>blau wir, grau Gegner | Spielrichtung →"
    apply_layout(fig, PHASE_LABELS[phase], info, HALF_PITCH_HEIGHT)
    if zone1.empty:
        fig.add_annotation(x=0, y=0, text="Keine Ballbesitze", showarrow=False, font=dict(size=14, color=MUTED))
        return fig

    # Anteil pro Zone: alle starten in Zone 1, dann Zone 2 und Zone 3 erreicht (Zone steht unter dem Feld)
    captions = ["starten hier", "erreichen", "erreichen"]
    columns = [None, "reachedZone2", "reachedZone3"]
    centers, hover = [], []
    for zone, (caption, column) in enumerate(zip(captions, columns)):
        ours = 1.0 if column is None else zone1[column].mean()
        theirs = 1.0 if column is None else (other[column].mean() if len(other) else None)
        left, right = ZONE_EDGES[zone] + 3, ZONE_EDGES[zone + 1] - 3
        middle = (left + right) / 2 + 4

        # Blau wir (breit, Zahl gross), grau der Gegner daneben (schmal, Zahl klein)
        blue_right = right if zone == 0 else middle - 1
        label = caption if zone == 0 else "wir"
        centers.append(zone_bar(fig, left, blue_right, ours, BLUE, f"<b>{percent_text(ours)}</b><br><span style='font-size:11px;"
                                f"color:{INK_SECONDARY}'>{label}</span>", 18))
        hover.append(f"{PHASE_LABELS[phase]}<br>wir: {percent_text(ours)} {caption} Zone {zone + 1} (n={len(zone1)})".replace(
            "starten hier Zone 1", "starten in Zone 1"))
        if theirs is not None and zone > 0:
            centers.append(zone_bar(fig, middle + 1, right, theirs, OPPONENT, f"<span style='color:{INK_SECONDARY}'>"
                                    f"Gegner<br>{percent_text(theirs)}</span>", 12))
            hover.append(f"{PHASE_LABELS[phase]}<br>Gegner: {percent_text(theirs)} {caption} Zone {zone + 1} (n={len(other)})")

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
    fig = pitch_figure()
    add_zone_lines(fig)
    add_teams(fig, squad, opponent_name(sequences, squad))
    info = f"{len(data)} Ballbesitze | {int(data[side_col].isna().sum())} {missing} | Spielrichtung →"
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
