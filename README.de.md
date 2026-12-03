<p align="center"><img src="docs/logo.webp" width="320" alt="Batterijplan Pro"></p>

# Batterijplan Pro

<p align="center"><a href="https://github.com/satscan1/batterijplan-pro/releases"><img src="https://img.shields.io/github/v/release/satscan1/batterijplan-pro?include_prereleases" alt="Release"></a> <a href="https://hacs.xyz"><img src="https://img.shields.io/badge/HACS-Custom-orange" alt="HACS"></a> <a href="https://github.com/satscan1/batterijplan-pro"><img src="https://img.shields.io/github/stars/satscan1/batterijplan-pro?style=flat&logo=github" alt="Stars"></a> <a href="https://ko-fi.com/satscan"><img src="https://img.shields.io/badge/Ko--fi-satscan-FF5E5B?logo=kofi&logoColor=white" alt="Support me on Ko-fi"></a></p>

*English: [README.md](README.md) · Nederlands: [README.nl.md](README.nl.md)*

*Version 1.0.1*

Batterijplan Pro macht einen Plan für deinen Heimspeicher 24 bis 48 Stunden im Voraus und passt ihn bei Bedarf jede Viertelstunde an. Dabei hält er den Zähler nahe null, und lädt oder entlädt, wenn das mehr bringt.

<p align="center"><img src="docs/screenshots/de/01-main.webp" width="95%" alt="Batterijplan Pro: die Hauptansicht"></p>

Die Beträge im Bild sind Beispielwerte.

1. **Schatten / Steuern**: im Schatten rechnet Pro mit und steuert nichts. Auf Steuern stellst du ihn selbst.
2. **Mit EMS verbinden**: die Verbindung mit anderen SatScan-Apps, an oder aus. Der Punkt zeigt den Zustand (grau, grün, orange oder rot); tippe darauf für die Erklärung.
3. **Schaltflächen**: Messwerte, Ertrag, Bericht, Empfehlung, Einstellungen und rechts Kapazität. Jede öffnet ein Fenster.
4. **Statuskarte**: EMS-Verbindung, Verbrauch lernen, Null am Zähler, Nächste Viertelstunde und Auto. Das (i) hinter einer Zeile erklärt sie.
5. **Briefing und Plan**: was im Speicher ist, was Pro in dieser Viertelstunde tut, was das gegenüber Null am Zähler bringt und warum.
6. **Regeln**: aus dem Netz laden, halten, entladen, einspeisen und das Auto.
7. **Wo Pro nachsteuert**: die Blöcke, in denen der Plan etwas anderes tut als Null am Zähler, mit einer Farbe je Aktion und dem Preis.
8. **Zahlen über dem Diagramm**: der Preis jetzt und die Stromkosten, was noch zu sparen ist und was jetzt im Speicher ist.
9. **Diagramm**: Preis, Solarprognose, der Ladestand von Pro neben dem von Null am Zähler und die Aktion je Viertelstunde. Zeigen oder tippen für Einzelheiten.

<p align="center"><img src="docs/infographic-de.webp" width="100%" alt="Batterijplan Pro in zehn Punkten"></p>

## Was Batterijplan Pro tut

- **Null am Zähler.** Hält den Zähler so nah wie möglich bei null: Sonne speichern und das Haus aus dem Speicher versorgen.
- **Klug laden und entladen.** Macht einen Plan 24 bis 48 Stunden im Voraus, passt ihn bei Bedarf jede Viertelstunde an und weicht von Null am Zähler ab, wenn das nach dem Verlust des Speichers mehr bringt.
- **Lernt deinen Verbrauch.** Je Tagesstunde, und danach laufend weiter.
- **Verschleiß einrechnen.** Mit den gemessenen Werten von Marstek Capacity Monitor oder mit einem Betrag je kWh, den du selbst einträgst.
- **Auto und Spitze.** Der Speicher entlädt nicht in dein Auto, solange es lädt; in Flandern hält Pro deine Monatsspitze niedrig (Peak Shaving) für den Kapazitätstarif.
- **Zeigt, was es bringt.** Je Tag, Woche, Monat, Quartal und Jahr, zusätzlich zu Null am Zähler.
- **Bericht und Meldungen.** Eine Berichtsseite und Meldungen auf dein Telefon, wenn etwas nicht stimmt.
- **Beginnt sicher.** Zuerst Schatten; steuern tut Pro erst nach deiner Wahl und je Speicher nach deiner Bestätigung.
- **Mit anderen SatScan-Apps.** Über das EMS mit HESC und Marstek Capacity Monitor. Ohne diese Apps arbeitet Pro völlig selbstständig.

**Weitere Ansichten**

<p align="center"><img src="docs/screenshots/de/02-meters.webp" width="48%" alt="Messwerte"> <img src="docs/screenshots/de/03-earnings.webp" width="48%" alt="Ertrag"> <img src="docs/screenshots/de/04-advice.webp" width="48%" alt="Empfehlung"> <img src="docs/screenshots/de/05-settings.webp" width="48%" alt="Einstellungen"> <img src="docs/screenshots/de/06-capacity.webp" width="48%" alt="Kapazität (Experiment)"></p>

## Neu in 1.0.1

Marstek-Batterien werden auch über ESPHome und MQTT gefunden, ein fester Vertrag kann einen Einspeisepreis haben, der der Börse folgt, eine optionale Wartungsladung hält die Batterie in Form, die Solarprognose wird auch aus Home Assistant gelesen, du kannst eigene Preissensoren wählen und der Ertrag pro Tag ist korrigiert. Alle Änderungen stehen im [CHANGELOG](CHANGELOG.md); die [Release Notes](docs/release-notes-1.0.0.md) (Englisch) gehören zur ersten Veröffentlichung.

## Installation

1. Ab Home Assistant 2026.11: **Einstellungen → Marketplace → Add from link** → `satscan1/batterijplan-pro` (falls gefragt, GitHub-Konto verbinden). Wähle **Herunterladen**.
2. Noch auf 2026.10? Dann über HACS: die drei Punkte oben rechts, **Benutzerdefinierte Repositories**, Adresse `https://github.com/satscan1/batterijplan-pro`, Kategorie **Integration**. Dann herunterladen.
3. Home Assistant neu starten, dann Einstellungen, Geräte & Dienste, **Integration hinzufügen**, **Batterijplan Pro**.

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
| [07 · Zusammenarbeit mit anderen SatScan-Apps über das EMS](docs/07-ems.de.md) | Der EMS-Schalter, HESC und Marstek Capacity Monitor |

## Status

Lass Pro zuerst im Schatten laufen, schau ein paar Tage mit und melde, was dir auffällt, über [Issues](https://github.com/satscan1/batterijplan-pro/issues).

Alles läuft in deinem eigenen Home Assistant. Die Berichtsseite ist nur für angemeldete Administratoren.

Pro ist Software. Er ersetzt keine Absicherung deiner Anlage. Du bleibst für die richtigen Einstellungen und eine sichere Anlage verantwortlich.

## Lizenz

Code: GPL-3.0 (`LICENSE`). Logo und Symbole: siehe `LICENSE-ICONS.md`.
