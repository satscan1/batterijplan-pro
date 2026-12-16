# 02 · Die Ansichten

*[Zurück zur README](../README.de.md) · English: [02-screen.md](02-screen.md) · Nederlands: [02-screen.nl.md](02-screen.nl.md)*

Die Beträge und Werte in den Bildern sind Beispielwerte.

## Hauptansicht

<p align="center"><img src="screenshots/de/01-overzicht-uitleg.webp" width="95%" alt="Hauptansicht mit den Nummern 1 bis 12"></p>

1. **Steuern**: der Schalter zwischen Schatten und Steuern. Im Schatten rechnet Pro mit und steuert nichts. Orange mit „wartet auf Batterien“ heißt: Steuern ist an, aber eine Batterie liefert gerade keine Werte. Pro wartet auf diese Batterie und steuert die anderen weiter.
2. **Mit EMS verbinden**: die Verbindung mit anderen SatScan-Apps, an oder aus. Der Punkt zeigt den Zustand; tippe darauf für die Erklärung.
3. **Schaltflächen**: Messwerte, Ertrag, Bericht, Empfehlung, Einstellungen und rechts Kapazität. Jede öffnet ein Fenster.
4. **Statuskarte**: Holt Pro mehr aus der Batterie als Null am Zähler? Mit dem, was er gerade lernt, was er in der nächsten Viertelstunde tut, ob das Auto lädt und ob du abwesend bist. Das (i) hinter einer Zeile erklärt sie.
5. **Briefing und Plan**: was in der Batterie ist, was Pro in dieser Viertelstunde tut, was das gegenüber Null am Zähler bringt und warum.
6. **Regeln**: aus dem Netz laden, halten, entladen, einspeisen, das Auto und Abwesend.
7. **Wo Pro nachsteuert**: die Blöcke, in denen der Plan etwas anderes tut als Null am Zähler, mit einer Farbe je Aktion und dem Preis.
8. **Preis jetzt**: was du jetzt je kWh bezahlst, der Energiepreis mit den Steuern und Aufschlägen deines Vertrags. Feste Kosten wie Netzentgelt und monatliche Grundgebühr zählen nicht mit; die zahlst du ohnehin. Darunter die Stromkosten bis zum Ende des Planfensters.
9. **Noch zu sparen** gegenüber Null am Zähler, bis zum Ende des Fensters.
10. **Jetzt in der Batterie**: die Ladung, der Ladestand und was der Plan für diesen Moment erwartet hat.
11. **Diagramm**: links der Linie Jetzt die letzten 24 Stunden (gemessene Ladung durchgezogen, erwartete Ladung gepunktet, der Solarertrag gedämpft violett), rechts der Plan. Zeigen oder tippen für Einzelheiten.
12. **Balken je Viertelstunde**: was Pro in dieser Viertelstunde tut.

Die Farben der Aktionen: blau = aus dem Netz laden, lila = Laden mit Sonne, grün = entladen, orange = für später halten, pink = einspeisen, grau = nicht laden und nicht entladen.

## Die Statuskarte

<p align="center"><img src="screenshots/de/15-kaart.webp" width="48%" alt="Die Statuskarte"></p>

## Messwerte

<p align="center"><img src="screenshots/de/14-meters.webp" width="95%" alt="Messwerte"></p>

**Du siehst:** die aktuelle Leistung von Haus, Auto, Solar und Netz, wie lange die Batterie noch reicht, den Leistungsfluss und die letzten 5 oder 30 Minuten. Im Schatten steht auch da, was Pro tun würde.

**Du tust:** prüfe, ob die Werte zu deinem Haus passen. Stimmt eine Messung nicht, wähle unter Einstellungen, Sensoren den richtigen Sensor. Plus beim Netz ist Bezug, Minus ist Einspeisung.

## Ertrag

<p align="center"><img src="screenshots/de/11-opbrengst.webp" width="95%" alt="Ertrag"></p>

**Du siehst:** je Tag, Woche, Monat, Quartal oder Jahr, was Pro zusätzlich zu Null am Zähler gebracht hat. ▲ ist mehr als im Zeitraum davor, ▼ weniger.

**Du tust:** Zeiträume vergleichen oder die Tage als Tabelle (CSV) speichern. Einzustellen gibt es nichts.

## Bericht

<p align="center"><img src="screenshots/de/10-rapport.webp" width="70%" alt="Bericht"></p>

**Du siehst:** die Schaltfläche, um den Bericht zu öffnen, die, um etwas zu melden, und eine zum SatScan Discord. Der Bericht zeigt unter anderem, ob Pro seine Kernaufgabe erfüllt, den Plan, die Batterien, was Pro liest und was er getan hat.

**Du tust:** öffne den Bericht, wenn etwas nicht stimmt. Er enthält Sensornamen: lies ihn, bevor du ihn teilst.

## Empfehlung

<p align="center"><img src="screenshots/de/12-advies.webp" width="60%" alt="Empfehlung"></p>

**Du siehst:** was Pro über deinen Verbrauch gelernt hat, wie er seinen Plan gewählt hat und wie dein Haus über den Tag Strom nutzt.

**Du tust:** nur lesen. Pro passt seine Entscheidungen selbst an.

