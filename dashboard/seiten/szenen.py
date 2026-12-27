"""Szenen: Welche Ballbesitze sollen wir im Video anschauen? Das Spiel kommt aus der Seitenleiste."""

import streamlit as st

from src.metrics.scenes import DEFAULT_SCENES, SCENE_TYPES, ZONE3, scene_list

# Frage, Filter und Liste der Szenen
st.header("Welche Szenen schauen wir im Video an?")
types = st.multiselect("Szene", SCENE_TYPES, default=DEFAULT_SCENES)
chosen = scene_list(st.session_state.sequences, st.session_state.matches, st.session_state.squad, types)
if chosen.empty:
    st.info("Keine Szenen für diese Auswahl.")
    st.stop()

# Antwort: wie viele Szenen von welcher Art (Reihenfolge wie im Filter)
counts = chosen.Szene.value_counts()
parts = [f"{counts[scene]} „{scene}“" for scene in SCENE_TYPES if scene in counts]

# Bei Zone 1 bis Zone 3 (immer zuerst) in Klammern, wie die Ballbesitze enden
if ZONE3 in counts:
    results = chosen[chosen.Szene == ZONE3].Ergebnis.value_counts()
    parts[0] += " (" + ", ".join(f"{results[r]} mit {r}" for r in ["Abschluss", "Ballverlust", "Unterbruch"]
                                 if r in results) + ")"

# Arten mit Komma, die letzte mit "und"
listed = parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " und " + parts[-1]
st.markdown(f"**{len(chosen)} Szenen** zum Anschauen, davon {listed}.")

# Tabelle als Hauptteil, Erklärung und Download
st.dataframe(chosen, hide_index=True, width="stretch")
st.caption("Erster Versuch = erster Pass oder erstes Dribbling aus Zone 1 nach vorne (leer ohne Versuch). "
           "Spieler, Aktion, Zone und Druck gehören zur letzten Aktion des Ballbesitzes. Unterbruch = weder Abschluss "
           "noch Ballverlust, z. B. eigener Einwurf danach. Begriffe im Glossar.")
st.download_button("Als CSV herunterladen", chosen.to_csv(index=False).encode("utf-8-sig"),
                   file_name="szenen.csv", mime="text/csv")
