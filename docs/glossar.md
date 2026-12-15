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

## Kontrollierter Aufbau

Ein Ballbesitz ab Zone 1, der eine weitere Zone nicht nur erreicht, sondern dort **kontrolliert**: Nach der Ankunft
folgen mindestens **2 aufeinanderfolgende angekommene Pässe** ab dieser Zone. Optional kann zusätzlich eine
Mindestzeit mit Ball verlangt werden (zurzeit keine). Das Gegenteil ist **Raumgewinn ohne Kontrolle**: Der Ball kommt
nach vorne, aber das Team kann ihn dort nicht halten.

## Offensiv und Transition

Die Spielphase kommt von Impect und gilt für den ganzen Ballbesitz (die häufigste Phase seiner Aktionen):

- **Offensiv** (`IN_POSSESSION`): geordneter eigener Ballbesitz, z. B. Aufbau nach Abstoss
- **Transition** (`ATTACKING_TRANSITION`): Umschalten direkt nach einem Ballgewinn, der Gegner ist noch nicht geordnet

Daneben gibt es **Zweiter Ball** (`SECOND_BALL`) und **Standard** (`SET_PIECE`).

## Angekommen

Ein Pass ist **angekommen**, wenn Impect ihn als erfolgreich meldet (`SUCCESS`): Ein Mitspieler hat den Ball.
Umkämpfte Bälle (`NEUTRAL`) zählen nicht als angekommen, auch wenn danach ein Mitspieler den Ball hat.
Angekommen sagt nichts darüber, wie wertvoll der Pass war.

## Ampel

Vergleicht Pässe mit ähnlichen Pässen: gleiche Zone und gleiche Richtung (vorwärts, seitlich, rückwärts).
Innerhalb dieser Gruppe wird geschaut, ob Pässe **zur Mitte**, **nach aussen** oder **auf gleicher Breite** öfter
oder seltener ankommen.

- 🟢 **grün**: kommt klar öfter an als die Gruppe
- 🔴 **rot**: kommt klar seltener an
- **grau**: kein klarer Unterschied, oder weniger als 30 Pässe (zu wenig für eine Aussage)

In der Grafik gibt es pro Zone einen Balken pro Passart. Der schwarze Strich zeigt die Gruppe: alle Pässe aus dieser
Zone in dieselbe Richtung.

„Klar“ heisst: Auch der ungünstigste Wert im Unsicherheitsbereich liegt noch über bzw. unter der Gruppe.
Es werden bis zu 27 Passarten geprüft. Darum kann etwa ein grüner oder roter Befund reiner Zufall sein:
Befunde im Video prüfen.

## Passrichtung

Der Winkel eines Passes: 0 Grad = vorwärts, 90 = links, 180 = rückwärts, 270 = rechts (aus Sicht des Teams mit Ball).
Die **mittlere Richtung** ist der Durchschnitt aller Winkel (Vektormittel). Die **Konzentration R** sagt, wie
einheitlich die Pässe sind: 1 = alle in dieselbe Richtung, 0 = gleichmässig in alle Richtungen. Bei kleinem R sagt
die mittlere Richtung wenig aus.

## Unsicherheitsbereich

Bei wenigen Pässen schwankt eine Quote stark. Der Unsicherheitsbereich (schwarzer Strich in den Balken) zeigt, wo die
echte Quote sehr wahrscheinlich liegt (95 %-Intervall nach Wilson). Je mehr Pässe, desto schmaler der Bereich.

## n

Die Anzahl, auf der ein Prozentwert beruht, z. B. `n=703` Ballbesitze. Unter 30 macht das Dashboard keine Aussage.
Bei den Kennzahlen oben auf einer Seite steht die Anzahl im Fragezeichen neben dem Namen.

## Ziel

Was wir erreichen wollen, in Prozent (z. B. mindestens 30 % der Ballbesitze ab Zone 1 erreichen Zone 3).
Die Startwerte sind Vorschläge. In der Seitenleiste unter „Ziele anpassen“ lassen sie sich ändern, bis das
Dashboard neu geladen wird. ✅ = erreicht, ❌ = nicht erreicht, ⚪ = zu wenige Daten.

## Pfeil bei den Kennzahlen

Zeigt den Unterschied zum Gegner (Übersicht) oder zum Ziel (Pässe) in Prozentpunkten. Grün = besser, rot =
schlechter, grau ohne Pfeil = gleich. Bei Ballverlusten ist weniger besser, darum ist dort ein Pfeil nach unten grün.
