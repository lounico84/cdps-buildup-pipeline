"""Diagramme ohne Spielfeld mit Plotly: Saisonverlauf, Gegnerdruck pro Spiel, Starttyp, Erfolg nach Druck und
Passlänge, Rosendiagramm der Passrichtungen."""

import pandas as pd
import plotly.graph_objects as go

from src.config import GOALS, MIN_PASSES
from src.metrics.season import THEM, US
from src.visualization.style import (
    BLUE, DARK_BLUE, FONT, GREY, GRID, INK, INK_SECONDARY, OPPONENT, RESULT_STYLE, SUCCESS_BLUES, SURFACE, subtitle,
    title_layout,
)


def base_layout(fig: go.Figure, title: str, info: str, height: int = 460) -> None:
    """Gemeinsames Aussehen der Diagramme: Fläche, Schrift, Titel oben links, feines Gitter."""
    fig.update_layout(
        height=height, plot_bgcolor=SURFACE, paper_bgcolor=SURFACE, font=dict(family=FONT, color=INK),
        margin=dict(l=70, r=20, t=100, b=40), title=title_layout(title, info),
        yaxis=dict(gridcolor=GRID, zeroline=False, automargin=True),
        xaxis=dict(showgrid=False, automargin=True),
    )


def plot_season(table: pd.DataFrame) -> go.Figure:
    """Saisonverlauf: pro Spiel Anteil der Ballbesitze ab Zone 1, die Zone 2 und Zone 3 erreichen.

    Punkte nach Resultat (Farbe und Zeichen), Ziele gestrichelt. Erwartet season_table().
    """
    fig = go.Figure()
    hover = [f"{r.Label}<br>{r.Ausgang}<br>Zone 2: {r.zone2:.0f} % | Zone 3: {r.zone3:.0f} %<br>n={r.n} Ballbesitze ab Zone 1"
             + ("<br>wenige Daten, Wert schwankt stark" if r.n < MIN_PASSES else "")
             for r in table.itertuples()]

    # Je eine Linie für Zone 2 und Zone 3, Name direkt am Ende der Linie
    for column, name, color in [("zone2", "Zone 2", BLUE), ("zone3", "Zone 3", DARK_BLUE)]:
        fig.add_trace(go.Scatter(x=table.Label, y=table[column], mode="lines", line=dict(color=color, width=2),
                                 hoverinfo="skip", showlegend=False))
        fig.add_annotation(x=table.Label.iloc[-1], y=table[column].iloc[-1], text=f"<b>{name}</b>", showarrow=False,
                           xanchor="left", xshift=12, font=dict(size=12, color=color))

        # Ziel als gestrichelte Linie in derselben Farbe
        goal = GOALS[f"{column}_reached"]
        fig.add_hline(y=goal, line=dict(color=color, width=1, dash="dash"), opacity=0.6,
                      annotation_text=f"Ziel {name}: {goal} %", annotation_position="top left",
                      annotation_font=dict(size=11, color=color))

    # Punkte nach Resultat (Legende: Sieg, Unentschieden, Niederlage)
    for result, style in RESULT_STYLE.items():
        part = table.Ausgang == result
        if not part.any():
            continue
        for column in ["zone2", "zone3"]:
            fig.add_trace(go.Scatter(
                x=table.Label[part], y=table[column][part], mode="markers", name=result, legendgroup=result,
                showlegend=column == "zone2",
                marker=dict(color=style["color"], symbol=style["symbol"], size=12, line=dict(color=SURFACE, width=2)),
                text=[h for h, p in zip(hover, part) if p], hovertemplate="%{text}<extra></extra>",
            ))

    base_layout(fig, "Wie weit kommen wir in jedem Spiel?",
                f"Anteil der Ballbesitze ab Zone 1, die Zone 2 bzw. Zone 3 erreichen | {len(table)} Spiele | "
                "Zeichen = Resultat", height=480)
    fig.update_layout(legend=dict(orientation="h", y=1.02, x=1, xanchor="right", yanchor="bottom"),
                      yaxis=dict(range=[0, 100], ticksuffix=" %"), xaxis=dict(tickangle=-30),
                      margin=dict(r=70))
    return fig


