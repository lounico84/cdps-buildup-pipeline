# cdps-buildup-pipeline

Projekt im Modul **Datapipelines im Sport** (Data Science & AI, 2. Semester).

Eine Pipeline für Impect-Eventdaten und ein Dashboard für den Trainer der FC St. Gallen U21
(1. Liga Classic, Gruppe 3, Saison 26/27).

**Leitfrage:** Wie kommen wir mit dem Ball von Zone 1 in Zone 3, und wann entsteht dabei Druck durch den Gegner?

- **Spielaufbau:** Wie viele Ballbesitze ab Zone 1 erreichen Zone 2 und Zone 3, über welche Seite, mit welchen Pässen?
- **Gegnerdruck:** Auf welcher Höhe setzt uns der Gegner unter Druck, und was heisst das für den Aufbau?
- **Offensiv und Transition:** Geordneter Aufbau gegenüber Umschalten nach Ballgewinn.

![Dashboard (künstliches Testspiel)](docs/bilder/dashboard.png)

*Das Bild zeigt das künstliche Testspiel (Team Blau), keine echten Impect-Daten.*

## Die zwei Befehle

```bash
# 1. Pipeline: Daten für eine Mannschaft aufbereiten (fragt nach Datenquelle und Mannschaft)
python -m src.pipeline

# 2. Dashboard starten (öffnet sich im Browser)
python -m streamlit run dashboard/app.py
```

Die Pipeline schreibt pro Mannschaft vier Dateien nach `data/processed/<Mannschaft>/`
(`events.parquet`, `sequences.parquet`, `spiele.csv`, `team.json`). Das Dashboard liest nur diese Dateien.

## Dashboard

Links in der Seitenleiste: Mannschaft, Spiel (alle oder eines) und die Seiten in zwei Gruppen.
Unter „Ziele anpassen“ lassen sich die sechs Ziele in Prozent ändern. Sie gelten sofort für alle Seiten,
bis das Dashboard neu geladen wird. Die Startwerte sind die Vorschläge aus `src/config.py`.
Unter dem Titel steht in einer grauen Zeile, was gerade gezeigt wird (Mannschaft, Saison, Anzahl Spiele oder das
gewählte Spiel mit Ort und Resultat).
Jede Trainer-Seite beginnt mit einer Frage und einer Antwort in einem Satz, darunter höchstens drei Kennzahlen,
eine Hauptgrafik, höchstens zwei Grafiken nebeneinander und die Zahlen als Tabelle zum Aufklappen.
Die Übersicht zeigt nur die drei Kennzahlen. Die Anzahl (n) steht im Fragezeichen neben jeder Kennzahl.
Farben: wir blau, Gegner grau, Druck orange, grün und rot nur für gut und schlecht
(Regel in `src/visualization/style.py`).

| Seite | Gruppe | Inhalt |
|---|---|---|
| Übersicht | Trainer | Drei Kennzahlen im Vergleich zum Gegner |
| Saisonverlauf | Trainer | Zone 2 und Zone 3 erreicht pro Spiel, mit Resultat und Ziel |
| Gegnerdruck | Trainer | Wo wir unter Druck kommen, Druckhöhe pro Gegner, Vergleich hohes Pressing |
| Spielaufbau | Trainer | Zone 3 erreicht nach Start des Ballbesitzes, Seiten aus Zone 1 und von Zone 2 in Zone 3 |
| Pässe | Trainer | Filter als Knöpfe, Passströme, alle Pässe als Pfeile, Erfolg nach Druck auf den Passgeber und nach Passlänge |
| Szenen | Trainer, Video | Gefährliche Ballverluste und Wege von Zone 1 bis zum Abschluss mit Minute, als CSV |
| Spielaufbau im Detail | Analyse | Ziele, Offensiv und Transition, Heatmap „Wo spielen wir?“ |
| Ballbesitz-Definition | Analyse | Kontrollierter Aufbau mit Schiebereglern |
| Ampel und Passrichtungen | Analyse | Ampel in Sätzen und als Balken pro Zone, Druck auf den Empfänger, Passrichtung |
| Definitionen und Glossar | Analyse | Alle Begriffe und alle Werte aus `src/config.py` |

Begriffe: [docs/glossar.md](docs/glossar.md). Offene Definitionen und Ziele: [docs/abstimmung.md](docs/abstimmung.md).

## Testen ohne Impect-Zugang

Die Impect-Daten sind lizenziert und deshalb nicht im Repo. Zum Testen gibt es ein
künstliches Spiel im gleichen Format (zufällig erzeugt, Teams „Team Blau“ und „Team Rot“).
Benötigt wird Python 3.11 oder neuer.

```bash
# 1. Repo herunterladen
git clone https://github.com/lounico84/cdps-buildup-pipeline.git
cd cdps-buildup-pipeline

# 2. Umgebung einrichten
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 3. Künstliches Testspiel erzeugen (landet in data/raw)
python -m scripts.testdaten_erstellen

# 4. Pipeline: „Bereits geladene Spiele“ und dann „Team Blau“ wählen
python -m src.pipeline

# 5. Dashboard starten und links „Team Blau“ wählen
python -m streamlit run dashboard/app.py

# 6. Automatische Tests (brauchen keine Daten)
python -m pytest
```

Mit Impect-Zugang: Zugangsdaten in `.env` eintragen (Vorlage `.env.example`), dann in der Pipeline
„Alle Spiele einer Mannschaft von Impect laden“ wählen. Die Rohdaten landen in `data/raw`.

## Struktur

```
data/
  raw/              Rohdaten von Impect (nicht im Repo)
  processed/        Aufbereitete Daten pro Mannschaft (nicht im Repo)
src/
  config.py         Alle Definitionen, Schwellen und Ziele an einer Stelle
  pipeline.py       Ganze Pipeline für alle Spiele einer Mannschaft
  ingestion/        Laden der Impect-Daten
  preprocessing/    Bereinigung und Aufbereitung
  features/         Merkmale pro Aktion (Zone, Seite, Druck, Passrichtung, Passlänge)
  events/           Ballbesitze (Start, Ende, erreichte Zonen, Ballverlust)
  metrics/          Kennzahlen und Aussagen in Worten
  visualization/    Plotly-Grafiken (Spielfeld, Spielaufbau, Pässe, Diagramme, Farben)
.streamlit/         Aussehen des Dashboards (helles Thema, Grün des FC St. Gallen, ohne Deploy-Knopf)
dashboard/          Streamlit-Dashboard: app.py (Daten, Seitenleiste, Navigation),
                    blocks.py (gemeinsame Bausteine), seiten/ (eine Datei pro Seite)
scripts/            Einzelne Schritte anschauen (fragen nach Spiel und Team)
tests/              Automatische Tests (python -m pytest)
docs/               Glossar, Abstimmung mit dem Verein, Bilder
```

Alle Werte, die eine Aussage verändern (Zonen, Druckschwelle, Ziele, Mindestanzahl), stehen in `src/config.py`.
Nach einer Änderung die Pipeline neu ausführen. Die Ziele lassen sich zusätzlich im Dashboard ändern (ohne Pipeline).
