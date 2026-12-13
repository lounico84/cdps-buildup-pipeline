"""Passrichtungen: durchschnittliche Richtung und Ampel nach Erfolgsquote.

Ampel-Regel (statistisch, nachvollziehbar):
- Vergleichsgruppe = Pässe aus derselben Zone in dieselbe Richtung (vorwärts / seitlich / rückwärts).
  So wird ein Vorwärtspass nur mit anderen Vorwärtspässen verglichen, nicht mit sicheren Rückpässen.
- Für jede Kategorie (z. B. "zur Mitte") wird die Erfolgsquote mit 95 %-Konfidenzintervall (Wilson) berechnet.
- Grün: Intervall liegt ganz über der Quote der Vergleichsgruppe (signifikant besser).
  Rot: Intervall liegt ganz darunter (signifikant schlechter). Gelb: kein klarer Unterschied.
  Grau: weniger als MIN_PASSES Pässe, zu wenig für eine Aussage.
"""

import numpy as np
import pandas as pd

# Mindestanzahl Pässe für eine Ampelfarbe
MIN_PASSES = 30

# z-Wert für ein 95 %-Konfidenzintervall
Z = 1.96


def wilson_interval(successes: int, n: int, z: float = Z) -> tuple[float, float]:
    """95 %-Konfidenzintervall für eine Erfolgsquote (Wilson-Methode, auch bei kleinen n stabil)."""
    if n == 0:
        return np.nan, np.nan
    p = successes / n
    center = (p + z**2 / (2 * n)) / (1 + z**2 / n)
    half = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / (1 + z**2 / n)
    return center - half, center + half


def traffic_light(low: float, high: float, reference: float, n: int) -> str:
    """Ampelfarbe aus Konfidenzintervall und Vergleichsquote."""
    if n < MIN_PASSES:
        return "grau"
    if low > reference:
        return "grün"
    if high < reference:
        return "rot"
    return "gelb"


def pass_light(events: pd.DataFrame, squad: str, category: str = "passTowardCenter") -> pd.DataFrame:
    """Ampel pro Zone, Richtung und Kategorie (Standard: zur Mitte / nach aussen / gleiche Breite).

    Erwartet Events mit add_pass_features().
    """
    passes = events[(events.squadName == squad) & events.inPossession & events.passDirection.notna()
                    & events[category].notna() & events.startZone.notna()]

    rows = []
    for (zone, direction), group in passes.groupby(["startZone", "passDirection"]):
        # Erfolgsquote der Vergleichsgruppe (gleiche Zone, gleiche Richtung)
        reference = group.passSuccess.astype(float).mean()

        for value, part in group.groupby(category):
            n, successes = len(part), int(part.passSuccess.astype(bool).sum())
            low, high = wilson_interval(successes, n)
            rows.append({
                "Zone": int(zone),
                "Richtung": direction,
                "Kategorie": value,
                "Pässe": n,
                "Erfolg (%)": round(successes / n * 100, 1),
                "Intervall (%)": f"{low * 100:.0f}-{high * 100:.0f}",
                "Vergleich (%)": round(reference * 100, 1),
                "Ampel": traffic_light(low, high, reference, n),
            })
    return pd.DataFrame(rows)


# Wörter für die Klartext-Sätze der Ampel
DIRECTION_WORDS = {"vorwärts": "Vorwärtspässe", "seitlich": "Seitliche Pässe", "rückwärts": "Rückpässe"}
# Gleiche Wörter nach "bei allen ..." (Dativ)
DIRECTION_DATIVE = {"vorwärts": "Vorwärtspässen", "seitlich": "seitlichen Pässen", "rückwärts": "Rückpässen"}
CATEGORY_WORDS = {"zur Mitte": "zur Mitte", "nach aussen": "nach aussen", "gleiche Breite": "auf gleicher Breite"}
LIGHT_DOTS = {"grün": "🟢", "rot": "🔴"}


