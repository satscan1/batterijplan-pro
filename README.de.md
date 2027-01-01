<p align="center"><img src="docs/images/logo.png" width="200" alt="Batterijplan Pro"></p>

<p align="center"><a href="https://github.com/satscan1/batterijplan-pro/releases"><img src="https://img.shields.io/github/v/release/satscan1/batterijplan-pro?include_prereleases" alt="Release"></a> <a href="https://github.com/satscan1/batterijplan-pro"><img src="https://img.shields.io/github/stars/satscan1/batterijplan-pro?style=flat&logo=github" alt="Stars"></a> <a href="https://ko-fi.com/satscan"><img src="https://img.shields.io/badge/Ko--fi-satscan-FF5E5B?logo=kofi&logoColor=white" alt="Support me on Ko-fi"></a></p>

# Batterijplan Pro

*English: [README.md](README.md) · Nederlands: [README.nl.md](README.nl.md)*

*Version 1.2.3*

Batterijplan Pro steuert deinen Heimspeicher. Pro macht einen Plan so weit im Voraus, wie die Energiepreise bekannt sind, berücksichtigt deinen Hausverbrauch und die Solarprognose und passt den Plan bei Bedarf je Viertelstunde an. Außerdem lernt er laufend deinen Hausverbrauch und die Null-am-Zähler-Regelung am P1-Zähler.

✨ **[Was macht Pro so besonders?](docs/why-pro.de.md)** Lies die sechs Merkmale →

<p align="center"><img src="docs/images/infographic-de.webp" width="100%" alt="Batterijplan Pro in zehn Punkten"></p>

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

## Was du siehst

<p align="center"><img src="docs/images/overview-numbered-de.webp" width="95%" alt="Batterijplan Pro: die Hauptansicht mit Nummern"></p>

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

**Weitere Ansichten**

**Einstellungen.** Neun Kacheln, ein Suchfeld und nur die Zeilen, die für dich gelten. Auf jeder Kachel siehst du sofort, wie es steht, und ganz oben, ob deine Installation in Ordnung ist.

<p align="center"><img src="docs/screenshots/de/02-basis.webp" width="95%" alt="Einstellungen in neun Kacheln"></p>

<p align="center"><img src="docs/screenshots/de/14-meters.webp" width="48%" alt="Messwerte"> <img src="docs/screenshots/de/11-opbrengst.webp" width="48%" alt="Ertrag"> <img src="docs/screenshots/de/12-advies.webp" width="48%" alt="Empfehlung"> <img src="docs/screenshots/de/03-standaard.webp" width="48%" alt="Vertrag und Preise"> <img src="docs/screenshots/de/07-batterijprofielen.webp" width="48%" alt="Einstellungen, Modell und Version je Batterie"> <img src="docs/screenshots/de/13-capaciteit.webp" width="48%" alt="Kapazität"></p>

## Neu in 1.2.3

### Neu

- Du kannst eine Batterie **pausieren**, und deine Daten bleiben erhalten. Pro steuert sie dann nicht, rechnet nicht mit ihr und meldet nichts über sie, auch wenn sie abgeklemmt ist. Mit **Wieder einschalten** macht sie wieder mit.
- **Indevolt** und **EcoFlow PowerOcean**: Pro kann sie laden, entladen und halten. Die PowerOcean nur, wenn sie deine einzige Batterie ist.
- Hat dein Stromzähler einen eigenen Sensor für die Einspeisung? Pro findet ihn, oder du wählst ihn selbst.
- **Teile dein Batterieprofil**: Kennt Pro deine Batterie noch nicht gut, fragt Pro, ob du das Profil teilen möchtest. Du liest zuerst alles nach und sendest es selbst.
- Marstek über Modbus: Du siehst, wie gut die Verbindung ist. Bei Venus A und D zählen Solarmodule an der Batterie als Solar.

### Geändert

- **Preisunterschied** zeigt Eigenverbrauch und Einspeisen getrennt, jeweils mit dem Preis, der wirklich zählt.
- Grün im Diagramm heißt jetzt **Eigenverbrauch**.

### Behoben

- Viertelstunden rund um einen Neustart gehen nicht mehr verloren.
- Bei Zonneplan bekommt die Viertelstunde, in der die Sonne aufgeht, jetzt den Bonus für tagsüber.

Alle Änderungen stehen im [CHANGELOG](CHANGELOG.md) und in den [Release Notes von 1.2.3](docs/release-notes-1.2.3.md) (Englisch).

## Was du brauchst

- Home Assistant 2026.11 oder neuer.
- Einen Heimspeicher, den Pro in Home Assistant finden kann. Pro erkennt die gängigen Marken und fragt dich nach dem, was fehlt.
- Einen Sensor mit der Leistung deines Netzzählers (plus = Bezug, minus = Einspeisung).
- Deinen Vertrag: dynamisch (mit einem Preissensor) oder fest. Eine Solarprognose ist optional.

Battery Capacity Pro und EV-Control Pro sind nicht nötig, arbeiten aber mit Pro zusammen: siehe [07](docs/07-ems.de.md).

## Installation

1. Ab Home Assistant 2026.11: **Einstellungen → Marketplace → Add from link** → `satscan1/batterijplan-pro` (falls gefragt, GitHub-Konto verbinden). Wähle **Herunterladen**.
2. Home Assistant neu starten, dann Einstellungen, Geräte & Dienste, **Integration hinzufügen**, **Batterijplan Pro**.
3. Lass Pro zuerst ein paar Tage im **Schatten** mitlaufen. Danach stellst du ihn selbst auf **Steuern**.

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
| [06 · Häufige Fragen](docs/06-faq.de.md) | Saldierung, Laden und Entladen, Batterien und Zähler |
| [07 · Zusammenarbeit mit anderen SatScan-Apps über das EMS](docs/07-ems.de.md) | Der EMS-Schalter, EV-Control Pro und Battery Capacity Pro |
| [08 · Verträge](docs/08-contracts.de.md) | Dynamisch, fest, Länder und Flandern |
| [09 · Eine Marstek Venus v3 oder neuer anschließen](docs/09-marstek-venus.de.md) | Vom Netzwerkkabel bis zum Steuern mit Pro, Schritt für Schritt |
| [Roadmap](ROADMAP.md) | Was geplant ist (Englisch) |

## Fragen und Probleme

Erstelle eine Meldung auf [GitHub Issues](https://github.com/satscan1/batterijplan-pro/issues) oder frage auf [Discord](https://discord.gg/eASY4eu7rF).

Alles läuft in deinem eigenen Home Assistant. Die Berichtsseite ist nur für angemeldete Administratoren.

Pro ist Software. Er ersetzt keine Absicherung deiner Anlage. Du bleibst für die richtigen Einstellungen und eine sichere Anlage verantwortlich.

## Unterstütze dieses Projekt

Gefällt dir Batterijplan Pro? Gib ihm einen ⭐ auf GitHub, dann finden es auch andere. Möchtest du mehr tun? Unterstütze mich auf [Ko-fi](https://ko-fi.com/satscan).

## Lizenz

Code: [GPL-3.0](LICENSE). Logo und Bilder: siehe [LICENSE-ICONS.md](LICENSE-ICONS.md).
