"""Spielaufbau im Detail: Ziele, Offensiv gegenüber Transition und wo wir spielen."""

import streamlit as st

from dashboard.blocks import show_chart, show_insights
from src.config import START_TYPE_ORDER
from src.metrics.insights import buildup_goals, phase_sentence, side_sentence
from src.visualization.buildup import plot_activity_heatmap, plot_buildup_phase

# Daten aus der Seitenleiste (app.py)
squad = st.session_state.squad
sequences = st.session_state.sequences

# Ziele und Aussagen (alle Ballbesitze ab Zone 1)
st.header("Spielaufbau im Detail")
show_insights(buildup_goals(sequences, squad, st.session_state.goal_values),
              [phase_sentence(sequences, squad), side_sentence(sequences, squad)])

# Offensiv und Transition nebeneinander, mit Filter nach Start des Ballbesitzes
st.subheader("Wie weit kommen wir im Offensivspiel und nach Ballgewinn?")
chosen = st.multiselect("Start des Ballbesitzes", START_TYPE_ORDER, default=START_TYPE_ORDER)
if chosen:
    filtered = sequences[sequences.startType.isin(chosen)]
    left, right = st.columns(2)
    show_chart(plot_buildup_phase(filtered, squad, "IN_POSSESSION"), left)
    show_chart(plot_buildup_phase(filtered, squad, "ATTACKING_TRANSITION"), right)
    st.caption("Anteil der Ballbesitze ab Zone 1, die Zone 2 und Zone 3 erreichen. Blau wir, grau der Gegner.")
else:
    st.info("Bitte mindestens einen Start des Ballbesitzes wählen.")

# Wo spielen wir? Heatmap mit Regler
left, right = st.columns(2)
opacity = left.slider("Deckkraft der Heatmap", min_value=0.2, max_value=1.0, value=0.85, step=0.05)
what = right.radio("Was zählt?", ["Alle Ballaktionen", "Nur Pässe"], horizontal=True)
show_chart(plot_activity_heatmap(st.session_state.events, squad, opacity=opacity, passes_only=what == "Nur Pässe"))
