# Mit dem FC St. Gallen abzustimmen

Diese Definitionen und Ziele sind Vorschläge. Sie stehen alle in `src/config.py` und lassen sich dort an einer Stelle
ändern. Danach die Pipeline neu ausführen (`python -m src.pipeline`).

Die Werte in Klammern beziehen sich auf die FC St. Gallen U21, Saison 26/27 (12 Spiele).

## Definitionen

| Nr. | Thema | Vorschlag | Frage an den Verein | Name in config.py |
|---|---|---|---|---|
| 1 | Zonen | Feld in drei gleich lange Drittel (je 35 m), nach den Spielfeldbereichen von Impect | Passt die Einteilung in Drittel, oder soll Zone 1 z. B. nur bis zur Strafraumgrenze plus x Meter gehen? | `ZONES`, `ZONE_EDGES` |
| 2 | Seiten | Mitte bis 9.15 m neben der Mittelachse, Halbraum und Flügel zählen zu links bzw. rechts | Sollen die Halbräume eine eigene Seite sein (fünf statt drei Streifen)? | `SIDE_EDGE` |
| 3 | Unter Druck | Ab Impect-Druck 30 (von 0 bis 100) | Ab welchem Druck spricht der Trainer von „unter Druck“? | `PRESSURE_THRESHOLD` |
| 4 | Kontrollierter Aufbau | Nach Ankunft in einer Zone mindestens 2 aufeinanderfolgende angekommene Pässe, keine Mindestzeit | Wie viele Pässe oder Sekunden machen für den Verein „Kontrolle“ aus? (Saison: 22 % kontrollierter Aufbau ab Zone 1) | `POSSESSION_MIN_PASSES`, `POSSESSION_MIN_SECONDS` |
| 5 | Hohes Pressing | Der Gegner setzt uns im Median näher als 52.5 m (Mittellinie) am eigenen Tor unter Druck | Ab wann gilt ein Gegner als hoch pressend? (Saison: 3 von 12 Gegnern) | `HIGH_PRESS_METRES` |
| 6 | Ballverlust | Nach dem Ballbesitz hat der Gegner den Ball (gleiche Halbzeit), ohne dass wir abgeschlossen haben. Ball ins Aus und eigenes Foul zählen dazu. Gefährlich, wenn der Gegner danach bis Zone 3 kommt oder abschliesst | Sollen Bälle ins Aus und Fouls als Ballverlust zählen? Ist „bis Zone 3 oder Abschluss“ die richtige Grenze für gefährlich? | `SHOT_ACTIONS` |
| 7 | Start des Ballbesitzes | Abstoss, Torhüter (aus der Hand), Einwurf, Freistoss / Ecke, Nach Ballgewinn, Aus dem Spiel. Ist die erste eigene Aktion kein Standard und kein Ballgewinn, zählt das Event davor (Fang unseres Torhüters oder Ball beim Gegner) | Soll der Torhüter mit dem Ball am Fuss (nach Rückpass) ein eigener Starttyp sein? Zurzeit „Aus dem Spiel“ bzw. „Nach Ballgewinn“. (Saison ab Zone 1: 88 Ballbesitze aus der Hand, nur noch 9 „Aus dem Spiel“) | `START_TYPES`, `KEEPER_CATCH` |
| 8 | Passlänge | Kurz unter 15 m, lang ab 30 m, dazwischen mittel. Hohe, gechippte und diagonale Bälle unter 30 m heissen „Hoher Ball“ | Passen die Grenzen zum Spielstil der U21? (Saison: 362 hohe Bälle, Median 15 m, 656 lange Bälle, Median 41 m) | `SHORT_PASS_MAX`, `LONG_PASS_MIN`, `HIGH_PASS_ACTIONS` |
| 9 | Standards im Aufbau | Abstoss, Freistoss und Einwurf zählen wie ein Pass als Versuch aus Zone 1 | Sollen Standards zum Spielaufbau zählen oder getrennt betrachtet werden? | `SET_PIECE_PASSES` |
| 10 | Angekommen | Nur Impect `SUCCESS`, umkämpfte Bälle (`NEUTRAL`) zählen nicht | Ist ein umkämpfter Ball, den danach ein Mitspieler hat, für den Trainer angekommen? | `src/features/passes.py` |
| 11 | Mindestanzahl | Unter 30 Pässen oder Ballbesitzen keine Aussage | Reicht 30, oder lieber strenger (z. B. 50)? | `MIN_PASSES` |
| 12 | Szenenliste | Gefährliche Ballverluste in Zone 1 oder 2 unter Druck und Wege von Zone 1 bis Zone 3 mit Abschluss (Saison: etwa 16 Szenen pro Spiel) | Passt die Menge fürs Video? Nur Zone 1 ergäbe etwa 10 Szenen pro Spiel | `SCENE_LOSS_ZONES` |

## Ziele

Gewählt knapp über den Werten der Saison 26/27, damit sie erreichbar sind, aber eine Verbesserung verlangen.
Im Dashboard lassen sie sich in der Seitenleiste unter „Ziele anpassen“ ausprobieren. Die festen Startwerte
stehen in `src/config.py`.

| Nr. | Ziel | Vorschlag | Saison 26/27 | Name in config.py |
|---|---|---|---|---|
| 1 | Ballbesitze ab Zone 1, die Zone 2 erreichen | mindestens 65 % | 59 % | `GOALS["zone2_reached"]` |
| 2 | Ballbesitze ab Zone 1, die Zone 3 erreichen | mindestens 30 % | 25 % | `GOALS["zone3_reached"]` |
| 3 | Kontrollierter Aufbau ab Zone 1 | mindestens 25 % | 22 % | `GOALS["controlled_buildup"]` |
| 4 | Pässe unter Druck, die ankommen | mindestens 72 % | 69 % | `GOALS["success_under_pressure"]` |
| 5 | Vorwärtspässe aus Zone 1, die ankommen | mindestens 70 % | 67 % | `GOALS["forward_success_zone1"]` |
| 6 | Pässe in roten Passarten der Ampel | höchstens 15 % | 18 % | `GOALS["red_share_max"]` |

Fragen an den Verein:

- Sind das die richtigen Ziele für die U21, oder gibt es eigene Zielwerte des Vereins?
- Soll es ein Ziel für **Ballverluste in Zone 1 unter Druck** geben? (Saison: 9.1 pro Spiel, Gegner 13.1)
- Sollen die Ziele für Offensiv und Transition getrennt gelten? (Saison Zone 3 erreicht: Offensiv 36 %, Transition 15 %)

## Dashboard

- Das Grün für Knöpfe und Regler (`#00843d` in `.streamlit/config.toml`) ist dem Vereinsgrün nur angenähert.
  Welchen Farbcode verwendet der FC St. Gallen?
- Die Übersicht zeigt drei Kennzahlen im Vergleich zum Gegner. Sind das die drei, die der Trainer zuerst sehen will?
