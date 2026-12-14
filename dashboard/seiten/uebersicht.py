"""Übersicht: Wie oft kommen wir von Zone 1 nach vorne, verglichen mit dem Gegner?"""

import pandas as pd
import streamlit as st

from dashboard.blocks import show_table
from src.config import PRESSURE_THRESHOLD
from src.helpers import percent_text
from src.metrics.insights import overview_sentence
from src.metrics.season import THEM, US, team_rates

# Daten aus der Seitenleiste (app.py)
squad = st.session_state.squad
sequences = st.session_state.sequences


def points_delta(ours: float, theirs: float, digits: int = 0, factor: float = 100) -> str | None:
    """Unterschied zum Gegner als Text für st.metric, z. B. "+4 Prozentpunkte zum Gegner" (None ohne Daten)."""
    if pd.isna(ours) or pd.isna(theirs):
        return None
    unit = "Prozentpunkte" if factor == 100 else ""
    return f"{(ours - theirs) * factor:+.{digits}f} {unit} zum Gegner".replace("  ", " ")


# Frage und Antwort
st.header("Wie oft kommen wir von Zone 1 nach vorne?")
st.markdown(overview_sentence(sequences, st.session_state.season, squad, st.session_state.match_id is not None))

# Drei Kennzahlen mit Unterschied zum Gegner (bei Ballverlusten ist weniger besser)
rates = team_rates(sequences, squad)
us, them = rates[US], rates[THEM]
col1, col2, col3 = st.columns(3)
col1.metric(f"Zone 2 erreicht (n={us['n']})", percent_text(us["zone2"]),
            delta=points_delta(us["zone2"], them["zone2"]), help=f"Gegner: {percent_text(them['zone2'])} (n={them['n']})")
col2.metric(f"Zone 3 erreicht (n={us['n']})", percent_text(us["zone3"]),
            delta=points_delta(us["zone3"], them["zone3"]), help=f"Gegner: {percent_text(them['zone3'])} (n={them['n']})")
col3.metric("Ballverluste in Zone 1 unter Druck", f"{us['losses_per_game']:.1f} pro Spiel",
            delta=points_delta(us["losses_per_game"], them["losses_per_game"], digits=1, factor=1),
            delta_color="inverse", help=f"Gegner: {them['losses_per_game']:.1f} pro Spiel")

# Was die Zonen bedeuten
st.caption("Zone 1 = eigenes Drittel, Zone 2 = Mittelfeld, Zone 3 = Angriffsdrittel. "
           f"Unter Druck = Gegnerdruck ab {PRESSURE_THRESHOLD} (Impect, 0 bis 100). n = Anzahl Ballbesitze ab Zone 1.")

# Gleiche Zahlen als Tabelle, wir und Gegner
show_table(pd.DataFrame({
    "Seite": ["Wir", "Gegner"],
    "Ballbesitze ab Zone 1": [us["n"], them["n"]],
    "Zone 2 erreicht": [percent_text(us["zone2"]), percent_text(them["zone2"])],
    "Zone 3 erreicht": [percent_text(us["zone3"]), percent_text(them["zone3"])],
    "Ballverluste in Zone 1 unter Druck": [us["losses"], them["losses"]],
    "Spiele": [us["games"], them["games"]],
}))
