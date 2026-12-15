"""Saisonverlauf: Wie weit kommen wir in jedem Spiel? Zeigt immer alle Spiele."""

import streamlit as st

from dashboard.blocks import show_chart, show_table
from src.config import MIN_PASSES
from src.metrics.insights import season_sentence
from src.metrics.season import season_table
from src.visualization.charts import plot_season

# Daten aus der Seitenleiste (app.py), hier immer die ganze Saison
table = season_table(st.session_state.season, st.session_state.matches, st.session_state.squad)

# Frage und Antwort
st.header("Wie entwickeln wir uns über die Saison?")
if table.empty:
    st.info("Keine Spiele mit Ballbesitzen ab Zone 1.")
    st.stop()
st.markdown(season_sentence(table, st.session_state.goal_values))

# Hauptgrafik, darunter der Hinweis auf Spiele mit wenigen Ballbesitzen
show_chart(plot_season(table, st.session_state.goal_values))
few = table[table.n < MIN_PASSES]
st.caption("Zeigt immer alle Spiele, unabhängig von der Auswahl in der Seitenleiste."
           + (f" Wenige Daten (unter {MIN_PASSES} Ballbesitze ab Zone 1): {', '.join(few.Label)}." if len(few) else ""))

# Gleiche Zahlen als Tabelle
show_table(table[["Label", "Ausgang", "n", "zone2", "zone3"]].rename(columns={
    "Label": "Spiel", "n": "Ballbesitze ab Zone 1", "zone2": "Zone 2 erreicht (%)", "zone3": "Zone 3 erreicht (%)",
}))
