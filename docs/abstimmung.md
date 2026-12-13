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
| 6 | Ballverlust | Nach dem Ballbesitz hat der Gegner den Ball (gleiche Halbzeit), ohne dass wir abgeschlossen haben. Ball ins Aus und eigenes Foul zählen dazu | Sollen Bälle ins Aus und Fouls als Ballverlust zählen? | `SHOT_ACTIONS` |
| 7 | Start des Ballbesitzes | Abstoss, Einwurf, Freistoss / Ecke, Nach Ballgewinn, Aus dem Spiel | Eine Torhüter-Parade (`GK_SAVE`) zählt zurzeit als „Aus dem Spiel“ (4 Ballbesitze). Soll sie zu „Nach Ballgewinn“? | `START_TYPES` |
| 8 | Passlänge | Kurz unter 15 m, lang ab 30 m, hohe und diagonale Bälle immer lang | Passen die Grenzen zum Spielstil der U21? | `SHORT_PASS_MAX`, `LONG_PASS_MIN`, `LONG_PASS_ACTIONS` |
| 9 | Standards im Aufbau | Abstoss, Freistoss und Einwurf zählen wie ein Pass als Versuch aus Zone 1 | Sollen Standards zum Spielaufbau zählen oder getrennt betrachtet werden? | `SET_PIECE_PASSES` |
| 10 | Angekommen | Nur Impect `SUCCESS`, umkämpfte Bälle (`NEUTRAL`) zählen nicht | Ist ein umkämpfter Ball, den danach ein Mitspieler hat, für den Trainer angekommen? | `src/features/passes.py` |
| 11 | Mindestanzahl | Unter 30 Pässen oder Ballbesitzen keine Aussage | Reicht 30, oder lieber strenger (z. B. 50)? | `MIN_PASSES` |

## Ziele

Gewählt knapp über den Werten der Saison 26/27, damit sie erreichbar sind, aber eine Verbesserung verlangen.

| Nr. | Ziel | Vorschlag | Saison 26/27 | Name in config.py |
|---|---|---|---|---|
| 1 | Ballbesitze ab Zone 1, die Zone 2 erreichen | mindestens 65 % | 59 % | `GOALS["zone2_reached"]` |
| 2 | Ballbesitze ab Zone 1, die Zone 3 erreichen | mindestens 30 % | 25 % | `GOALS["zone3_reached"]` |
| 3 | Kontrollierter Aufbau ab Zone 1 | mindestens 25 % | 22 % | `GOALS["controlled_buildup"]` |
| 4 | Pässe unter Druck, die ankommen | mindestens 72 % | 69 % | `GOALS["success_under_pressure"]` |
| 5 | Vorwärtspässe aus Zone 1, die ankommen | mindestens 70 % | 67 % | `GOALS["forward_success_zone1"]` |
| 6 | Pässe in roten Kombinationen der Ampel | höchstens 15 % | 18 % | `GOALS["red_share_max"]` |

Fragen an den Verein:

- Sind das die richtigen Ziele für die U21, oder gibt es eigene Zielwerte des Vereins?
- Soll es ein Ziel für **Ballverluste in Zone 1 unter Druck** geben? (Saison: 9.1 pro Spiel, Gegner 13.1)
- Sollen die Ziele für Offensiv und Transition getrennt gelten? (Saison Zone 3 erreicht: Offensiv 36 %, Transition 15 %)
