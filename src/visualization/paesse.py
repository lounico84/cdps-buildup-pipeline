"""Grafiken zu den Pässen: Passpfeile, Passströme und Ampel-Raster."""

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from src.helpers import minute
from src.visualization.spielfeld import X_EDGES, Y_EDGES, Y_NAMES, add_teams, pitch_figure, zone_of
from src.visualization.style import (
    FLOW_BLUES, FLOW_STEPS, FONT, INK, LIGHT_COLORS, LIGHT_SYMBOLS, OUTCOME_STYLE, SURFACE, title_layout,
)


def own_passes(events: pd.DataFrame, squad: str, zones: list[int] | None = None, phases: list[str] | None = None,
               outcomes: list[str] | None = None, directions: list[str] | None = None) -> pd.DataFrame:
    """Pässe des Teams mit Ball, gefiltert nach Startzone, Phase, Ausgang und Richtung."""
    # Nur eigene Pässe mit Richtung und Ziel
    passes = events[(events.squadName == squad) & events.inPossession & events.passDirection.notna()
                    & events.endAdjCoordinatesX.notna()]

    # Filter nur anwenden, wenn etwas gewählt ist
    if zones:
        passes = passes[passes.startZone.isin(zones)]
    if phases:
        passes = passes[passes.phase.isin(phases)]
    if directions:
        passes = passes[passes.passDirection.isin(directions)]
    if outcomes:
        passes = passes[passes.passOutcome.isin(outcomes)]
    return passes


def plot_pass_arrows(passes: pd.DataFrame, squad: str, opponent: str = "Gegner", opacity: float = 0.6) -> go.Figure:
    """Jeder Pass als Linie vom Start zum Ziel. Farbe, Linie und Zeichen am Ziel zeigen den Ausgang:
    angekommen, angekommen unter Druck, beim Gegner, ins Aus / Abseits, geblockt / umkämpft."""
    fig = pitch_figure()

    for outcome, style in OUTCOME_STYLE.items():
        part = passes[passes.passOutcome == outcome]
        if part.empty:
            continue

        # Alle Linien eines Ausgangs in einer Spur: Start, Ziel, Lücke (NaN), nächster Pass ...
        x = np.column_stack([part.startAdjCoordinatesX, part.endAdjCoordinatesX, np.full(len(part), np.nan)]).ravel()
        y = np.column_stack([part.startAdjCoordinatesY, part.endAdjCoordinatesY, np.full(len(part), np.nan)]).ravel()
        fig.add_trace(go.Scatter(x=x, y=y, mode="lines", line=dict(color=style["color"], width=1.5, dash=style["dash"]),
                                 opacity=opacity, hoverinfo="skip", legendgroup=outcome, showlegend=False))

        # Zeichen am Ziel mit Tooltip (Spieler, Richtung, Ausgang, Druck bei der Annahme, Minute)
        hover = [f"{p}<br>{d} | {outcome}" + (f" (Druck {rp:.0f})" if pd.notna(rp) else "") + f"<br>Minute {minute(t)}"
                 for p, d, rp, t in zip(part.playerName, part.passDirection, part.receptionPressure, part.gameTimeInSec)]
        fig.add_trace(go.Scatter(
            x=part.endAdjCoordinatesX, y=part.endAdjCoordinatesY, mode="markers", name=f"{outcome} ({len(part)})",
            marker=dict(color=style["color"], size=8, symbol=style["symbol"], line=dict(color=style["color"], width=1.5)),
            opacity=min(1.0, opacity + 0.3), text=hover, hovertemplate="%{text}<extra></extra>", legendgroup=outcome,
        ))

    # Titel mit Anteil angekommen, Legende unter dem Feld
    arrived = passes.passSuccess.astype(float).mean() if len(passes) else 0
    add_teams(fig, squad, opponent)
    fig.update_layout(
        title=title_layout("Wohin spielen wir die Pässe?",
                           f"{squad} | {len(passes)} Pässe | {arrived:.0%} beim Mitspieler angekommen | Spielrichtung →<br>"
                           "Durchgezogen = angekommen | gepunktet = nicht angekommen | Legende anklicken zum Ein-/Ausblenden"),
        legend=dict(orientation="h", y=-0.02, x=0.5, xanchor="center"),
    )
    return fig


