"""Ballbesitz-Definition: Wann gilt eine Zone als kontrolliert? Mit Schiebereglern zum Ausprobieren."""

import pandas as pd
import streamlit as st

from dashboard.blocks import show_insights
from src.config import POSSESSION_MIN_PASSES, POSSESSION_MIN_SECONDS
from src.events.possession import add_control, control_stats
from src.helpers import percent_text
from src.metrics.insights import possession_insights
from src.metrics.possession import compare_definitions, zone1_outcomes

# Daten aus der Seitenleiste (app.py)
squad = st.session_state.squad
sequences = st.session_state.sequences
events = st.session_state.events


@st.cache_data
def stats_for(folder_name: str, match_id: int | None, _events: pd.DataFrame) -> pd.DataFrame:
    """Pass-Serien und Zeiten pro Ballbesitz einmal pro Mannschaft und Spiel berechnen.

    Der Unterstrich bei _events sagt Streamlit: diese Tabelle nicht prüfen, Mannschaft und Spiel reichen als Schlüssel.
    """
    return control_stats(_events)


# Erklärung
st.header("Ballbesitz-Definition")
st.markdown(
    "**Wann gilt eine Zone als kontrolliert?** Nach der Ankunft in der Zone braucht es mindestens so viele "
    "aufeinanderfolgende erfolgreiche Pässe ab dieser Zone (0 = Zone nur erreicht), optional zusätzlich eine "
    "Mindestzeit mit Ball. Die Definition ist mit dem FC St. Gallen abzustimmen."
)

# Schieberegler für die Definition (Standard aus config.py)
left, right = st.columns(2)
min_passes = left.slider("Aufeinanderfolgende erfolgreiche Pässe", min_value=0, max_value=5, value=POSSESSION_MIN_PASSES)
seconds_choice = right.select_slider(
    "Mindestzeit mit Ball nach Ankunft (Sekunden)", options=["keine", 3, 5, 10, 15],
    value="keine" if POSSESSION_MIN_SECONDS is None else POSSESSION_MIN_SECONDS,
)
min_seconds = None if seconds_choice == "keine" else seconds_choice

# Kontrolle mit dieser Definition
stats = stats_for(st.session_state.folder_name, st.session_state.match_id, events)
controlled = add_control(events, sequences, min_passes, min_seconds, stats)
own_zone1 = controlled[(controlled.squadName == squad) & (controlled.startZone == 1)]

# Erreicht gegenüber kontrolliert, für Zone 2 und Zone 3
n = len(own_zone1)
col1, col2, col3, col4 = st.columns(4)
col1.metric(f"Zone 2 erreicht (n={n})", percent_text(own_zone1.reachedZone2.mean()))
col2.metric(f"Zone 2 kontrolliert (n={n})", percent_text(own_zone1.zone2Controlled.mean()))
col3.metric(f"Zone 3 erreicht (n={n})", percent_text(own_zone1.reachedZone3.mean()))
col4.metric(f"Zone 3 kontrolliert (n={n})", percent_text(own_zone1.zone3Controlled.mean()))

# Ziel und Aussage mit der gewählten Definition, Ergebnis nach erstem Versuch, alle Varianten
show_insights(*possession_insights(controlled, squad))
st.markdown("**Ergebnis ab Zone 1 nach erstem Versuch nach vorne**")
st.dataframe(zone1_outcomes(controlled, squad), hide_index=True, width="stretch")
with st.expander("Alle Definitionen im Vergleich"):
    st.dataframe(compare_definitions(events, sequences, squad, stats=stats), hide_index=True, width="stretch")
