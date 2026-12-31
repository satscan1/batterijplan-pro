<p align="center"><img src="docs/logo.webp" width="320" alt="Batterijplan Pro"></p>

# Batterijplan Pro

<p align="center"><a href="https://github.com/satscan1/batterijplan-pro/releases"><img src="https://img.shields.io/github/v/release/satscan1/batterijplan-pro?include_prereleases" alt="Release"></a> <a href="https://github.com/satscan1/batterijplan-pro"><img src="https://img.shields.io/github/stars/satscan1/batterijplan-pro?style=flat&logo=github" alt="Stars"></a> <a href="https://ko-fi.com/satscan"><img src="https://img.shields.io/badge/Ko--fi-satscan-FF5E5B?logo=kofi&logoColor=white" alt="Support me on Ko-fi"></a></p>

*English: [README.md](README.md) · Nederlands: [README.nl.md](README.nl.md)*

*Version 1.2.2*

Batterijplan Pro steuert deinen Heimspeicher. Pro macht einen Plan so weit im Voraus, wie die Energiepreise bekannt sind, berücksichtigt deinen Hausverbrauch und die Solarprognose und passt den Plan bei Bedarf je Viertelstunde an. Außerdem lernt er laufend deinen Hausverbrauch und die Null-am-Zähler-Regelung am P1-Zähler.

✨ **[Was macht Pro so besonders?](docs/why-pro.de.md)** Lies die sechs Merkmale →

<p align="center"><img src="docs/screenshots/de/01-overzicht-uitleg.webp" width="95%" alt="Batterijplan Pro: die Hauptansicht mit Nummern"></p>

Die Beträge im Bild sind Beispielwerte.

1. **Steuern**: Schatten oder Steuern (orange = wartet auf Batterien).
2. **Mit EMS verbinden**: die Verbindung mit anderen SatScan-Apps.
3. **Schaltflächen**: Messwerte, Batterien, Ertrag, Bericht, Empfehlung, Einstellungen und Kapazität.
4. **Statuskarte**: Holt Pro mehr aus der Batterie als Null am Zähler?
5. **Briefing und Plan**: was Pro tut, was es bringt und warum.
6. **Regeln**: was Pro darf und was nicht.
7. **Wo Pro nachsteuert**: wo der Plan von Null am Zähler abweicht.
8. **Preis dieser Viertelstunde** (oder **dieser Stunde**, wenn deine Preisquelle Stundenpreise liefert; je kWh, ohne feste Kosten) und die Stromkosten.
9. **Noch zu sparen** gegenüber Null am Zähler.
10. **Jetzt in der Batterie**.
11. **Diagramm**: 24 Stunden zurück und der Plan voraus.
12. **Balken je Viertelstunde**: was Pro tut.

Jede Ansicht wird in [02 · Die Ansichten](docs/02-screen.de.md) erklärt.

<p align="center"><img src="docs/infographic-de.webp" width="100%" alt="Batterijplan Pro in zehn Punkten"></p>

## Was Batterijplan Pro tut

- **Null am Zähler.** Hält den Zähler so nah wie möglich bei null: Sonne speichern und das Haus aus dem Speicher versorgen.
- **Klug laden und entladen.** Macht einen Plan so weit im Voraus, wie die Energiepreise bekannt sind, passt ihn bei Bedarf je Viertelstunde an und weicht von Null am Zähler ab, wenn das nach dem Verlust des Speichers mehr bringt.
- **Lernt deinen Verbrauch.** Je Tagesstunde, und danach laufend weiter.
- **Verschleiß einrechnen.** Mit den gemessenen Werten von Battery Capacity Pro oder mit einem Betrag je kWh, den du selbst einträgst.
- **Auto und Spitze.** Der Speicher entlädt nicht in dein Auto, solange es lädt; in Flandern hält Pro deine Monatsspitze niedrig (Peak Shaving) für den Kapazitätstarif.
- **Zeigt, was es bringt.** Je Tag, Woche, Monat, Quartal und Jahr, zusätzlich zu Null am Zähler.
- **Bericht und Meldungen.** Eine Berichtsseite und Meldungen auf dein Telefon, wenn etwas nicht stimmt.
- **Überwacht deine Sicherung.** Je Phase, und entlastet eine Phase, die zu voll zu werden droht.
- **Mehrere Marken gemeinsam.**
- **Beginnt sicher.** Zuerst Schatten; steuern tut Pro erst nach deiner Wahl und je Speicher nach deiner Bestätigung.
- **Mit anderen SatScan-Apps.** Über das EMS mit EV-Control Pro und Battery Capacity Pro. Ohne diese Apps arbeitet Pro völlig selbstständig.

