"""Spielaufbau: Wie beginnt der Ballbesitz, und über welche Seite kommen wir nach vorne?"""

import streamlit as st

from dashboard.blocks import show_chart, show_table
from src.metrics.insights import side_sentence
from src.metrics.season import start_type_table
from src.visualization.buildup import plot_side_panel
from src.visualization.charts import plot_start_types

# Daten aus der Seitenleiste (app.py)
squad = st.session_state.squad
sequences = st.session_state.sequences

# Frage und Antwort
st.header("Wie beginnt der Ballbesitz, und über welche Seite kommen wir nach vorne?")
st.markdown(side_sentence(sequences, squad))

# Hauptgrafik: Zone 3 erreicht nach Start des Ballbesitzes, wir und Gegner
types = start_type_table(sequences, squad)
if types.empty:
    st.info("Keine Ballbesitze ab Zone 1.")
    st.stop()
show_chart(plot_start_types(types, "zone3", 3))

# Daneben: über welche Seite raus aus Zone 1 und von Zone 2 in Zone 3
left, right = st.columns(2)
show_chart(plot_side_panel(sequences, squad, "zone1"), left)
show_chart(plot_side_panel(sequences, squad, "zone2"), right)
st.caption("Pfeildicke = Anteil der Versuche über diese Seite. „klappen“ = der Versuch kommt an, "
           "„danach in Zone 3“ = der Ballbesitz erreicht später Zone 3.")

# Zahlen pro Starttyp als Tabelle
show_table(types[["startType", "Seite", "n", "zone2", "zone3"]].round(0).rename(columns={
    "startType": "Start des Ballbesitzes", "n": "Ballbesitze ab Zone 1", "zone2": "Zone 2 erreicht (%)",
    "zone3": "Zone 3 erreicht (%)",
}))
