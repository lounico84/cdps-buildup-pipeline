"""Gegnerdruck: Wo, wann und wie hoch setzt uns der Gegner unter Druck?"""

import streamlit as st

from dashboard.blocks import show_chart, show_table
from src.config import HIGH_PRESS_METRES, MIN_MATCHES, MIN_PASSES
from src.metrics.insights import high_press_sentence, pressure_time_sentence
from src.metrics.season import pressure_by_match, pressure_time_base, pressure_time_table
from src.visualization.buildup import plot_pressure_heatmap
from src.visualization.charts import plot_match_bars, plot_pressure_time

# Daten aus der Seitenleiste (app.py): Heatmap und erster Druck für die Auswahl, Pressinghöhe immer für alle Spiele
squad = st.session_state.squad
table = pressure_by_match(st.session_state.season_events, st.session_state.matches, squad)

# Frage und Antwort: hoch pressende Gegner gegenüber den anderen (nur mit genug Daten)
st.header("Wo, wann und wie hoch presst uns der Gegner?")
sentence = high_press_sentence(st.session_state.season, table, squad)
st.markdown(sentence or f"Für den Vergleich mit hoch pressenden Gegnern gibt es zu wenige Spiele oder Ballbesitze "
                        f"(nötig sind {MIN_MATCHES} Spiele und {MIN_PASSES} Ballbesitze pro Gruppe).")

# Hauptgrafik: wo wir unter Druck kommen
show_chart(plot_pressure_heatmap(st.session_state.events, squad))

# Wann kommt der erste Druck? Für das gewählte Spiel, ohne Ballbesitze nach Ballgewinn
base = pressure_time_base(st.session_state.sequences, squad)
st.markdown(pressure_time_sentence(base))
if table.empty:
    st.stop()

# Nebeneinander: Höhe des Drucks pro Spiel und Zeit bis zum ersten Druck
left, right = st.columns(2)
show_chart(plot_match_bars(
    table, "median", "Wie hoch presst der Gegner?",
    # Kurze Zeilen, damit in der schmalen Spalte nichts abgeschnitten wird
    f"Median in Metern vom eigenen Tor<br>Strich bei {HIGH_PRESS_METRES:g} m<br>kürzere Balken = hohes Pressing", " m",
    HIGH_PRESS_METRES), left)
show_chart(plot_pressure_time(pressure_time_table(base), len(base)), right)
st.caption("Erster Druck: ohne Ballbesitze nach Ballgewinn, weil dort schon die Balleroberung als Druck zählt. "
           "Kein Druck heisst oft, dass der Ball vorher weg war. Die Pressinghöhe zeigt immer alle Spiele, "
           "n = Anzahl eigene Aktionen unter Druck.")

# Pressinghöhe als Tabelle
show_table(table[["Label", "n", "median"]].rename(columns={
    "Label": "Spiel", "n": "Aktionen unter Druck", "median": "Median vom eigenen Tor (m)",
}))
