"""Zeigt Erfolg nach Druck (Passgeber und Empfänger), nach Passlänge und das Rosendiagramm der Passrichtungen.

Start aus dem Projektordner: python -m scripts.druck_laenge_anschauen
Die Tabellen werden ausgegeben, die Grafiken als HTML gespeichert und das Rosendiagramm im Browser geöffnet.
"""

import webbrowser

import pandas as pd

from src.config import DATA_PROCESSED
from src.features.actions import add_action_features
from src.features.passes import add_pass_features
from src.features.zones import add_zone_features
from src.ingestion.impect_api import read_local_events
from src.menu import choose, choose_local_match
from src.metrics.passes import (
    LENGTH_BINS, LENGTH_LABELS, PRESSURE_BINS, PRESSURE_LABELS, add_receiver_next_pass, angle_rose, success_by,
)
from src.preprocessing.clean import clean_events
from src.visualization.charts import overall_success, plot_angle_rose, plot_success_bars
from src.visualization.interactive import own_passes

pd.set_option("display.width", 200)

# Spiel aus data/raw wählen (kein Login nötig)
match_id = choose_local_match()
events = add_pass_features(add_action_features(add_zone_features(clean_events(read_local_events(match_id)))))
events = add_receiver_next_pass(events)

# Team wählen, alle Pässe mit Ball (ohne Filter)
squads = sorted(events.squadName.dropna().unique())
squad = squads[choose("Team wählen:", squads)]
passes = own_passes(events, squad)
reference = overall_success(passes)
print(f"\n{len(passes)} Pässe, {reference:.1f} % angekommen")

# Tabellen
passer = success_by(passes, "pressure", PRESSURE_BINS, PRESSURE_LABELS)
receiver = success_by(passes, "receptionPressure", PRESSURE_BINS, PRESSURE_LABELS, success="receiverNextPassSuccess")
length = success_by(passes, "passDistance", LENGTH_BINS, LENGTH_LABELS)
rose = angle_rose(passes)

print("\nDruck auf den Passgeber -> kommt der Pass an?")
print(passer.to_string(index=False))
print("\nDruck auf den Empfänger -> kommt sein nächster Pass an?")
print(f"({passes.receiverNextPassSuccess.notna().sum()} von {passes.receptionPressure.notna().sum()} angekommenen Pässen, "
      "bei denen der Empfänger selbst weiterspielt)")
print(receiver.to_string(index=False))
print("\nPasslänge -> kommt der Pass an?")
print(length.to_string(index=False))
print("\nPassrichtung (0 = vorwärts, 90 = links, 180 = rückwärts, 270 = rechts):")
print(rose.to_string(index=False))

# Grafiken als HTML speichern
folder = DATA_PROCESSED / "grafiken"
folder.mkdir(parents=True, exist_ok=True)
name = f"{match_id}_{squad.replace(' ', '_')}"
figures = {
    "druck_passgeber": plot_success_bars(passer, "Druck auf den Passgeber", squad, "Druck auf den Passgeber", reference),
    "druck_empfaenger": plot_success_bars(receiver, "Druck auf den Empfänger", "Kommt sein nächster Pass an?",
                                          "Druck bei der Ballannahme", reference),
    "passlaenge": plot_success_bars(length, "Passlänge", squad, "Passlänge", reference),
    "passrichtung": plot_angle_rose(rose, squad),
}
print("\nGespeichert:")
for key, figure in figures.items():
    path = folder / f"{name}_{key}.html"
    figure.write_html(path, include_plotlyjs="cdn")
    print(f"  {path}")

# Rosendiagramm im Browser öffnen
webbrowser.open((folder / f"{name}_passrichtung.html").as_uri())
