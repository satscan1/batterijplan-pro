# 05 · Probleme lösen

*[Zurück zur README](../README.de.md) · English: [05-troubleshooting.md](05-troubleshooting.md) · Nederlands: [05-troubleshooting.nl.md](05-troubleshooting.nl.md)*

## Steuern ist an, aber die Batterie tut nichts

- Pro hat die Batterie selbst gefunden und du hast bei „Darf Pro sie steuern?“ noch nicht auf **Ja** gedrückt (in den Einstellungen unter der Kachel **Batterien**).
- Etwas anderes steuert die Batterie. Pro beginnt erst nach 10 Minuten ohne Befehl von etwas anderem (nach einer Übernahme beim Steuern: 30 Minuten).
- Der Plan hat gerade nichts zu tun. Das Briefing sagt, warum.

## Ich habe selbst eine Leistung eingestellt und jetzt steuert Pro nicht mehr. Was nun?

Pro hat aufgehört zu steuern und lässt stehen, was du eingestellt hast. Nach 10 Minuten ohne anderen Befehl fragt Pro auf deinem Telefon und in der Übersicht, ob es wieder steuern darf.

- **Ja, übernehmen**: Pro steuert sofort wieder, auch wenn die Batterie noch auf erzwungenem Laden oder Entladen steht.
- **Nein, so lassen**: Pro bleibt weg, bis du **Steuern** selbst aus- und wieder einschaltest.
- Keine Antwort: Die Frage bleibt stehen. Ist die Batterie in Ruhe, beginnt Pro nach 30 Minuten von selbst wieder, höchstens einmal am Tag.

Die Schaltflächen in der Übersicht sind für einen Administrator von Home Assistant. Steuern aus- und wieder einschalten bewirkt dasselbe wie Ja.

## Pro steuert keine Batterie

Ist Steuern an und steuert Pro keine Batterie, wird der Schalter in der Knopfleiste orange und zeigt „keine Batterie gesteuert“ (oder „steuert 1 von 2“, wenn nur ein Teil gesteuert wird). Tippe auf diesen Text, dann öffnen sich die Einstellungen bei der Kachel Batterien. Der Bericht zeigt dasselbe oben in der Zusammenfassung, mit dem Grund je Batterie, und nach 10 Minuten schickt Pro eine Meldung auf dein Telefon (eigener Schalter: öffne die Einstellungen, wähle die Kachel **Benachrichtigungen** und öffne dort **Mehr**). Die Gründe:

- **Die Steuer-Entitäten sind in der Integration ausgeschaltet.** Bei einer Marstek Venus über Modbus schaltet die Integration vier Steuer-Entitäten standardmäßig aus: RS485 Control Mode, Force Mode, Set Charge Power und Set Discharge Power. Schalte sie ein: Einstellungen, Geräte & Dienste, Entitäten, die Entität wählen und **Aktiviert** einschalten. Tu das bei allen vieren und lade Pro danach neu (Einstellungen, Geräte & Dienste, Batterijplan Pro, drei Punkte, Neu laden).
- **Die Steuer-Entitäten fehlen.** Pro findet nicht alle Entitäten, die es zum Steuern dieser Batterie braucht. Prüfe die Integration der Batterie.
- **Du hast noch nicht bestätigt, dass Pro sie steuern darf.** Eine Batterie, die Pro selbst fand, bleibt auf Schatten, bis du sie bestätigst (in den Einstellungen unter der Kachel **Batterien**).
- **Der Steuerschalter dieser Batterie ist aus.** Jede Batterie hat einen eigenen Schalter; schalte ihn in den Einstellungen unter der Kachel **Batterien** ein.
- **Die Richtung stimmt nicht oder ist nicht sicher.** Pro steuert eine Batterie nicht, wenn Plus und Minus vertauscht sein können. Öffne die Einstellungen und wähle die Kachel **Batterien**: Dort korrigierst du es.
- **Eine andere Batterie verwendet dieselbe Steuerung.** Pro steuert dann eine davon. Arbeiten sie zusammen an einem Regler, füge sie als eine Batterie hinzu.
- **Nur lesen, oder von deinem Anbieter gesteuert.** Pro kann diese Batterie nur lesen, oder dein Anbieter steuert sie; Pro steuert sie nicht.
- **Etwas anderes steuert die Batterie.** In der Übersicht steht, was du tun kannst.
- **Pro hat keine Batterie oder keinen Netzzähler gefunden.** Schau in den Einstellungen unter den Kacheln **Batterien** und **Zähler und Solar**.

