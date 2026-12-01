# 05 · Probleme lösen

*[Zurück zur README](../README.de.md) · English: [05-troubleshooting.md](05-troubleshooting.md) · Nederlands: [05-troubleshooting.nl.md](05-troubleshooting.nl.md)*

## Warum entlädt die Batterie nicht?

Das ist oft Absicht. Die häufigsten Gründe:

- Pro steht auf **Schatten**: er steuert nichts.
- Der Plan **hält die Ladung** für einen teureren Zeitpunkt.
- Der **Preisunterschied ist zu klein**: beim Laden und Entladen geht ein Teil verloren, und darüber hinaus müssen mindestens 2 Cent je kWh bleiben.
- Es gibt **Solarüberschuss**: dann plant Pro kein Entladen.
- Das **Auto lädt**: die Batterie entlädt dann nicht in das Auto.
- Die Batterie ist auf dem **niedrigsten Ladestand**, oder der Rest ist deine **Mindestreserve**.
- Die Regel **Entladen** oder **Einspeisen** ist aus. Bei einer neuen Installation ist die Einspeisung aus.
- Einspeisen würde Geld kosten (negativer Einspeisepreis).
- Eine Messung fehlt: ohne Netzmessung oder Ladestand tut Pro nichts mit der Batterie.

Das Briefing in der Hauptansicht und der Bericht zeigen, was Pro tut.

## Warum lädt Pro nicht aus dem Netz?

Laden aus dem Netz lohnt nur, wenn Speichern und späteres Nutzen günstiger ist als der Einkauf zu diesem späteren Zeitpunkt. Es spielt vor allem bei einem dynamischen Vertrag eine Rolle. Prüfe auch, ob die Regel **Laden** eingeschaltet ist.

## Ich sehe eine rote Meldung

- **Steuern** in Rot: kein Fehler. Pro steuert die Batterien.
- **„Ohne Netzmessung bleiben die Batterien im Standby“**: der Sensor deines Stromzählers liefert keinen Wert. Repariere den Sensor oder wähle unter Einstellungen, Sensoren einen anderen.
- Eine Quelle mit **fehlt**: suche erneut oder wähle einen anderen Sensor.
- **EMS-Verbindung** in Rot: die Verbindung ist eingeschaltet, wegen Fehlern wird aber nichts geteilt. Prüfe die andere App oder schalte die Verbindung aus.
- Eine rote Karte von Home Assistant, dass ein Element nicht existiert, direkt nach Installation oder Aktualisierung: starte Home Assistant neu und lade den Browser neu (am Telefon: App schließen und wieder öffnen).

Orange **Steuern blockiert** bedeutet, dass etwas anderes die Batterie steuert oder Pro noch startet. Schalte die andere Steuerung aus. Ist Pro während des Steuerns ausgestiegen, beginnt er nach 30 ruhigen Minuten von selbst wieder, höchstens einmal am Tag; danach stellst du den Schalter selbst erneut auf Steuern.

## Ein Speicher steht nicht in der Ansicht

Pro sucht die Speicher beim Start, bis zu neun. Starte Home Assistant neu. Fehlt er danach noch, schau unter Einstellungen, Standard, Batterieprofile.

## Melden

Kommst du nicht weiter? [Melde es](https://github.com/satscan1/batterijplan-pro/issues), oder nutze die Schaltfläche **Bericht** in Pro. Der Bericht enthält Sensornamen: lies ihn, bevor du ihn teilst.

Weiter: [06 · Verträge](06-contracts.de.md)
