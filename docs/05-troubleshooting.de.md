# 05 · Probleme lösen

*[Zurück zur README](../README.de.md) · English: [05-troubleshooting.md](05-troubleshooting.md) · Nederlands: [05-troubleshooting.nl.md](05-troubleshooting.nl.md)*

## Steuern ist an, aber die Batterie tut nichts

- Du hast bei der Batterie noch nicht bestätigt: **Pro darf diese Batterie steuern**.
- Etwas anderes steuert die Batterie. Pro beginnt erst nach 10 Minuten ohne Befehl von etwas anderem (nach einer Übernahme beim Steuern: 30 Minuten).
- Der Plan hat gerade nichts zu tun. Das Briefing sagt, warum.

## Muss ich meine andere Regelung entfernen?

Nein. Schalte sie aus, sodass sie nichts mehr an die Batterie schreibt, warte 10 Minuten und beginne im **Schatten**.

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

- **Steuern** in Rot: kein Fehler. Pro steuert die Batterien.
- **„Ohne Netzmessung bleiben die Batterien im Standby“**: der Sensor deines Stromzählers liefert keinen Wert. Repariere den Sensor oder wähle unter Einstellungen, Sensoren einen anderen.
- Eine Quelle mit **fehlt**: suche erneut oder wähle einen anderen Sensor.
- **EMS-Verbindung** in Rot: die Verbindung ist eingeschaltet, wegen Fehlern wird aber nichts geteilt. Prüfe die andere App oder schalte die Verbindung aus.
- Eine rote Karte von Home Assistant, dass ein Element nicht existiert, direkt nach Installation oder Aktualisierung: starte Home Assistant neu und lade den Browser neu (am Telefon: App schließen und wieder öffnen).

Orange **Steuern blockiert** bedeutet, dass etwas anderes die Batterie steuert oder Pro noch startet. Schalte die andere Steuerung aus. Ist Pro während des Steuerns ausgestiegen, beginnt er nach 30 ruhigen Minuten von selbst wieder, höchstens einmal am Tag; danach stellst du den Schalter selbst erneut auf Steuern.

## Ich sehe Fehlerkacheln statt der Karten

Dein Browser oder die App hat die Karten von Pro noch nicht geladen. Das passiert, wenn die Seite schon offen war, als du Pro hinzugefügt oder aktualisiert hast. Starte Home Assistant neu, falls noch nicht geschehen, lade die Seite neu (F5) oder schließe die App ganz und öffne sie wieder. Ab 1.0.2 öffnet sich das Dashboard immer: oben steht, was Pro noch fehlt, auch ohne die Karten.

## Pro findet meinen Speicher, Zähler oder meine Solaranlage nicht

Pro sucht die Speicher beim Start. Starte Home Assistant zuerst neu.

- **Zähler und Solar:** Einstellungen, Standard, Sensoren. Pro zeigt dort eine Liste mit den passendsten Sensoren oben. Ist deiner nicht dabei? Tippe einen Teil des Namens, dann sucht Pro in all deinen Sensoren.
- **Speicher:** Pro erkennt einen Marstek automatisch auf drei Wegen: über Modbus TCP/IP (ab V3, ohne zusätzliche Hardware), über ein ESP32-Board (ESPHome, RS485) oder über MQTT, auch wenn du die Sensoren umbenannt hast. Bei Modbus TCP/IP müssen die Steuer-Entitäten in der Integration eingeschaltet sein; Pro nennt die noch ausgeschalteten. Wird sonst nichts gefunden, nimmt Pro jeden Speicher, der Ladestand und Batterieleistung meldet, nur zum Auslesen. Bei einer anderen Anbindung fügst du ihn selbst hinzu über Einstellungen, Standard, Batterieprofile, **Gerät unbekannten Modells hinzufügen**.
- **Melden:** Melde es danach über Bericht, Etwas melden, **Neues Gerät**. Deine Meldung landet auf GitHub, mit deiner Anbindung und den Namen deiner Sensoren. So klappt es in einer nächsten Version von selbst.

