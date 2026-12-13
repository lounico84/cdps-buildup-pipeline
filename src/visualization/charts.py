"""Diagramme ohne Spielfeld mit Plotly: Erfolg nach Druck und Passlänge, Rosendiagramm der Passrichtungen.

Gleiche Farben und Schrift wie die Spielfeld-Grafiken (interactive.py).
"""

import pandas as pd
import plotly.graph_objects as go

from src.metrics.passes import MIN_PASSES
from src.visualization.interactive import FONT, INK, INK_SECONDARY, SURFACE

# Eine Farbe für die Balken, grau für Stufen mit zu wenigen Pässen
BLUE = "#2a78d6"
GREY = "#d6d4cd"
GRID = "#e6e5e0"

# Blau von hell nach dunkel: je mehr Pässe ankommen, desto dunkler
SUCCESS_BLUES = [[0, "#dbe9fb"], [0.5, "#5598e7"], [1, "#0d366b"]]


def subtitle(text: str) -> str:
    """Grauer Untertitel unter dem fetten Titel."""
    return f"<span style='font-size:13px;color:{INK_SECONDARY}'>{text}</span>"


def plot_success_bars(table: pd.DataFrame, title: str, info: str, xlabel: str, reference: float | None = None) -> go.Figure:
    """Erfolgsquote pro Stufe als Balken mit 95 %-Intervall (schwarzer Strich). Erwartet success_by().

    reference: Erfolgsquote aller Pässe in % als gestrichelte Linie (optional).
    Stufen mit weniger als MIN_PASSES Pässen sind grau, weil die Quote dort unsicher ist.
    """
    table = table[table["Pässe"] > 0]
    colors = [BLUE if n >= MIN_PASSES else GREY for n in table["Pässe"]]

    fig = go.Figure(go.Bar(
        x=table.Stufe, y=table["Erfolg (%)"], marker=dict(color=colors, cornerradius=4),
        # Intervall als Fehlerbalken (Abstand nach oben und unten)
        error_y=dict(type="data", array=table["bis (%)"] - table["Erfolg (%)"],
                     arrayminus=table["Erfolg (%)"] - table["von (%)"], color=INK, thickness=1.5, width=6),
        # Beschriftung im Balken: Quote und Anzahl
        text=[f"{s:.0f} %<br>n={n}" for s, n in zip(table["Erfolg (%)"], table["Pässe"])],
        textposition="inside", insidetextanchor="start", textfont=dict(color="white", size=12),
        customdata=table[["Pässe", "von (%)", "bis (%)"]],
        hovertemplate="%{x}<br>%{y:.0f} % angekommen (Intervall %{customdata[1]:.0f}-%{customdata[2]:.0f} %)"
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
        title=dict(text=f"<b>{title}</b><br>{subtitle(info)}", x=0.01, xanchor="left", font=dict(size=18)),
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

    total = int(rose["Pässe"].sum())
    fig.update_layout(
        height=500, paper_bgcolor=SURFACE, font=dict(family=FONT, color=INK), margin=dict(l=80, r=80, t=160, b=90),
        title=dict(text=f"<b>In welche Richtung spielen wir?</b><br>"
                        f"{subtitle(f'{squad} | {total} Pässe<br>Länge = Anzahl Pässe | dunkler = mehr angekommen<br>'
                                    'Wie auf dem Spielfeld: vorwärts = nach rechts (Spielrichtung →)')}",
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
