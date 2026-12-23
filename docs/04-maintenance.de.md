# 04 · Wartung und Aktualisieren

*[Zurück zur README](../README.de.md) · English: [04-maintenance.md](04-maintenance.md) · Nederlands: [04-maintenance.nl.md](04-maintenance.nl.md)*

## Was du ab und zu tust

- Schau ab und zu in den **Bericht**, auf die Karte, die zeigt, ob Pro seine Kernarbeit macht.
- Prüfe unter **Messwerte**, ob die Werte noch zu deinem Haus passen.

## Wartungsladung

Eine Batterie bleibt am besten in Form, wenn sie ab und zu ganz voll wird. Unter Einstellungen, Batterien, Mehr, **Wartungsladung** wählst du: aus (Standard) oder alle 1, 2, 3 oder 4 Wochen. War die Batterie in dieser Zeit nicht bei 100 %, plant Pro eine volle Ladung. Mit Solaranlage ist das am Tag mit der wenigsten Sonne in der Prognose; ohne Solaranlage bei einem dynamischen Vertrag in den günstigsten Viertelstunden und bei einem festen Vertrag nachts. Wann die Batterie zuletzt voll war, kommt von Pro selbst oder von Battery Capacity Pro, wenn er da ist. Das Briefing sagt, wann die Ladung geplant ist.

## Aktualisieren

Aktualisiere Pro über den Marketplace und starte danach Home Assistant neu.

## Wann muss ich neu starten?

- Nach dem **Installieren oder Aktualisieren** von Pro: starte Home Assistant neu.
- Siehst du **„Neue Version — zum Aktualisieren tippen“**: tippe darauf; die Seite lädt neu.
- Nach einer Änderung der **Einstellungen** ist kein Neustart nötig. Bei einer anderen Quelle oder Batterie lädt Pro sich selbst neu.

Nach einem Neustart merkt sich Pro Schatten oder Steuern. Bei Steuern wartet er, bis Home Assistant gestartet ist und die Prüfungen stimmen. War Pro ausgestiegen und wartete auf den Schalter, beginnt er im Schatten. Das Diagramm der letzten Minuten beginnt neu.

## Sicherung

Unter Einstellungen, System speicherst du die Einstellungen von Pro und stellst sie wieder her. Dort siehst du auch, wann die letzte Sicherung erstellt wurde. Vor dem Zurücksetzen zeigt Pro, was sich ändert, und speichert zuerst eine Kopie deiner Einstellungen von diesem Moment. Was Pro steuern darf, ändert eine Sicherung nie.

## Ein Speicher mehr oder weniger

Starte Home Assistant neu. Prüfe danach unter Einstellungen, Batterien die Werte und bestätige, ob Pro den Speicher steuern darf. Einen Speicher entfernen oder selbst einen hinzufügen kannst du dort unter Mehr, **Batterien hinzufügen oder entfernen**.

## Entfernen

Stelle Pro zuerst auf **Schatten**. Lösche dann die Integration unter Einstellungen, Geräte & Dienste, und entferne Pro im Marketplace. Starte Home Assistant neu.

Weiter: [05 · Probleme lösen](05-troubleshooting.de.md)