**Weitere Ansichten**

**Einstellungen.** Neun Kacheln, ein Suchfeld und nur die Zeilen, die für dich gelten. Auf jeder Kachel siehst du sofort, wie es steht, und ganz oben, ob deine Installation in Ordnung ist.

<p align="center"><img src="docs/screenshots/de/02-basis.webp" width="95%" alt="Einstellungen in neun Kacheln"></p>

<p align="center"><img src="docs/screenshots/de/14-meters.webp" width="48%" alt="Messwerte"> <img src="docs/screenshots/de/11-opbrengst.webp" width="48%" alt="Ertrag"> <img src="docs/screenshots/de/12-advies.webp" width="48%" alt="Empfehlung"> <img src="docs/screenshots/de/03-standaard.webp" width="48%" alt="Vertrag und Preise"> <img src="docs/screenshots/de/07-batterijprofielen.webp" width="48%" alt="Einstellungen, Modell und Version je Batterie"> <img src="docs/screenshots/de/13-capaciteit.webp" width="48%" alt="Kapazität"></p>

## Neu in 1.2.2

### Neu

- Ändert etwas anderes deine Batterie, zum Beispiel eine Leistung, die du aus Versehen verschiebst? Dann hört Pro auf zu steuern, sagt, was passiert ist, und fragt nach 10 ruhigen Minuten, ob es wieder steuern darf. Du antwortest auf deinem Telefon oder in der Übersicht.
- **Batterien abwechseln** geht jetzt auch pro halbe Stunde. Dann geht beim Entladen die vollste Batterie vor und beim Laden die leerste. Praktisch, wenn du viele kleine Batterien hast.
- Hast du selbst eine Batterie hinzugefügt, die Pro auch selbst erkennt? Dann steht dort die Schaltfläche **Von Pro erkennen lassen**. Dein niedrigster und höchster Ladestand bleiben, und Pro fragt zuerst, ob es steuern darf.
- EcoFlow STREAM hat ein eigenes Profil, neben PowerOcean.

### Geändert

- Hast du zwei Batterien, stehen sie im Fenster Batterien nebeneinander, wenn Platz ist. Auf deinem Telefon sind die Uhrzeiten am Streifen jetzt gut lesbar.
- Die Wartungsladung ist eine vollständige Runde: erst leer bis zum niedrigsten Stand, dann voll bis 100 %, zu dem Zeitpunkt, der dich am wenigsten kostet. Bei mehreren Batterien sind sie nacheinander an der Reihe, und die anderen arbeiten normal weiter.
- Steuert Pro gerade nicht, siehst du in der Übersicht, warum. Zum Beispiel: "Batterie 1 steht noch auf erzwungenem Laden." Du liest dort auch, was du tun kannst oder wann Pro wieder beginnt.
- Weniger Meldungen, und die, die du bekommst, stimmen: Nach einem Neustart bleibt Pro eine Viertelstunde still, und klappt ein Befehl nicht, versucht Pro es zuerst dreimal. Klappt es wirklich nicht, liest du, warum.
- Auf deinem Telefon stehen die Schaltflächen oben in der Übersicht jetzt nebeneinander.
- Bei einem Stromausfall sagt Pro, dass die Batterien mit Notstrom laufen, wenn deine Batterie das weitergibt.
- Victron: Pro wiederholt seinen Befehl alle 5 Sekunden, damit die Batterie ihm weiter folgt.
- Pro nutzt jede Batterie jetzt bis zum niedrigsten Ladestand, den du einstellst. Das zusätzliche 1 % entfällt.
- Ist dein Marstek über die API von Marstek verbunden? Dann rät Pro davon ab, ihn so zu steuern, weil ein Ladebefehl wegfallen kann. Steuern bleibt möglich.

