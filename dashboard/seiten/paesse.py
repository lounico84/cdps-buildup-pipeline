"""Pässe: Wohin spielen wir unsere Pässe, und wann kommen sie an?"""

import pandas as pd
import streamlit as st

from dashboard.blocks import show_chart, show_table
from src.config import LENGTH_BINS, LENGTH_LABELS, PRESSURE_BINS, PRESSURE_LABELS
from src.features.passes import OUTCOMES
from src.helpers import opponent_name
from src.metrics.buildup import PHASE_LABELS
from src.metrics.insights import length_sentence, pass_metrics
from src.metrics.passes import success_by
from src.visualization.charts import overall_success, plot_success_bars
from src.visualization.passes import own_passes, plot_pass_arrows, plot_pass_flows

# Daten aus der Seitenleiste (app.py)
squad = st.session_state.squad
events = st.session_state.events
all_passes = own_passes(events, squad)

# Frage und Antwort (alle Pässe, unabhängig von den Filtern)
st.header("Wann kommen unsere Pässe an?")
st.markdown(length_sentence(all_passes))

# Drei Kennzahlen: Anteil angekommen, mit Abstand zum Ziel (Vorschlag)
for column, (label, value, n, goal) in zip(st.columns(3), pass_metrics(all_passes)):
    delta = None if goal is None or pd.isna(value) else f"{value - goal:+.0f} Prozentpunkte zum Ziel ({goal} %)"
    column.metric(f"{label} angekommen", "keine Daten" if pd.isna(value) else f"{value:.0f} %", delta=delta,
                  help=f"Von {n} Pässen.")

# Filter in einer Reihe: Zone, Phase, Ausgang, Richtung (gelten für die Grafiken darunter)
col1, col2, col3, col4 = st.columns(4)
zones = col1.multiselect("Startzone", [1, 2, 3], default=[1, 2, 3], format_func=lambda z: f"Zone {z}")
phase_names = col2.multiselect("Phase", list(PHASE_LABELS.values()), default=list(PHASE_LABELS.values()))
outcomes = col3.multiselect("Ausgang", OUTCOMES, default=OUTCOMES)
all_directions = ["vorwärts", "seitlich", "rückwärts"]
directions = col4.multiselect("Passrichtung", all_directions, default=all_directions)
if not (zones and phase_names and outcomes and directions):
    st.info("Bitte in jedem Filter mindestens einen Wert wählen.")
    st.stop()

# Hauptgrafik: Passströme (Phasen-Namen zurück in Impect-Werte übersetzen)
phases = [key for key, label in PHASE_LABELS.items() if label in phase_names]
passes = own_passes(events, squad, zones=zones, phases=phases, outcomes=outcomes, directions=directions)
opponent = opponent_name(events, squad)
show_chart(plot_pass_flows(passes, squad, opponent))

# Alle Pässe einzeln als Pfeile, mit Regler für die Deckkraft (gleiche Filter)
opacity = st.slider("Deckkraft der Passpfeile", min_value=0.1, max_value=1.0, value=0.5, step=0.05)
show_chart(plot_pass_arrows(passes, squad, opponent, opacity=opacity))

# Daneben: Erfolg nach Druck und nach Länge.
# Gleiche Filter, aber ohne "Ausgang": sonst wäre die Erfolgsquote verfälscht
without_outcome = own_passes(events, squad, zones=zones, phases=phases, directions=directions)
reference = overall_success(without_outcome)
by_pressure = success_by(without_outcome, "pressure", PRESSURE_BINS, PRESSURE_LABELS)
by_length = success_by(without_outcome, "passDistance", LENGTH_BINS, LENGTH_LABELS)
left, right = st.columns(2)
show_chart(plot_success_bars(by_pressure, "Druck auf den Passgeber", f"{squad} | Druck beim Abspielen",
                             "Druck auf den Passgeber", reference), left)
show_chart(plot_success_bars(by_length, "Passlänge", f"{squad} | Distanz vom Start zum Ziel", "Passlänge",
                             reference), right)
st.caption("Der Filter Ausgang gilt hier nicht. Schwarzer Strich = Unsicherheitsbereich, gestrichelt = alle Pässe.")

# Zahlen nach Druck und Länge als eine Tabelle
table = pd.concat([by_pressure.assign(Nach="Druck"), by_length.assign(Nach="Länge")])
show_table(table[["Nach", "Stufe", "Pässe", "Erfolg (%)", "von (%)", "bis (%)"]])
