# cdps-buildup-pipeline

Projekt im Modul **Datapipelines im Sport** (Data Science & AI, 2. Semester).

Eine Pipeline für Impect-Eventdaten und ein Dashboard für den Trainer der FC St. Gallen U21
(1. Liga Classic, Gruppe 3, Saison 26/27).

**Leitfrage:** Wie kommen wir mit dem Ball von Zone 1 in Zone 2 und von Zone 2 in Zone 3, und wo und wann entsteht
dabei Gegnerdruck?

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

In der Seitenleiste stehen die Seiten in zwei Gruppen (Trainer und Hilfe), darunter die Auswahl von Mannschaft und
Spiel (alle oder eines). Eine graue Zeile unter dem Titel sagt, was gerade gezeigt wird.
Jede Trainer-Seite stellt oben eine Frage und beantwortet sie in einem Satz. Darunter folgen Kennzahlen und
Grafiken, höchstens zwei nebeneinander, und meistens die Zahlen als Tabelle zum Aufklappen. Die Anzahl (n) steht
im Fragezeichen neben jeder Kennzahl. Unter 30 Ballbesitzen oder Pässen steht ein Hinweis statt einer Aussage.
Farben: wir blau, Gegner grau, Druck orange, grün und rot nur für gut und schlecht
(Regel in `src/visualization/style.py`).

| Seite | Gruppe | Inhalt |
|---|---|---|
| Übersicht | Trainer | Wie oft wir von Zone 1 in Zone 2 und Zone 3 kommen, als Satz, Kennzahlen und Trichter |
| Saisonverlauf | Trainer | Zone 2 und Zone 3 erreicht pro Spiel über die Saison |
| Gegnerdruck | Trainer | Wo, wann und wie hoch uns der Gegner unter Druck setzt |
| Spielaufbau | Trainer | Mit welcher Aktion und über welche Seite wir raus aus Zone 1 und in Zone 3 kommen, geordnet oder nach Ballgewinn |
| Pässe | Trainer | Wohin unsere Pässe aus einer Zone gehen und wie viele ankommen, auch unter Druck |
| Szenen | Trainer | Ballbesitze von Zone 1 bis Zone 3 und gefährliche Ballverluste zum Anschauen im Video, als CSV |
| Definitionen und Glossar | Hilfe | Alle Begriffe und alle Werte aus `src/config.py` |

Begriffe: [docs/glossar.md](docs/glossar.md). Wie gerechnet wird: [docs/methoden.md](docs/methoden.md).
Offene Definitionen: [docs/abstimmung.md](docs/abstimmung.md).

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
  config.py         Alle Definitionen und Schwellen an einer Stelle
  definitions.py    Werte aus config.py mit Erklärung (für die Seite Definitionen und Glossar)
  pipeline.py       Ganze Pipeline für alle Spiele einer Mannschaft
  menu.py, helpers.py  Auswahlmenü im Terminal und kleine Hilfen
  ingestion/        Laden der Impect-Daten
  preprocessing/    Bereinigung und Aufbereitung
  features/         Merkmale pro Aktion (Zone, Seite, Passart, Passrichtung, Druck)
  events/           Ballbesitze (Start, Versuche, erster Druck, Ballverlust, kontrollierter Aufbau)
  metrics/          Kennzahlen und Aussagen in Worten
  visualization/    Plotly-Grafiken (Spielfeld, Spielaufbau, Pässe, Diagramme, Farben)
.streamlit/         Aussehen des Dashboards (helles Thema, Grün des FC St. Gallen, ohne Deploy-Knopf)
dashboard/          Streamlit-Dashboard: app.py (Daten, Seitenleiste, Navigation),
                    blocks.py (gemeinsame Bausteine), seiten/ (eine Datei pro Seite)
scripts/            Einzelne Schritte anschauen (fragen nach Spiel und Team)
tests/              Automatische Tests (python -m pytest)
docs/               Glossar, Methoden, Abstimmung mit dem Verein, Bilder
```

Alle Werte, die eine Aussage verändern (Zonen, Druckschwelle, Mindestanzahl), stehen in `src/config.py`.
Nach einer Änderung die Pipeline neu ausführen.
