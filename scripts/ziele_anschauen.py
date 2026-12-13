"""Zeigt die Ziele (Vorschlag aus config.GOALS) und die automatischen Aussagen pro Dashboard-Bereich.

Start aus dem Projektordner: python -m scripts.ziele_anschauen
In einem einzelnen Spiel fehlen manche Aussagen, weil es zu wenige Ballbesitze oder Pässe hat (unter 30).
"""

from src.config import GOALS
from src.events.possession import add_control
from src.events.sequences import build_sequences
from src.features.actions import add_action_features
from src.features.passes import add_pass_features
from src.features.zones import add_zone_features
from src.ingestion.impect_api import read_local_events
from src.menu import choose, choose_local_match
from src.metrics.insights import light_insights, overview_insights, pass_insights, possession_insights
from src.metrics.passes import pass_light
from src.preprocessing.clean import clean_events
from src.visualization.interactive import own_passes

# Spiel aus data/raw wählen (kein Login nötig), Pipeline bis zu den Ballbesitzen
match_id = choose_local_match()
events = add_pass_features(add_action_features(add_zone_features(clean_events(read_local_events(match_id)))))
sequences = build_sequences(events)

# Team wählen
squads = sorted(events.squadName.dropna().unique())
squad = squads[choose("Team wählen:", squads)]

# Ziele aus config.py
print("\nZiele (Vorschlag, in %):")
for key, value in GOALS.items():
    print(f"  {key}: {value}")

# Pro Bereich: Ziele und Aussagen (ohne Markdown-Sterne für die Konsole)
sections = {
    "Überblick": overview_insights(sequences, squad),
    "Ballbesitz-Definition": possession_insights(add_control(events, sequences), squad),
    "Pässe": pass_insights(own_passes(events, squad)),
    "Ampel": light_insights(pass_light(events, squad)),
}
for name, (goals, facts) in sections.items():
    print(f"\n--- {name} ---")
    for line in goals + facts:
        print("  " + line.replace("**", "").replace(" ", " "))