## Mein Tagesergebnis ist negativ an einem Tag, an dem Pro viel geladen hat

Das kann sein. An einem Tag, an dem Pro vor allem für später lädt, zählt die zusätzliche Ladung im Speicher mit, aber zum niedrigsten Einkaufspreis des Plans. Laden kostet mehr, und beim Laden geht etwas verloren. Der Vorteil kommt an dem Tag, an dem diese Ladung die teuren Viertelstunden abdeckt.

In Version 1.0.0 steckte außerdem ein Rechenfehler: Pro begann jeden Tag neu bei der echten Ladung des Speichers. Ein Unterschied zwischen dem Ende des einen Tages und dem Beginn des nächsten zählte dadurch nirgends mit. Das ist in 1.0.1 behoben: Die Rechnung läuft von Tag zu Tag durch, und nach dem Update werden alle Tage einmalig neu berechnet.

## Fragen und Antworten

### Brauche ich eine smarte Wallbox oder einen Wechselrichter mit Modbus?

Nein. Für das Auto reicht ein kWh-Zähler an der Wallbox. Wähle ihn unter Einstellungen, Standard, Sensoren als Sensor der Wallbox. Pro erkennt dann selbst, dass das Auto lädt, sobald die Leistung über der Schwelle liegt. Ob das Auto angesteckt ist, muss Pro nicht wissen. Pro steuert die Wallbox nicht, sorgt aber dafür, dass deine Hausbatterie nicht ins Auto fließt (Experte, **Auto lädt**). Für die Solaranlage reicht ein kWh-Zähler hinter dem Wechselrichter.

### Arbeitet Pro für sich allein, oder brauche ich noch eine andere Regelung?

Pro arbeitet ganz für sich allein. Es hat einen eigenen Planer und eine eigene Steuerung. Eine andere Regelung ist nicht nötig und darf auch nicht gleichzeitig steuern (siehe *Muss ich meine andere Regelung entfernen?*).

### Muss ich bei einem Marstek die RS485-Steuerung selbst einschalten?

Nein. Im **Schatten** schreibt Pro nichts an deine Batterie. Stellst du Pro auf **Steuern**, schaltet Pro die RS485-Steuerung selbst ein. Vor dem ersten Befehl merkt sich Pro, wie deine Batterie eingestellt war. Hörst du mit dem Steuern auf, stellt Pro das wieder her. Danach bedienst du die Batterie wie gewohnt mit der App des Herstellers.

### Wie lade ich die Batterie einmal von Hand?

Stelle Pro auf **Schatten**. Pro steuert dann nicht mehr und stellt die Batterie zurück, wie sie war. Lade danach mit der eigenen Bedienung deiner Batterie in Home Assistant oder mit der App des Herstellers. Ist die Batterie voll genug, stelle Pro wieder auf **Steuern**. Lass Pro nicht auf Steuern, während du selbst lädst: Dann arbeiten beide gegeneinander.

### Kann Pro schon lernen, bevor meine Batterie da ist?

Noch nicht. Pro berechnet deinen Verbrauch aus Zähler, Solaranlage und Batterie. Ohne Batterie lernt Pro noch nichts, und der Bildschirm meldet *Keine Batterie gefunden*. Sobald deine Batterie in Home Assistant ist, findet Pro sie selbst und fängt an zu lernen.

## Melden

Kommst du nicht weiter? [Melde es](https://github.com/satscan1/batterijplan-pro/issues), oder nutze die Schaltfläche **Bericht** in Pro. Der Bericht enthält Sensornamen: lies ihn, bevor du ihn teilst.

Fragen oder mitreden? Komm auf den [SatScan-Discord](https://discord.gg/eASY4eu7rF).

Weiter: [06 · Verträge](06-contracts.de.md)
