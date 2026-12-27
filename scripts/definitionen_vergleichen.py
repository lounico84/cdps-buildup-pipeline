"""Vergleicht die Ballbesitz-Definitionen: Wie viele Ballbesitze ab Zone 1 sind je nach Definition kontrolliert?

Rechnet über alle Spiele in data/raw, an denen das gewählte Team beteiligt ist.
Start aus dem Projektordner: python -m scripts.definitionen_vergleichen
"""

import pandas as pd

from src.events.sequences import build_sequences
from src.ingestion.impect_api import get_local_matches, get_squads, matches_of_squad, read_local_events
from src.menu import choose
from src.metrics.possession import compare_definitions
from src.preprocessing.prepare import prepare_events

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 20)

# Team wählen, dann alle seine lokalen Spiele laden
matches = get_local_matches()
squads = get_squads(matches)
squad = squads[choose("Team wählen:", squads)]
match_ids = matches_of_squad(matches, squad).matchId.tolist()
print(f"\n{squad}: {len(match_ids)} Spiele")

# Pipeline bis zu den Ballbesitzen für jedes Spiel
events = pd.concat([
    prepare_events(read_local_events(m)) for m in match_ids
], ignore_index=True)
sequences = pd.concat([build_sequences(events[events.matchId == m]) for m in match_ids], ignore_index=True)

# Wie stark hängt das Ergebnis von der Definition ab?
print("\nBallbesitze ab Zone 1 je nach Definition von 'kontrolliert':")
print(compare_definitions(events, sequences, squad).to_string(index=False))
