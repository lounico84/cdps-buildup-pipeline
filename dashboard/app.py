"""Dashboard für Coaches: Spielaufbau von Zone 1 nach vorne.

Start aus dem Projektordner: python -m streamlit run dashboard/app.py
Vorher die Pipeline ausführen (python -m src.pipeline), sie erzeugt die Daten in data/processed.
"""

import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

# Projektordner zum Suchpfad hinzufügen, damit "from src..." funktioniert
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.config import (
    DATA_PROCESSED, LENGTH_BINS, LENGTH_LABELS, MIN_PASSES, POSSESSION_MIN_PASSES, POSSESSION_MIN_SECONDS,
    PRESSURE_BINS, PRESSURE_LABELS,
)
from src.events.possession import add_control, control_stats
from src.features.passes import OUTCOMES
from src.helpers import opponent_name
from src.metrics.buildup import PHASE_LABELS
from src.metrics.insights import light_insights, overview_insights, pass_insights, possession_insights
from src.metrics.passes import (
    add_receiver_next_pass, angle_rose, light_sentences, mean_direction, pass_light, success_by,
)
from src.metrics.possession import compare_definitions, zone1_outcomes
from src.visualization.aufbau import plot_activity_heatmap, plot_buildup_phase, plot_side_panel
from src.visualization.charts import overall_success, plot_angle_rose, plot_success_bars
from src.visualization.paesse import own_passes, plot_pass_arrows, plot_pass_flows, plot_pass_light

# Spalten, die die aktuelle Pipeline schreibt: fehlen sie, sind die Daten veraltet
SEQUENCE_COLUMNS = ["inZone2", "exitSide", "zone3EntrySide"]
EVENT_COLUMNS = ["passOutcome", "receptionPressure", "passSuccess"]


# ---------- Daten laden ----------

def team_name(folder_name: str) -> str:
    """Echter Teamname aus team.json (von der Pipeline geschrieben), sonst der Ordnername."""
    path = DATA_PROCESSED / folder_name / "team.json"
    if not path.exists():
        return folder_name
    return json.loads(path.read_text(encoding="utf-8"))["name"]


