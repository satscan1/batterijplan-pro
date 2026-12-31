# 07 · Zusammenarbeit mit anderen SatScan-Apps über das EMS

*[Zurück zur README](../README.de.md) · English: [07-ems.md](07-ems.md) · Nederlands: [07-ems.nl.md](07-ems.nl.md)*

## Zusammenarbeit mit anderen Apps: der EMS-Schalter

Öffne die Einstellungen und wähle die Kachel **System**. Dort steht der Schalter **Mit dem EMS verbinden**. Er ist standardmäßig aus. Findet Pro eine App, mit der er zusammenarbeiten kann, fragt er, ob er sich verbinden darf.

Derselbe Schalter, **Mit EMS verbinden**, steht oben in der Schaltflächenzeile neben Schatten / Steuern.

## EMS aus

Pro steht für sich. Er nutzt seine eigenen Messungen und Einstellungen und die Sensoren, die du selbst wählst. Er liest nichts von anderen Apps und legt keine zusätzlichen Sensoren zum Teilen an. Er schaut nur, ob eine andere App vorhanden ist, um fragen zu können, ob er sich verbinden darf.

## EMS an

Pro lädt sich neu und arbeitet dann so:

**Pro teilt** (als Sensoren, die mit `sensor.batterijplan_pro_ems_` beginnen): den Plan, den Vorteil heute und gesamt, den freien Platz in den Batterien, den Wert des Speicherns jetzt, den aktuellen Preis und deinen Energievertrag. Als Experiment auch: wie viel das Auto nachts aus dem Heimspeicher nehmen darf (siehe unten).

Pro teilt auch, was die Batterien in den letzten 24 Stunden getan haben, was noch zu sparen ist, ob das Steuern gelingt, was jetzt gemessen wird (Solar, das Haus ohne das Auto und das Netz), das Haus pro Tag, die Solarprognose und die offenen Benachrichtigungen. Bei jeder Viertelstunde des Plans steht, ob Pro anders steuert als Null am Zähler, und bei einer offenen Benachrichtigung die Ursache, wenn Pro sie sicher kennt. Andere Apps können das nur lesen. Pro teilt auch, wer gerade wen versorgt (Solar, Haus, Netz, Batterie und Auto) und wie lange es dauert, bis die Batterie voll oder leer ist.

Pro teilt auch, was hinter vier Ansichten steckt: „Installation prüfen“ (jeder Punkt mit seiner Farbe), die Zahlen des Berichts, das Fenster Kapazität und das Fenster Beratung. Sie stammen aus derselben Berechnung wie die Ansichten. Eine Batterie heißt MT1, MT2 und so weiter: keine Sensornamen, Seriennummern oder Namen.

Pro teilt je Batterie auch, wie voll sie ist, ihre Leistung, ihr Profil (was sie ist, welche Entitäten sie nutzt, was messbar ist, Kapazität, Garantie, ob und wie Pro sie steuert) und ihre Zelltemperatur (die höchste Zelle oder die Batterietemperatur, wenn die Zellen nicht angegeben sind).

**Dein Energievertrag** (`sensor.batterijplan_pro_ems_prijs_contract`) ist nur zum Lesen: Vertragsart, Anbieter, MwSt., Energiesteuer, Aufschlag, Festpreis oder Tag- und Nachtpreis, Niedertarifzeiten und Einspeisung. Bei einem dynamischen Vertrag auch der Faktor auf den Marktpreis und das zeitabhängige Netzentgelt. Für die Einspeisung stehen die Regeln je Zeitraum darin, am 31. Dezember also auch schon die vom 1. Januar. Von einem eigenen Preissensor teilt Pro nur, ob du einen gewählt hast und ob Pro ihn gerade nutzt, nie welchen. Beträge stehen in Cent pro kWh; bei jedem Feld steht, ob es inklusive oder exklusive MwSt. ist. Was du nicht ausgefüllt hast, ist leer. Ist dein Vertrag nicht vollständig, sagt der zugehörige Zustandssensor, was fehlt. Der Name deines Anbieters steht in diesem Sensor, aber nicht im Bericht.

**Pro liest:**

