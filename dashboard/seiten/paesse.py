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

# Nebeneinander: Erfolg nach Druck auf den Passgeber und nach Druck auf den Empfänger
by_pressure = success_by(passes, "pressure", PRESSURE_BINS, PRESSURE_LABELS)
by_receiver = success_by(passes, "receptionPressure", PRESSURE_BINS, PRESSURE_LABELS,
                         success="receiverNextPassSuccess")
left, right = st.columns(2)
show_chart(plot_success_bars(by_pressure, "Druck auf den Passgeber", f"{squad} | Pässe aus Zone {zone}",
                             "Druck auf den Passgeber", overall_success(passes)), left)
# Ohne Vergleichslinie: hier zählt der nächste Pass des Empfängers, nicht der Pass selbst
show_chart(plot_success_bars(by_receiver, "Druck auf den Empfänger", "Kommt sein nächster Pass an?",
                             "Druck bei der Ballannahme"), right)
st.caption(f"Schwarzer Strich = Unsicherheitsbereich, gestrichelt = alle gewählten Pässe aus Zone {zone}. "
           "Druck auf den Empfänger zählt nur, wenn der Empfänger selbst weiterspielt.")

# Zahlen nach Druck auf Passgeber und Empfänger und nach Länge als eine Tabelle
by_length = success_by(passes, "passDistance", LENGTH_BINS, LENGTH_LABELS)
table = pd.concat([by_pressure.assign(Nach="Passgeber"), by_receiver.assign(Nach="Empfänger"),
                   by_length.assign(Nach="Länge")])
show_table(table[["Nach", "Stufe", "Pässe", "Erfolg (%)", "von (%)", "bis (%)"]])
