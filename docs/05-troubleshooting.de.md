# 05 · Probleme lösen

*[Zurück zur README](../README.de.md) · English: [05-troubleshooting.md](05-troubleshooting.md) · Nederlands: [05-troubleshooting.nl.md](05-troubleshooting.nl.md)*

## Steuern ist an, aber die Batterie tut nichts

- Du hast bei der Batterie noch nicht bestätigt: **Pro darf diese Batterie steuern**.
- Etwas anderes steuert die Batterie. Pro beginnt erst nach 10 Minuten ohne Befehl von etwas anderem (nach einer Übernahme beim Steuern: 30 Minuten).
- Der Plan hat gerade nichts zu tun. Das Briefing sagt, warum.

## Muss ich meine andere Regelung entfernen?

Nein. Schalte sie aus, sodass sie nichts mehr an die Batterie schreibt, warte 10 Minuten und beginne im **Schatten**.

## Was mache ich mit der Marstek-App, wenn Pro steuert?

Stelle die Marstek-App nicht auf manuell: Diese Einstellung steht über allem, auch über Pro, und dann tut der Speicher nichts mehr.

Du musst sonst nichts in der App ändern. Stellst du Pro auf **Steuern**, übernimmt Pro den Speicher und in der App ist kein Modus mehr angehakt: das ist normal. Schaltest du Steuern wieder aus, stellt Pro deinen alten Stand wieder her.

## Es gibt keinen Plan

Ohne Preise macht Pro bei einem dynamischen Vertrag keinen Plan. Briefing und Bericht sagen, warum und was du tun kannst. Prüfe den Preissensor unter Einstellungen, Sensoren.

## Der Solarsensor liefert nachts keinen Wert

Kein Problem: zwischen Sonnenuntergang und Sonnenaufgang zählt das als 0 W, ohne Meldung.

## Meldung, dass die Solarmessung nicht stimmt

Speist du mehr ein, als Sonne und Batterien zusammen erklären können, fehlt wahrscheinlich ein Wechselrichter in der Messung. Nach 10 Minuten lernt Pro den Hausverbrauch nicht mehr dazu, nach 30 Minuten bekommst du eine Meldung. Prüfe den Solarsensor.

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

Seit 1.0.9 starten die Karten nach einem Neustart oder Update von selbst; nur wenn die Meldung bleibt, gehe so vor. - **Steuern** in Rot: kein Fehler. Pro steuert die Batterien.
- **„Ohne Netzmessung bleiben die Batterien im Standby“**: der Sensor deines Stromzählers liefert keinen Wert. Repariere den Sensor oder wähle unter Einstellungen, Sensoren einen anderen.
- Eine Quelle mit **fehlt**: suche erneut oder wähle einen anderen Sensor.
- **EMS-Verbindung** in Rot: die Verbindung ist eingeschaltet, wegen Fehlern wird aber nichts geteilt. Prüfe die andere App oder schalte die Verbindung aus.
- Eine rote Karte von Home Assistant, dass ein Element nicht existiert, direkt nach Installation oder Aktualisierung: starte Home Assistant neu und lade den Browser neu (am Telefon: App schließen und wieder öffnen).

Orange **Steuern blockiert** bedeutet, dass etwas anderes die Batterie steuert oder Pro noch startet. Schalte die andere Steuerung aus. Ist Pro während des Steuerns ausgestiegen, beginnt er nach 30 ruhigen Minuten von selbst wieder, höchstens einmal am Tag; danach stellst du den Schalter selbst erneut auf Steuern.

## Ich sehe Fehlerkacheln statt der Karten

Dein Browser oder die App hat die Karten von Pro noch nicht geladen. Das passiert, wenn die Seite schon offen war, als du Pro hinzugefügt oder aktualisiert hast. Starte Home Assistant neu, falls noch nicht geschehen, lade die Seite neu (F5) oder schließe die App ganz und öffne sie wieder. Ab 1.0.2 öffnet sich das Dashboard immer: oben steht, was Pro noch fehlt, auch ohne die Karten.

## Wie findet Pro meine Speicher?

Pro schaut in Home Assistant selbst nach. Es geht die Geräte und Entitäten durch, die deine Integrationen bereits angelegt haben, und erkennt einen Speicher an der Integration, aus der er stammt. Für jede Integration, die Pro kennt, weiß es, welche Entität der Ladestand ist, welche die Leistung und welche den Speicher steuert. Marke und Modell stammen aus dem Geräteregister von Home Assistant.

