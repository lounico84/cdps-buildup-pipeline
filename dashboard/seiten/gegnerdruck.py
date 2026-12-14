"""Gegnerdruck: Wo setzt uns der Gegner unter Druck, und wie hoch presst er?"""

import streamlit as st

from dashboard.blocks import show_chart, show_table
from src.config import HIGH_PRESS_METRES, MIN_MATCHES, MIN_PASSES
from src.metrics.insights import high_press_sentence
from src.metrics.season import pressure_by_match
from src.visualization.buildup import plot_pressure_heatmap
from src.visualization.charts import plot_match_bars

# Daten aus der Seitenleiste (app.py): Heatmap für die Auswahl, Balken immer für alle Spiele
squad = st.session_state.squad
table = pressure_by_match(st.session_state.season_events, st.session_state.matches, squad)

# Frage und Antwort: hoch pressende Gegner gegenüber den anderen (nur mit genug Daten)
st.header("Wo und wie hoch presst uns der Gegner?")
sentence = high_press_sentence(st.session_state.season, table, squad)
st.markdown(sentence or f"Für den Vergleich mit hoch pressenden Gegnern gibt es zu wenige Spiele oder Ballbesitze "
                        f"(nötig sind {MIN_MATCHES} Spiele und {MIN_PASSES} Ballbesitze pro Gruppe).")

# Hauptgrafik: wo wir unter Druck kommen
show_chart(plot_pressure_heatmap(st.session_state.events, squad))
if table.empty:
    st.stop()

# Daneben: Höhe des Drucks und Anteil in Zone 1 pro Spiel
left, right = st.columns(2)
show_chart(plot_match_bars(
    table, "median", "Wie hoch presst der Gegner?",
    "Median in Metern vom eigenen Tor | kleiner = Gegner presst höher", " m",
    HIGH_PRESS_METRES, f"links davon: hohes Pressing ({HIGH_PRESS_METRES:g} m)"), left)
show_chart(plot_match_bars(
    table, "zone1", "Wie oft kommen wir in Zone 1 unter Druck?",
    "Anteil der eigenen Aktionen unter Druck, die in Zone 1 sind", " %"), right)
st.caption("Die Balken zeigen immer alle Spiele. n = Anzahl eigene Aktionen unter Druck.")

# Gleiche Zahlen als Tabelle
show_table(table[["Label", "n", "median", "zone1"]].round(0).rename(columns={
    "Label": "Spiel", "n": "Aktionen unter Druck", "median": "Median vom eigenen Tor (m)", "zone1": "Davon in Zone 1 (%)",
}))