## Pro sagt Steuern an, aber unter der Kachel Batterien steht nur „mitgerechnet“

Steht der Schalter auf Steuern, zeigt die Kachel **Batterien** in den Einstellungen bei einer Batterie aber nur, dass Pro sie mitrechnet, und nicht, dass sie gesteuert wird? Dann findet Pro die Steuer-Entitäten dieser Batterie nicht. Bei einer Marstek Venus über Modbus gibt es die vier Steuer-Entitäten (RS485 Control Mode, Force Mode, Set Charge Power und Set Discharge Power) zwar, sie sind aber standardmäßig ausgeschaltet und Home Assistant blendet sie aus. So schaltest du sie ein:

In den Einstellungen unter der Kachel **Batterien** steht dann bei dieser Batterie „Benötigte Entitäten sind in der Integration deaktiviert“. Ein Administrator drückt auf **Aktivieren** (auch bei Meine Installation prüfen, über den Kacheln der Einstellungen). Pro aktiviert nur, was er braucht und was die Integration selbst ausgeschaltet hatte (die Steuer-Entitäten und die Zelltemperaturen), Home Assistant lädt die Integration neu und danach Pro (etwa 45 Sekunden). Drücke danach bei „Darf Pro sie steuern?“ auf **Ja**.

Die Zelltemperatur („kein Sensor“) löst derselbe Knopf: bei einer Marstek Venus über Modbus sind **Max. Celtemperatuur** und **Min. Celtemperatuur** standardmäßig aus.

Hast du eine Entität selbst deaktiviert? Dann lässt Pro sie aus. Aktiviere sie unter Einstellungen > Geräte & Dienste > die Integration > deine Batterie (Zahnrad der Entität > **Aktiviert** > **Aktualisieren**) und lade Pro neu.

## Muss ich meine andere Regelung entfernen?

Nein. Schalte sie aus, sodass sie nichts mehr an die Batterie schreibt, warte 10 Minuten und beginne im **Schatten**.

## Was mache ich mit der Marstek-App, wenn Pro steuert?

Stelle die Marstek-App nicht auf manuell: Diese Einstellung steht über allem, auch über Pro, und dann tut der Speicher nichts mehr.

Du musst sonst nichts in der App ändern. Stellst du Pro auf **Steuern**, übernimmt Pro den Speicher und in der App ist kein Modus mehr angehakt: das ist normal. Schaltest du Steuern wieder aus, stellt Pro deinen alten Stand wieder her.

## Es gibt keinen Plan

Ohne Preise macht Pro bei einem dynamischen Vertrag keinen Plan. Briefing und Bericht sagen, warum und was du tun kannst. Prüfe die Preisquelle: Öffne die Einstellungen, wähle die Kachel **Vertrag und Preise** und öffne dort **Macht Pro selbst**. Schau bei **Preisquelle**.

## Der Solarsensor liefert nachts keinen Wert

Kein Problem: zwischen Sonnenuntergang und Sonnenaufgang zählt das als 0 W, ohne Meldung.

## Meldung, dass die Solarmessung nicht stimmt

Speist du mehr ein, als Sonne und Batterien zusammen erklären können, fehlt wahrscheinlich ein Wechselrichter in der Messung. Nach 10 Minuten lernt Pro den Hausverbrauch nicht mehr dazu, nach 30 Minuten bekommst du eine Meldung. Prüfe den Solarsensor.

## Warum entlädt die Batterie nicht?

Das ist oft Absicht. Die häufigsten Gründe:

