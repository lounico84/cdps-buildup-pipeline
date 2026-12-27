"""Übersicht: Wie oft kommen wir von Zone 1 nach vorne? Ein Satz, zwei Kennzahlen und ein Trichter."""

import pandas as pd
import streamlit as st

from dashboard.blocks import show_chart
from src.helpers import percent_text
from src.metrics.insights import overview_sentence
from src.metrics.season import team_rates
from src.visualization.charts import plot_funnel

# Daten aus der Seitenleiste (app.py): gewählte Spiele und ganze Saison
squad = st.session_state.squad
rates = team_rates(st.session_state.sequences, squad)
season = team_rates(st.session_state.season, squad)
single_match = st.session_state.match_id is not None
# Text unter dem Pfeil, nur bei einem einzelnen Spiel
delta_text = "Prozentpunkte zum Saisonschnitt" if single_match else None


def difference(ours: float, season_value: float) -> int | None:
    """Unterschied zum Saisonschnitt in Prozentpunkten, nur bei einem einzelnen Spiel (sonst kein Pfeil)."""
    if not single_match or pd.isna(ours) or pd.isna(season_value):
        return None
    return round((ours - season_value) * 100)


# Frage und Antwort
st.header("Wie oft kommen wir von Zone 1 nach vorne?")
st.markdown(overview_sentence(rates))
if rates["n"] == 0:
    st.info("Keine Ballbesitze ab Zone 1.")
    st.stop()

# Zwei Kennzahlen, Anzahl im Fragezeichen, bei einem Spiel mit Unterschied zum Saisonschnitt
col1, col2 = st.columns(2)
col1.metric("Zone 2 erreicht", percent_text(rates["zone2"]), delta=difference(rates["zone2"], season["zone2"]),
            delta_description=delta_text,
            help=f"{rates['zone2_n']} von {rates['n']} Ballbesitzen ab Zone 1.")
col2.metric("Zone 3 erreicht", percent_text(rates["zone3"]), delta=difference(rates["zone3"], season["zone3"]),
            delta_description=delta_text,
            help=f"{rates['zone3_n']} von {rates['n']} Ballbesitzen ab Zone 1.")

# Trichter: wie viele kommen wie weit?
show_chart(plot_funnel(rates, squad))
st.caption("Gezählt werden Ballbesitze, die in Zone 1 (eigenes Drittel) beginnen. Bei einem einzelnen Spiel zeigt "
           "der Pfeil den Unterschied zum Saisonschnitt.")
