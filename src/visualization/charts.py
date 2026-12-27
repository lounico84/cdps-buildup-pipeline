"""Diagramme ohne Spielfeld mit Plotly: Saisonverlauf, Gegnerdruck pro Spiel, Versuche pro Aktion, Erfolg nach Druck."""

import pandas as pd
import plotly.graph_objects as go

from src.config import ACTION_CATEGORIES, MIN_PASSES
from src.visualization.style import (
    BLUE, DARK_BLUE, GREY, GRID, INK, INK_SECONDARY, OPPONENT, RESULT_STYLE, SURFACE, apply_layout,
    bar_height,
)


def plot_season(table: pd.DataFrame) -> go.Figure:
    """Saisonverlauf: pro Spiel Anteil der Ballbesitze ab Zone 1, die Zone 2 und Zone 3 erreichen.

    Punkte nach Resultat (Farbe und Zeichen). Erwartet season_table().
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

    apply_layout(fig, "Wie weit kommen wir in jedem Spiel?",
                 f"Anteil der Ballbesitze ab Zone 1, die Zone 2 bzw. Zone 3 erreichen | {len(table)} Spiele | "
                 "Zeichen = Resultat", right=70)
    fig.update_layout(legend=dict(orientation="h", y=1.02, x=1, xanchor="right", yanchor="bottom"),
                      yaxis=dict(range=[0, 100], ticksuffix=" %", gridcolor=GRID, zeroline=False, automargin=True),
                      xaxis=dict(tickangle=-30, showgrid=False, automargin=True))
    return fig


def plot_match_bars(table: pd.DataFrame, column: str, title: str, info: str, unit: str,
                    line: float | None = None) -> go.Figure:
    """Ein liegender Balken pro Spiel (erstes Spiel oben), Wert und n im Balken, optional eine gestrichelte
    Linie (ihre Bedeutung gehört in den Untertitel info)."""
    fig = go.Figure(go.Bar(
        y=table.Label, x=table[column], orientation="h", marker=dict(color=BLUE, cornerradius=4),
        text=[f"{v:.0f}{unit} | n={n}" for v, n in zip(table[column], table.n)],
        textposition="inside", insidetextanchor="start", textfont=dict(color="white", size=11),
        hovertemplate="%{y}<br>%{x:.0f}" + unit + "<extra></extra>",
    ))
    # Senkrechte gestrichelte Linie (z. B. Grenze für hohes Pressing)
    if line is not None:
        fig.add_vline(x=line, line=dict(color=INK, width=1.5, dash="dash"), layer="below")
    apply_layout(fig, title, info, bar_height(len(table)))
    # ticksuffix: etwas Abstand zwischen Beschriftung und Balken
    fig.update_layout(bargap=0.3, yaxis=dict(autorange="reversed", showgrid=False, automargin=True, ticksuffix="  "),
                      xaxis=dict(showgrid=True, gridcolor=GRID, ticksuffix=unit, rangemode="tozero"))
    return fig


def plot_attempts(totals: pd.DataFrame, missing: str, title: str, info: str) -> go.Figure:
    """Versuche pro Aktion als liegende Balken: Länge = Anzahl Versuche, blau klappt, hellgrau klappt nicht.

    Am Balken Quote und n, unter MIN_PASSES Versuchen nur n. Ballbesitze ohne Versuch (missing) als grauer
    Balken zuunterst. Reihenfolge wie ACTION_CATEGORIES. Erwartet total_over_matches() mit label "Aktion".
    """
    # Feste Reihenfolge, "kein Versuch" zuunterst
    order = [a for a in ACTION_CATEGORIES + [missing] if a in set(totals.Aktion)]
    totals = totals.set_index("Aktion").loc[order].reset_index()
    tried = totals.Aktion != missing
    fails = totals.Ballbesitze - totals.klappt
    # Kurzer Name für den grauen Balken, damit er neben dem schmalen Diagramm Platz hat
    labels = totals.Aktion.where(tried, "Kein Versuch")

    # Text am Balken: Quote und n, bei wenigen Versuchen und ohne Versuch nur n
    texts = [f"{k / n * 100:.0f} % | n={n}" if t and n >= MIN_PASSES else f"n={n}"
             for k, n, t in zip(totals.klappt, totals.Ballbesitze, tried)]

    fig = go.Figure()
    # Blau: Versuch klappt (bei "kein Versuch" 0)
    fig.add_trace(go.Bar(
        y=labels, x=totals.klappt.where(tried, 0), orientation="h", marker=dict(color=BLUE),
        customdata=totals.Ballbesitze, hovertemplate="%{y}<br>%{x} von %{customdata} klappen<extra></extra>",
    ))
    # Hellgrau: Versuch klappt nicht. "Kein Versuch" ganzer Balken in dunklerem Grau, Text am Ende
    fig.add_trace(go.Bar(
        y=labels, x=fails.where(tried, totals.Ballbesitze), orientation="h",
        marker=dict(color=[GREY if t else OPPONENT for t in tried], cornerradius=4),
        text=texts, textposition="outside", textfont=dict(color=INK_SECONDARY, size=11), cliponaxis=False,
        customdata=totals.Ballbesitze,
        hovertext=["klappen nicht" if t else "Ballbesitze ohne Versuch" for t in tried],
        hovertemplate="%{y}<br>%{x} %{hovertext}<extra></extra>",
    ))
    apply_layout(fig, title, info, bar_height(len(totals)), right=90)
    fig.update_layout(barmode="stack", bargap=0.3, showlegend=False,
                      # Wenige Zahlen auf der Achse, damit sie im schmalen Diagramm waagrecht bleiben
                      xaxis=dict(showgrid=True, gridcolor=GRID, rangemode="tozero", nticks=4, tickangle=0),
                      yaxis=dict(autorange="reversed", showgrid=False, automargin=True, ticksuffix="  "))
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

    apply_layout(fig, title, info)
    fig.update_layout(
        bargap=0.25, showlegend=False,
        xaxis=dict(title=dict(text=xlabel, standoff=12), showgrid=False, automargin=True),
        yaxis=dict(title=dict(text="angekommen", standoff=8), range=[0, 100], gridcolor=GRID, zeroline=False,
                   ticksuffix=" %", automargin=True),
    )
    return fig


def overall_success(passes: pd.DataFrame) -> float | None:
    """Erfolgsquote aller Pässe in % (für die Vergleichslinie), None wenn keine Pässe."""
    values = passes.passSuccess.dropna()
    return float(values.astype(float).mean() * 100) if len(values) else None
