"""Spielaufbau: Wie beginnt der Ballbesitz, und über welche Seite kommen wir nach vorne?"""

import pandas as pd
import streamlit as st

from dashboard.blocks import show_chart, show_table
from src.config import POSSESSION_MIN_PASSES
from src.events.possession import add_control
from src.helpers import percent_text
from src.metrics.insights import phase_sentence, side_sentence
from src.metrics.season import start_type_table
from src.visualization.buildup import plot_side_panel
from src.visualization.charts import plot_start_types

# Impect-Phase zu jedem Wert des Schalters
PHASES = {"Offensiv": "IN_POSSESSION", "Transition": "ATTACKING_TRANSITION"}



@st.cache_data
def control_for(folder_name: str, match_id: int | None, _events: pd.DataFrame, _sequences: pd.DataFrame) -> pd.DataFrame:
    """Kontrollierten Aufbau (Definition aus config.py) einmal pro Mannschaft und Spiel berechnen.

    Der Unterstrich bei _events und _sequences sagt Streamlit: diese Tabellen nicht prüfen, Mannschaft und Spiel
    reichen als Schlüssel.
    """
    return add_control(_events, _sequences)


# Daten aus der Seitenleiste (app.py), mit Spalte zone1Outcome für den kontrollierten Aufbau
squad = st.session_state.squad
sequences = control_for(st.session_state.folder_name, st.session_state.match_id, st.session_state.events,
                        st.session_state.sequences)

# Frage und Vergleich Offensiv gegenüber Transition (immer mit allen Ballbesitzen)
st.header("Wie beginnt der Ballbesitz, und über welche Seite kommen wir nach vorne?")
st.markdown(phase_sentence(sequences, squad))

# Schalter für die Phase: filtert alles darunter
choice = st.radio("Phase", ["Alle", "Offensiv", "Transition"], horizontal=True)
if choice != "Alle":
    sequences = sequences[sequences.phase == PHASES[choice]]

# Kennzahl: Anteil der eigenen Ballbesitze ab Zone 1 mit kontrolliertem Aufbau
own_zone1 = sequences[(sequences.squadName == squad) & (sequences.startZone == 1)]
controlled = own_zone1.zone1Outcome == "Kontrollierter Aufbau"
st.metric("Kontrollierter Aufbau", percent_text(controlled.mean()),
          help=f"{controlled.sum()} von {len(own_zone1)} Ballbesitzen ab Zone 1. Kontrolliert heisst: in Zone 2 "
               f"angekommen und danach mindestens {POSSESSION_MIN_PASSES} erfolgreiche Pässe in Folge.")

# Antwort: über welche Seite kommen wir am häufigsten bis Zone 3?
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
st.caption("Pfeildicke = Anteil der Versuche über diese Seite. Mehr dazu im Glossar unter „Seite“.")

# Zahlen pro Starttyp als Tabelle
show_table(types[["startType", "Seite", "n", "zone2", "zone3"]].rename(columns={
    "startType": "Start des Ballbesitzes", "n": "Ballbesitze ab Zone 1", "zone2": "Zone 2 erreicht (%)",
    "zone3": "Zone 3 erreicht (%)",
}))