- Pro steht auf **Schatten**: er steuert nichts.
- Der Plan **hält die Ladung** für einen teureren Zeitpunkt.
- Der **Preisunterschied ist zu klein**: beim Laden und Entladen geht ein Teil verloren, und darüber hinaus müssen mindestens 2 Cent je kWh bleiben, plus der Betrag für Verschleiß, wenn du ihn einrechnen lässt. Pro rechnet das selbst aus; möchtest du es sehen, öffne die Einstellungen, wähle die Kachel **Steuern und Regeln**, öffne dort **Macht Pro selbst** und schau bei **Preisunterschied zum Entladen**.
- Es gibt **Solarüberschuss**: dann plant Pro kein Entladen.
- Das **Auto lädt**: die Batterie entlädt dann nicht in das Auto. Hast du in den Einstellungen unter der Kachel **E-Auto und Großverbraucher** einen Ein/Aus-Sensor oder Schalter gewählt, prüfe, ob er nur an ist, wenn das Auto wirklich lädt. Bleibt er immer an, entlädt die Batterie nicht: wähle dort Leistung, mit dem Leistungssensor deiner Ladestation.
- Die Batterie ist auf dem **niedrigsten Ladestand**, oder der Rest ist deine **Reserve** (in den Einstellungen unter der Kachel **Batterien**).
- **Einspeisen aus der Batterie** ist aus (in den Einstellungen unter der Kachel **Steuern und Regeln**), oder **Entladen nach Plan** ist aus (öffne dort **Mehr**). Bei einer neuen Installation ist die Einspeisung aus.
- Einspeisen würde Geld kosten (negativer Einspeisepreis).
- Eine Messung fehlt: ohne Netzmessung oder Ladestand tut Pro nichts mit der Batterie.

Das Briefing in der Hauptansicht und der Bericht zeigen, was Pro tut.

## Warum lädt Pro nicht aus dem Netz?

Laden aus dem Netz lohnt nur, wenn Speichern und späteres Nutzen günstiger ist als der Einkauf zu diesem späteren Zeitpunkt. Es spielt vor allem bei einem dynamischen Vertrag eine Rolle. Prüfe auch, ob **Laden aus dem Netz** eingeschaltet ist (in den Einstellungen unter der Kachel **Steuern und Regeln**).

## Meine Batterie wird im Winter nie voll

Öffne die Einstellungen, wähle die Kachel **Batterien**, öffne dort **Mehr** und schalte die **Wartungsladung** ein. Du wählst alle 1, 2, 3 oder 4 Wochen; standardmäßig ist sie aus. War die Batterie in dieser Zeit nicht von selbst ganz leer und danach ganz voll, macht Pro eine Runde: zuerst leer (für dein Haus, und der Rest ins Netz), dann weiter bis 100 %. Das passiert auch, wenn dein höchster Ladestand niedriger eingestellt ist. Pro wählt dafür den günstigsten Zeitpunkt: mit der Sonne, aus dem Netz oder beidem.

Meldet Battery Capacity Pro, dass die SOC-Anzeige danebenliegt? Lass die Batterie dann zuerst einmal bis zum niedrigsten Ladestand leer laufen und danach ganz voll werden.

## Ich sehe eine rote Meldung

- **Steuern** in Rot: kein Fehler. Pro steuert die Batterien.
- **„Ohne Netzmessung bleiben die Batterien im Standby“**: der Sensor deines Stromzählers liefert keinen Wert. Repariere den Sensor oder wähle in den Einstellungen unter der Kachel **Zähler und Solar** einen anderen.
- Eine Quelle mit **fehlt**: suche erneut oder wähle einen anderen Sensor.
- **EMS-Verbindung** in Rot: die Verbindung ist eingeschaltet, wegen Fehlern wird aber nichts geteilt. Prüfe die andere App oder schalte die Verbindung aus.
- Eine rote Karte von Home Assistant, dass ein Element nicht existiert, direkt nach Installation oder Aktualisierung: starte Home Assistant neu und lade den Browser neu (am Telefon: App schließen und wieder öffnen).