@st.cache_data
def load(folder_name: str) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Ballbesitze, Events und Spielliste einer Mannschaft laden (zwischengespeichert)."""
    folder = DATA_PROCESSED / folder_name
    sequences = pd.read_parquet(folder / "sequences.parquet")
    events = pd.read_parquet(folder / "events.parquet")
    # Kommt der nächste Pass des Empfängers an? (nur bei aktuellen Daten mit receptionPressure)
    if "receptionPressure" in events.columns:
        events = add_receiver_next_pass(events)
    return sequences, events, pd.read_csv(folder / "spiele.csv", encoding="utf-8-sig")


@st.cache_data
def stats_for(folder_name: str, match_id: int | None) -> pd.DataFrame:
    """Pass-Serien und Zeiten pro Ballbesitz einmal berechnen (für die Schieberegler der Definition)."""
    _, events, _ = load(folder_name)
    if match_id is not None:
        events = events[events.matchId == match_id]
    return control_stats(events)


def is_current(folder_name: str, sequences: pd.DataFrame, events: pd.DataFrame) -> bool:
    """Stammen die Daten von der aktuellen Pipeline? (team.json vorhanden und alle nötigen Spalten da)"""
    has_team = (DATA_PROCESSED / folder_name / "team.json").exists()
    has_columns = set(SEQUENCE_COLUMNS) <= set(sequences.columns) and set(EVENT_COLUMNS) <= set(events.columns)
    return has_team and has_columns


# ---------- Bausteine ----------

def show_chart(fig, place=st) -> None:
    """Plotly-Grafik über die ganze Breite, mit unseren Farben statt dem Streamlit-Thema."""
    place.plotly_chart(fig, width="stretch", theme=None)


def show_insights(goals: list[str], facts: list[str]) -> None:
    """Kasten mit Zielen (Vorschlag) und automatischen Aussagen aus den Daten."""
    with st.container(border=True):
        st.markdown("**🎯 Ziel** (Vorschlag, mit dem FC St. Gallen abzustimmen)")
        for line in goals:
            st.markdown(line)
        if facts:
            st.markdown("**Was die Daten sagen**")
            for line in facts:
                st.markdown(f"- {line}")


# ---------- Tabs ----------

def overview_tab(sequences: pd.DataFrame, events: pd.DataFrame, squad: str) -> None:
    """Überblick: Kennzahlen, Heatmap, Spielaufbau Offensiv gegenüber Transition, Seiten."""
    # Kennzahlen der eigenen Mannschaft: Ballbesitze ab Zone 1
    zone1 = sequences[(sequences.squadName == squad) & (sequences.startZone == 1)]
    col1, col2, col3 = st.columns(3)
    col1.metric("Ballbesitze ab Zone 1", len(zone1))
    col2.metric("Zone 2 erreicht", f"{zone1.reachedZone2.mean():.0%}")
    col3.metric("Zone 3 erreicht", f"{zone1.reachedZone3.mean():.0%}")

    # Ziele und Aussagen: Wie weit kommen wir? Offensiv gegenüber Transition? Welche Seite?
    show_insights(*overview_insights(sequences, squad))

    # Grüne Heatmap mit Regler für Deckkraft und Art der Aktionen
    left, right = st.columns(2)
    opacity = left.slider("Deckkraft der Heatmap", min_value=0.2, max_value=1.0, value=0.85, step=0.05)
    what = right.radio("Was zählt?", ["Alle Ballaktionen", "Nur Pässe"], horizontal=True)
    show_chart(plot_activity_heatmap(events, squad, opacity=opacity, passes_only=what == "Nur Pässe"))

    # Spielaufbau: Offensiv und Transition nebeneinander
    st.subheader("Wie weit kommen wir von Zone 1 aus?")
    st.caption("Anteil der Ballbesitze ab Zone 1, die Zone 2 und Zone 3 erreichen. Mit der Maus auf einen Balken "
               "zeigen für die Anzahl Ballbesitze.")
    left, right = st.columns(2)
    show_chart(plot_buildup_phase(sequences, squad, "IN_POSSESSION"), left)
    show_chart(plot_buildup_phase(sequences, squad, "ATTACKING_TRANSITION"), right)

    # Seiten: raus aus Zone 1 und von Zone 2 in Zone 3
    st.subheader("Über welche Seite kommen wir nach vorne?")
    st.caption("Pfeildicke = Anteil der Versuche über diese Seite. Seite = wo der Versuch startet. "
               "„klappen“ = der Versuch kommt an, „danach in Zone 3“ = der Ballbesitz erreicht später Zone 3. "
               "Mit der Maus auf einen Pfeil zeigen für mehr Details.")
    left, right = st.columns(2)
    show_chart(plot_side_panel(sequences, squad, "zone1"), left)
    show_chart(plot_side_panel(sequences, squad, "zone2"), right)


def possession_tab(sequences: pd.DataFrame, events: pd.DataFrame, squad: str, folder_name: str,
                   match_id: int | None) -> None:
    """Ballbesitz-Definition: Wann gilt eine Zone als kontrolliert? Mit Schiebereglern zum Ausprobieren."""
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

    # Kontrolle mit dieser Definition (Pass-Serien sind zwischengespeichert)
    stats = stats_for(folder_name, match_id)
    controlled = add_control(events, sequences, min_passes, min_seconds, stats)
    own_zone1 = controlled[(controlled.squadName == squad) & (controlled.startZone == 1)]

    # Erreicht gegenüber kontrolliert, für Zone 2 und Zone 3
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Zone 2 erreicht", f"{own_zone1.reachedZone2.mean():.0%}")
    col2.metric("Zone 2 kontrolliert", f"{own_zone1.zone2Controlled.mean():.0%}")
    col3.metric("Zone 3 erreicht", f"{own_zone1.reachedZone3.mean():.0%}")
    col4.metric("Zone 3 kontrolliert", f"{own_zone1.zone3Controlled.mean():.0%}")

    # Ziel und Aussage mit der gewählten Definition
    show_insights(*possession_insights(controlled, squad))

    # Ergebnis ab Zone 1 nach erstem Versuch: bleibt / Raumgewinn ohne Kontrolle / kontrolliert
    st.subheader("Ergebnis ab Zone 1 nach erstem Versuch nach vorne")
    st.dataframe(zone1_outcomes(controlled, squad), hide_index=True, width="stretch")

    # Alle Varianten nebeneinander
    with st.expander("Alle Definitionen im Vergleich"):
        st.dataframe(compare_definitions(events, sequences, squad, stats=stats), hide_index=True, width="stretch")


def passes_tab(events: pd.DataFrame, squad: str, opponent: str) -> None:
    """Pässe: Passpfeile und Passströme mit Filtern, Erfolg nach Druck, Länge und Richtung."""
    # Ziele und Aussagen über alle Pässe (unabhängig von den Filtern darunter)
    show_insights(*pass_insights(own_passes(events, squad)))
    st.caption("Ziel und Aussagen gelten für alle Pässe, die Filter darunter ändern nur die Grafiken.")

    # Filter in einer Reihe: Zone, Phase, Ausgang, Richtung
    col1, col2, col3, col4 = st.columns(4)
    zones = col1.multiselect("Startzone", [1, 2, 3], default=[1, 2, 3], format_func=lambda z: f"Zone {z}")
    phase_names = col2.multiselect("Phase", list(PHASE_LABELS.values()), default=list(PHASE_LABELS.values()))
    outcomes = col3.multiselect("Ausgang", OUTCOMES, default=OUTCOMES)
    all_directions = ["vorwärts", "seitlich", "rückwärts"]
    directions = col4.multiselect("Passrichtung", all_directions, default=all_directions)

    # Phasen-Namen zurück in Impect-Werte übersetzen
    phases = [key for key, label in PHASE_LABELS.items() if label in phase_names]
    passes = own_passes(events, squad, zones=zones, phases=phases, outcomes=outcomes, directions=directions)

    # Einzelne Passpfeile mit Regler für die Deckkraft
    pass_opacity = st.slider("Deckkraft der Passpfeile", min_value=0.1, max_value=1.0, value=0.5, step=0.05)
    show_chart(plot_pass_arrows(passes, squad, opponent, opacity=pass_opacity))

    # Zusammengefasst: durchschnittliche Richtung pro Feld, Farbe = Anzahl Pässe
    show_chart(plot_pass_flows(passes, squad, opponent))

    # Erfolg nach Druck, Länge und Richtung.
    # Gleiche Filter wie oben, aber ohne "Ausgang": sonst wäre die Erfolgsquote verfälscht
    st.subheader("Wann kommen unsere Pässe an?")
    all_outcomes = own_passes(events, squad, zones=zones, phases=phases, directions=directions)
    reference = overall_success(all_outcomes)
    st.caption(
        "Filter Startzone, Phase und Passrichtung gelten auch hier, der Filter Ausgang nicht. "
        "Balken = Anteil angekommen, schwarzer Strich = 95 %-Intervall, gestrichelt = alle Pässe. "
        f"Grau = weniger als {MIN_PASSES} Pässe. Druck von Impect: 0 = kein Druck, 100 = maximaler Druck."
    )

    # Druck auf den Passgeber und auf den Empfänger nebeneinander
    left, right = st.columns(2)
    show_chart(plot_success_bars(
        success_by(all_outcomes, "pressure", PRESSURE_BINS, PRESSURE_LABELS),
        "Druck auf den Passgeber", f"{squad} | Druck beim Abspielen", "Druck auf den Passgeber", reference,
    ), left)
    show_chart(plot_success_bars(
        success_by(all_outcomes, "receptionPressure", PRESSURE_BINS, PRESSURE_LABELS, success="receiverNextPassSuccess"),
        "Druck auf den Empfänger", "Kommt sein nächster Pass an? | nur wenn er selbst weiterspielt",
        "Druck bei der Ballannahme", reference,
    ), right)

    # Passlänge und Richtung nebeneinander
    left, right = st.columns(2)
    show_chart(plot_success_bars(
        success_by(all_outcomes, "passDistance", LENGTH_BINS, LENGTH_LABELS),
        "Passlänge", f"{squad} | Distanz vom Start zum Ziel", "Passlänge", reference,
    ), left)
    show_chart(plot_angle_rose(angle_rose(all_outcomes), squad), right)


def light_tab(events: pd.DataFrame, squad: str, match_id: int | None) -> None:
    """Ampel: Welche Pässe kommen öfter oder seltener an als üblich? Als Sätze, Raster und mittlere Richtung."""
    st.markdown(
        "**Welche Pässe kommen öfter oder seltener an als üblich?** Jeder Pass wird nur mit Pässen aus derselben "
        "Zone in dieselbe Richtung verglichen, ein Vorwärtspass also nur mit anderen Vorwärtspässen. "
        "Hier stehen nur die klaren Unterschiede (statistisch gesichert). "
        "Ankommen heisst nur, dass der Mitspieler den Ball hat, nicht, wie wertvoll der Pass war."
    )
    if match_id is not None:
        st.info("In einem einzelnen Spiel sind es meist zu wenige Pässe. Für die Ampel besser 'Alle Spiele' wählen.")

    # Ziel und Aussage: Wie viele Pässe gehen in rote bzw. grüne Kombinationen?
    light = pass_light(events, squad)
    show_insights(*light_insights(light))

    # Klartext: pro Zone die grünen und roten Befunde als Sätze
    sentences = light_sentences(light)
    for zone in [1, 2, 3]:
        st.markdown(f"##### Zone {zone}")
        found = sentences[sentences.Zone == zone]
        if found.empty:
            st.markdown("Kein klarer Unterschied.")
        for sentence in found.Satz:
            st.markdown(sentence)

    # Was nicht als Satz erscheint: kein klarer Unterschied oder zu wenige Pässe
    if not light.empty:
        unclear, too_few = int((light.Ampel == "gelb").sum()), int((light.Ampel == "grau").sum())
        st.caption(f"Nicht aufgeführt: {unclear} Kombinationen ohne klaren Unterschied, "
                   f"{too_few} mit weniger als {MIN_PASSES} Pässen (zu wenig für eine Aussage).")

    # Alle Kombinationen als Raster, für alle, die es genauer wissen wollen
    with st.expander("Alle Kombinationen als Raster"):
        st.caption("▲ grün = kommt öfter an, ▼ rot = kommt seltener an (95 %-Konfidenzintervall), "
                   f"● gelb = kein klarer Unterschied, ○ grau = weniger als {MIN_PASSES} Pässe.")
        if not light.empty:
            show_chart(plot_pass_light(light, squad))

    # Durchschnittliche Passrichtung pro Zone
    st.subheader("Durchschnittliche Passrichtung")
    st.caption("0 Grad = vorwärts, 90 = links, 270 = rechts. Konzentration R: 1 = alle Pässe in dieselbe Richtung, "
               "0 = gleichmässig verteilt. Bei kleinem R sagt die durchschnittliche Richtung wenig aus.")
    st.dataframe(mean_direction(events, squad), hide_index=True)


# ---------- Seite ----------

def main() -> None:
    """Seitenleiste (Mannschaft, Spiel), Prüfung der Daten und die Tabs."""
    st.set_page_config(page_title="Spielaufbau", layout="wide")
    st.title("Spielaufbau: Wie kommen wir von Zone 1 nach vorne?")

    # Mannschaften = Ordner in data/processed, für die die Pipeline gelaufen ist
    teams = sorted(folder.name for folder in DATA_PROCESSED.iterdir() if (folder / "sequences.parquet").exists())
    if not teams:
        st.error("Keine Daten gefunden. Zuerst die Pipeline ausführen: python -m src.pipeline")
        st.stop()

    # Mannschaft wählen (angezeigt wird der echte Name aus team.json)
    folder_name = st.sidebar.selectbox("Mannschaft", teams, format_func=team_name)
    squad = team_name(folder_name)
    sequences, events, matches = load(folder_name)

    # Alte Daten ohne team.json oder ohne die neuen Spalten erkennen
    if not is_current(folder_name, sequences, events):
        st.warning("Die Daten sind veraltet. Bitte die Pipeline für diese Mannschaft nochmals ausführen.")
        st.stop()

    # Alle Spiele oder ein einzelnes (mit Resultat, falls vorhanden)
    result = matches.Resultat if "Resultat" in matches.columns else pd.Series("", index=matches.index)
    labels = ["Alle Spiele"] + [f"{row.Datum} gegen {row.Gegner} ({row.Ort}) {res}"
                                for row, res in zip(matches.itertuples(), result)]
    choice = st.sidebar.selectbox("Spiel", labels)
    match_id = None
    if choice != "Alle Spiele":
        match_id = int(matches.Spiel[labels.index(choice) - 1])
        sequences = sequences[sequences.matchId == match_id]
        events = events[events.matchId == match_id]

    # Vier Bereiche, damit nicht alles auf einer Seite steht
    tabs = st.tabs(["Überblick", "Ballbesitz-Definition", "Pässe", "Ampel"])
    with tabs[0]:
        overview_tab(sequences, events, squad)
    with tabs[1]:
        possession_tab(sequences, events, squad, folder_name, match_id)
    with tabs[2]:
        passes_tab(events, squad, opponent_name(events, squad))
    with tabs[3]:
        light_tab(events, squad, match_id)


main()
