# 01 · Installation

*[Zurück zur README](../README.de.md) · English: [01-installation.md](01-installation.md) · Nederlands: [01-installation.nl.md](01-installation.nl.md)*

## Was du brauchst

- Home Assistant 2026.10.1 oder neuer.
- Heimspeicher, die Pro in Home Assistant finden kann. Pro erkennt die gängigen Marken und zeigt, was er über dein Modell weiß; was fehlt, fragt er dich. Pro steuert einen Speicher erst nach deiner Bestätigung.
- Einen Sensor mit der Leistung deines Stromzählers (Plus = Bezug, Minus = Einspeisung).
- Deinen Vertrag: dynamisch (mit Preissensor) oder fest. Eine Solarprognose kann dazu.
- Nicht nötig, aber möglich: Marstek Capacity Monitor und HESC, siehe [07](07-ems.de.md).

## Installieren

1. Ab Home Assistant 2026.11: **Einstellungen → Marketplace → Add from link** → `satscan1/batterijplan-pro` (falls gefragt, GitHub-Konto verbinden). Wähle **Herunterladen**.
2. Noch auf 2026.10? Dann über HACS: die drei Punkte oben rechts, **Benutzerdefinierte Repositories**, Adresse `https://github.com/satscan1/batterijplan-pro`, Kategorie **Integration**. Dann herunterladen.
3. Home Assistant neu starten.
4. Einstellungen, Geräte & Dienste, **Integration hinzufügen**, **Batterijplan Pro**. In der Seitenleiste erscheint der Reiter *Batterijplan Pro* (nur für Administratoren). Der erste Start stellt dort die wenigen Fragen.

## So beginnt es

- Pro beginnt im **Schatten**: er rechnet mit und steuert nichts. Auf **Steuern** stellst du ihn selbst.
- Eine neue Installation beginnt vorsichtig: höchstens 800 W je Speicher und keine Einspeisung. Erhöhe die Leistung unter Einstellungen, Batterien, und schalte die Einspeisung ein, wenn du sie willst.
- Pro sucht die Speicher beim Start. Hast du einen Speicher hinzugefügt, starte Home Assistant neu: danach steht er in der Ansicht.
- Nach drei Tagen kennt Pro deinen Verbrauch grob und du kannst auf Steuern stellen. Nach sieben Tagen kennt er ihn gut, danach lernt er einfach weiter. Schau bis dahin im Schatten mit.

Weiter: [02 · Die Ansichten](02-screen.de.md)