Orange **Steuern blockiert** bedeutet, dass etwas anderes die Batterie steuert oder Pro noch startet. Schalte die andere Steuerung aus. Hat Pro deshalb mit dem Steuern aufgehört, beginnt er nach 30 ruhigen Minuten von selbst wieder, höchstens einmal am Tag; danach stellst du den Schalter selbst erneut auf Steuern.

**Sessy und dein Anbieter.** Steuert dein Energieanbieter deine Sessy eine Zeit lang, dann wartet Pro mit dieser Batterie. Eine Minute nachdem der Anbieter fertig ist, macht Pro von selbst weiter. Deine anderen Batterien arbeiten normal weiter. Du musst nichts einstellen. Gibt deine Sessy das nicht weiter, zum Beispiel wegen älterer Firmware? Dann hält Pro an und macht nach 30 ruhigen Minuten weiter, höchstens einmal am Tag.

## Ich sehe Fehlerkacheln statt der Karten

Seit 1.0.9 starten die Karten nach einem Neustart oder Update von selbst; nur wenn die Meldung bleibt, gehe so vor. Dein Browser oder die App hat die Karten von Pro noch nicht geladen. Das passiert, wenn die Seite schon offen war, als du Pro hinzugefügt oder aktualisiert hast. Starte Home Assistant neu, falls noch nicht geschehen, lade die Seite neu (F5) oder schließe die App ganz und öffne sie wieder. Ab 1.0.2 öffnet sich das Dashboard immer: oben steht, was Pro noch fehlt, auch ohne die Karten.

## Wie findet Pro meine Speicher?

Pro schaut in Home Assistant selbst nach. Es geht die Geräte und Entitäten durch, die deine Integrationen bereits angelegt haben, und erkennt einen Speicher an der Integration, aus der er stammt. Für jede Integration, die Pro kennt, weiß es, welche Entität der Ladestand ist, welche die Leistung und welche den Speicher steuert. Marke und Modell stammen aus dem Geräteregister von Home Assistant.

Beim ersten Start siehst du die gefundenen Speicher und bestätigst sie. Ist deiner nicht dabei? Dann füge ihn selbst hinzu: Pro schaut in die Entitäten dieses Geräts und macht einen Vorschlag, den du bestätigst. Mit **Neues Gerät** (Bericht, Etwas melden) kommt das Gerät in einer nächsten Version standardmäßig in die Liste.

## Mein Marstek ist über die API von Marstek verbunden

Diese Verbindung ist nicht stabil: Die Batterie kann einen Ladebefehl nach kurzer Zeit fallen lassen. Deshalb raten wir vom Steuern über die API ab. Pro steuert sie, wenn du das bestätigst. So steigst du auf Modbus TCP um:

1. Verbinde die Batterie mit deinem Netzwerk. Eine v3 bekommt ein Netzwerkkabel. Eine v1 oder v2 bekommt ein Kästchen, das RS485 auf dein Netzwerk umsetzt.
2. Füge in Home Assistant die Modbus-Integration für deine Batterie hinzu.
3. Schalte die vier Steuer-Entitäten ein: RS485 Control Mode, Force Mode, Set Charge Power und Set Discharge Power (Einstellungen, Geräte & Dienste, Entitäten, **Aktiviert**).
4. Starte Home Assistant neu und bestätige in Pro, dass es die Batterie steuern darf.
5. Entferne die alte Batterie aus Pro. Fragt Pro, ob es dieselbe Batterie ist, antworte mit **Ja**. Kommt die Frage nicht, öffne die Einstellungen, wähle die Kachel **Batterien**, öffne **Mehr** und wähle **Batterien hinzufügen oder entfernen**.
6. Schalte die alte API-Integration aus.

## Pro findet meinen Speicher, Zähler oder meine Solaranlage nicht

Pro sucht die Speicher beim Start. Starte Home Assistant zuerst neu.

