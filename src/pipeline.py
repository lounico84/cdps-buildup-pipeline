"""Ganze Pipeline für alle Spiele einer Mannschaft.

Start aus dem Projektordner: python -m src.pipeline
Ergebnisse landen in data/processed/<Mannschaft>/: genau die Dateien, die das Dashboard liest
(events.parquet, sequences.parquet, spiele.csv, team.json).
"""

import json

import pandas as pd

from src.config import DATA_PROCESSED
from src.events.sequences import build_sequences
from src.ingestion.impect_api import (
    connect, get_iterations, get_local_matches, get_matches, get_squads, load_events, matches_of_squad, read_local_events,
)
from src.menu import choose
from src.metrics.buildup import after_regain, buildup_from_zone1
from src.preprocessing.prepare import prepare_events


def choose_local() -> tuple[str, list[int]]:
    """Mannschaft aus den bereits geladenen Spielen wählen (kein Login nötig)."""
    matches = get_local_matches()
    if matches.empty:
        raise SystemExit("Noch keine Spiele in data/raw.")

    # Mannschaft wählen, dann alle ihre lokalen Spiele
    squads = get_squads(matches)
    squad = squads[choose("Mannschaft wählen:", squads)]
    return squad, matches_of_squad(matches, squad).matchId.astype(int).tolist()


def choose_impect(api) -> tuple[str, list[int]]:
    """Saison und Mannschaft bei Impect wählen."""
    # Saison wählen
    iterations = get_iterations(api)
    labels = [f"{row.competitionName} {row.season}" for row in iterations.itertuples()]
    iteration = int(iterations.id[choose("Saison wählen:", labels)])

    # Mannschaft wählen, dann alle ihre Spiele mit Daten
    matches = get_matches(api, iteration)
    squads = get_squads(matches)
    squad = squads[choose("Mannschaft wählen:", squads)]
    return squad, matches_of_squad(matches, squad).id.astype(int).tolist()


def match_info(raw: pd.DataFrame, squad: str) -> dict:
    """Datum, Gegner, Heim/Auswärts und Resultat eines Spiels (aus Sicht der Mannschaft)."""
    first = raw.iloc[0]
    home = first.homeSquadName == squad

    # Tore aus den Events: Tor zählt für das eigene Team, Eigentor für den Gegner (ohne Elfmeterschiessen)
    goals = raw[raw.actionType.isin(["GOAL", "OWN_GOAL"]) & (raw.periodId != 5)]
    own_team = goals.squadName == squad
    scored = int(((goals.actionType == "GOAL") & own_team).sum() + ((goals.actionType == "OWN_GOAL") & ~own_team).sum())
    conceded = int(len(goals) - scored)

    return {
        "Spiel": int(first.matchId),
        "Datum": str(first.dateTime)[:10],
        "Gegner": first.awaySquadName if home else first.homeSquadName,
        "Ort": "Heim" if home else "Auswärts",
        "Resultat": f"{scored}:{conceded}",
        "Ausgang": "Sieg" if scored > conceded else "Niederlage" if scored < conceded else "Unentschieden",
    }


def main() -> None:
    # Datenquelle wählen
    source = choose("Woher kommen die Spiele?", [
        "Bereits geladene Spiele (ohne Login)",
        "Alle Spiele einer Mannschaft von Impect laden",
    ])
    api = connect() if source == 1 else None
    squad, match_ids = choose_impect(api) if api else choose_local()
    print(f"\n{squad}: {len(match_ids)} Spiele")

    # Jedes Spiel laden, bereinigen, Zonen, Aktionstyp und Passrichtung ergänzen, Sequenzen bilden
    all_events, all_sequences, infos, failed = [], [], [], []
    for match_id in match_ids:
        # Spiel laden; schlägt es fehl, überspringen statt alles abzubrechen
        try:
            raw = load_events(api, match_id) if api else read_local_events(match_id)
        except Exception as error:
            print(f"  Spiel {match_id} übersprungen: {error}")
            failed.append(match_id)
            continue

        events = prepare_events(raw)
        all_events.append(events)
        all_sequences.append(build_sequences(events))
        infos.append(match_info(raw, squad))
        print(f"  {infos[-1]['Datum']} gegen {infos[-1]['Gegner']}: {len(all_sequences[-1])} Ballbesitze")

    # Ohne ein einziges Spiel gibt es nichts auszuwerten
    if not all_events:
        raise SystemExit("Kein Spiel konnte geladen werden.")

    # Alle Spiele zusammenfügen
    events = pd.concat(all_events, ignore_index=True)
    sequences = pd.concat(all_sequences, ignore_index=True)

    # Ordner pro Mannschaft (Leerzeichen im Ordnernamen vermeiden)
    folder = DATA_PROCESSED / squad.replace(" ", "_")
    folder.mkdir(parents=True, exist_ok=True)

    # Nur speichern, was das Dashboard liest: Events, Ballbesitze, Spielliste und der echte Teamname
    events.to_parquet(folder / "events.parquet", index=False)
    sequences.to_parquet(folder / "sequences.parquet", index=False)
    pd.DataFrame(infos).to_csv(folder / "spiele.csv", index=False, encoding="utf-8-sig")
    (folder / "team.json").write_text(json.dumps({"name": squad}, ensure_ascii=False), encoding="utf-8")

    # Kurze Zusammenfassung für die eigene Mannschaft, geordneter Start und nach Ballgewinn getrennt
    # (nur Ausgabe, wird nicht gespeichert)
    own = sequences[sequences.squadName == squad]
    regain = after_regain(own)
    parts = [buildup_from_zone1(group.assign(matchId="Saison"), by_phase=False).assign(Start=name)
             for name, group in [("Geordnet", own[~regain]), ("Nach Ballgewinn", own[regain])]]
    summary = pd.concat(parts).drop(columns=["Spiel", "Team"])
    print(f"\nSpielaufbau ab Zone 1, alle Spiele ({squad}):")
    print(summary[["Start", *summary.columns[:-1]]].to_string(index=False))
    print(f"\nGespeichert in {folder}")

    # Hinweis auf übersprungene Spiele
    if failed:
        print(f"\nNicht geladen: {failed}. Pipeline später nochmals starten, "
              "bereits geladene Spiele werden nicht erneut angefragt.")


if __name__ == "__main__":
    main()
