"""Übersicht: Wie oft kommen wir von Zone 1 nach vorne, verglichen mit dem Gegner? Nur drei Kennzahlen."""

import pandas as pd
import streamlit as st

from src.helpers import percent_text
from src.metrics.season import THEM, US, team_rates

# Daten aus der Seitenleiste (app.py)
rates = team_rates(st.session_state.sequences, st.session_state.squad)
us, them = rates[US], rates[THEM]


def difference(ours: float, theirs: float, digits: int = 0, factor: float = 100) -> float | None:
    """Unterschied zum Gegner als Zahl für st.metric (None ohne Daten). Bei 0 zeigt Streamlit keinen Pfeil."""
    if pd.isna(ours) or pd.isna(theirs):
        return None
    change = (ours - theirs) * factor
    if digits == 0:
        return round(change)  # ganze Zahl, z. B. 4 statt 4.0
    return round(change, digits)


# Frage und drei Kennzahlen mit Unterschied zum Gegner (bei Ballverlusten ist weniger besser)
st.header("Wie oft kommen wir von Zone 1 nach vorne?")
col1, col2, col3 = st.columns(3)
col1.metric("Zone 2 erreicht", percent_text(us["zone2"]), delta=difference(us["zone2"], them["zone2"]),
            delta_description="Prozentpunkte zum Gegner",
            help=f"Von {us['n']} Ballbesitzen ab Zone 1. Gegner: {percent_text(them['zone2'])} von {them['n']}.")
col2.metric("Zone 3 erreicht", percent_text(us["zone3"]), delta=difference(us["zone3"], them["zone3"]),
            delta_description="Prozentpunkte zum Gegner",
            help=f"Von {us['n']} Ballbesitzen ab Zone 1. Gegner: {percent_text(them['zone3'])} von {them['n']}.")
col3.metric("Ballverluste in Zone 1 unter Druck", f"{us['losses_per_game']:.1f} pro Spiel",
            delta=difference(us["losses_per_game"], them["losses_per_game"], digits=1, factor=1),
            delta_description="zum Gegner", delta_color="inverse",
            help=f"{us['losses']} Ballverluste in {us['games']} Spiel{'en' if us['games'] != 1 else ''}. "
                 f"Gegner: {them['losses_per_game']:.1f} pro Spiel.")

# Ein Satz darunter, ohne Zahlen
st.caption("Gezählt werden Ballbesitze, die in Zone 1 (eigenes Drittel) beginnen. Der Pfeil zeigt den Unterschied "
           "zum Gegner.")