## Einstellungen

Die Einstellungen stehen in drei Reitern mit Kacheln. Tippe auf eine Kachel und ändere den Wert; Pro wendet ihn sofort an.

### Basis

<p align="center"><img src="screenshots/de/02-basis.webp" width="95%" alt="Einstellungen, Basis"></p>

Vertrag, Ladestation oder Auto, Batterien, mit dem EMS verbinden und Benachrichtigungen.

- **Vertrag**: fest oder dynamisch, mit deinen Preisen. Bei einem dynamischen Vertrag kannst du einen **Faktor auf den Marktpreis** eintragen, getrennt für Bezug und Einspeisung (Standard 1 = kein Faktor). Siehe [06](06-contracts.de.md).
- **Ladestation / Auto**: unter Experte, **Auto lädt**, wählst du, was die Batterie tut, während das Auto lädt: **Nicht entladen** (Standard) oder **Haus aus der Batterie**. Bei der zweiten Wahl lädt das Auto aus dem Netz und die Batterie liefert nur, was das Haus ohne das Auto verbraucht.

### Standard

<p align="center"><img src="screenshots/de/03-standaard.webp" width="95%" alt="Einstellungen, Standard"></p>

Quellen, Sensoren, Batterieprofile, Batterie, Anschluss, Regeln und Sicherung.

#### Sensoren

<p align="center"><img src="screenshots/de/05-sensoren.webp" width="80%" alt="Sensoren"></p>

Auf einem breiten Bildschirm stehen die Sensoren in zwei Spalten, auf dem Telefon untereinander. Eine Wärmepumpe richtest du nicht getrennt ein: sie gehört zum Hausverbrauch.

#### Batterie

<p align="center"><img src="screenshots/de/06-batterij.webp" width="50%" alt="Batterien"></p>

Je Batterie siehst du die nutzbare Kapazität, was Pro sie jetzt tun lässt und den Verschleiß. Hier wählst du auch, ob Pro sie steuern darf und auf welcher **Phase** sie sitzt: 1, 2, 3 oder **Weiß nicht** (siehe [03](03-how-it-works.de.md#phasenüberwachung)).

#### Batterieprofile

<p align="center"><img src="screenshots/de/07-batterijprofielen.webp" width="50%" alt="Batterieprofile"></p>

Je Batterie die Marke und was Pro über das Modell weiß. Unbekanntes steht als „unbekannt, eintragen“ da. Kann Pro die Version einer Batterie nicht auslesen, wählst du sie hier selbst (zum Beispiel v1, v2 oder v3 bei einer Venus E).

#### Anschluss

<p align="center"><img src="screenshots/de/08-aansluiting.webp" width="50%" alt="Anschluss"></p>

- **Anzahl Phasen**: Weiß nicht (Pro schaut selbst auf den Zähler), 1 oder 3.
- **Hauptsicherung je Phase**: wähle einen Wert oder trage selbst 6 bis 250 A ein. Solange du nichts wählst, rechnet Pro mit 25 A. Ein höherer Wert zählt erst, nachdem du bestätigt hast, dass du für eine sichere Installation verantwortlich bist; ein niedrigerer zählt sofort.
- **Phasenüberwachung**: die Zeile zeigt, was Pro verwendet und ob er gerade begrenzt.

#### Regeln

<p align="center"><img src="screenshots/de/09-regels.webp" width="50%" alt="Regeln"></p>

Aus dem Netz laden, Ladung für später halten, entladen, einspeisen und (in Flandern) Spitzenkappung. **Abwesend**: wähle 1 bis 21 Tage. In diesen Tagen lernt Pro deinen normalen Verbrauch nicht dazu, die Tage zählen nicht für die Empfehlung und den Preisunterschied, und danach geht der Schalter von selbst aus.

### Experte

<p align="center"><img src="screenshots/de/04-expert.webp" width="95%" alt="Einstellungen, Experte"></p>

Für Fortgeschrittene: Batterie und Plan, Verschleiß verteilen, Mindestreserve, Auto lädt, Null am Zähler und Experimente. Ändere sie nur, wenn du weißt, warum.

## Spitze (Flandern)

**Du siehst:** die Viertelstundenleistung, die Monatsspitze und die Grenze, unter der Pro zu bleiben versucht. Die Schaltfläche gibt es nur, wenn Flandern an ist.

**Du tust:** stelle unter Einstellungen den Kapazitätstarif und deine eigene Grenze ein.

## Kapazität (Experiment)

<p align="center"><img src="screenshots/de/13-capaciteit.webp" width="60%" alt="Kapazität (Experiment)"></p>

Ein Tag zählt, wenn mindestens 80 % seiner Viertelstunden vorliegen. Auf dem Bildschirm schaust du höchstens 3 Jahre zurück; etwa 5 Jahre werden gespeichert und exportiert.

**Du siehst:** wie viel Speicher verfügbar war und wie viel nötig, und je Zeitraum, wie gut deine Batterie passt.

**Du tust:** nutze es als Hilfe bei der Frage, ob mehr oder weniger Speicher sinnvoll ist. Die Zahlen werden besser, je mehr Tage Pro kennt.

Weiter: [03 · So funktioniert es](03-how-it-works.de.md)
