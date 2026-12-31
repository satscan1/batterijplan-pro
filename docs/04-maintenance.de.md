# 04 · Wartung und Aktualisieren

*[Zurück zur README](../README.de.md) · English: [04-maintenance.md](04-maintenance.md) · Nederlands: [04-maintenance.nl.md](04-maintenance.nl.md)*

## Was du ab und zu tust

- Schau ab und zu in den **Bericht**, auf die Karte, die zeigt, ob Pro seine Kernarbeit macht.
- Prüfe unter **Messwerte**, ob die Werte noch zu deinem Haus passen.

## Wartungsladung

Ab und zu ganz leer und danach ganz voll ist gut für deine Batterie: Die Zellen bleiben im Gleichgewicht und sie weiß besser, wie voll sie ist. Öffne die Einstellungen, wähle die Kachel **Batterien** und öffne dort **Mehr**. Bei **Wartungsladung** wählst du: aus (Standard) oder alle 1, 2, 3 oder 4 Wochen. Ist das in dieser Zeit nicht von selbst passiert, macht Pro eine Runde. Zuerst läuft die Batterie bis zum niedrigsten Ladestand leer, meist innerhalb von 12 Stunden. Der Strom geht zuerst in dein Haus und der Rest ins Netz, zu dem Zeitpunkt, der am meisten bringt. Darf Pro nicht einspeisen, geht der Strom nur in dein Haus und es dauert höchstens 24 Stunden. Danach lädt Pro sie zum günstigsten Zeitpunkt bis 100 %: mit der Sonne, aus dem Netz oder beidem. Die Mindestreserve und der höchste Ladestand gelten in dieser Zeit nicht. Mit Spitzenkappung bleibt immer genug Reserve für deine Spitzen. Können andere Batterien diese Reserve nicht halten, lädt Pro die Batterie nur voll. Klappt ganz leer nicht, zum Beispiel wegen viel Sonne, läuft sie so weit wie möglich leer. Hast du mehrere Batterien, machen sie die Runde nacheinander; die anderen arbeiten ganz normal weiter. Ist in der Batterie selbst eine niedrigere Obergrenze eingestellt, ändert Pro sie nicht. Das Briefing sagt, wann die Runde geplant ist und welcher Schritt läuft.

## Aktualisieren

Aktualisiere Pro über den Marketplace und starte danach Home Assistant neu.

## Wann muss ich neu starten?

- Nach dem **Installieren oder Aktualisieren** von Pro: starte Home Assistant neu.
- Siehst du **„Neue Version — zum Aktualisieren tippen“**: tippe darauf; die Seite lädt neu.
- Nach einer Änderung der **Einstellungen** ist kein Neustart nötig. Bei einer anderen Quelle oder Batterie lädt Pro sich selbst neu.

Nach einem Neustart merkt sich Pro Schatten oder Steuern. Bei Steuern wartet er, bis Home Assistant gestartet ist und die Prüfungen stimmen. Hatte Pro mit dem Steuern aufgehört und auf den Schalter gewartet, beginnt er im Schatten. Das Diagramm der letzten Minuten beginnt neu.

## Sicherung

In den Einstellungen unter der Kachel **System** speicherst du die Einstellungen von Pro und stellst sie wieder her. Dort siehst du auch, wann die letzte Sicherung erstellt wurde. Vor dem Zurücksetzen zeigt Pro, was sich ändert, und speichert zuerst eine Kopie deiner Einstellungen von diesem Moment. Was Pro steuern darf, ändert eine Sicherung nie.

## Ein Speicher mehr oder weniger

Starte Home Assistant neu. Öffne danach die Einstellungen, wähle die Kachel **Batterien**, prüfe die Werte und bestätige, ob Pro den Speicher steuern darf. Einen Speicher entfernen oder selbst einen hinzufügen kannst du dort auch: Öffne **Mehr** und wähle **Batterien hinzufügen oder entfernen**.

Hast du eine Batterie selbst hinzugefügt und erkennt Pro sie auch selbst? Dann hat diese Batterie die Schaltfläche **Von Pro erkennen lassen**. Dein niedrigster und höchster Ladestand bleiben. Danach fragt Pro, ob es die Batterie steuern darf.

## Entfernen

Stelle Pro zuerst auf **Schatten**. Lösche dann die Integration unter Einstellungen, Geräte & Dienste, und entferne Pro im Marketplace. Starte Home Assistant neu.

Weiter: [05 · Probleme lösen](05-troubleshooting.de.md)
