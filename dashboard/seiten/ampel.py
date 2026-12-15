"""Ampel und Passrichtungen: Welche Pässe kommen öfter oder seltener an als üblich, und wohin spielen wir?"""

import streamlit as st

from dashboard.blocks import show_chart, show_insights, show_table
from src.config import PRESSURE_BINS, PRESSURE_LABELS
from src.metrics.insights import light_insights
from src.metrics.passes import angle_rose, light_sentences, mean_direction, pass_light, success_by
from src.visualization.charts import overall_success, plot_angle_rose, plot_success_bars
from src.visualization.passes import own_passes, plot_pass_light

# Daten aus der Seitenleiste (app.py)
squad = st.session_state.squad
events = st.session_state.events
passes = own_passes(events, squad)

# Ampel in Sätzen: pro Zone die grünen und roten Befunde
st.header("Ampel und Passrichtungen")
st.markdown("Jeder Pass wird nur mit Pässen aus derselben Zone in dieselbe Richtung verglichen. Ankommen heisst nur, "
            "dass der Mitspieler den Ball hat, nicht, wie wertvoll der Pass war.")
if st.session_state.match_id is not None:
    st.info("In einem einzelnen Spiel sind es meist zu wenige Pässe. Für die Ampel besser „Alle Spiele“ wählen.")
light = pass_light(events, squad)
show_insights(*light_insights(light, st.session_state.goal_values))
if light.empty:
    st.info("Keine Pässe für die Ampel.")
else:
    # Pro Zone: die klaren Befunde als Sätze, darunter alle Passarten als Balken
    sentences = light_sentences(light)
    for zone in sorted(light.Zone.unique()):
        st.markdown(f"##### Zone {zone}")
        found = sentences[sentences.Zone == zone]
        if found.empty:
            st.markdown("Kein klarer Unterschied.")
        for sentence in found.Satz:
            st.markdown(sentence)
        show_chart(plot_pass_light(light, zone, squad))

    # Warum ein Befund Zufall sein kann, und alle Zahlen als Tabelle
    tested = int((light.Ampel != "grau").sum())
    st.caption(f"Bei {tested} geprüften Passarten kann etwa {max(1, round(tested * 0.05))} Befund Zufall sein: "
               "im Video prüfen. Mehr dazu im Glossar unter „Ampel“.")
    show_table(light)

# Druck auf den Empfänger: kommt sein nächster Pass an?
show_chart(plot_success_bars(
    success_by(passes, "receptionPressure", PRESSURE_BINS, PRESSURE_LABELS, success="receiverNextPassSuccess"),
    "Druck auf den Empfänger", "Kommt sein nächster Pass an? | nur wenn er selbst weiterspielt",
    "Druck bei der Ballannahme", overall_success(passes),
))

# Mittlere Passrichtung und Rose
st.subheader("Passrichtung")
st.caption("0 Grad = vorwärts, 90 = links, 270 = rechts. Konzentration R erklärt das Glossar unter „Passrichtung“.")
st.dataframe(mean_direction(events, squad), hide_index=True)
show_chart(plot_angle_rose(angle_rose(passes), squad))
