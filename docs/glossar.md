# Glossar

Die Begriffe aus dem Dashboard, kurz erklärt. Alle Zahlenwerte stehen in `src/config.py`.

## Zone 1, Zone 2, Zone 3

Das Feld ist der Länge nach in drei gleich lange Teile geteilt (je 35 m), immer aus Sicht des Teams mit Ball:

- **Zone 1**: eigenes Drittel, mit dem eigenen Strafraum
- **Zone 2**: Mittelfeld
- **Zone 3**: Angriffsdrittel, mit dem Strafraum des Gegners

Grundlage sind die Spielfeldbereiche von Impect (`OWN_BOX` und `FIRST_THIRD` = Zone 1, `MIDDLE_THIRD` = Zone 2,
`FINAL_THIRD` und `OPPONENT_BOX` = Zone 3).

**Zone erreicht** heisst: Eine Aktion startet in dieser Zone oder eine erfolgreiche Aktion endet dort.

## Seite (links, Mitte, rechts)

Die Breite des Feldes, immer aus Sicht des Teams mit Ball. **Mitte** ist der Streifen bis 9.15 m neben der
Mittelachse, das entspricht der Impect-Bahn `CENTER`. Halbraum und Flügel zählen zusammen als **links** bzw. **rechts**.

In den Grafiken „Raus aus Zone 1“ und „Von Zone 2 in Zone 3“ zählt die Seite, auf der der Versuch startet.
Beide zählen nur Ballbesitze ab Zone 1. „Von Zone 2 in Zone 3“ sind davon die Ballbesitze, die den Ball in Zone 2
haben. So hat alles auf der Seite Spielaufbau dieselbe Grundlage.
Die Pfeildicke zeigt den Anteil der Versuche über diese Seite. **klappen** heisst: der Versuch kommt an.
**danach in Zone 3** heisst: der Ballbesitz erreicht später noch Zone 3.

## Ballbesitz

Eine Folge von Aktionen, in der ein Team ohne Unterbruch den Ball hat. Impect nummeriert die Ballbesitze
(`sequenceIndex`). Im Dashboard zählen meistens nur die **Ballbesitze ab Zone 1**: Die erste eigene Aktion liegt in Zone 1.

**Start des Ballbesitzes**: Wie der Ballbesitz beginnt. Zuerst zählt die erste eigene Aktion: Abstoss, Einwurf,
Freistoss / Ecke oder Nach Ballgewinn (z. B. abgefangener Ball, gewonnener Zweikampf). Sonst zählt das Event direkt davor:

- **Torhüter (aus der Hand)**: Unser Torhüter hat den Ball gefangen. Impect zählt den Fang noch zum Ballbesitz des
  Gegners, darum braucht es das Event davor.
- **Nach Ballgewinn**: Davor hatte der Gegner den Ball (z. B. misslungener Pass oder Schuss des Gegners).
- **Aus dem Spiel**: alles andere, z. B. ein neuer Ballbesitz direkt nach einem eigenen oder der Anstoss.

**Ballverlust**: Nach dem Ballbesitz hat in derselben Halbzeit der Gegner den Ball, und es gab keinen Abschluss.
Dazu zählen auch ein Ball ins Aus und ein eigenes Foul.

**Gefährlicher Ballverlust**: Ein Ballverlust, nach dem der Gegner in seinem Ballbesitz bis Zone 3 kommt oder
abschliesst. In der Szenenliste nur in Zone 1 oder 2 und unter Druck.

**Szenenliste**: Zuerst kommen unsere Ballbesitze **von Zone 1 bis Zone 3**, dann gefährliche Ballverluste, dann
Ballverluste unter Druck in Zone 1. Passt ein Ballbesitz zu mehreren Arten, zählt die erste. Bei Zone 1 bis Zone 3
steht das Ergebnis: **Abschluss**, **Ballverlust** oder **Unterbruch** (weder noch, z. B. eigener Einwurf danach).
**Erster Versuch** ist der erste Pass oder das erste Dribbling aus Zone 1 nach vorne.

## Passlänge

- **Kurzer Pass**: unter 15 m
- **Mittlerer Pass**: 15 bis unter 30 m
- **Hoher Ball**: Impect meldet einen hohen, gechippten oder diagonalen Ball, der kürzer als 30 m ist
- **Langer Ball**: ab 30 m, egal welche Passart

Abstoss, Freistoss und Einwurf werden wie ein Pass nach Länge eingeteilt.

## Unter Druck

