<p align="center"><img src="docs/logo.webp" width="320" alt="Batterijplan Pro"></p>

# Batterijplan Pro

<p align="center"><a href="https://github.com/satscan1/batterijplan-pro/releases"><img src="https://img.shields.io/github/v/release/satscan1/batterijplan-pro?include_prereleases" alt="Release"></a> <a href="https://github.com/satscan1/batterijplan-pro"><img src="https://img.shields.io/github/stars/satscan1/batterijplan-pro?style=flat&logo=github" alt="Stars"></a> <a href="https://ko-fi.com/satscan"><img src="https://img.shields.io/badge/Ko--fi-satscan-FF5E5B?logo=kofi&logoColor=white" alt="Support me on Ko-fi"></a></p>

*English: [README.md](README.md) · Nederlands: [README.nl.md](README.nl.md)*

*Version 1.0.8*

Batterijplan Pro steuert deinen Heimspeicher. Pro macht einen Plan so weit im Voraus, wie die Energiepreise bekannt sind, berücksichtigt deinen Hausverbrauch und die Solarprognose und passt den Plan bei Bedarf je Viertelstunde an. Außerdem lernt er laufend deinen Hausverbrauch und die Null-am-Zähler-Regelung am P1-Zähler.

<p align="center"><img src="docs/screenshots/de/01-overzicht-uitleg.webp" width="95%" alt="Batterijplan Pro: die Hauptansicht mit Nummern"></p>

Die Beträge im Bild sind Beispielwerte.

1. **Steuern**: Schatten oder Steuern (orange = wartet auf Batterien).
2. **Mit EMS verbinden**: die Verbindung mit anderen SatScan-Apps.
3. **Schaltflächen**: Messwerte, Ertrag, Bericht, Empfehlung, Einstellungen und Kapazität.
4. **Statuskarte**: Holt Pro mehr aus der Batterie als Null am Zähler?
5. **Briefing und Plan**: was Pro tut, was es bringt und warum.
6. **Regeln**: was Pro darf und was nicht.
7. **Wo Pro nachsteuert**: wo der Plan von Null am Zähler abweicht.
8. **Preis jetzt** (je kWh, ohne feste Kosten) und die Stromkosten.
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
- **Verschleiß einrechnen.** Mit den gemessenen Werten von Marstek Capacity Monitor oder mit einem Betrag je kWh, den du selbst einträgst.
- **Auto und Spitze.** Der Speicher entlädt nicht in dein Auto, solange es lädt; in Flandern hält Pro deine Monatsspitze niedrig (Peak Shaving) für den Kapazitätstarif.
- **Zeigt, was es bringt.** Je Tag, Woche, Monat, Quartal und Jahr, zusätzlich zu Null am Zähler.
- **Bericht und Meldungen.** Eine Berichtsseite und Meldungen auf dein Telefon, wenn etwas nicht stimmt.
- **Überwacht deine Sicherung.** Je Phase, und entlastet eine Phase, die zu voll zu werden droht.
- **Mehrere Marken gemeinsam.**
- **Beginnt sicher.** Zuerst Schatten; steuern tut Pro erst nach deiner Wahl und je Speicher nach deiner Bestätigung.
- **Mit anderen SatScan-Apps.** Über das EMS mit EV-Control Pro und Marstek Capacity Monitor. Ohne diese Apps arbeitet Pro völlig selbstständig.

**Weitere Ansichten**

<p align="center"><img src="docs/screenshots/de/14-meters.webp" width="48%" alt="Messwerte"> <img src="docs/screenshots/de/11-opbrengst.webp" width="48%" alt="Ertrag"> <img src="docs/screenshots/de/12-advies.webp" width="48%" alt="Empfehlung"> <img src="docs/screenshots/de/03-standaard.webp" width="48%" alt="Einstellungen"> <img src="docs/screenshots/de/07-batterijprofielen.webp" width="48%" alt="Batterieprofile"> <img src="docs/screenshots/de/13-capaciteit.webp" width="48%" alt="Kapazität (Experiment)"></p>

## Neu in 1.0.8

- Neu: mehr Batterien werden erkannt und gesteuert: EcoFlow STREAM, MyGrid ModuleTwo, Homevolt und GoodWe (eingeschränkt: Laden und Entladen mit fester Geschwindigkeit, Leistung nicht einstellbar).
- Geändert: die Tabelle der Quellen zeigt die echte Preisquelle; die App, die den Ladevorgang liefert, heißt EV-Control Pro; der Schalter im Fenster Ladestation / Auto hat einen normalen Namen; die Sicherheitsmarge hat ein (i).
- Neu: das Fenster Kapazität hat eine Auswahl aus Tagen, Wochen, Monaten, Quartalen oder einem Jahr, Kacheln pro Zeitraum und einen Export jedes gespeicherten Tages (CSV). Pro lernt auch schon, bevor die Batterie da ist.
- Behoben: die Zeile "EMS verfügbar" bleibt im Fenster Sensoren; nach der Wahl der Version einer Venus E ist die Frage weg.

Alle Änderungen stehen im [CHANGELOG](CHANGELOG.md) und in den [Release Notes](docs/release-notes-1.0.8.md) (Englisch).

## Installation

1. Ab Home Assistant 2026.11: **Einstellungen → Marketplace → Add from link** → `satscan1/batterijplan-pro` (falls gefragt, GitHub-Konto verbinden). Wähle **Herunterladen**.
2. Home Assistant neu starten, dann Einstellungen, Geräte & Dienste, **Integration hinzufügen**, **Batterijplan Pro**.

Einzelheiten und was du brauchst: [01 · Installation](docs/01-installation.de.md).

## Dokumentation

| | |
|---|---|
| [01 · Installation](docs/01-installation.de.md) | Was du brauchst, installieren, die ersten Tage |
| [02 · Die Ansichten](docs/02-screen.de.md) | Was jede Ansicht zeigt und was du tust |
| [03 · So funktioniert es](docs/03-how-it-works.de.md) | Der Plan, Verschleiß, mehrere Speicher, Lernen, Sicherheit |
| [04 · Wartung und Aktualisieren](docs/04-maintenance.de.md) | Aktualisieren, neu starten, Sicherung, entfernen |
| [05 · Probleme lösen](docs/05-troubleshooting.de.md) | Warum Pro etwas nicht tut, rote Meldungen, melden |
| [06 · Verträge](docs/06-contracts.de.md) | Dynamisch, fest, Länder und Flandern |
| [07 · Zusammenarbeit mit anderen SatScan-Apps über das EMS](docs/07-ems.de.md) | Der EMS-Schalter, EV-Control Pro und Marstek Capacity Monitor |
| [Roadmap](ROADMAP.md) | Was geplant ist (Englisch) |

## Status

Lass Pro zuerst im Schatten laufen, schau ein paar Tage mit und melde, was dir auffällt, über [Issues](https://github.com/satscan1/batterijplan-pro/issues).

Fragen oder mitreden? Komm auf den [SatScan-Discord](https://discord.gg/eASY4eu7rF).

Alles läuft in deinem eigenen Home Assistant. Die Berichtsseite ist nur für angemeldete Administratoren.

Pro ist Software. Er ersetzt keine Absicherung deiner Anlage. Du bleibst für die richtigen Einstellungen und eine sichere Anlage verantwortlich.

## Lizenz

Code: GPL-3.0 (`LICENSE`). Logo und Symbole: siehe `LICENSE-ICONS.md`.