def plot_match_bars(table: pd.DataFrame, column: str, title: str, info: str, unit: str,
                    line: float | None = None, line_label: str = "") -> go.Figure:
    """Ein liegender Balken pro Spiel (erstes Spiel oben), Wert und n neben dem Balken, optional eine Linie."""
    fig = go.Figure(go.Bar(
        y=table.Label, x=table[column], orientation="h", marker=dict(color=BLUE, cornerradius=4),
        text=[f"{v:.0f}{unit} | n={n}" for v, n in zip(table[column], table.n)],
        textposition="outside", textfont=dict(color=INK_SECONDARY, size=11), cliponaxis=False,
        hovertemplate="%{y}<br>%{x:.0f}" + unit + "<extra></extra>",
    ))
    # Senkrechte gestrichelte Linie (z. B. Grenze für hohes Pressing), beschriftet über dem Diagramm
    if line is not None:
        fig.add_vline(x=line, line=dict(color=INK, width=1.5, dash="dash"), layer="below", annotation_text=line_label,
                      annotation_position="top", annotation_font=dict(size=11, color=INK))
    base_layout(fig, title, info, height=120 + 34 * len(table))
    fig.update_layout(bargap=0.3, margin=dict(r=90, t=120),
                      yaxis=dict(autorange="reversed", gridcolor=None, showgrid=False),
                      xaxis=dict(showgrid=True, gridcolor=GRID, ticksuffix=unit, rangemode="tozero"))
    return fig


def plot_start_types(table: pd.DataFrame, column: str, zone: int) -> go.Figure:
    """Pro Starttyp: Anteil der Ballbesitze ab Zone 1, die diese Zone erreichen. Wir blau, Gegner grau.

    Liegende Balken, Wert und n daneben. Erwartet start_type_table(). column: "zone2" oder "zone3".
    """
    fig = go.Figure()
    for side, color in [(US, BLUE), (THEM, OPPONENT)]:
        part = table[table.Seite == side]
        fig.add_trace(go.Bar(
            y=part.startType.astype(str), x=part[column], orientation="h", name="Wir" if side == US else "Gegner",
            marker=dict(color=color, cornerradius=4),
            text=[f"{v:.0f} % | n={n}" for v, n in zip(part[column], part.n)], textposition="outside",
            textfont=dict(color=INK_SECONDARY, size=11), cliponaxis=False,
            hovertemplate="%{y}<br>%{x:.0f} % erreichen Zone " + str(zone) + "<extra></extra>",
        ))
    base_layout(fig, f"Zone {zone} erreicht nach Start des Ballbesitzes",
                "Ballbesitze ab Zone 1 | wir blau, Gegner grau | n = Anzahl Ballbesitze", height=460)
    fig.update_layout(barmode="group", bargap=0.25, bargroupgap=0.08, margin=dict(r=90),
                      xaxis=dict(range=[0, 100], ticksuffix=" %", showgrid=True, gridcolor=GRID),
                      # Erster Starttyp oben, Wir über Gegner
                      yaxis=dict(autorange="reversed", showgrid=False), legend=dict(traceorder="normal",
                      orientation="h", y=-0.12, x=0, xanchor="left"))
    return fig


def plot_success_bars(table: pd.DataFrame, title: str, info: str, xlabel: str, reference: float | None = None) -> go.Figure:
    """Erfolgsquote pro Stufe als Balken mit Unsicherheitsbereich (95 %-Intervall, schwarzer Strich). Erwartet success_by().

    reference: Erfolgsquote aller Pässe in % als gestrichelte Linie (optional).
    Stufen mit weniger als MIN_PASSES Pässen sind grau, weil die Quote dort unsicher ist.
    """
    table = table[table["Pässe"] > 0]
    colors = [BLUE if n >= MIN_PASSES else GREY for n in table["Pässe"]]

    fig = go.Figure(go.Bar(
        x=table.Stufe, y=table["Erfolg (%)"], marker=dict(color=colors, cornerradius=4),
        # Unsicherheitsbereich als Fehlerbalken (Abstand nach oben und unten)
        error_y=dict(type="data", array=table["bis (%)"] - table["Erfolg (%)"],
                     arrayminus=table["Erfolg (%)"] - table["von (%)"], color=INK, thickness=1.5, width=6),
        # Beschriftung im Balken: Quote und Anzahl
        text=[f"{s:.0f} %<br>n={n}" for s, n in zip(table["Erfolg (%)"], table["Pässe"])],
        textposition="inside", insidetextanchor="start", textfont=dict(color="white", size=12),
        customdata=table[["Pässe", "von (%)", "bis (%)"]],
        hovertemplate="%{x}<br>%{y:.0f} % angekommen (Unsicherheitsbereich %{customdata[1]:.0f} bis %{customdata[2]:.0f} %)"
                      "<br>%{customdata[0]} Pässe<extra></extra>",
    ))

    # Gestrichelte Linie: Erfolgsquote aller Pässe zum Vergleich
    if reference is not None:
        fig.add_hline(y=reference, line=dict(color=INK_SECONDARY, width=1.5, dash="dash"),
                      annotation_text=f"alle Pässe {reference:.0f} %", annotation_position="top right",
                      annotation_font=dict(size=12, color=INK_SECONDARY))

    fig.update_layout(
        height=500, plot_bgcolor=SURFACE, paper_bgcolor=SURFACE, font=dict(family=FONT, color=INK),
        # Links genug Platz für Achsentitel und Prozentwerte
        margin=dict(l=70, r=10, t=100, b=40), bargap=0.25, showlegend=False,
        title=title_layout(title, info),
        xaxis=dict(title=dict(text=xlabel, standoff=12), showgrid=False, automargin=True),
        yaxis=dict(title=dict(text="angekommen", standoff=8), range=[0, 100], gridcolor=GRID, zeroline=False,
                   ticksuffix=" %", automargin=True),
    )
    return fig


