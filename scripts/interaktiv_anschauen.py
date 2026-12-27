"""Zeigt die interaktiven Plotly-Grafiken: Seiten, Passpfeile und Passströme.

Start aus dem Projektordner: python -m scripts.interaktiv_anschauen
Die Grafiken werden als HTML-Dateien gespeichert, die Passpfeile werden im Browser geöffnet.
"""

import webbrowser

from src.config import DATA_PROCESSED
from src.events.sequences import build_sequences
from src.helpers import opponent_name
from src.ingestion.impect_api import read_local_events
from src.menu import choose, choose_local_match
from src.preprocessing.prepare import prepare_events
from src.visualization.buildup import plot_side_panel
from src.visualization.passes import own_passes, plot_pass_arrows, plot_pass_flows

# Spiel aus data/raw wählen (kein Login nötig)
match_id = choose_local_match()
events = prepare_events(read_local_events(match_id))

# Team wählen
squads = sorted(events.squadName.dropna().unique())
squad = squads[choose("Team wählen:", squads)]

# Ballbesitze für die Seiten
sequences = build_sequences(events)

# Pässe des Teams (hier ohne Filter, im Dashboard mit Zone, Phase und Ergebnis)
passes = own_passes(events, squad)

# Alle Grafiken erstellen und als HTML speichern
folder = DATA_PROCESSED / "grafiken"
folder.mkdir(parents=True, exist_ok=True)
name = f"{match_id}_{squad.replace(' ', '_')}"
figures = {
    "seiten_zone1": plot_side_panel(sequences, squad, "zone1"),
    "seiten_zone2": plot_side_panel(sequences, squad, "zone2"),
    "passpfeile": plot_pass_arrows(passes, squad, opponent_name(events, squad)),
    "passstroeme": plot_pass_flows(passes, squad, opponent_name(events, squad)),
}
print("\nGespeichert:")
for key, figure in figures.items():
    path = folder / f"{name}_{key}.html"
    figure.write_html(path, include_plotlyjs="cdn")
    print(f"  {path}")

# Passpfeile im Browser öffnen
webbrowser.open((folder / f"{name}_passpfeile.html").as_uri())
