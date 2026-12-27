"""Spielaufbau: Wie kommen wir raus aus Zone 1 und in Zone 3? Mit welcher Aktion und über welche Seite?"""

import pandas as pd
import streamlit as st

from dashboard.blocks import show_chart, show_table
from src.config import MIN_PASSES, POSSESSION_MIN_PASSES
from src.events.possession import add_control
from src.helpers import percent_text
from src.metrics.insights import patience_sentence, phase_sentence, side_sentence
from src.metrics.routes import exit_by_action, total_over_matches, zone3_by_action
from src.metrics.season import start_type_table
from src.visualization.buildup import plot_side_panel
from src.visualization.charts import plot_attempts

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
st.header("Wie kommen wir raus aus Zone 1 und in Zone 3?")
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

if own_zone1.empty:
    st.info("Keine Ballbesitze ab Zone 1.")
    st.stop()

# Nebeneinander: mit welcher Aktion raus aus Zone 1 und von Zone 2 in Zone 3 (nur unsere Mannschaft)
own = sequences[sequences.squadName == squad]
exits = total_over_matches(exit_by_action(own), "Aktion")
entries = total_over_matches(zone3_by_action(own), "Aktion")
left, right = st.columns(2)
show_chart(plot_attempts(exits, "Kein Versuch nach vorne", "Raus aus Zone 1",
                         f"{exits.Ballbesitze.sum()} Ballbesitze ab Zone 1<br>blau = klappt, hellgrau = klappt nicht"),
           left)
show_chart(plot_attempts(entries, "Kein Versuch in Zone 3", "Von Zone 2 in Zone 3",
                         f"{entries.Ballbesitze.sum()} Ballbesitze mit Ball in Zone 2<br>"
                         "blau = klappt, hellgrau = klappt nicht"), right)
st.caption(f"Balkenlänge = Anzahl Versuche. Quote = Anteil, der klappt, ab {MIN_PASSES} Versuchen.")

# Geduldiger Aufbau: mehr Pässe in Zone 1 vor dem ersten Versuch nach vorne?
st.markdown(patience_sentence(sequences, squad))

# Antwort: über welche Seite kommen wir am häufigsten bis Zone 3?
st.markdown(side_sentence(sequences, squad))

# Nebeneinander: über welche Seite raus aus Zone 1 und von Zone 2 in Zone 3
left, right = st.columns(2)
show_chart(plot_side_panel(sequences, squad, "zone1"), left)
show_chart(plot_side_panel(sequences, squad, "zone2"), right)
st.caption("Pfeildicke = Anteil der Versuche über diese Seite. Mehr dazu im Glossar unter „Seite“.")

# Zahlen pro Starttyp als Tabelle zum Aufklappen
types = start_type_table(sequences, squad)
show_table(types[["startType", "Seite", "n", "zone2", "zone3"]].rename(columns={
    "startType": "Start des Ballbesitzes", "n": "Ballbesitze ab Zone 1", "zone2": "Zone 2 erreicht (%)",
    "zone3": "Zone 3 erreicht (%)",
}))