def plot_angle_rose(rose: pd.DataFrame, squad: str) -> go.Figure:
    """Rosendiagramm: Länge eines Sektors = Anzahl Pässe in diese Richtung, Farbe = Anteil angekommen.

    Ausrichtung wie auf dem Spielfeld: vorwärts zeigt nach rechts (Spielrichtung →), links nach oben.
    Erwartet angle_rose().
    """
    width = 360 / len(rose)
    hover = [f"{d:.1f} Grad<br>{n} Pässe ({a:.0f} %)<br>{s:.0f} % angekommen<br>Länge Median {m:.0f} m"
             if n else f"{d:.1f} Grad<br>keine Pässe"
             for d, n, a, s, m in zip(rose["Richtung (Grad)"], rose["Pässe"], rose["Anteil (%)"],
                                      rose["Erfolg (%)"], rose["Länge Median (m)"])]

    fig = go.Figure(go.Barpolar(
        theta=rose["Richtung (Grad)"], r=rose["Pässe"], width=[width * 0.92] * len(rose),
        marker=dict(color=rose["Erfolg (%)"].fillna(0), colorscale=SUCCESS_BLUES, cmin=40, cmax=100,
                    line=dict(color=SURFACE, width=1),
                    # Farbskala waagrecht unter dem Diagramm, damit sie keine Beschriftung überdeckt
                    colorbar=dict(title=dict(text="angekommen", side="bottom"), orientation="h", thickness=10, len=0.6,
                                  x=0.5, xanchor="center", y=-0.1, yanchor="top", ticksuffix=" %")),
        text=hover, hovertemplate="%{text}<extra></extra>",
    ))

    # Titel und Untertitel zuerst als Text zusammensetzen
    total = int(rose["Pässe"].sum())
    info = (f"{squad} | {total} Pässe<br>Länge = Anzahl Pässe | dunkler = mehr angekommen<br>"
            "Wie auf dem Spielfeld: vorwärts = nach rechts (Spielrichtung →)")
    title = "<b>In welche Richtung spielen wir?</b><br>" + subtitle(info)
    fig.update_layout(
        height=500, paper_bgcolor=SURFACE, font=dict(family=FONT, color=INK), margin=dict(l=80, r=80, t=160, b=90),
        title=dict(text=title,
                   # Titel ganz oben verankern, damit die Untertitel nicht ins Diagramm rutschen
                   x=0.01, xanchor="left", y=0.96, yanchor="top", font=dict(size=18)),
        polar=dict(
            bgcolor=SURFACE,
            # 0 Grad rechts, Gegenuhrzeigersinn: 90 Grad (links aus Sicht des Teams) oben, wie auf dem Spielfeld
            angularaxis=dict(rotation=0, direction="counterclockwise", gridcolor=GRID,
                             tickvals=[0, 45, 90, 135, 180, 225, 270, 315],
                             ticktext=["vorwärts", "", "links", "", "rückwärts", "", "rechts", ""]),
            # Anzahl Pässe auf der Diagonale (45 Grad), damit sie die Beschriftung "links" nicht überdeckt
            radialaxis=dict(gridcolor=GRID, showticklabels=True, tickfont=dict(size=10, color=INK_SECONDARY), angle=45,
                            tickangle=45),
        ),
    )
    return fig


def overall_success(passes: pd.DataFrame) -> float | None:
    """Erfolgsquote aller Pässe in % (für die Vergleichslinie), None wenn keine Pässe."""
    values = passes.passSuccess.dropna()
    return float(values.astype(float).mean() * 100) if len(values) else None