Impect misst für jede Aktion den Druck des Gegners von 0 (kein Druck) bis 100 (keine Ballkontrolle möglich).
Ab **30** gilt eine eigene Aktion als **unter Druck**.

**Druckhöhe**: Wie weit vom eigenen Tor wir unter Druck kommen, als Median in Metern. Die Hälfte des Drucks kommt
näher am eigenen Tor. **Hohes Pressing**: Der Gegner setzt uns im Median näher als 52.5 m (Mittellinie) am eigenen
Tor unter Druck.

**Erster Druck**: Sekunden vom Start des Ballbesitzes bis zur ersten eigenen Aktion unter Druck. Gezählt werden
unsere Ballbesitze ab Zone 1 ohne Start nach Ballgewinn, weil dort schon die Balleroberung als Druck zählt.
**Kein Druck** heisst: In diesem Ballbesitz kam keine Aktion unter Druck, oft weil der Ball vorher weg war.

## Kontrollierter Aufbau

Ein Ballbesitz ab Zone 1, der eine weitere Zone nicht nur erreicht, sondern dort **kontrolliert**: Nach der Ankunft
folgen mindestens **2 aufeinanderfolgende angekommene Pässe** ab dieser Zone. Optional kann zusätzlich eine
Mindestzeit mit Ball verlangt werden (zurzeit keine). Das Gegenteil ist **Raumgewinn ohne Kontrolle**: Der Ball kommt
nach vorne, aber das Team kann ihn dort nicht halten.

## Offensiv und Transition

Das Dashboard trennt nach dem **Start des Ballbesitzes**:

- **Geordnet** (entspricht dem Offensivspiel): alle Starts ausser Nach Ballgewinn, z. B. Abstoss, Torhüter oder
  Einwurf
- **Nach Ballgewinn** (entspricht der Transition): Wir gewinnen den Ball, der Gegner ist noch nicht geordnet

Warum der Start und nicht die häufigste Impect-Phase? Der Start ist eindeutig und im Video sofort zu erkennen. Die
häufigste Phase kippt bei längeren Ballbesitzen: Ein Konter nach Ballgewinn wird mit jeder weiteren Aktion zum
Offensivspiel. Ausserdem gehört so jeder Ballbesitz zu einer Gruppe, auch Zweiter Ball und Standard. Die
Impect-Phase bleibt in den Daten (Spalte `phase`), zählt im Dashboard aber nicht mehr.

## Angekommen

Ein Pass ist **angekommen**, wenn Impect ihn als erfolgreich meldet (`SUCCESS`): Ein Mitspieler hat den Ball.
Umkämpfte Bälle (`NEUTRAL`) zählen nicht als angekommen, auch wenn danach ein Mitspieler den Ball hat.
Angekommen sagt nichts darüber, wie wertvoll der Pass war.

## Passrichtung

Der Winkel eines Passes: 0 Grad = vorwärts, 90 = links, 180 = rückwärts, 270 = rechts (aus Sicht des Teams mit Ball).
Daraus werden drei Richtungen:

- **vorwärts**: höchstens 45 Grad von vorwärts entfernt
- **rückwärts**: höchstens 45 Grad von rückwärts entfernt
- **seitlich**: alles dazwischen

## Druck auf den Empfänger

Der Druck des Gegners bei der Ballannahme nach einem angekommenen Pass. Die Grafik zeigt, ob der **nächste Pass des
Empfängers** ankommt. Das zählt nur, wenn der Empfänger selbst weiterspielt. Verliert er den Ball vorher oder
schiesst er, zählt der Pass nicht.

## Unsicherheitsbereich

Bei wenigen Pässen schwankt eine Quote stark. Der Unsicherheitsbereich (schwarzer Strich in den Balken) zeigt, wo die
echte Quote sehr wahrscheinlich liegt (95 %-Intervall nach Wilson). Je mehr Pässe, desto schmaler der Bereich.

## n

Die Anzahl, auf der ein Prozentwert beruht, z. B. `n=703` Ballbesitze. Unter 30 macht das Dashboard keine Aussage.
Bei den Kennzahlen oben auf einer Seite steht die Anzahl im Fragezeichen neben dem Namen.

## Pfeil bei den Kennzahlen

Zeigt auf der Übersicht bei einem einzelnen Spiel den Unterschied zum Saisonschnitt in Prozentpunkten. Grün = besser,
rot = schlechter, grau ohne Pfeil = gleich. Bei „Alle Spiele“ gibt es keinen Pfeil.