- **Zähler und Solar:** Öffne die Einstellungen und wähle die Kachel **Zähler und Solar**. Pro zeigt höchstens zehn Sensoren, die gut passen, mit einem Vorschlag oben, wenn Pro sicher genug ist. Ist der richtige nicht dabei? Tippe auf **In allen Sensoren suchen** und gib einen Teil des Namens ein. Dann sucht Pro auch unter Sensoren ohne Wort wie Solar im Namen. Der erste Start funktioniert genauso.
- **Speicher:** Pro erkennt einen Marstek automatisch auf drei Wegen: über Modbus TCP/IP (ab V3, ohne zusätzliche Hardware), über ein ESP32-Board (RS485) oder über MQTT, auch wenn du die Sensoren umbenannt hast. Bei Modbus TCP/IP müssen die Steuer-Entitäten in der Integration eingeschaltet sein; Pro nennt die noch ausgeschalteten. Wird sonst nichts gefunden, nimmt Pro jeden Speicher, der Ladestand und Batterieleistung meldet, nur zum Auslesen. Bei einer anderen Anbindung fügst du ihn selbst hinzu: Öffne die Einstellungen, wähle die Kachel **Batterien**, öffne dort **Mehr** und wähle **Batterien hinzufügen oder entfernen**. Dort kannst du auch ein Gerät unbekannten Modells hinzufügen.
- **Melden:** Melde es danach über Bericht, Etwas melden, **Neues Gerät**. Deine Meldung landet auf GitHub mit allen Entitäten des Geräts, anonym: keine Namen und keine IDs. So klappt es in einer nächsten Version von selbst.

## Die Meldung „Batterie folgt Pro nicht“

Pro sendet sie, wenn eine Batterie 5 Minuten lang etwas anderes tut, als Pro verlangt: die falsche Richtung, Leistung, obwohl Pro Ruhe verlangt, viel mehr als verlangt, oder Stillstand, obwohl sie arbeiten kann. Pro hat es dann schon dreimal erneut versucht. Ist eine Batterie voll, leer oder zu kalt, bekommst du diese Meldung nicht. Meist steuert etwas anderes die Batterie: ein CT der Batterie selbst, die App des Herstellers (nicht auf manuell stellen) oder eine andere Regelung. Schalte das aus; Pro meldet, wenn die Batterie wieder folgt. Der Bericht zeigt den Zeitpunkt unter Aktionen. Möchtest du diese Meldung ausschalten, öffne die Einstellungen, wähle die Kachel **Benachrichtigungen** und öffne dort **Mehr**.

## Was macht Pro bei einem Stromausfall?

Fällt der Netzzähler aus und meldet deine Batterie, dass sie getrennt vom Netz läuft, sendet Pro nichts, damit die Batterie ihren Notstrom selbst regelt. Du bekommst dann die Meldung, dass die Batterien mit Notstrom laufen. Nicht jede Batterie gibt das an Pro weiter. Dann bekommst du die Meldung, dass der Netzzähler fehlt.

## Mein Tagesergebnis ist negativ an einem Tag, an dem Pro viel geladen hat

Das kann sein. An einem Tag, an dem Pro vor allem für später lädt, zählt die zusätzliche Ladung im Speicher mit, aber zum niedrigsten Einkaufspreis des Plans. Laden kostet mehr, und beim Laden geht etwas verloren. Der Vorteil kommt an dem Tag, an dem diese Ladung die teuren Viertelstunden abdeckt.

Die Meldung „Ersparnis unter Null am Zähler“ zählt den Wert der gespeicherten Ladung mit: Ein Tag, an dem Pro Ladung im Speicher hielt, sieht nicht teurer aus als Null am Zähler. Sie kommt, wenn die letzten zwei Tage zusammen mehr als 0,10 Euro teurer waren.

In Version 1.0.0 steckte außerdem ein Rechenfehler: Pro begann jeden Tag neu bei der echten Ladung des Speichers. Ein Unterschied zwischen dem Ende des einen Tages und dem Beginn des nächsten zählte dadurch nirgends mit. Das ist in 1.0.1 behoben: Die Rechnung läuft von Tag zu Tag durch, und nach dem Update werden alle Tage einmalig neu berechnet.

## Warum reagiert meine Batterie erst nach 10 Sekunden?