def light_sentences(light: pd.DataFrame) -> pd.DataFrame:
    """Nur die klaren Befunde der Ampel (grün und rot) als Sätze, z. B.
    "🟢 Vorwärtspässe nach aussen in Zone 2 kommen öfter an: 71 % statt 63 % bei allen Vorwärtspässen in Zone 2."

    Erwartet pass_light(). Sortiert nach Zone, dann grün vor rot, dann nach Grösse des Unterschieds.
    Gelb (kein klarer Unterschied) und grau (zu wenige Pässe) werden nicht als Satz ausgegeben.
    """
    # Keine Pässe: leere Tabelle
    if light.empty:
        return pd.DataFrame(columns=["Zone", "Ampel", "Satz"])

    # Kurze Spaltennamen, damit sie im Text einfach zu verwenden sind
    clear = light[light.Ampel.isin(["grün", "rot"])].rename(columns={"Erfolg (%)": "erfolg", "Vergleich (%)": "vergleich"})
    clear["Unterschied"] = (clear.erfolg - clear.vergleich).abs()
    clear = clear.sort_values(["Zone", "Ampel", "Unterschied"], ascending=[True, True, False])

    rows = []
    for item in clear.itertuples():
        passes = DIRECTION_WORDS[item.Richtung]
        more = "öfter" if item.Ampel == "grün" else "seltener"
        rows.append({
            "Zone": item.Zone,
            "Ampel": item.Ampel,
            "Satz": f"{LIGHT_DOTS[item.Ampel]} **{passes} {CATEGORY_WORDS[item.Kategorie]} in Zone {item.Zone}** "
                    # Geschütztes Leerzeichen vor %, damit "92 %" nicht auf zwei Zeilen umbricht
                    f"kommen {more} an: {item.erfolg:.0f}\u00a0% statt {item.vergleich:.0f}\u00a0% bei allen {DIRECTION_DATIVE[item.Richtung]} "
                    f"in Zone {item.Zone} ({item.Pässe} Pässe).",
        })
    return pd.DataFrame(rows, columns=["Zone", "Ampel", "Satz"])


def mean_direction(events: pd.DataFrame, squad: str) -> pd.DataFrame:
    """Durchschnittliche Passrichtung pro Zone (Vektormittel der Winkel) und wie stark die Pässe streuen.

    Konzentration R: 1 = alle Pässe in dieselbe Richtung, 0 = Richtungen gleichmässig verteilt.
    Bei kleinem R sagt die durchschnittliche Richtung wenig aus.
    """
    passes = events[(events.squadName == squad) & events.inPossession & events.passAngle.notna() & events.startZone.notna()]

    rows = []
    for zone, group in passes.groupby("startZone"):
        # Winkel als Vektoren mitteln (sonst wäre der Mittelwert von 350 und 10 Grad falsch 180)
        radians = np.deg2rad(group.passAngle)
        sin, cos = np.sin(radians).mean(), np.cos(radians).mean()
        rows.append({
            "Zone": int(zone),
            "Pässe": len(group),
            "Mittlere Richtung (Grad)": round(float(np.rad2deg(np.arctan2(sin, cos)) % 360)),
            "Konzentration R": round(float(np.hypot(sin, cos)), 2),
        })
    return pd.DataFrame(rows)


# ---------- Erfolg nach Druck, Länge und Winkel ----------

# Druck-Stufen (Impect-Druck 0-100 in 10er-Schritten). Die Grenze 30 ist config.PRESSURE_THRESHOLD ("unter Druck").
# Untere Grenze gehört zur Stufe, obere nicht: [0, 10) = 0, [10, 30) = 10-20, [30, 60) = 30-50, [60, 101) = 60-90
PRESSURE_BINS = [0, 10, 30, 60, 101]
PRESSURE_LABELS = ["kein (0)", "wenig (10-20)", "mittel (30-50)", "hoch (60+)"]