### Behoben

- Manchmal kam die Meldung **Batterie folgt Pro nicht**, obwohl alles in Ordnung war.
- Hast du Solarmodule und einen Festvertrag, wurde die Wartungsladung manchmal immer wieder um einen Tag verschoben. Jetzt findet sie statt.
- Hast du selbst eine Leistung eingestellt, konnte die Batterie so stehen bleiben und Pro begann nie wieder. Das ist behoben.
- Der Verlust in deinem Wechselrichter zählte als Verbrauch deines Hauses. Pro lässt ihn jetzt weg, wenn es diesen Verlust kennt.
- Bei Zonneplan liest Pro jetzt die Viertelstundenpreise, wenn die Integration sie anbietet.
- Nennt der Name deines Marstek das Modell nicht? Dann kannst du jetzt Modell und Version selbst wählen.

## Neu in 1.2.1

### Geändert

- Die erneuerte Steuerung war in v1.2.0 noch nicht enthalten. Mit diesem Quickfix bekommst du sie doch noch, für alle Batterien. Pro lernt, wie schnell deine Batterie reagiert, und steuert in dem Tempo nach, das dazu passt.

## Neu in 1.2.0

### Neu

- Die Regeln von 2027. Die Saldierung in den Niederlanden endet am 1.1.2027 (dein Lieferant vergütet danach bis 2030 mindestens 50 % des reinen Liefertarifs), und Pro rechnet jede Viertelstunde mit den Regeln dieses Tages, auch in einem Plan über den Jahreswechsel.
- Die Lieferantenprofile ab dem 1.1.2027 (Stand 22.12.2026), mit Vattenfall. Pro ändert nichts von selbst: wer schon ein Profil benutzt, bekommt einmal einen Vorschlag und übernimmt ihn mit **Erneut anwenden**.
- Pro kennt die Energiesteuer von Belgien, Deutschland und Österreich, und eine neue Installation in Belgien beginnt mit 6 % MwSt. Eine bestehende Installation behält ihre eigenen Beträge.
- "Meine Installation prüfen", ein Balken mit dem nutzbaren Bereich je Batterie, und eine Meldung, wenn Steuern an ist, aber keine Batterie gesteuert wird.
- Die Einstellungen stehen jetzt nach Thema geordnet, in neun Kacheln, mit einem Suchfeld und nur den Zeilen, die für dich gelten. Deine Einstellungen bleiben; nur der Platz ändert sich. Siehe [02 · Die Ansichten](docs/02-screen.de.md#einstellungen).
- Eine Schaltfläche, die mehr als eine Sache ändert, zeigt zuerst, was sich ändert, von alt nach neu. Nach einer normalen Änderung kannst du etwa 10 Sekunden lang auf **Rückgängig machen** tippen. Ein gewählter Sensor bleibt stehen, bis du wirklich einen anderen wählst.
- Unter vielen Einstellungen steht, was Pro sicher weiß, zum Beispiel die DSMR-Version deines Stromzählers. Der erste Start fragt auch, wie viel kWp deine Solarmodule zusammen haben.
- **Vertrag und Preise** ist einfacher: dein Lieferant, die Art des Vertrags (Dynamisch, Variabel oder Fest) und das Startdatum. Darunter steht in einfachen Worten, was du jetzt zahlst und zurückbekommst, was sich am 1. Januar ändert und was noch fehlt.
- Mit einem dunklen Theme ist Pro dunkelblau. Dein Theme selbst ändert sich nicht. Möchtest du lieber die Farben deines Themes, dann schalte bei System **Den Farben von Home Assistant folgen** ein.
- **Etwas melden** fügt anonyme Angaben hinzu, mit denen ein Problem schnell zu finden ist. Du liest sie vorher, du kannst sie weglassen und du sendest die Meldung selbst. Siehe [05 · Probleme lösen](docs/05-troubleshooting.de.md#melden).
- Im Fenster Batterien hat jede Batterie eine Schaltfläche **Einstellen**, die dich sofort zur richtigen Batterie bringt.

### Geändert

- Jede Erklärung hinter einem (i) ist in einfachen Worten neu geschrieben, mit einem Beispiel. Du liest nur, was für dich gilt.
- Bei einer Marstek Venus E, die 12 % als niedrigsten Ladestand meldet, rechnet Pro mit 11 % als niedrigstem Ladestand statt mit 12 %. Eine Sicherheitsmarge oder Reserve kommt noch obendrauf.
- Die Experimente "Auto aus Heimspeicher" und "Batterien abwechseln" sind standardmäßig aus. Sie stehen zusammen in der neuen Kachel Experimente.

### Behoben

- Bei wenig Bedarf entladen nicht mehr alle Batterien weiter, und die Batterie mit der niedrigsten Leistung geht vor.
- **Zurück auf Standard** bei den Steuern folgt wieder der Tabelle deines Landes. Vorher wurde die Energiesteuer 0 und die MwSt. 21 %. Hast du diese Schaltfläche benutzt, tippe noch einmal darauf.
- Ein iPhone zoomt nicht mehr hinein, wenn du in einem Feld tippst, und Zurück und das Kreuz bleiben sichtbar, unter der Uhr.

Alle Änderungen stehen im [CHANGELOG](CHANGELOG.md) und in den Release Notes von [1.2.2](docs/release-notes-1.2.2.md), [1.2.1](docs/release-notes-1.2.1.md) und [1.2.0](docs/release-notes-1.2.0.md) (Englisch).

## Installation

1. Ab Home Assistant 2026.11: **Einstellungen → Marketplace → Add from link** → `satscan1/batterijplan-pro` (falls gefragt, GitHub-Konto verbinden). Wähle **Herunterladen**.
2. Home Assistant neu starten, dann Einstellungen, Geräte & Dienste, **Integration hinzufügen**, **Batterijplan Pro**.

Einzelheiten und was du brauchst: [01 · Installation](docs/01-installation.de.md).

## Dokumentation

| | |
|---|---|
| [Was macht Pro so besonders?](docs/why-pro.de.md) | Die sechs Merkmale von Pro |
| [01 · Installation](docs/01-installation.de.md) | Was du brauchst, installieren, die ersten Tage |
| [02 · Die Ansichten](docs/02-screen.de.md) | Was jede Ansicht zeigt und was du tust |
| [03 · So funktioniert es](docs/03-how-it-works.de.md) | Der Plan, Verschleiß, mehrere Speicher, Lernen, Sicherheit |
| [04 · Wartung und Aktualisieren](docs/04-maintenance.de.md) | Aktualisieren, neu starten, Sicherung, entfernen |
| [05 · Probleme lösen](docs/05-troubleshooting.de.md) | Wenn etwas schiefläuft, rote Meldungen, melden |
| [06 · Verträge](docs/06-contracts.de.md) | Dynamisch, fest, Länder und Flandern |
| [07 · Zusammenarbeit mit anderen SatScan-Apps über das EMS](docs/07-ems.de.md) | Der EMS-Schalter, EV-Control Pro und Battery Capacity Pro |
| [08 · Häufige Fragen](docs/08-faq.de.md) | Saldierung, Laden und Entladen, Batterien und Zähler |
| [09 · Eine Marstek Venus v3 oder neuer anschließen](docs/09-marstek-venus.de.md) | Vom Netzwerkkabel bis zum Steuern mit Pro, Schritt für Schritt |
| [Roadmap](ROADMAP.md) | Was geplant ist (Englisch) |

## Status

Lass Pro zuerst im Schatten laufen, schau ein paar Tage mit und melde, was dir auffällt, über [Issues](https://github.com/satscan1/batterijplan-pro/issues).

Fragen oder mitreden? Komm auf den [SatScan-Discord](https://discord.gg/eASY4eu7rF).

Alles läuft in deinem eigenen Home Assistant. Die Berichtsseite ist nur für angemeldete Administratoren.

Pro ist Software. Er ersetzt keine Absicherung deiner Anlage. Du bleibst für die richtigen Einstellungen und eine sichere Anlage verantwortlich.

## Lizenz

Code: GPL-3.0 (`LICENSE`). Logo und Symbole: siehe `LICENSE-ICONS.md`.
