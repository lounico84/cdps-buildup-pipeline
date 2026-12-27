"""Spielaufbau: Wie kommen wir raus aus Zone 1 und in Zone 3? Mit welcher Aktion und über welche Seite?"""

import pandas as pd
import streamlit as st

from dashboard.blocks import show_chart, show_table
from src.config import MIN_PASSES, POSSESSION_MIN_PASSES
from src.events.possession import add_control
from src.helpers import percent_text
from src.metrics.buildup import after_regain
from src.metrics.insights import patience_sentence, side_sentence, start_sentence
from src.metrics.routes import total_over_matches
from src.metrics.season import start_type_table
from src.visualization.buildup import plot_side_panel
from src.visualization.charts import plot_attempts


@st.cache_data
def control_for(folder_name: str, match_id: int | None, _events: pd.DataFrame, _sequences: pd.DataFrame) -> pd.DataFrame:
    """Kontrollierten Aufbau (Definition aus config.py) einmal pro Mannschaft und Spiel berechnen.

    Der Unterstrich bei _events und _sequences sagt Streamlit: diese Tabellen nicht prüfen, Mannschaft und Spiel
    reichen als Schlüssel.
    """
    return add_control(_events, _sequences)


# Daten aus der Seitenleiste (app.py), mit Spalte zone1Outcome für den kontrollierten Aufbau.
# Nur Ballbesitze ab Zone 1, damit alles auf der Seite dieselbe Grundlage hat (auch von Zone 2 in Zone 3)
squad = st.session_state.squad
sequences = control_for(st.session_state.folder_name, st.session_state.match_id, st.session_state.events,
                        st.session_state.sequences)
sequences = sequences[sequences.startZone == 1]

# Frage und Vergleich geordneter Start gegenüber Ballgewinn (immer mit beiden Gruppen, vor dem Schalter)
st.header("Wie kommen wir raus aus Zone 1 und in Zone 3?")
st.markdown(start_sentence(sequences, squad))

# Schalter für den Start des Ballbesitzes: filtert alles darunter
choice = st.radio("Start des Ballbesitzes", ["Alle", "Geordnet", "Nach Ballgewinn"], horizontal=True)
if choice == "Geordnet":
    sequences = sequences[~after_regain(sequences)]
elif choice == "Nach Ballgewinn":
    sequences = sequences[after_regain(sequences)]

# Kennzahl: Anteil der eigenen Ballbesitze ab Zone 1 mit kontrolliertem Aufbau
own_zone1 = sequences[sequences.squadName == squad]
controlled = own_zone1.zone1Outcome == "Kontrollierter Aufbau"
st.metric("Kontrollierter Aufbau", percent_text(controlled.mean()),
          help=f"{controlled.sum()} von {len(own_zone1)} Ballbesitzen ab Zone 1. Kontrolliert heisst: in Zone 2 "
               f"angekommen und danach mindestens {POSSESSION_MIN_PASSES} erfolgreiche Pässe in Folge.")

if own_zone1.empty:
    st.info("Keine Ballbesitze ab Zone 1.")
    st.stop()

# Nebeneinander: mit welcher Aktion raus aus Zone 1 und von Zone 2 in Zone 3 (nur unsere Mannschaft)
in_zone2 = own_zone1[own_zone1.inZone2]
exits = total_over_matches(own_zone1, "exitCategory", "exitSuccess")
entries = total_over_matches(in_zone2, "zone3EntryCategory", "zone3EntrySuccess")
colors = "blau = klappt, hellgrau = klappt nicht"
left, right = st.columns(2)
# "ohne Versuch" auf eigener Zeile, damit in den schmalen Spalten nichts abgeschnitten wird
show_chart(plot_attempts(exits, "Raus aus Zone 1", f"{len(own_zone1)} Ballbesitze<br>"
                         f"{own_zone1.exitCategory.isna().sum()} ohne Versuch nach vorne<br>{colors}"), left)
show_chart(plot_attempts(entries, "Von Zone 2 in Zone 3", f"{len(in_zone2)} Ballbesitze<br>"
                         f"{in_zone2.zone3EntryCategory.isna().sum()} ohne Versuch in Zone 3<br>{colors}"), right)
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
