# 04 · Wartung und Aktualisieren

*[Zurück zur README](../README.de.md) · English: [04-maintenance.md](04-maintenance.md) · Nederlands: [04-maintenance.nl.md](04-maintenance.nl.md)*

## Was du ab und zu tust

- Schau ab und zu in den **Bericht**, auf die Karte, die zeigt, ob Pro seine Kernarbeit macht.
- Prüfe unter **Messwerte**, ob die Werte noch zu deinem Haus passen.

## Aktualisieren

Aktualisiere Pro über den Marketplace (oder HACS auf 2026.10) und starte danach Home Assistant neu.

## Wann muss ich neu starten?

- Nach dem **Installieren oder Aktualisieren** von Pro: starte Home Assistant neu.
- Siehst du **„Neue Version — zum Aktualisieren tippen“**: tippe darauf; die Seite lädt neu.
- Nach einer Änderung der **Einstellungen** ist kein Neustart nötig. Bei einer anderen Quelle oder Batterie lädt Pro sich selbst neu.

Nach einem Neustart merkt sich Pro Schatten oder Steuern. Bei Steuern wartet er, bis Home Assistant gestartet ist und die Prüfungen stimmen. War Pro ausgestiegen und wartete auf den Schalter, beginnt er im Schatten. Das Diagramm der letzten Minuten beginnt neu.

## Sicherung

Die Kachel **Sicherung** (Einstellungen, Standard) speichert die Einstellungen von Pro und stellt sie wieder her. Was Pro steuern darf, ändert eine Sicherung nie.

## Ein Speicher mehr oder weniger

Starte Home Assistant neu. Prüfe danach unter Einstellungen, Batterien die Werte und bestätige, ob Pro den Speicher steuern darf.

## Entfernen

Stelle Pro zuerst auf **Schatten**. Lösche dann die Integration unter Einstellungen, Geräte & Dienste, und entferne Pro im Marketplace (oder in HACS). Starte Home Assistant neu.

Weiter: [05 · Probleme lösen](05-troubleshooting.de.md)
