"""Grafiken zu den Pässen: Passpfeile, Passströme und Ampel als Balken pro Zone."""

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from src.helpers import direction_text, minute, percent_text
from src.metrics.passes import CATEGORY_WORDS
from src.visualization.pitch import X_EDGES, Y_EDGES, Y_NAMES, add_teams, pitch_figure, zone_of
from src.visualization.style import (
    FLOW_BLUES, FLOW_STEPS, FONT, GRID, INK, LIGHT_COLORS, OUTCOME_STYLE, SURFACE, title_layout,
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
    arrived = percent_text(passes.passSuccess.astype(float).mean() if len(passes) else float("nan"))
    add_teams(fig, squad, opponent)
    fig.update_layout(
        title=title_layout("Wohin spielen wir die Pässe?",
                           f"{squad} | {len(passes)} Pässe | {arrived} beim Mitspieler angekommen | Spielrichtung →<br>"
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
                          n=len(part), angle=np.arctan2(sin, cos),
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
    hover = [f"Zone {c.zone} | {c.side}<br>{c.n} Pässe | {percent_text(c.success)} angekommen<br>"
             f"meist {direction_text(np.rad2deg(c.angle))}"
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


# Passarten von oben nach unten: Richtung, dann Kategorie
LIGHT_ROWS = [(direction, category) for direction in ["vorwärts", "seitlich", "rückwärts"]
              for category in ["zur Mitte", "nach aussen", "gleiche Breite"]]
# Wort am Balken, damit die Bedeutung nicht nur an der Farbe hängt
LIGHT_WORDS = {"grün": " | öfter", "rot": " | seltener", "gelb": "", "grau": " | zu wenige Pässe"}


def plot_pass_light(light: pd.DataFrame, zone: int, squad: str) -> go.Figure:
    """Ampel einer Zone als Balken: Anteil angekommen pro Passart.

    Strich = alle Pässe aus dieser Zone in dieselbe Richtung (der Vergleich). Grün = kommt klar öfter an,
    rot = klar seltener, grau = kein klarer Unterschied oder zu wenige Pässe. Erwartet pass_light().
    """
    part = light[light.Zone == zone].copy()
    part["order"] = [LIGHT_ROWS.index((r.Richtung, r.Kategorie)) for r in part.itertuples()]
    part = part.sort_values("order")
    labels = [f"{r.Richtung.capitalize()} {CATEGORY_WORDS[r.Kategorie]}" for r in part.itertuples()]

    # Ein Balken pro Passart, Wert, n und Wort im Balken (weiss auf grün und rot), damit der Strich nichts verdeckt
    fig = go.Figure(go.Bar(
        y=labels, x=part["Erfolg (%)"], orientation="h", showlegend=False,
        marker=dict(color=[LIGHT_COLORS[a] for a in part.Ampel], cornerradius=4),
        text=[f"{value:.0f} % | n={n}{LIGHT_WORDS[light]}"
              for value, n, light in zip(part["Erfolg (%)"], part["Pässe"], part.Ampel)],
        textposition="inside", insidetextanchor="start", constraintext="none",
        textfont=dict(color=["white" if a in ("grün", "rot") else INK for a in part.Ampel], size=11),
        customdata=part[["Intervall (%)", "Vergleich (%)"]],
        hovertemplate="%{y}<br>%{x:.0f} % angekommen (Unsicherheitsbereich %{customdata[0]} %)<br>"
                      "Vergleich: %{customdata[1]:.0f} %<extra></extra>",
    ))

    # Strich beim Vergleich: alle Pässe aus dieser Zone in dieselbe Richtung
    fig.add_trace(go.Scatter(
        y=labels, x=part["Vergleich (%)"], mode="markers", showlegend=False, hoverinfo="skip",
        marker=dict(symbol="line-ns", size=24, color=INK, line=dict(color=INK, width=2)),
    ))

    fig.update_layout(
        height=150 + 36 * len(part), plot_bgcolor=SURFACE, paper_bgcolor=SURFACE, font=dict(family=FONT, color=INK),
        margin=dict(l=10, r=20, t=90, b=30), bargap=0.3,
        xaxis=dict(range=[0, 100], ticksuffix=" %", gridcolor=GRID, zeroline=False),
        yaxis=dict(autorange="reversed", automargin=True),
        title=title_layout(f"Zone {zone}: Welche Pässe kommen öfter an?",
                           f"{squad} | Strich = alle Pässe aus Zone {zone} in dieselbe Richtung | "
                           "grün = klar öfter, rot = klar seltener"),
    )
    return fig
