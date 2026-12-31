# 01 · Installation

*[Zurück zur README](../README.de.md) · English: [01-installation.md](01-installation.md) · Nederlands: [01-installation.nl.md](01-installation.nl.md)*

## Was du brauchst

- Home Assistant 2026.11 oder neuer.
- Heimspeicher, die Pro in Home Assistant finden kann. Pro erkennt die gängigen Marken und zeigt, was er über dein Modell weiß; was fehlt, fragt er dich. Pro steuert einen Speicher erst nach deiner Bestätigung.
- Einen Sensor mit der Leistung deines Stromzählers (Plus = Bezug, Minus = Einspeisung).
- Deinen Vertrag: dynamisch (mit Preissensor) oder fest. Eine Solarprognose kann dazu.
- Nicht nötig, aber möglich: Battery Capacity Pro und EV-Control Pro, siehe [07](07-ems.de.md).

## Installieren

1. Ab Home Assistant 2026.11: **Einstellungen → Marketplace → Add from link** → `satscan1/batterijplan-pro` (falls gefragt, GitHub-Konto verbinden). Wähle **Herunterladen**.
2. Home Assistant neu starten.
3. Einstellungen, Geräte & Dienste, **Integration hinzufügen**, **Batterijplan Pro**. In der Seitenleiste erscheint der Reiter *Batterijplan Pro* (nur für Administratoren). Der erste Start stellt dort ein paar Fragen. Hast du eine Solaranlage, fragt er auch: wie viel kWp haben deine Solarmodule zusammen? Das steht auf dem Angebot oder der Rechnung. Kennt die Solarprognose es schon, steht die Zahl da und du musst sie nur bestätigen. Weißt du es nicht, überspringe die Frage; du kannst es später in den Einstellungen unter der Kachel **Zähler und Solar** eintragen.

## So beginnt es

Pro macht einen Plan so weit im Voraus, wie die Energiepreise bekannt sind, berücksichtigt deinen Hausverbrauch und die Solarprognose und passt den Plan bei Bedarf je Viertelstunde an. Außerdem lernt er laufend deinen Hausverbrauch und die Null-am-Zähler-Regelung am P1-Zähler.

- Alles stellst du in der App ein, mit der Schaltfläche **Einstellungen** (siehe [02](02-screen.de.md#einstellungen)). In Home Assistant selbst gibt es danach nichts mehr einzustellen.
- Pro beginnt im **Schatten**: er rechnet mit und steuert nichts. Auf **Steuern** stellst du ihn selbst.
- Pro arbeitet innerhalb der Leistung, die du in der App des Herstellers eingestellt hast. Du kannst Pro auch mit weniger Leistung laden und entladen lassen: Öffne die Einstellungen, wähle die Kachel **Batterien** und öffne dort **Mehr**. Bei einer neuen Installation ist die Einspeisung aus. Du schaltest sie in den Einstellungen unter der Kachel **Steuern und Regeln** ein.
- Pro sucht die Speicher beim Start. Hast du einen Speicher hinzugefügt, starte Home Assistant neu: danach steht er in der Ansicht.
- Nach drei Tagen kennt Pro deinen Verbrauch grob und du kannst auf Steuern stellen. Nach sieben Tagen kennt er ihn gut, danach lernt er einfach weiter. Schau bis dahin im Schatten mit.

Weiter: [02 · Die Ansichten](02-screen.de.md)