Steht bei deiner Batterie eine Reaktionszeit von ungefähr 10 Sekunden, liegt das meistens nicht an deinem P1-Zähler. Die Zahl sagt, wie lange es dauert, bis Pro sieht, dass die Batterie einen neuen Auftrag ausführt. Pro wartet darauf, bevor es erneut nachregelt, sonst beginnt die Regelung zu schwingen.

Oft kommt es von der Integration deiner Batterie: Sie liest die Leistung nur alle paar Sekunden aus. Bei Marstek Venus Modbus ist das standardmäßig alle 10 Sekunden, um dein Netzwerk nicht zu stark zu belasten. Zum Steuern darf es schneller sein:

1. Gehe in Home Assistant zu **Einstellungen > Geräte & Dienste > Marstek Venus Modbus** und wähle **Konfigurieren**.
2. Wähle **Polling-Intervalle**.
3. Stelle **High-Priorität Intervall** von 10 auf 5 Sekunden.

Weniger als 5 bringt kaum etwas, denn schneller regelt Pro diese Batterie nicht nach. In Pro musst du nichts ändern: Pro misst die Reaktionszeit selbst neu. Die Zahl sinkt erst nach einigen neuen Messungen, also nicht sofort. Bekommst du danach Meldungen, dass die Verbindung abbricht, stelle den Wert wieder auf 10.

## Die Saldierung in den Niederlanden ist beendet. Was bekomme ich noch zurück, und was macht Pro damit?

Bis einschließlich 31. Dezember 2026 bekamst du mit der Saldierung für deinen eingespeisten Strom ungefähr so viel zurück, wie du bezahlt hast, bis zu deinem eigenen Verbrauch. Ab dem 1. Januar 2027 bekommst du die Energiesteuer nicht mehr zurück. Den Strom selbst zu verbrauchen bringt dadurch fast immer mehr als einzuspeisen.

**Beispiel: Zonneplan, dynamischer Vertrag.** Du bekommst den reinen Marktpreis, ohne MwSt. und Energiesteuer. Zwischen Sonnenaufgang und Sonnenuntergang kommen 1,65 Cent dazu, und 10 Prozent auf die Summe. Das gilt auch, wenn es bewölkt ist.

| Du zahlst pro kWh | Du bekommst tagsüber | Du bekommst im Dunkeln |
|---|---|---|
| 16,7 ct | 5,5 ct | 3,3 ct |
| 25,0 ct | 13,0 ct | 10,2 ct |
| 28,7 ct | 16,4 ct | 13,3 ct |
| 57,7 ct | 42,8 ct | 37,2 ct |

Die zusätzliche Vergütung tagsüber gilt bis 7.500 kWh pro Jahr und nur, wenn der Marktpreis plus 1,65 Cent über null liegt. Bei einem anderen Lieferanten gelten andere Beträge. Pro rechnet mit dem Vertrag, den du eingetragen hast.

### Was macht Pro?

In diesen Beispielen gehen beim Laden und Entladen zusammen 20 Prozent verloren. Pro rechnet mit dem Wirkungsgrad deiner eigenen Batterie. Außerdem muss eine kWh aus der Batterie mindestens 2 Cent Vorteil bringen.

**1. Die Sonne scheint und du hast Strom übrig: Pro speichert ihn.**
Einspeisen bringt 5,5 Cent pro kWh. Speicherst du diese kWh, bleiben nach dem Verlust 0,8 kWh für den Abend. Bei einem Abendpreis von 28,7 Cent spart das 23 Cent. Erst wenn die Batterie voll ist, geht der Rest ins Netz.

**2. Ein gewöhnlicher Abend: Pro nutzt die Batterie für dein Haus.**
Selbst verbrauchen spart 28,7 Cent pro kWh, einspeisen bringt 13,3 Cent. Pro speist deshalb nicht aus der Batterie ein und hebt den Rest für später auf. Mit der Saldierung konnte sich der Verkauf an so einem Abend noch lohnen.

