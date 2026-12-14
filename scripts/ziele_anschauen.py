"""Zeigt die Ziele (Vorschlag aus config.GOALS) und die automatischen Aussagen pro Dashboard-Bereich.

Start aus dem Projektordner: python -m scripts.ziele_anschauen
In einem einzelnen Spiel fehlen manche Aussagen, weil es zu wenige Ballbesitze oder Pässe hat (unter 30).
"""

from src.config import GOALS
from src.events.possession import add_control
from src.events.sequences import build_sequences
from src.ingestion.impect_api import read_local_events
from src.menu import choose, choose_local_match
from src.metrics.insights import (
    buildup_goals, length_sentence, light_insights, pass_metrics, phase_sentence, possession_insights, side_sentence,
)
from src.metrics.passes import pass_light
from src.preprocessing.prepare import prepare_events
from src.visualization.passes import own_passes

# Spiel aus data/raw wählen (kein Login nötig), Pipeline bis zu den Ballbesitzen
match_id = choose_local_match()
events = prepare_events(read_local_events(match_id))
sequences = build_sequences(events)

# Team wählen
squads = sorted(events.squadName.dropna().unique())
squad = squads[choose("Team wählen:", squads)]

# Ziele aus config.py
print("\nZiele (Vorschlag, in %):")
for key, value in GOALS.items():
    print(f"  {key}: {value}")

# Pro Bereich: Ziele und Aussagen (ohne Markdown-Sterne für die Konsole)
passes = own_passes(events, squad)
sections = {
    "Spielaufbau": (buildup_goals(sequences, squad), [phase_sentence(sequences, squad), side_sentence(sequences, squad)]),
    "Ballbesitz-Definition": possession_insights(add_control(events, sequences), squad),
    "Pässe": ([f"{label}: {value:.0f} % angekommen (n={n}, Ziel {goal or 'keines'})"
               for label, value, n, goal in pass_metrics(passes)], [length_sentence(passes)]),
    "Ampel": light_insights(pass_light(events, squad)),
}
for name, (goals, facts) in sections.items():
    print(f"\n--- {name} ---")
    for line in goals + facts:
        print("  " + line.replace("**", "").replace(" ", " "))
