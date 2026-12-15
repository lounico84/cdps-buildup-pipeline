"""Dashboard für den Trainer: Wie kommen wir von Zone 1 nach vorne, und wo presst der Gegner?

Start aus dem Projektordner: python -m streamlit run dashboard/app.py
Vorher die Pipeline ausführen (python -m src.pipeline), sie erzeugt die Daten in data/processed.

Diese Datei lädt die Daten, baut die Seitenleiste und die Navigation. Jede Seite ist eine eigene Datei in
dashboard/seiten/ und liest die Auswahl aus st.session_state.
"""

import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

# Projektordner zum Suchpfad hinzufügen, damit "from src..." und "from dashboard..." funktionieren
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.config import DATA_PROCESSED, DEFAULT_TEAM, GOALS, MIN_PASSES
from src.metrics.passes import add_receiver_next_pass

# Spalten, die die aktuelle Pipeline schreibt: fehlen sie, sind die Daten veraltet
SEQUENCE_COLUMNS = ["inZone2", "exitSide", "zone3EntrySide", "startType", "endsWithLoss", "dangerousLoss", "lastZone"]
EVENT_COLUMNS = ["passOutcome", "receptionPressure", "passSuccess"]

# Kurzer Name und Erklärung (im Fragezeichen) für jedes Ziel in der Seitenleiste (Schlüssel wie in config.GOALS)
GOAL_FIELDS = {
    "zone2_reached": ("Zone 2 erreicht", "Mindestens so viele Prozent der Ballbesitze ab Zone 1 erreichen Zone 2."),
    "zone3_reached": ("Zone 3 erreicht", "Mindestens so viele Prozent der Ballbesitze ab Zone 1 erreichen Zone 3."),
    "controlled_buildup": ("Kontrollierter Aufbau",
                           "Mindestens so viele Prozent der Ballbesitze ab Zone 1 sind ein kontrollierter Aufbau."),
    "success_under_pressure": ("Pässe unter Druck", "Mindestens so viele Prozent der Pässe unter Druck kommen an."),
    "forward_success_zone1": ("Vorwärts aus Zone 1",
                              "Mindestens so viele Prozent der Vorwärtspässe aus Zone 1 kommen an."),
    "red_share_max": ("Rote Passarten, höchstens",
                      "Höchstens so viele Prozent unserer Pässe gehören zu roten Passarten."),
}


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


def season_text(dates: pd.Series) -> str:
    """Saison aus dem ersten Spieldatum, z. B. "2026-08-08" -> "Saison 26/27" (eine Saison beginnt im Juli)."""
    first = pd.to_datetime(dates.min())
    start = first.year if first.month >= 7 else first.year - 1
    return f"Saison {start % 100:02d}/{(start + 1) % 100:02d}"


def is_current(folder_name: str, sequences: pd.DataFrame, events: pd.DataFrame) -> bool:
    """Stammen die Daten von der aktuellen Pipeline? (team.json vorhanden und alle nötigen Spalten da)"""
    has_team = (DATA_PROCESSED / folder_name / "team.json").exists()
    has_columns = set(SEQUENCE_COLUMNS) <= set(sequences.columns) and set(EVENT_COLUMNS) <= set(events.columns)
    return has_team and has_columns


def goal_inputs() -> dict:
    """Ein Feld pro Ziel in der Seitenleiste. Am Anfang stehen die Vorschläge aus config.GOALS."""
    goal_values = {}
    with st.sidebar.expander("🎯 Ziele anpassen"):
        st.caption("In Prozent. Gilt für alle Seiten bis zum Neuladen.")
        for key, (label, explanation) in GOAL_FIELDS.items():
            goal_values[key] = st.number_input(f"{label} (%)", min_value=0, max_value=100, value=GOALS[key], step=1,
                                               help=explanation)
    return goal_values


def main() -> None:
    """Seitenleiste (Mannschaft, Spiel, Ziele), Prüfung der Daten, Auswahl für die Seiten und Navigation."""
    st.set_page_config(page_title="Spielaufbau", layout="wide")
    st.title("Spielaufbau")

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

    # Alle Spiele oder ein einzelnes (kurz, damit es in die Seitenleiste passt: 08.08. FC Locarno 3:2)
    matches = matches.sort_values("Datum")
    labels = ["Alle Spiele"] + [f"{row.Datum[8:10]}.{row.Datum[5:7]}. {row.Gegner} {row.Resultat}"
                                for row in matches.itertuples()]
    choice = st.sidebar.selectbox("Spiel", labels)
    match_id, sequences, events = None, season, season_events
    if choice != "Alle Spiele":
        match = matches.iloc[labels.index(choice) - 1]
        match_id = int(match.Spiel)
        sequences = season[season.matchId == match_id]
        events = season_events[season_events.matchId == match_id]

        # Hinweis, wenn das Spiel wenige Ballbesitze ab Zone 1 hat
        n = int(((sequences.squadName == squad) & (sequences.startZone == 1)).sum())
        if n < MIN_PASSES:
            st.sidebar.info(f"Nur {n} Ballbesitze ab Zone 1. Die Prozente schwanken stark, "
                            "zum Vergleich besser „Alle Spiele“ wählen.")

    # Eigene Ziele (gelten für alle Seiten)
    goal_values = goal_inputs()

    # Graue Zeile unter dem Titel: Mannschaft, Saison und alle Spiele oder das gewählte Spiel mit Ort
    if match_id is None:
        st.caption(f"{squad} | {season_text(matches.Datum)} | {len(matches)} Spiel{'e' if len(matches) != 1 else ''}")
    else:
        date = f"{match.Datum[8:10]}.{match.Datum[5:7]}.{match.Datum[:4]}"
        st.caption(f"{squad} | {date} gegen {match.Gegner} ({match.Ort}) {match.Resultat}")

    # Auswahl für die Seiten speichern
    st.session_state.folder_name = folder_name
    st.session_state.squad = squad
    st.session_state.match_id = match_id
    st.session_state.matches = matches
    st.session_state.season = season
    st.session_state.season_events = season_events
    st.session_state.sequences = sequences
    st.session_state.events = events
    st.session_state.goal_values = goal_values

    # Navigation: zuerst die Seiten für den Trainer, dann für Analysten
    pages = {
        "Trainer": [
            st.Page("seiten/uebersicht.py", title="Übersicht", default=True),
            st.Page("seiten/saisonverlauf.py", title="Saisonverlauf"),
            st.Page("seiten/gegnerdruck.py", title="Gegnerdruck"),
            st.Page("seiten/spielaufbau.py", title="Spielaufbau"),
            st.Page("seiten/paesse.py", title="Pässe"),
            st.Page("seiten/szenen.py", title="Szenen"),
        ],
        "Analyse": [
            st.Page("seiten/spielaufbau_detail.py", title="Spielaufbau im Detail"),
            st.Page("seiten/ballbesitz.py", title="Ballbesitz-Definition"),
            st.Page("seiten/ampel.py", title="Ampel und Passrichtungen"),
            st.Page("seiten/definitionen.py", title="Definitionen und Glossar"),
        ],
    }
    st.navigation(pages).run()


main()