**3. Eine Nacht ohne Aussicht auf Sonne: Pro lädt günstig für deinen eigenen Verbrauch nach.**
Du lädst für 16,7 Cent. Mit dem Verlust kostet eine kWh aus der Batterie 20,9 Cent, mit den 2 Cent dazu 22,9 Cent. Kostet der Strom tagsüber oder abends 28,7 Cent, lohnt es sich. Kostet der Nachtstrom 25 Cent, bist du allein mit dem Verlust schon bei 31,3 Cent, und Pro lädt nicht nach.

**4. Ein außergewöhnlich teurer Abend: Pro speist manchmal doch ein.**
Strom kostet 57,7 Cent und Einspeisen bringt im Dunkeln 37,2 Cent. Zuerst bekommt dein Haus Strom aus der Batterie. Ist mehr da, als dein Haus in diesen teuren Stunden braucht, vergleicht Pro: Verkaufen bringt 37,2 Cent, Aufheben für die Zeit nach der Spitze spart 32,7 Cent. Verkaufen ist dann besser.

### Muss ich etwas einstellen?

Bei Zonneplan nicht: Hast du Zonneplan als Lieferanten gewählt, rechnet Pro ab dem 1. Januar von selbst mit den neuen Regeln. Bei einem anderen Lieferanten prüfst du unter **Einstellungen > Vertrag und Preise**, ob der Einspeisepreis zu deinem Vertrag passt. Hast du eine Meldung bekommen, dass sich dein Lieferantenprofil ändert, tippe dort unter **Stimmt etwas nicht?** auf **Erneut anwenden**. Achtung: Das setzt auch die Werte zurück, die du selbst geändert hast.

## Melden

Kommst du nicht weiter? Melde es aus Pro selbst: **Bericht**, **Etwas melden**. Dann schickt Pro die Angaben mit, mit denen ein Problem schnell zu finden ist.

<p align="center"><img src="screenshots/de/22-iets-melden.webp" width="50%" alt="Etwas melden"></p>

1. Wähle **Fehler** und trage ein, was schiefging.
2. Wähle wann: **Jetzt** oder **Datum und Uhrzeit**. Pro behält die Messwerte eine halbe Stunde und seine Aktionen einen Tag, melde es also so bald wie möglich.
3. Lass das Häkchen **Angaben für den Entwickler mitschicken** an. Unter **Alles lesen, was mitgeht** steht vorher genau, was das ist.
4. Tippe auf **Auf GitHub öffnen**. Passt die Liste nicht in den Link, legt Pro sie in deine Zwischenablage und du fügst sie an der leeren Stelle ein. Klappt das Kopieren nicht, sagt Pro das. Tippe dann auf **Als Datei speichern** und füge die Datei deiner Meldung hinzu.
5. Drücke auf GitHub selbst auf Senden. Pro sendet nie etwas.

- **Öffentlich:** Jeder kann eine Meldung auf GitHub lesen, und du brauchst dafür ein kostenloses Konto. Kein Konto? Tippe auf **Für Discord kopieren** und füge die kurze Zusammenfassung im [SatScan-Discord](https://discord.gg/eASY4eu7rF) ein.
- **Was geht mit?** Versionen, deine Vertragsart, deine Batterien, die Quellen, die Einstellungen, die vom Standard abweichen, der Plan, und die Aktionen und Messwerte um diesen Moment.
- **Was geht nie mit?** Namen, Sensornamen, Seriennummern, Adressen und Passwörter. Ein Anbieter, den du selbst getippt hast, heißt in den Angaben "eigen invoer" (eigene Eingabe).
- **Aus einer Warnung heraus:** Öffne die Einstellungen und tippe auf **Meine Installation prüfen**. Dort hat jede Zeile, die nicht in Ordnung ist, die Schaltfläche **Das melden**.

Nur ein Administrator von Home Assistant kann die Angaben mitschicken. Der Bericht selbst (**Bericht öffnen**) enthält Sensornamen: lies ihn, bevor du ihn teilst. Alle Meldungen stehen auf [GitHub](https://github.com/satscan1/batterijplan-pro/issues).

Fragen oder mitreden? Komm auf den [SatScan-Discord](https://discord.gg/eASY4eu7rF).

Weiter: [06 · Verträge](06-contracts.de.md)
