<p align="center"><img src="custom_components/batterijplan_pro/brand/icon.png" width="140" alt="Batterijplan Pro"></p>

# Batterijplan Pro

*English: [README.md](README.md) · Nederlands: [README.nl.md](README.nl.md)*

Batterijplan Pro plant deinen Heimspeicher je Viertelstunde: den Zähler nahe null halten, und laden oder entladen, wenn das mehr bringt. Für Haushalte in Deutschland, den Niederlanden und Belgien (Flandern).

<p align="center"><img src="docs/infographic-de.webp" width="100%" alt="Batterijplan Pro in zehn Punkten"></p>

## Installation

1. Öffne **HACS** und **suche nach „Batterijplan Pro“**. Wähle **Herunterladen**.
2. Nicht gefunden? Füge dieses Repository von Hand hinzu: HACS, die drei Punkte oben rechts, **Benutzerdefinierte Repositories**, Adresse `https://github.com/satscan1/batterijplan-pro`, Kategorie **Integration**. Dann herunterladen.
3. Home Assistant neu starten.
4. Einstellungen, Geräte & Dienste, **Integration hinzufügen**, **Batterijplan Pro**. In der Seitenleiste erscheint der Reiter *Batterijplan Pro* (nur für Administratoren). Der erste Start stellt dort die wenigen Fragen.

## Was du brauchst

- Home Assistant 2026.10.1 oder neuer.
- Einen Heimspeicher, den Pro in Home Assistant findet. Marstek-Venus-Speicher werden erkannt; bei anderen Marken zeigt Pro, was er über das Modell weiß, und fragt, was fehlt. Pro steuert einen Speicher erst nach deiner Bestätigung.
- Einen Sensor mit der Leistung deines Stromzählers (plus = Bezug, minus = Einspeisung).
- Deinen Vertrag: dynamisch (mit Preissensor) oder fest. Eine Solarprognose ist optional.

## So beginnt es

- Pro beginnt im **Schatten**: er rechnet mit und steuert nichts. Auf **Steuern** stellst du ihn selbst.
- Eine neue Installation beginnt vorsichtig: höchstens 800 W je Speicher und keine Einspeisung. Erhöhe die Leistung unter Einstellungen, Batterien, und schalte die Einspeisung ein, wenn du möchtest.

## Ansichten

Status, Briefing und Plan sowie die Schaltflächen **Messwerte**, **Ertrag**, **Bericht**, **Empfehlung**, **Einstellungen**, **Spitze** (Flandern) und **Kapazität**. Jede Zeile mit (i) erklärt sich. Sprachen: Deutsch, Niederländisch, Englisch.

## Sicherheit

- Pro steuert nicht, solange etwas anderes den Speicher steuert, und tritt zurück, wenn etwas anderes übernimmt. Nach 30 ruhigen Minuten beginnt er von selbst wieder, höchstens einmal am Tag.
- Ein Speicher mit fehlendem oder unmöglichem Wert wird nach 10 Sekunden gestoppt; die anderen regeln weiter.
- Beim Stoppen von Home Assistant, Neuladen oder Zurückschalten auf Schatten gibt Pro die Speicher frei.
- Pro ist Software. Er ersetzt keinen Schutz deiner Anlage. Für richtige Einstellungen und eine sichere Anlage bleibst du verantwortlich.

## Datenschutz

Alles läuft in deinem eigenen Home Assistant. Die Berichtsseite ist nur für angemeldete Administratoren.

## Fragen und Probleme

[Melde es](https://github.com/satscan1/batterijplan-pro/issues) oder nutze die Schaltfläche **Bericht** in Pro.

## Lizenz

Code: GPL-3.0 (`LICENSE`). Logo und Symbole: siehe `LICENSE-ICONS.md`.
