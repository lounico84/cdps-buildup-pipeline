"""Szenen: Welche Ballbesitze sollen wir im Video anschauen? Das Spiel kommt aus der Seitenleiste."""

import streamlit as st

from src.config import SCENE_LOSS_ZONES
from src.metrics.scenes import DEFAULT_SCENES, SCENE_TYPES, scene_list

# Frage, Filter und Liste der Szenen
st.header("Welche Szenen schauen wir im Video an?")
types = st.multiselect("Szene", SCENE_TYPES, default=DEFAULT_SCENES)
chosen = scene_list(st.session_state.sequences, st.session_state.matches, st.session_state.squad, types)
if chosen.empty:
    st.info("Keine Szenen für diese Auswahl.")
    st.stop()

# Antwort: wie viele Szenen von welcher Art
counts = chosen.Szene.value_counts()
parts = [f"{counts[scene]} „{scene}“" for scene in counts.index]
st.markdown(f"**{len(chosen)} Szenen** zum Anschauen, davon " + " und ".join(parts) + ".")

# Tabelle als Hauptteil, Erklärung und Download
st.dataframe(chosen, hide_index=True, width="stretch")
zones = " oder ".join(str(zone) for zone in SCENE_LOSS_ZONES)
st.caption(f"Gefährlicher Ballverlust: in Zone {zones} unter Druck, danach kommt der Gegner bis Zone 3 oder "
           "schliesst ab. Spieler, Aktion, Zone und Druck gehören zur letzten Aktion des Ballbesitzes.")
st.download_button("Als CSV herunterladen", chosen.to_csv(index=False).encode("utf-8-sig"),
                   file_name="szenen.csv", mime="text/csv")
