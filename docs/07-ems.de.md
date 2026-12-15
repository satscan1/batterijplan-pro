# 07 · Zusammenarbeit mit anderen SatScan-Apps über das EMS

*[Zurück zur README](../README.de.md) · English: [07-ems.md](07-ems.md) · Nederlands: [07-ems.nl.md](07-ems.nl.md)*

## Zusammenarbeit mit anderen Apps: der EMS-Schalter

Du findest ihn unter Einstellungen, **Mit dem EMS verbinden**. Er ist standardmäßig aus. Findet Pro eine App, mit der er zusammenarbeiten kann, fragt er, ob er sich verbinden darf.

Derselbe Schalter, **Mit EMS verbinden**, steht oben in der Schaltflächenzeile neben Schatten / Steuern.

## EMS aus

Pro steht für sich. Er nutzt seine eigenen Messungen und Einstellungen und die Sensoren, die du selbst wählst. Er liest nichts von anderen Apps und legt keine zusätzlichen Sensoren zum Teilen an. Er schaut nur, ob eine andere App vorhanden ist, um fragen zu können, ob er sich verbinden darf.

## EMS an

Pro lädt sich neu und arbeitet dann so:

**Pro teilt** (als Sensoren, die mit `sensor.batterijplan_pro_ems_` beginnen): den Plan, den Vorteil heute und gesamt, den freien Platz in den Batterien, den Wert des Speicherns jetzt und den aktuellen Preis.

**Pro liest:**

- von **Marstek Capacity Monitor**: die gemessene Kapazität je Batterie (der Plan rechnet damit) und die Zahl der Zyklen (für Verschleiß und Garantie);
- von **EV-Control Pro**: ob das Auto lädt. Ein Ein/Aus-Sensor des Autos, den du selbst gewählt hast, geht vor.

**Vertrag mit EV-Control Pro:** ist der EMS-Schalter in beiden Apps eingeschaltet, gibst du den Vertrag an einer Stelle ein, in Pro. EV-Control Pro übernimmt ihn. Änderst du den Vertrag in EV-Control Pro, geht die Änderung an Pro; der Bericht von Pro nennt EV-Control Pro dann unter Aktionen.

Fehlt ein gemeinsamer Wert oder ist er nicht aktuell, nutzt Pro seinen eigenen Wert.

## Marstek Capacity Monitor und deine Speicher

Pro sucht zu jedem Speicher den passenden Speicher von Marstek Capacity Monitor: über einen gemeinsamen Sensor oder ein gemeinsames Gerät, sonst über den gleichen Namen (mt1 für den ersten). Prüfe im (i) der Zeile EMS-Verbindung, ob die Werte zum richtigen Speicher gehören. Für „Verschleiß einrechnen“ liest Pro aus dieser App auch das Alter des Speichers: trage dort das Kaufdatum ein.

## Die Zeile EMS-Verbindung

Auf der Statuskarte steht die Zeile **EMS-Verbindung**:

- **Grau:** die Verbindung ist aus.
- **Grün:** die Verbindung ist an, die geteilten Daten sind in Ordnung und es gibt mindestens eine andere SatScan-App (EV-Control Pro oder Marstek Capacity Monitor).
- **Orange:** die Verbindung ist an, aber ein geteilter Wert ist blockiert oder fehlt, ein Wert meldet einen Fehler, oder es wurde keine andere SatScan-App gefunden.
- **Rot:** die Verbindung ist an, aber wegen Fehlern wird nichts geteilt.

Tippe auf das (i) für die Einzelheiten.
