"""Dashboard für den Trainer: Wie kommen wir von Zone 1 nach vorne, und wo presst der Gegner?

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
    DATA_PROCESSED, DEFAULT_TEAM, HIGH_PRESS_METRES, LENGTH_BINS, LENGTH_LABELS, MIN_MATCHES, MIN_PASSES,
    POSSESSION_MIN_PASSES, POSSESSION_MIN_SECONDS, PRESSURE_BINS, PRESSURE_LABELS, PRESSURE_THRESHOLD, ROOT,
    START_TYPE_ORDER,
)
from src.definitions import definitions_table
from src.events.possession import add_control, control_stats
from src.features.passes import OUTCOMES
from src.helpers import opponent_name, percent_text
from src.metrics.buildup import PHASE_LABELS
from src.metrics.insights import (
    high_press_sentence, key_sentences, light_insights, overview_insights, pass_insights, possession_insights,
)
from src.metrics.passes import (
    add_receiver_next_pass, angle_rose, light_sentences, mean_direction, pass_light, success_by,
)
from src.metrics.possession import compare_definitions, zone1_outcomes
from src.metrics.scenes import SCENE_TYPES, scene_list
from src.metrics.season import THEM, US, pressure_by_match, season_table, start_type_table, team_rates
from src.visualization.aufbau import (
    plot_activity_heatmap, plot_buildup_phase, plot_pressure_heatmap, plot_side_panel,
)
from src.visualization.charts import (
    overall_success, plot_angle_rose, plot_match_bars, plot_season, plot_start_types, plot_success_bars,
)
from src.visualization.paesse import own_passes, plot_pass_arrows, plot_pass_flows, plot_pass_light

# Glossar mit allen Begriffen (gleiche Datei wie in docs/)
GLOSSARY = ROOT / "docs" / "glossar.md"

# Spalten, die die aktuelle Pipeline schreibt: fehlen sie, sind die Daten veraltet
SEQUENCE_COLUMNS = ["inZone2", "exitSide", "zone3EntrySide", "startType", "endsWithLoss", "lastZone"]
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


def few_data_note(sequences: pd.DataFrame, squad: str, match_id: int | None) -> None:
    """Kurzer Hinweis, wenn ein einzelnes Spiel zu wenige Ballbesitze ab Zone 1 hat."""
    n = int(((sequences.squadName == squad) & (sequences.startZone == 1)).sum())
    if match_id is not None and n < MIN_PASSES:
        st.info(f"In diesem Spiel gibt es nur {n} Ballbesitze ab Zone 1. Die Prozente schwanken darum stark, "
                "zum Vergleich besser „Alle Spiele“ wählen.")


def points_delta(ours: float, theirs: float, digits: int = 0, factor: float = 100) -> str | None:
    """Unterschied zum Gegner als Text für st.metric, z. B. "+4 Prozentpunkte zum Gegner" (None ohne Daten)."""
    if pd.isna(ours) or pd.isna(theirs):
        return None
    unit = "Prozentpunkte" if factor == 100 else ""
    return f"{(ours - theirs) * factor:+.{digits}f} {unit} zum Gegner".replace("  ", " ")


# ---------- Tab 1: Auf einen Blick ----------

def glance_tab(sequences: pd.DataFrame, season: pd.DataFrame, squad: str, match_id: int | None) -> None:
    """Drei Kernaussagen, drei Kennzahlen mit Vergleich zum Gegner und die Erklärung der Zonen."""
    few_data_note(sequences, squad, match_id)

    # Drei Kernaussagen
    with st.container(border=True):
        for sentence in key_sentences(sequences, season, squad, match_id is not None):
            st.markdown(f"- {sentence}")

    # Drei Kennzahlen mit Unterschied zum Gegner (bei Ballverlusten ist weniger besser)
    rates = team_rates(sequences, squad)
    us, them = rates[US], rates[THEM]
    col1, col2, col3 = st.columns(3)
    col1.metric(f"Zone 2 erreicht (n={us['n']})", percent_text(us["zone2"]),
                delta=points_delta(us["zone2"], them["zone2"]), help=f"Gegner: {percent_text(them['zone2'])} (n={them['n']})")
    col2.metric(f"Zone 3 erreicht (n={us['n']})", percent_text(us["zone3"]),
                delta=points_delta(us["zone3"], them["zone3"]), help=f"Gegner: {percent_text(them['zone3'])} (n={them['n']})")
    games = f"{us['games']} Spiel" + ("e" if us["games"] != 1 else "")
    col3.metric("Ballverluste in Zone 1 unter Druck", f"{us['losses_per_game']:.1f} pro Spiel",
                delta=points_delta(us["losses_per_game"], them["losses_per_game"], digits=1, factor=1),
                delta_color="inverse",
                help=f"{us['losses']} Ballverluste in {games}. Gegner: {them['losses_per_game']:.1f} pro Spiel")

    # Was die Zonen bedeuten
    st.caption("Das Feld ist in drei gleich lange Teile geteilt: Zone 1 = eigenes Drittel, Zone 2 = Mittelfeld, "
               "Zone 3 = Angriffsdrittel. Gezählt werden Ballbesitze, die in Zone 1 beginnen. "
               f"Unter Druck heisst: Impect misst Gegnerdruck ab {PRESSURE_THRESHOLD} (von 0 bis 100). "
               "n = Anzahl Ballbesitze.")


# ---------- Tab 2: Saisonverlauf ----------

def season_tab(season: pd.DataFrame, matches: pd.DataFrame, squad: str) -> None:
    """Zone 2 und Zone 3 erreicht pro Spiel, Punkte nach Resultat, Ziele gestrichelt."""
    st.caption("Zeigt immer alle Spiele, unabhängig von der Auswahl in der Seitenleiste.")
    table = season_table(season, matches, squad)
    if table.empty:
        st.info("Keine Spiele mit Ballbesitzen ab Zone 1.")
        return
    show_chart(plot_season(table))

    # Hinweis auf Spiele mit wenigen Ballbesitzen
    few = table[table.n < MIN_PASSES]
    if not few.empty:
        st.caption(f"Wenige Daten (unter {MIN_PASSES} Ballbesitze ab Zone 1): {', '.join(few.Label)}. "
                   "Diese Werte schwanken stark.")

    # Gleiche Zahlen als Tabelle
    with st.expander("Zahlen als Tabelle"):
        st.dataframe(table[["Label", "Ausgang", "n", "zone2", "zone3"]].round(0).rename(columns={
            "Label": "Spiel", "n": "Ballbesitze ab Zone 1", "zone2": "Zone 2 erreicht (%)", "zone3": "Zone 3 erreicht (%)",
        }), hide_index=True, width="stretch")


# ---------- Tab 3: Gegnerdruck ----------

def pressure_tab(events: pd.DataFrame, season: pd.DataFrame, season_events: pd.DataFrame, matches: pd.DataFrame,
                 squad: str) -> None:
    """Wo setzt uns der Gegner unter Druck? Heatmap mit Median, Druckhöhe pro Spiel, hohes Pressing im Vergleich."""
    # Kernaussage: hoch pressende Gegner gegenüber den anderen (nur mit genug Daten)
    table = pressure_by_match(season_events, matches, squad)
    sentence = high_press_sentence(season, table, squad)
    if sentence:
        st.markdown(sentence)
    else:
        st.caption(f"Für den Vergleich mit hoch pressenden Gegnern gibt es zu wenige Spiele oder Ballbesitze "
                   f"(mindestens {MIN_MATCHES} Spiele und {MIN_PASSES} Ballbesitze pro Gruppe).")

    # Heatmap: wo wir unter Druck kommen (folgt der Auswahl in der Seitenleiste)
    show_chart(plot_pressure_heatmap(events, squad))

    # Pro Spiel: Höhe des Drucks und Anteil in Zone 1 (immer alle Spiele)
    if table.empty:
        return
    st.caption("Die Balken zeigen immer alle Spiele. n = Anzahl eigene Aktionen unter Druck.")
    left, right = st.columns(2)
    show_chart(plot_match_bars(
        table, "median", "Wie hoch presst der Gegner?",
        "Median in Metern vom eigenen Tor | kleiner = Gegner presst höher", " m",
        HIGH_PRESS_METRES, f"links davon: hohes Pressing ({HIGH_PRESS_METRES:g} m)"), left)
    show_chart(plot_match_bars(
        table, "zone1", "Wie oft kommen wir in Zone 1 unter Druck?",
        "Anteil der eigenen Aktionen unter Druck, die in Zone 1 sind", " %"), right)


# ---------- Tab 4: Spielaufbau ----------

def buildup_tab(sequences: pd.DataFrame, events: pd.DataFrame, squad: str, match_id: int | None) -> None:
    """Ziele, Zone 2 / 3 nach Starttyp, Spielaufbau Offensiv und Transition, Seiten und Heatmap."""
    few_data_note(sequences, squad, match_id)

    # Ziele und Aussagen (alle Ballbesitze ab Zone 1)
    show_insights(*overview_insights(sequences, squad))

    # Nach Start des Ballbesitzes, wir gegenüber Gegner
    st.subheader("Wie beginnt der Ballbesitz?")
    types = start_type_table(sequences, squad)
    if types.empty:
        st.info("Keine Ballbesitze ab Zone 1.")
        return
    left, right = st.columns(2)
    show_chart(plot_start_types(types, "zone2", 2), left)
    show_chart(plot_start_types(types, "zone3", 3), right)

    # Filter nach Starttyp für alle Grafiken darunter
    chosen = st.multiselect("Start des Ballbesitzes (gilt für die Grafiken darunter)", START_TYPE_ORDER,
                            default=START_TYPE_ORDER)
    if not chosen:
        st.info("Bitte mindestens einen Start des Ballbesitzes wählen.")
        return
    filtered = sequences[sequences.startType.isin(chosen)]

    # Spielaufbau: Offensiv und Transition nebeneinander, Gegner grau
    st.subheader("Wie weit kommen wir von Zone 1 aus?")
    st.caption("Anteil der Ballbesitze ab Zone 1, die Zone 2 und Zone 3 erreichen. Blau wir, grau der Gegner. "
               "Mit der Maus auf einen Balken zeigen für die Anzahl.")
    left, right = st.columns(2)
    show_chart(plot_buildup_phase(filtered, squad, "IN_POSSESSION"), left)
    show_chart(plot_buildup_phase(filtered, squad, "ATTACKING_TRANSITION"), right)

    # Seiten: raus aus Zone 1 und von Zone 2 in Zone 3
    st.subheader("Über welche Seite kommen wir nach vorne?")
    st.caption("Pfeildicke = Anteil der Versuche über diese Seite. Seite = wo der Versuch startet. "
               "„klappen“ = der Versuch kommt an, „danach in Zone 3“ = der Ballbesitz erreicht später Zone 3.")
    left, right = st.columns(2)
    show_chart(plot_side_panel(filtered, squad, "zone1"), left)
    show_chart(plot_side_panel(filtered, squad, "zone2"), right)

    # Wo spielen wir? Heatmap mit Regler (alle Ballaktionen der Auswahl in der Seitenleiste)
    st.subheader("Wo spielen wir?")
    left, right = st.columns(2)
    opacity = left.slider("Deckkraft der Heatmap", min_value=0.2, max_value=1.0, value=0.85, step=0.05)
    what = right.radio("Was zählt?", ["Alle Ballaktionen", "Nur Pässe"], horizontal=True)
    show_chart(plot_activity_heatmap(events, squad, opacity=opacity, passes_only=what == "Nur Pässe"))


# ---------- Tab 5: Pässe ----------

def pass_charts(events: pd.DataFrame, squad: str, opponent: str) -> None:
    """Passpfeile und Passströme mit Filtern, Erfolg nach Druck und Länge."""
    # Filter in einer Reihe: Zone, Phase, Ausgang, Richtung
    col1, col2, col3, col4 = st.columns(4)
    zones = col1.multiselect("Startzone", [1, 2, 3], default=[1, 2, 3], format_func=lambda z: f"Zone {z}")
    phase_names = col2.multiselect("Phase", list(PHASE_LABELS.values()), default=list(PHASE_LABELS.values()))
    outcomes = col3.multiselect("Ausgang", OUTCOMES, default=OUTCOMES)
    all_directions = ["vorwärts", "seitlich", "rückwärts"]
    directions = col4.multiselect("Passrichtung", all_directions, default=all_directions)
    if not (zones and phase_names and outcomes and directions):
        st.info("Bitte in jedem Filter mindestens einen Wert wählen.")
        return

    # Phasen-Namen zurück in Impect-Werte übersetzen
    phases = [key for key, label in PHASE_LABELS.items() if label in phase_names]
    passes = own_passes(events, squad, zones=zones, phases=phases, outcomes=outcomes, directions=directions)

    # Einzelne Passpfeile mit Regler für die Deckkraft, dann zusammengefasst als Passströme
    pass_opacity = st.slider("Deckkraft der Passpfeile", min_value=0.1, max_value=1.0, value=0.5, step=0.05)
    show_chart(plot_pass_arrows(passes, squad, opponent, opacity=pass_opacity))
    show_chart(plot_pass_flows(passes, squad, opponent))

    # Erfolg nach Druck und Länge.
    # Gleiche Filter wie oben, aber ohne "Ausgang": sonst wäre die Erfolgsquote verfälscht
    st.subheader("Wann kommen unsere Pässe an?")
    all_outcomes = own_passes(events, squad, zones=zones, phases=phases, directions=directions)
    reference = overall_success(all_outcomes)
    st.caption(
        "Filter Startzone, Phase und Passrichtung gelten auch hier, der Filter Ausgang nicht. "
        "Balken = Anteil angekommen, schwarzer Strich = Unsicherheitsbereich (dort liegt die echte Quote "
        f"sehr wahrscheinlich), gestrichelt = alle Pässe. Grau = weniger als {MIN_PASSES} Pässe. "
        "Druck von Impect: 0 = kein Druck, 100 = maximaler Druck."
    )

    # Druck auf den Passgeber und auf den Empfänger nebeneinander, Passlänge darunter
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
    show_chart(plot_success_bars(
        success_by(all_outcomes, "passDistance", LENGTH_BINS, LENGTH_LABELS),
        "Passlänge", f"{squad} | Distanz vom Start zum Ziel", "Passlänge", reference,
    ))


def light_section(events: pd.DataFrame, squad: str, match_id: int | None) -> None:
    """Ampel in Sätzen: Welche Pässe kommen öfter oder seltener an als üblich?"""
    st.subheader("Welche Pässe kommen öfter oder seltener an als üblich?")
    st.markdown(
        "Jeder Pass wird nur mit Pässen aus derselben Zone in dieselbe Richtung verglichen, ein Vorwärtspass also "
        "nur mit anderen Vorwärtspässen. Hier stehen nur die klaren Unterschiede. "
        "Ankommen heisst nur, dass der Mitspieler den Ball hat, nicht, wie wertvoll der Pass war."
    )
    if match_id is not None:
        st.info("In einem einzelnen Spiel sind es meist zu wenige Pässe. Für die Ampel besser „Alle Spiele“ wählen.")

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

    # Was nicht als Satz erscheint, und warum ein Befund Zufall sein kann
    if not light.empty:
        unclear, too_few = int((light.Ampel == "gelb").sum()), int((light.Ampel == "grau").sum())
        tested = len(light) - too_few
        chance = max(1, round(tested * 0.05))
        st.caption(f"Nicht aufgeführt: {unclear} Kombinationen ohne klaren Unterschied, "
                   f"{too_few} mit weniger als {MIN_PASSES} Pässen (zu wenig für eine Aussage). "
                   f"Geprüft werden {tested} Kombinationen (höchstens 27). Bei so vielen Vergleichen kann etwa "
                   f"{chance} grüner oder roter Befund reiner Zufall sein: Befunde im Video prüfen.")


def passes_tab(events: pd.DataFrame, squad: str, opponent: str, match_id: int | None) -> None:
    """Pässe: Ziele, Passpfeile, Passströme, Erfolg nach Druck und Länge, Ampel in Sätzen."""
    # Ziele und Aussagen über alle Pässe (unabhängig von den Filtern darunter)
    show_insights(*pass_insights(own_passes(events, squad)))
    st.caption("Ziel und Aussagen gelten für alle Pässe, die Filter darunter ändern nur die Grafiken.")
    pass_charts(events, squad, opponent)
    light_section(events, squad, match_id)


# ---------- Tab 6: Szenen ----------

def scenes_tab(sequences: pd.DataFrame, matches: pd.DataFrame, squad: str) -> None:
    """Szenen zum Anschauen im Video: Ballverluste unter Druck und Ballbesitze von Zone 1 bis Zone 3."""
    scenes = scene_list(sequences, matches, squad)

    # Filter: Art der Szene und Spiel
    left, right = st.columns(2)
    types = left.multiselect("Szene", SCENE_TYPES, default=SCENE_TYPES)
    games = ["Alle Spiele"] + list(scenes.Spiel.unique())
    game = right.selectbox("Spiel", games)
    chosen = scenes[scenes.Szene.isin(types)]
    if game != "Alle Spiele":
        chosen = chosen[chosen.Spiel == game]

    st.caption("Ballverlust unter Druck: in Zone 1 oder 2, Minute = Ende des Ballbesitzes. "
               "Von Zone 1 bis Zone 3: Minute = Start des Ballbesitzes. Spieler, Aktion, Zone und Druck gehören zur "
               "letzten Aktion des Ballbesitzes. Druck: 0 = kein Druck, 100 = maximaler Druck.")
    if chosen.empty:
        st.info("Keine Szenen für diese Auswahl.")
        return

    # Tabelle und Download
    st.markdown(f"**{len(chosen)} Szenen**")
    st.dataframe(chosen, hide_index=True, width="stretch")
    st.download_button("Als CSV herunterladen", chosen.to_csv(index=False).encode("utf-8-sig"),
                       file_name="szenen.csv", mime="text/csv")


# ---------- Tab 7: Für Analysten ----------

def possession_section(sequences: pd.DataFrame, events: pd.DataFrame, squad: str, folder_name: str,
                       match_id: int | None) -> None:
    """Ballbesitz-Definition: Wann gilt eine Zone als kontrolliert? Mit Schiebereglern zum Ausprobieren."""
    st.subheader("Ballbesitz-Definition")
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
    n = len(own_zone1)
    col1, col2, col3, col4 = st.columns(4)
    col1.metric(f"Zone 2 erreicht (n={n})", percent_text(own_zone1.reachedZone2.mean()))
    col2.metric(f"Zone 2 kontrolliert (n={n})", percent_text(own_zone1.zone2Controlled.mean()))
    col3.metric(f"Zone 3 erreicht (n={n})", percent_text(own_zone1.reachedZone3.mean()))
    col4.metric(f"Zone 3 kontrolliert (n={n})", percent_text(own_zone1.zone3Controlled.mean()))

    # Ziel und Aussage mit der gewählten Definition, Ergebnis nach erstem Versuch, alle Varianten
    show_insights(*possession_insights(controlled, squad))
    st.markdown("**Ergebnis ab Zone 1 nach erstem Versuch nach vorne**")
    st.dataframe(zone1_outcomes(controlled, squad), hide_index=True, width="stretch")
    with st.expander("Alle Definitionen im Vergleich"):
        st.dataframe(compare_definitions(events, sequences, squad, stats=stats), hide_index=True, width="stretch")


def analysts_tab(sequences: pd.DataFrame, events: pd.DataFrame, squad: str, folder_name: str,
                 match_id: int | None) -> None:
    """Für Analysten: Ballbesitz-Definition, Ampel-Raster, mittlere Passrichtung, Rose und alle Definitionen."""
    possession_section(sequences, events, squad, folder_name, match_id)

    # Ampel als Raster
    st.subheader("Ampel: alle Kombinationen")
    st.caption("▲ grün = kommt öfter an, ▼ rot = kommt seltener an (95 %-Konfidenzintervall nach Wilson liegt ganz "
               f"über bzw. unter der Vergleichsquote), ● gelb = kein klarer Unterschied, ○ grau = weniger als "
               f"{MIN_PASSES} Pässe.")
    light = pass_light(events, squad)
    if light.empty:
        st.info("Keine Pässe für die Ampel.")
    else:
        show_chart(plot_pass_light(light, squad))

    # Mittlere Passrichtung und Rose
    st.subheader("Passrichtung")
    st.caption("0 Grad = vorwärts, 90 = links, 270 = rechts (Vektormittel). Konzentration R: 1 = alle Pässe in "
               "dieselbe Richtung, 0 = gleichmässig verteilt. Bei kleinem R sagt die mittlere Richtung wenig aus.")
    st.dataframe(mean_direction(events, squad), hide_index=True)
    show_chart(plot_angle_rose(angle_rose(own_passes(events, squad)), squad))

    # Glossar: Begriffe in Worten (ohne die erste Zeile mit dem Titel)
    st.subheader("Glossar")
    if GLOSSARY.exists():
        with st.expander("Alle Begriffe des Dashboards"):
            st.markdown(GLOSSARY.read_text(encoding="utf-8").split("\n", 1)[1])

    # Alle Werte aus config.py
    st.subheader("Definitionen")
    st.caption("Alle Werte stehen in src/config.py. Werte mit Vorschlag sind mit dem FC St. Gallen abzustimmen.")
    # Als feste Tabelle, damit die Erklärungen ganz sichtbar sind (umbrechen statt abschneiden)
    st.table(definitions_table().set_index("Name in config.py"))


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
    start = teams.index(DEFAULT_TEAM) if DEFAULT_TEAM in teams else 0
    folder_name = st.sidebar.selectbox("Mannschaft", teams, index=start, format_func=team_name)
    squad = team_name(folder_name)
    season, season_events, matches = load(folder_name)

    # Alte Daten ohne team.json oder ohne die neuen Spalten erkennen
    if not is_current(folder_name, season, season_events):
        st.warning("Die Daten sind veraltet. Bitte die Pipeline für diese Mannschaft nochmals ausführen.")
        st.stop()

    # Alle Spiele oder ein einzelnes (mit Resultat)
    matches = matches.sort_values("Datum")
    labels = ["Alle Spiele"] + [f"{row.Datum} gegen {row.Gegner} ({row.Ort}) {row.Resultat}"
                                for row in matches.itertuples()]
    choice = st.sidebar.selectbox("Spiel", labels)
    match_id, sequences, events = None, season, season_events
    if choice != "Alle Spiele":
        match_id = int(matches.Spiel.iloc[labels.index(choice) - 1])
        sequences = season[season.matchId == match_id]
        events = season_events[season_events.matchId == match_id]

    # Sieben Bereiche: zuerst für den Trainer, zuletzt für Analysten
    tabs = st.tabs(["Auf einen Blick", "Saisonverlauf", "Gegnerdruck", "Spielaufbau", "Pässe", "Szenen",
                    "Für Analysten"])
    with tabs[0]:
        glance_tab(sequences, season, squad, match_id)
    with tabs[1]:
        season_tab(season, matches, squad)
    with tabs[2]:
        pressure_tab(events, season, season_events, matches, squad)
    with tabs[3]:
        buildup_tab(sequences, events, squad, match_id)
    with tabs[4]:
        passes_tab(events, squad, opponent_name(events, squad), match_id)
    with tabs[5]:
        scenes_tab(sequences, matches, squad)
    with tabs[6]:
        analysts_tab(sequences, events, squad, folder_name, match_id)


main()