- von **Battery Capacity Pro**: die gemessene Kapazität je Batterie (der Plan rechnet damit) und die Zahl der Zyklen (für Verschleiß und Garantie), gelesen über das Gerät der Batterie;
- von **EV-Control Pro**: ob das Auto lädt, und für das Experiment den Ladeplan mit der Quelle je Viertelstunde (Netz oder Heimspeicher). Ein Ein/Aus-Sensor oder Schalter des Autos, den du selbst gewählt hast, geht vor.

**Vertrag mit EV-Control Pro:** ist der EMS-Schalter in beiden Apps eingeschaltet, gibst du den Vertrag an einer Stelle ein, in Pro. EV-Control Pro übernimmt ihn. Änderst du den Vertrag in EV-Control Pro, geht die Änderung an Pro; der Bericht von Pro nennt EV-Control Pro dann unter Aktionen.

Fehlt ein gemeinsamer Wert oder ist er nicht aktuell, nutzt Pro seinen eigenen Wert.

## Experiment: Auto aus dem Heimspeicher

Ist das Experiment **Auto aus Heimspeicher** an (in den Einstellungen unter der Kachel **Experimente**) und steht Pro auf **Steuern**, lässt Pro den Heimspeicher nachts wirklich für das Auto entladen. Pro rechnet aus, wie viel das Auto im Nachtfenster nehmen darf (von und bis stellst du an derselben Stelle ein, Standard 23:00 bis 07:00; unabhängig von deinen Niedertarifzeiten; für jeden Vertrag gleich, Wochenenden zählen nicht; sind von und bis gleich, gibt es keine Nacht und Pro gibt nichts frei): zuerst das Haus, dann das Auto, dann der Verkauf, und nur das, was die Sonne am nächsten Tag zurückbringt und was mehr einbringt, als es kostet. EV-Control Pro plant das Auto in diesen Vierteln und meldet das Pro in seinem Ladeplan. In so einem Viertel entlädt die Batterie für Haus und Auto, auch wenn „Während das Auto lädt“ auf „Nicht entladen“ steht, bis zur freigegebenen Leistung und den freigegebenen kWh. Das Haus geht immer vor, innerhalb der Phasenüberwachung und der anderen Grenzen, und Pro speist für das Auto nie ein. Es hört auf, wenn die freigegebenen kWh aufgebraucht sind oder bei der Untergrenze der Batterie.

Ist das Experiment aus oder steht Pro im Schatten, rechnet Pro nur und teilt die Zahl; das Fenster und der Bericht sagen, welcher der beiden Fälle es ist. Ohne aktuellen, gesunden Ladeplan (nicht älter als 30 Minuten) oder ohne Freigabe, oder außerhalb dieser Zeiten, verhält sich Pro wie bisher. Unter Aktionen im Bericht steht je Viertel eine Zeile mit den kWh, die das Auto bekam. Hast du kein Auto (keine Ladestation und kein EV-Control Pro), berechnet Pro diesen Wert nicht und teilt ihn nicht; kommt eine Ladestation oder EV-Control Pro dazu, ist er von selbst wieder da.

## Battery Capacity Pro und deine Speicher

Pro sucht zu jedem Speicher den passenden Speicher von Battery Capacity Pro: über einen gemeinsamen Sensor oder ein gemeinsames Gerät, sonst über den gleichen Namen (mt1 für den ersten). Prüfe im (i) der Zeile EMS-Verbindung, ob die Werte zum richtigen Speicher gehören. Für „Verschleiß einrechnen“ (öffne die Einstellungen, wähle die Kachel **Batterien** und öffne dort **Mehr**) liest Pro aus dieser App auch das Alter des Speichers: trage dort das Kaufdatum ein.

## Die Zeile EMS-Verbindung

Auf der Statuskarte steht die Zeile **EMS-Verbindung**:

- **Grau:** die Verbindung ist aus.
- **Grün:** die Verbindung ist an, die geteilten Daten sind in Ordnung und es gibt mindestens eine andere SatScan-App (EV-Control Pro oder Battery Capacity Pro).
- **Orange:** die Verbindung ist an, aber ein geteilter Wert ist blockiert oder fehlt, ein Wert meldet einen Fehler, oder es wurde keine andere SatScan-App gefunden.
- **Rot:** die Verbindung ist an, aber wegen Fehlern wird nichts geteilt.

Tippe auf das (i) für die Einzelheiten.