def plot_pass_flows(passes: pd.DataFrame, squad: str, opponent: str = "Gegner") -> go.Figure:
    """Ein Pfeil pro Feld: zeigt in die durchschnittliche Passrichtung, je mehr Pässe, desto dicker und dunkler."""
    fig = pitch_figure()

    # Feld (6 in der Länge, 3 in der Breite) für jeden Pass bestimmen
    passes = passes.assign(
        col=np.clip(np.digitize(passes.startAdjCoordinatesX, X_EDGES[1:-1]), 0, len(X_EDGES) - 2),
        row=np.clip(np.digitize(passes.startAdjCoordinatesY, Y_EDGES[1:-1]), 0, len(Y_EDGES) - 2),
    )
    cells = []
    for (row, col), part in passes.groupby(["row", "col"]):
        # Durchschnittliche Richtung als Vektormittel der Winkel
        radians = np.deg2rad(part.passAngle)
        sin, cos = np.sin(radians).mean(), np.cos(radians).mean()
        cells.append(dict(x=(X_EDGES[col] + X_EDGES[col + 1]) / 2, y=(Y_EDGES[row] + Y_EDGES[row + 1]) / 2,
                          n=len(part), angle=np.arctan2(sin, cos), concentration=np.hypot(sin, cos),
                          success=part.passSuccess.astype(float).mean(), zone=zone_of(X_EDGES[col] + 1), side=Y_NAMES[row]))
    cells = pd.DataFrame(cells)
    if cells.empty:
        return fig

    # Je mehr Pässe, desto dicker und dunkler der Pfeil (alle gleich lang)
    most = cells.n.max()
    for cell in cells.itertuples():
        share = cell.n / most
        color = FLOW_STEPS[min(int(share * 4), 3)]
        dx, dy = 7 * np.cos(cell.angle), 7 * np.sin(cell.angle)
        fig.add_annotation(x=cell.x + dx, y=cell.y + dy, ax=cell.x - dx, ay=cell.y - dy, xref="x", yref="y",
                           axref="x", ayref="y", showarrow=True, arrowhead=2, arrowsize=0.8, arrowwidth=2 + 10 * share,
                           arrowcolor=color)

    # Unsichtbare Punkte in der Feldmitte für den Tooltip, Farbskala als Legende
    hover = [f"Zone {c.zone} | {c.side}<br>{c.n} Pässe | {c.success:.0%} angekommen<br>"
             f"mittlere Richtung {np.rad2deg(c.angle) % 360:.0f} Grad | Konzentration {c.concentration:.2f}"
             for c in cells.itertuples()]
    fig.add_trace(go.Scatter(x=cells.x, y=cells.y, mode="markers", text=hover, hovertemplate="%{text}<extra></extra>",
                             marker=dict(size=40, color=cells.n, colorscale=FLOW_BLUES, opacity=0, showscale=True,
                                         colorbar=dict(title="Pässe", thickness=12, len=0.6))))

    # Titel
    add_teams(fig, squad, opponent)
    fig.update_layout(title=title_layout(
        "Passströme", f"{squad} | {len(passes)} Pässe | Spielrichtung →<br>"
                      "Pfeil = durchschnittliche Richtung ab diesem Feld | dicker und dunkler = mehr Pässe"))
    return fig


def plot_pass_light(light: pd.DataFrame, squad: str) -> go.Figure:
    """Ampel als Raster: Zeilen = Richtung und Kategorie, Spalten = Zone, Farbe = Ampel. Erwartet pass_light()."""
    light = light.rename(columns={"Erfolg (%)": "erfolg", "Intervall (%)": "intervall", "Vergleich (%)": "vergleich"})
    light = light.assign(row=light.Richtung + " | " + light.Kategorie)

    # Feste Reihenfolge von oben nach unten: vorwärts, seitlich, rückwärts (Plotly zählt von unten)
    order = [f"{d} | {c}" for d in ["vorwärts", "seitlich", "rückwärts"] for c in ["zur Mitte", "nach aussen", "gleiche Breite"]]
    rows = [r for r in reversed(order) if r in set(light.row)]
    columns = [f"Zone {z}" for z in sorted(light.Zone.unique())]

    # Pro Feld ein farbiges Rechteck mit Erfolg und Anzahl
    fig = go.Figure()
    for item in light.itertuples():
        x, y = columns.index(f"Zone {item.Zone}"), rows.index(item.row)
        fig.add_shape(type="rect", x0=x - 0.46, x1=x + 0.46, y0=y - 0.42, y1=y + 0.42, line=dict(width=0),
                      fillcolor=LIGHT_COLORS[item.Ampel])
        dark = item.Ampel in ("grün", "rot")
        fig.add_annotation(x=x, y=y, showarrow=False, font=dict(size=13, color="white" if dark else INK),
                           text=f"{LIGHT_SYMBOLS[item.Ampel]} {item.erfolg:.0f} % (n={item.Pässe})")

    # Tooltip mit Intervall und Vergleich
    hover = [f"{r.row}, Zone {r.Zone}<br>{r.erfolg:.0f} % angekommen (Intervall {r.intervall} %)<br>"
             f"Vergleich gleiche Zone und Richtung: {r.vergleich:.0f} %<br>Ampel: {r.Ampel}" for r in light.itertuples()]
    fig.add_trace(go.Scatter(x=[columns.index(f"Zone {z}") for z in light.Zone], y=[rows.index(r) for r in light.row],
                             mode="markers", marker=dict(size=60, opacity=0, symbol="square"), text=hover,
                             hovertemplate="%{text}<extra></extra>", showlegend=False))

    # Achsen: Zonen oben, Zeilen links
    fig.update_layout(
        height=160 + 48 * len(rows), plot_bgcolor=SURFACE, paper_bgcolor=SURFACE, font=dict(family=FONT, color=INK),
        margin=dict(l=10, r=10, t=140, b=10),
        xaxis=dict(tickvals=list(range(len(columns))), ticktext=columns, side="top", showgrid=False, zeroline=False,
                   range=[-0.5, len(columns) - 0.5]),
        # automargin: Platz für die Zeilenbeschriftung, auch in schmalen Fenstern
        yaxis=dict(tickvals=list(range(len(rows))), ticktext=rows, showgrid=False, zeroline=False,
                   range=[-0.5, len(rows) - 0.5], automargin=True),
        title=title_layout("Ampel: Welche Pässe kommen besser an?",
                           f"{squad} | Vergleich mit Pässen aus gleicher Zone in gleiche Richtung<br>"
                           "▲ signifikant besser | ● kein klarer Unterschied | ▼ signifikant schlechter | ○ zu wenige Pässe"),
    )
    return fig
