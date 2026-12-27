"""Pässe: Wie spielen wir aus einer Zone nach vorne? Zeigt die Pässe, die in der gewählten Zone beginnen."""

import pandas as pd
import streamlit as st

from dashboard.blocks import show_chart, show_table
from src.config import LENGTH_BINS, LENGTH_LABELS, PRESSURE_BINS, PRESSURE_LABELS
from src.helpers import opponent_name
from src.metrics.insights import pass_metrics, zone_pass_sentence
from src.metrics.passes import success_by
from src.visualization.charts import overall_success, plot_success_bars
from src.visualization.passes import own_passes, plot_pass_arrows, plot_pass_flows

# Daten aus der Seitenleiste (app.py)
squad = st.session_state.squad
events = st.session_state.events

# Frage und Wahl der Startzone (gilt für die ganze Seite)
st.header("Wie spielen wir nach vorne?")
zone = st.radio("Pässe aus", [1, 2, 3], format_func=lambda z: f"Zone {z}", horizontal=True)
zone_passes = own_passes(events, squad, zones=[zone])

# Antwort: in welcher Zone enden die Pässe?
st.markdown(zone_pass_sentence(zone_passes, zone))

# Drei Kennzahlen: Anteil angekommen, Anzahl im Fragezeichen
for column, (label, value, n) in zip(st.columns(3), pass_metrics(zone_passes)):
    column.metric(f"{label} angekommen", "keine Daten" if pd.isna(value) else f"{value:.0f} %",
                  help=f"Von {n} Pässen aus Zone {zone}.")

# Filter Passrichtung als Knöpfe (gilt für alle Grafiken darunter)
all_directions = ["vorwärts", "seitlich", "rückwärts"]
directions = st.pills("Passrichtung", all_directions, selection_mode="multi", default=all_directions)
if not directions:
    st.info("Bitte mindestens eine Passrichtung wählen.")
    st.stop()
passes = own_passes(events, squad, zones=[zone], directions=directions)

# Hauptgrafik: Passströme
opponent = opponent_name(events, squad)
show_chart(plot_pass_flows(passes, squad, opponent))

# Alle Pässe einzeln als Pfeile, mit Regler für die Deckkraft
opacity = st.slider("Deckkraft der Passpfeile", min_value=0.1, max_value=1.0, value=0.5, step=0.05)
show_chart(plot_pass_arrows(passes, squad, opponent, opacity=opacity))

# Daneben: Erfolg nach Druck und nach Länge
reference = overall_success(passes)
by_pressure = success_by(passes, "pressure", PRESSURE_BINS, PRESSURE_LABELS)
by_length = success_by(passes, "passDistance", LENGTH_BINS, LENGTH_LABELS)
left, right = st.columns(2)
show_chart(plot_success_bars(by_pressure, "Druck auf den Passgeber", f"{squad} | Pässe aus Zone {zone}",
                             "Druck auf den Passgeber", reference), left)
show_chart(plot_success_bars(by_length, "Passlänge", f"{squad} | Pässe aus Zone {zone}",
                             "Passlänge", reference), right)
st.caption(f"Schwarzer Strich = Unsicherheitsbereich, gestrichelt = alle gewählten Pässe aus Zone {zone}.")

# Zahlen nach Druck und Länge als eine Tabelle
table = pd.concat([by_pressure.assign(Nach="Druck"), by_length.assign(Nach="Länge")])
show_table(table[["Nach", "Stufe", "Pässe", "Erfolg (%)", "von (%)", "bis (%)"]])