# Passlängen in Metern
LENGTH_BINS = [0, 10, 20, 30, 40, np.inf]
LENGTH_LABELS = ["unter 10 m", "10-20 m", "20-30 m", "30-40 m", "40 m und mehr"]


def success_by(passes: pd.DataFrame, column: str, bins: list[float], labels: list[str],
               success: str = "passSuccess") -> pd.DataFrame:
    """Erfolgsquote mit 95 %-Intervall pro Stufe einer Zahl (z. B. Druck oder Passlänge).

    column: Spalte, die in Stufen eingeteilt wird. success: Spalte mit True/False (fehlende Werte zählen nicht).
    """
    data = passes[passes[column].notna() & passes[success].notna()]
    groups = pd.cut(data[column], bins=bins, labels=labels, right=False)

    rows = []
    for label in labels:
        part = data[groups == label]
        n, successes = len(part), int(part[success].astype(bool).sum())
        low, high = wilson_interval(successes, n)
        rows.append({"Stufe": label, "Pässe": n,
                     "Erfolg (%)": round(successes / n * 100, 1) if n else np.nan,
                     "von (%)": round(low * 100, 1) if n else np.nan,
                     "bis (%)": round(high * 100, 1) if n else np.nan})
    return pd.DataFrame(rows)


def add_receiver_next_pass(events: pd.DataFrame) -> pd.DataFrame:
    """Für jeden angekommenen Pass: Kommt der nächste Pass des Empfängers an?

    Empfänger = Spieler der Ballannahme (RECEPTION) direkt nach dem Pass.
    Gezählt wird nur, wenn der Empfänger im selben Ballbesitz selbst den nächsten Pass des Teams spielt.
    Verliert er den Ball vorher (Dribbling, Zweikampf) oder schiesst, bleibt der Wert leer.
    """
    events = events.copy()

    # Empfänger: Spieler des nächsten Events (nur wenn es die Annahme ist, siehe receptionPressure)
    receiver = events.groupby("matchId").playerName.shift(-1).where(events.receptionPressure.notna())

    # Nächster Pass im selben Ballbesitz: Pässe pro Spiel und Ballbesitz um eins verschieben
    passes = events[events.actionType == "PASS"]
    following = passes.groupby(["matchId", "sequenceIndex"])[["playerName", "passSuccess"]].shift(-1)

    # Nur wenn der nächste Pass vom Empfänger kommt
    same_player = following.playerName == receiver.loc[passes.index]
    events["receiverNextPassSuccess"] = following.passSuccess.where(same_player)
    return events


def angle_rose(passes: pd.DataFrame, sectors: int = 16) -> pd.DataFrame:
    """Pässe pro Richtungs-Sektor (z. B. 16 Sektoren à 22.5 Grad) mit Erfolgsquote, für ein Rosendiagramm.

    Sektor 0 liegt um 0 Grad (vorwärts), also von -11.25 bis +11.25 Grad.
    """
    data = passes[passes.passAngle.notna() & passes.passSuccess.notna()]
    width = 360 / sectors
    # Um eine halbe Sektorbreite verschieben, damit 0 Grad in der Mitte eines Sektors liegt
    sector = ((data.passAngle + width / 2) % 360 // width).astype(int)

    table = data.groupby(sector).agg(n=("passSuccess", "size"), success=("passSuccess", "mean"))
    table = table.reindex(range(sectors), fill_value=0)
    return pd.DataFrame({
        "Richtung (Grad)": table.index * width,
        "Pässe": table.n.astype(int).values,
        "Anteil (%)": (table.n / max(len(data), 1) * 100).round(1).values,
        "Erfolg (%)": (table.success.astype(float) * 100).round(1).values,
        "Länge Median (m)": [round(float(data.passDistance[sector == s].median()), 1) if (sector == s).any() else np.nan
                             for s in range(sectors)],
    })
