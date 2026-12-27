# Methoden

Wie aus den Impect-Events die Zahlen im Dashboard entstehen. Alle Schwellen stehen mit ihrem Namen in
`src/config.py`. **Vorschlag** heisst: noch mit dem FC St. Gallen abzustimmen ([abstimmung.md](abstimmung.md)).
Was die Begriffe für den Trainer bedeuten, steht im [Glossar](glossar.md).

## Architektur

```mermaid
flowchart LR
    A[Impect API] --> B[Laden]
    B --> C[Aufbereitung]
    C --> D[Merkmale]
    D --> E[Event Detection]
    E --> F[Speichern]
    F --> G[Dashboard]
```

| Schritt | Eingabe | Aufgabe | Ausgabe | Ordner |
|---|---|---|---|---|
| Laden | Impect API mit Login aus `.env`, oder schon geladene Spiele | Events pro Spiel holen, bei Serverfehlern bis zu 3 Versuche, jedes Spiel nur einmal anfragen | `events_<Spiel>.parquet` | `src/ingestion/`, `data/raw/` |
| Aufbereitung | rohe Events | Spalten wählen, Events ohne Spielinhalt entfernen, Zahlen prüfen, sortieren | bereinigte Events | `src/preprocessing/` |
| Merkmale | bereinigte Events | Zone, Seite, Passart, Passrichtung und Druck pro Aktion | Events mit Merkmalen | `src/features/` |
| Event Detection | Events mit Merkmalen | Aktionen zu Ballbesitzen zusammenfassen: Start, Versuche, erster Druck, Ende | eine Zeile pro Ballbesitz | `src/events/` |
| Speichern | Events, Ballbesitze, Spielinfos | alle Spiele einer Mannschaft zusammenfügen | `events.parquet`, `sequences.parquet`, `spiele.csv`, `team.json` | `src/pipeline.py`, `data/processed/<Mannschaft>/` |
| Dashboard | Dateien aus `data/processed/` | Kennzahlen, Sätze und Grafiken für die gewählte Mannschaft und das Spiel | Seiten im Browser | `dashboard/`, `src/metrics/`, `src/visualization/` |

Die Pipeline startet mit `python -m src.pipeline`. Das Dashboard liest nur die vier Dateien aus `data/processed/`.

## Aufbereitung

- **Entfernt**: alle Spalten, die nicht gebraucht werden, und Events ohne Spielinhalt (`NO_VIDEO`, `FINAL_WHISTLE`).
  Fehlt eine Spalte, wird sie leer ergänzt.
- **Geprüft**: Zahlenspalten werden zu Zahlen, ungültige Werte bleiben leer. Die Events werden nach Spiel und
  Reihenfolge (`eventNumber`) sortiert. Ein Spiel, das sich nicht laden lässt, wird übersprungen und am Ende
  gemeldet. Das Resultat kommt aus den Toren (Eigentore für den Gegner, ohne Elfmeterschiessen). Das Dashboard
  prüft beim Start, ob die Dateien von der aktuellen Pipeline stammen, sonst bittet es um einen neuen Lauf.
- **Spielrichtung und Koordinaten**: Impect gibt jede Aktion aus Sicht des Teams an, das sie ausführt. Das Feld ist
  105 x 68 m, der Ursprung liegt in der Mitte, und jedes Team spielt von links (eigenes Tor bei x = -52.5) nach
  rechts. Der Abstand zum eigenen Tor ist darum x + 52.5 m, ohne Umrechnung pro Halbzeit.
- **Gespiegelte Seite**: Für das Team ohne Ball sind x und y gespiegelt, sein links ist unser rechts. Damit links,
  Mitte und rechts immer aus Sicht des Teams mit Ball gelten, wird y bei Aktionen des Teams ohne Ball umgedreht.

## Merkmale (pro Aktion)

- **Zone**: Der Impect-Spielfeldbereich wird zur Zone: `OWN_BOX` und `FIRST_THIRD` = 1, `MIDDLE_THIRD` = 2,
  `FINAL_THIRD` und `OPPONENT_BOX` = 3 (`ZONES`, Vorschlag).
- **Seite**: Liegt y am Start über `SIDE_EDGE` = 9.15 m, ist es links, unter -9.15 m rechts, dazwischen Mitte
  (Vorschlag).
- **Passart**: Ein Pass oder Standard aus `SET_PIECE_PASSES` ist ab `LONG_PASS_MIN` = 30 m ein Langer Ball,
  darunter mit einer Impect-Passart aus `HIGH_PASS_ACTIONS` ein Hoher Ball, sonst unter `SHORT_PASS_MAX` = 15 m kurz
  und dazwischen mittel (alles Vorschlag), `DRIBBLE` ist ein Dribbling.