Beim ersten Start siehst du die gefundenen Speicher und bestätigst sie. Ist deiner nicht dabei? Dann füge ihn selbst hinzu: Pro schaut in die Entitäten dieses Geräts und macht einen Vorschlag, den du bestätigst. Mit **Neues Gerät** (Bericht, Etwas melden) kommt das Gerät in einer nächsten Version standardmäßig in die Liste.

## Pro findet meinen Speicher, Zähler oder meine Solaranlage nicht

Pro sucht die Speicher beim Start. Starte Home Assistant zuerst neu.

- **Zähler und Solar:** Einstellungen, Standard, Sensoren. Pro zeigt dort eine Liste mit den passendsten Sensoren oben. Ist deiner nicht dabei? Tippe einen Teil des Namens, dann sucht Pro in all deinen Sensoren. Auch der erste Start hat unter jeder Liste ein Suchfeld: es durchsucht alle Leistungssensoren (W/kW), auch einen ohne Wort wie Solar im Namen, ohne Begrenzung der Anzahl.
- **Speicher:** Pro erkennt einen Marstek automatisch auf drei Wegen: über Modbus TCP/IP (ab V3, ohne zusätzliche Hardware), über ein ESP32-Board (ESPHome, RS485) oder über MQTT, auch wenn du die Sensoren umbenannt hast. Bei Modbus TCP/IP müssen die Steuer-Entitäten in der Integration eingeschaltet sein; Pro nennt die noch ausgeschalteten. Wird sonst nichts gefunden, nimmt Pro jeden Speicher, der Ladestand und Batterieleistung meldet, nur zum Auslesen. Bei einer anderen Anbindung fügst du ihn selbst hinzu über Einstellungen, Standard, Batterieprofile, **Gerät unbekannten Modells hinzufügen**.
- **Melden:** Melde es danach über Bericht, Etwas melden, **Neues Gerät**. Deine Meldung landet auf GitHub mit allen Entitäten des Geräts, anonym: keine Namen und keine IDs. So klappt es in einer nächsten Version von selbst.

## Die Meldung „Batterie folgt Pro nicht“

Pro sendet sie, wenn eine Batterie, die Pro steuert, 5 Minuten lang mehr als 150 W anders lädt oder entlädt, als Pro verlangt, auch wenn Pro Ruhe verlangt. Eine Batterie, die in der richtigen Richtung weniger liefert als verlangt, zählt nicht (sie ist voll, leer oder an einer Grenze). Meist steuert etwas anderes die Batterie: ein CT der Batterie selbst, die App des Herstellers (nicht auf manuell stellen) oder eine andere Regelung. Schalte das aus; Pro meldet, wenn die Batterie wieder folgt. Der Bericht zeigt den Zeitpunkt unter Aktionen. Du kannst diese Meldung unter Einstellungen, Basis, Benachrichtigungen ausschalten.

## Mein Tagesergebnis ist negativ an einem Tag, an dem Pro viel geladen hat

Das kann sein. An einem Tag, an dem Pro vor allem für später lädt, zählt die zusätzliche Ladung im Speicher mit, aber zum niedrigsten Einkaufspreis des Plans. Laden kostet mehr, und beim Laden geht etwas verloren. Der Vorteil kommt an dem Tag, an dem diese Ladung die teuren Viertelstunden abdeckt.

Die Meldung „Ersparnis unter Null am Zähler“ zählt den Wert der gespeicherten Ladung mit: Ein Tag, an dem Pro Ladung im Speicher hielt, sieht nicht teurer aus als Null am Zähler. Sie kommt, wenn die letzten zwei Tage zusammen mehr als 0,25 Euro teurer waren.

In Version 1.0.0 steckte außerdem ein Rechenfehler: Pro begann jeden Tag neu bei der echten Ladung des Speichers. Ein Unterschied zwischen dem Ende des einen Tages und dem Beginn des nächsten zählte dadurch nirgends mit. Das ist in 1.0.1 behoben: Die Rechnung läuft von Tag zu Tag durch, und nach dem Update werden alle Tage einmalig neu berechnet.

## Melden

Kommst du nicht weiter? [Melde es](https://github.com/satscan1/batterijplan-pro/issues), oder nutze die Schaltfläche **Bericht** in Pro. Der Bericht enthält Sensornamen: lies ihn, bevor du ihn teilst.

Fragen oder mitreden? Komm auf den [SatScan-Discord](https://discord.gg/eASY4eu7rF).

Weiter: [06 · Verträge](06-contracts.de.md)
