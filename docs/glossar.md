# Glossar

Die Begriffe aus dem Dashboard, kurz erklärt. Wie sie berechnet werden, steht in [methoden.md](methoden.md), alle
Zahlenwerte in `src/config.py`.

## Zone 1, Zone 2, Zone 3

Das Feld ist der Länge nach in drei gleich lange Teile geteilt (je 35 m), immer aus Sicht des Teams mit Ball:
**Zone 1** ist das eigene Drittel, **Zone 2** das Mittelfeld, **Zone 3** das Angriffsdrittel.
**Zone erreicht** heisst: Eine Aktion startet in dieser Zone oder eine erfolgreiche Aktion endet dort.

## Seite (links, Mitte, rechts)

Die Breite des Feldes, aus Sicht des Teams mit Ball. **Mitte** ist der Streifen bis 9.15 m neben der Mittelachse,
Halbraum und Flügel zählen zu **links** bzw. **rechts**. Es zählt die Seite, auf der ein Versuch startet.
Die Pfeildicke zeigt den Anteil der Versuche über diese Seite. **klappen** heisst: der Versuch kommt an.
**danach in Zone 3** heisst: der Ballbesitz erreicht später noch Zone 3.

## Ballbesitz

Eine Folge von Aktionen, in der ein Team ohne Unterbruch den Ball hat. Meistens zählen nur die **Ballbesitze ab
Zone 1**: Die erste eigene Aktion liegt in Zone 1.

**Start des Ballbesitzes**: Abstoss, Torhüter (aus der Hand), Einwurf, Freistoss / Ecke, Nach Ballgewinn oder Aus
dem Spiel (alles andere, z. B. der Anstoss).

**Geordnet** und **Nach Ballgewinn**: Der Schalter auf der Seite Spielaufbau trennt nach dem Start. Nach Ballgewinn
entspricht der Transition (der Gegner ist noch nicht geordnet), geordnet dem Offensivspiel.

**Erster Versuch**: der erste Pass oder das erste Dribbling aus Zone 1 nach vorne („Raus aus Zone 1“) bzw. von Zone 2
in Zone 3, egal ob er ankommt. **Ohne Versuch** heisst: Der Ballbesitz endet ohne einen solchen Versuch.

**Ballverlust**: Danach hat der Gegner den Ball, ohne dass wir abgeschlossen haben. Auch ein Ball ins Aus und ein
eigenes Foul zählen dazu. **Gefährlicher Ballverlust**: Der Gegner kommt danach bis Zone 3 oder schliesst ab.

## Szenenliste

Zuerst kommen unsere Ballbesitze **von Zone 1 bis Zone 3**, dann gefährliche Ballverluste in Zone 1 oder 2 unter
Druck, dann Ballverluste unter Druck in Zone 1. Passt ein Ballbesitz zu mehreren Arten, zählt die erste. Das
**Ergebnis** bei Zone 1 bis Zone 3 ist **Abschluss**, **Ballverlust** oder **Unterbruch** (weder noch, z. B. eigener
Einwurf danach).

## Passart

**Kurzer Pass** unter 15 m, **Mittlerer Pass** 15 bis unter 30 m, **Langer Ball** ab 30 m. **Hoher Ball**: ein hoher,
gechippter oder diagonaler Ball unter 30 m. Abstoss, Freistoss und Einwurf zählen wie ein Pass.

## Angekommen

Ein Pass ist **angekommen**, wenn ein Mitspieler den Ball hat. Umkämpfte Bälle zählen nicht als angekommen.
Angekommen sagt nichts darüber, wie wertvoll der Pass war.

## Passrichtung

**vorwärts**, **seitlich** oder **rückwärts**, aus Sicht des Teams mit Ball. Vorwärts und rückwärts heisst: höchstens
45 Grad von dieser Richtung entfernt.

## Unter Druck

Impect misst für jede Aktion den Druck des Gegners von 0 (kein Druck) bis 100 (keine Ballkontrolle möglich).
Ab **30** gilt eine eigene Aktion als **unter Druck**.

**Druckhöhe**: Wie weit vom eigenen Tor wir unter Druck kommen, als Median in Metern. **Hohes Pressing**: Der Gegner
setzt uns im Median näher als 52.5 m (Mittellinie) am eigenen Tor unter Druck.

**Erster Druck**: Sekunden vom Start des Ballbesitzes bis zur ersten eigenen Aktion unter Druck, ohne Ballbesitze
nach Ballgewinn (dort zählt schon die Balleroberung als Druck). **Kein Druck**: keine Aktion unter Druck, oft weil
der Ball vorher weg war.

**Druck auf den Empfänger**: der Druck bei der Ballannahme nach einem angekommenen Pass. Die Grafik zeigt, ob der
nächste Pass des Empfängers ankommt.

## Kontrollierter Aufbau

Ein Ballbesitz ab Zone 1, der Zone 2 nicht nur erreicht, sondern dort hält: Danach folgen mindestens
**2 aufeinanderfolgende angekommene Pässe** ab Zone 2.

## Unsicherheitsbereich

Bei wenigen Pässen schwankt eine Quote stark. Der Unsicherheitsbereich (schwarzer Strich in den Balken) zeigt, wo die
echte Quote sehr wahrscheinlich liegt. Je mehr Pässe, desto schmaler der Bereich.

## n

Die Anzahl, auf der ein Prozentwert beruht, z. B. `n=35` Ballbesitze. Unter 30 macht das Dashboard keine Aussage.
Bei den Kennzahlen oben auf einer Seite steht die Anzahl im Fragezeichen neben dem Namen.

## Pfeil bei den Kennzahlen

Zeigt auf der Übersicht bei einem einzelnen Spiel den Unterschied zum Saisonschnitt in Prozentpunkten. Grün = besser,
rot = schlechter, grau ohne Pfeil = gleich. Bei „Alle Spiele“ gibt es keinen Pfeil.