- **Passrichtung**: Ein Pass aus dem Spiel ist vorwärts oder rückwärts, wenn sein Impect-Winkel höchstens
  `FORWARD_MAX_DEG` = 45 Grad von dieser Richtung abweicht, sonst seitlich.
- **Unter Druck**: eigene Aktion mit Impect-Druck ab `PRESSURE_THRESHOLD` = 30 auf der Skala 0 bis 100 (Vorschlag).
- **Angekommen**: Impect-Ergebnis `SUCCESS`, umkämpfte Bälle (`NEUTRAL`) zählen nicht (Vorschlag).

## Event Detection (pro Ballbesitz)

Ein **Ballbesitz** sind alle Aktionen des Teams mit Ball, die Impect im selben Spiel mit derselben Nummer
(`sequenceIndex`) führt und die eine Position haben.

- **Start**: Zuerst zählt die erste eigene Aktion (Standard oder Ballgewinn, `START_TYPES`, Vorschlag), sonst das
  Event davor: Fang unseres Torhüters = Torhüter (aus der Hand), Ball beim Gegner = Nach Ballgewinn, alles andere =
  Aus dem Spiel.
- **Geordnet oder nach Ballgewinn**: Nach Ballgewinn heisst Start `START_TYPE_REGAIN` (Vorschlag), alle anderen
  Starts sind geordnet. Die Trennung steht nur an einer Stelle (`after_regain` in `src/metrics/buildup.py`).
  Sie hängt am Start und nicht an der häufigsten Impect-Phase, weil der Start eindeutig und im Video zu erkennen ist.
  Die häufigste Phase kippt bei längeren Ballbesitzen, ein Konter wird mit jeder Aktion zum Offensivspiel.
- **Erster Versuch aus Zone 1**: erster Pass (auch Abstoss, Freistoss oder Einwurf) oder erstes Dribbling, das in
  Zone 1 startet und in Zone 2 oder 3 endet, egal ob es ankommt.
- **Erster Versuch in Zone 3**: erster Pass oder erstes Dribbling, das in Zone 2 startet und in Zone 3 endet.
- **Erster Druck**: erste eigene Aktion unter Druck, gemessen in Sekunden seit der ersten Aktion des Ballbesitzes.
- **Ballverlust**: Der nächste Ballbesitz derselben Halbzeit gehört dem Gegner, und es gab keinen Abschluss
  (`SHOT_ACTIONS`, Vorschlag). Gefährlich ist er, wenn dieser Ballbesitz des Gegners Zone 3 erreicht oder abschliesst.
- **Kontrollierter Aufbau**: Nach der Ankunft in Zone 2 folgen mindestens `POSSESSION_MIN_PASSES` = 2
  aufeinanderfolgende angekommene Pässe ab Zone 2 (Vorschlag). Das rechnet das Dashboard beim Öffnen der Seite.

## Kennzahlen

- **Quote mit Unsicherheitsbereich**: Eine Quote ist der Anteil, der klappt, z. B. angekommene Pässe von allen
  Pässen. Der Unsicherheitsbereich ist das 95 %-Intervall nach Wilson (z = 1.96). Es bleibt auch bei kleinen
  Anzahlen sinnvoll und reicht nie unter 0 % oder über 100 %.
- **Mindestanzahl**: Unter `MIN_PASSES` = 30 Pässen oder Ballbesitzen macht das Dashboard keine Aussage: Es zeigt
  nur n, eine graue Stufe oder einen Hinweis (Vorschlag). Ein Vergleich zwischen Gruppen von Spielen braucht `MIN_MATCHES` = 2 Spiele pro
  Gruppe.
- **Vergleich zweier Quoten**: Enthält das 95 %-Intervall der Differenz nach Newcombe (gebaut aus den zwei
  Wilson-Intervallen) die 0, endet der Satz mit „Der Unterschied kann Zufall sein.“
- **Hohes Pressing**: Ein Gegner presst hoch, wenn der Median des Abstands zum eigenen Tor bei unseren Aktionen unter
  Druck in diesem Spiel unter `HIGH_PRESS_METRES` = 52.5 m liegt (Vorschlag).

## Grenzen

- **Nur Aktionen am Ball**: Impect liefert Events, keine Positionen aller Spieler. Laufwege, freie Mitspieler und
  die Ordnung des Gegners fehlen, der Druck ist ein einzelner Wert pro Aktion.
- **Fehlpässe in Zone 1**: Ein Fehlpass, der in Zone 1 endet (z. B. dort abgefangen), zählt nicht als Versuch aus
  Zone 1, weil er nie in Zone 2 ankommt. Das trifft vor allem kurze Pässe, darum sind ihre Quoten etwas zu günstig.
- **Druck auf den Empfänger**: Er zählt nur, wenn der Empfänger selbst den nächsten Pass spielt. Verliert er den Ball
  vorher oder schiesst er, fehlt dieser Pass in der Grafik.
