# 06 · Häufige Fragen

*[Zurück zur README](../README.de.md) · English: [06-faq.md](06-faq.md) · Nederlands: [06-faq.nl.md](06-faq.nl.md)*

Läuft etwas schief, zum Beispiel eine Batterie, die nichts tut, oder eine rote Meldung? Dann schau in [05 · Probleme lösen](05-troubleshooting.de.md).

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

In diesen Beispielen gehen beim Laden und Entladen zusammen 20 Prozent verloren. Pro rechnet mit dem Wirkungsgrad deiner eigenen Batterie. Außerdem muss eine kWh aus der Batterie einen Mindestvorteil von 2 Cent bringen.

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

## Warum reagiert meine Batterie erst nach 10 Sekunden?

Steht bei deiner Batterie eine Reaktionszeit von ungefähr 10 Sekunden, liegt das meistens nicht an deinem P1-Zähler. Die Zahl sagt, wie lange es dauert, bis Pro sieht, dass die Batterie einen neuen Auftrag ausführt. Pro wartet darauf, bevor es erneut nachregelt, sonst beginnt die Regelung zu schwingen.

Oft kommt es von der Integration deiner Batterie: Sie liest die Leistung nur alle paar Sekunden aus. Bei Marstek Venus Modbus ist das standardmäßig alle 10 Sekunden, um dein Netzwerk nicht zu stark zu belasten. Zum Steuern darf es schneller sein:

1. Gehe in Home Assistant zu **Einstellungen > Geräte & Dienste > Marstek Venus Modbus** und wähle **Konfigurieren**.
2. Wähle **Polling-Intervalle**.
3. Stelle **High-Priorität Intervall** von 10 auf 5 Sekunden.

Weniger als 5 bringt kaum etwas, denn schneller regelt Pro diese Batterie nicht nach. In Pro musst du nichts ändern: Pro misst die Reaktionszeit selbst neu. Die Zahl sinkt erst nach einigen neuen Messungen, also nicht sofort. Bekommst du danach Meldungen, dass die Verbindung abbricht, stelle den Wert wieder auf 10.

## Warum entlädt die Batterie nicht?

Das ist oft Absicht. Die häufigsten Gründe:

- Pro steht auf **Schatten**: er steuert nichts.
- Der Plan **hält die Ladung** für einen teureren Zeitpunkt.
- Der **Preisunterschied ist zu klein**: beim Laden und Entladen geht ein Teil verloren (der Umwandlungsverlust), und darüber hinaus muss ein Mindestvorteil von 2 Cent je kWh bleiben, plus der Betrag für Verschleiß, wenn du ihn einrechnen lässt. Pro rechnet das selbst aus; möchtest du es sehen, öffne die Einstellungen, wähle die Kachel **Steuern und Regeln**, öffne dort **Macht Pro selbst** und schau bei **Preisunterschied zum Entladen**.
- Es gibt **Solarüberschuss**: dann plant Pro kein Entladen.
- Das **Auto lädt**: die Batterie entlädt dann nicht in das Auto. Hast du in den Einstellungen unter der Kachel **E-Auto und Großverbraucher** einen Ein/Aus-Sensor oder Schalter gewählt, prüfe, ob er nur an ist, wenn das Auto wirklich lädt. Bleibt er immer an, entlädt die Batterie nicht: wähle dort Leistung, mit dem Leistungssensor deiner Ladestation.
- Die Batterie ist auf dem **niedrigsten Ladestand**, oder der Rest ist deine **Reserve** (in den Einstellungen unter der Kachel **Batterien**).
- **Einspeisen aus der Batterie** ist aus (in den Einstellungen unter der Kachel **Steuern und Regeln**), oder **Entladen nach Plan** ist aus (öffne dort **Mehr**). Bei einer neuen Installation ist die Einspeisung aus.
- Einspeisen würde Geld kosten (negativer Einspeisepreis).
- Eine Messung fehlt: ohne Netzmessung oder Ladestand tut Pro nichts mit der Batterie.

Das Briefing in der Hauptansicht und der Bericht zeigen, was Pro tut.

## Warum lädt Pro nicht aus dem Netz?

Laden aus dem Netz lohnt nur, wenn Speichern und späteres Nutzen günstiger ist als der Einkauf zu diesem späteren Zeitpunkt. Es spielt vor allem bei einem dynamischen Vertrag eine Rolle. Prüfe auch, ob **Laden aus dem Netz** eingeschaltet ist (in den Einstellungen unter der Kachel **Steuern und Regeln**).

## Muss ich meine andere Regelung entfernen?

Nein. Schalte sie aus, sodass sie nichts mehr an die Batterie schreibt, warte 10 Minuten und beginne im **Schatten**.

## Was mache ich mit der Marstek-App, wenn Pro steuert?

Stelle die Marstek-App nicht auf manuell: Diese Einstellung steht über allem, auch über Pro, und dann tut der Speicher nichts mehr.

Du musst sonst nichts in der App ändern. Stellst du Pro auf **Steuern**, übernimmt Pro den Speicher und in der App ist kein Modus mehr angehakt: das ist normal. Schaltest du Steuern wieder aus, stellt Pro deinen alten Stand wieder her.

## Wie findet Pro meine Speicher?

Pro schaut in Home Assistant selbst nach. Es geht die Geräte und Entitäten durch, die deine Integrationen bereits angelegt haben, und erkennt einen Speicher an der Integration, aus der er stammt. Für jede Integration, die Pro kennt, weiß es, welche Entität der Ladestand ist, welche die Leistung und welche den Speicher steuert. Marke und Modell stammen aus dem Geräteregister von Home Assistant.

Beim ersten Start siehst du die gefundenen Speicher und bestätigst sie. Ist deiner nicht dabei? Dann füge ihn selbst hinzu: Pro schaut in die Entitäten dieses Geräts und macht einen Vorschlag, den du bestätigst. Mit **Neues Gerät** (Bericht, Etwas melden) kommt das Gerät in einer nächsten Version standardmäßig in die Liste.

## Was macht Pro bei einem Stromausfall?

Fällt der Netzzähler aus und meldet deine Batterie, dass sie getrennt vom Netz läuft, sendet Pro nichts, damit die Batterie ihren Notstrom selbst regelt. Du bekommst dann die Meldung, dass die Batterien mit Notstrom laufen. Nicht jede Batterie gibt das an Pro weiter. Dann bekommst du die Meldung, dass der Netzzähler fehlt.

## Tibber hat getrennte Sensoren für Bezug und Einspeisung. Welchen wähle ich?

Keinen von beiden: Pro braucht einen Sensor, der beides zeigt, mit Plus für Bezug und Minus für Einspeisung. Wählst du nur den Sensor für den Bezug, sieht Pro 0 W, während du einspeist. Der Solarüberschuss geht dann nicht in die Batterie.

Erstelle in Home Assistant einen Helfer, der die beiden Sensoren zusammenfasst:

1. Gehe zu **Einstellungen > Geräte & Dienste > Helfer** und wähle **Helfer erstellen**.
2. Wähle **Template** und danach **Sensor**.
3. Gib dem Sensor einen Namen, zum Beispiel „Netzleistung“.
4. Trage bei **Zustand** diese Zeile ein, mit den Namen deiner eigenen zwei Sensoren:

   ```
   {{ states('sensor.bezug') | float - states('sensor.einspeisung') | float }}
   ```

5. Wähle als Maßeinheit **W** und als Geräteklasse **Leistung**, und speichere.
6. Öffne in Pro die **Einstellungen**, wähle die Kachel **Zähler und Solar** und wähle den neuen Sensor bei **Stromzähler**. Steht er nicht dabei, tippe auf **In allen Sensoren suchen** und gib den Namen ein.

Beispiel: Du beziehst 0 W und speist 520 W ein. Der neue Sensor zeigt dann −520 W. Prüfe das in einem Moment mit Solarüberschuss: Die Zahl muss unter null liegen. Geben deine zwei Sensoren kW aus, wähle **kW** als Einheit.

Das funktioniert auch bei anderen Zählern mit getrennten Sensoren für Bezug und Einspeisung.

## Warum ist mein Tagesergebnis manchmal negativ?

Das kann sein. An einem Tag, an dem Pro vor allem für später lädt, zählt die zusätzliche Ladung im Speicher mit, aber zum niedrigsten Einkaufspreis des Plans. Laden kostet mehr, und beim Laden geht etwas verloren. Der Vorteil kommt an dem Tag, an dem diese Ladung die teuren Viertelstunden abdeckt.

Die Meldung „Ersparnis unter Null am Zähler“ zählt den Wert der gespeicherten Ladung mit: Ein Tag, an dem Pro Ladung im Speicher hielt, sieht nicht teurer aus als Null am Zähler. Sie kommt, wenn die letzten zwei Tage zusammen mehr als 0,10 Euro teurer waren.

In Version 1.0.0 steckte außerdem ein Rechenfehler: Pro begann jeden Tag neu bei der echten Ladung des Speichers. Ein Unterschied zwischen dem Ende des einen Tages und dem Beginn des nächsten zählte dadurch nirgends mit. Das ist in 1.0.1 behoben: Die Rechnung läuft von Tag zu Tag durch, und nach dem Update werden alle Tage einmalig neu berechnet.

## Warum fragt Pro nach meinem Batterieprofil?

Kennt Pro deine Batterie noch nicht oder ist dieser Typ in der Praxis noch nicht ausreichend getestet, fragt Pro einmal, ob du das Profil teilen möchtest. Das Teilen ist freiwillig. Du siehst zuerst die ganze Meldung; dann öffnet Pro das Formular auf GitHub und du drückst selbst auf Senden. Pro sendet nie etwas von sich aus. Ohne GitHub-Konto kannst du die Meldung kopieren und im SatScan Discord einfügen. Mit Später fragt Pro nach einer Woche erneut, mit Nicht mehr fragen nie wieder für diesen Typ. Der Knopf Mein Batterieprofil teilen bleibt bei deiner Batterie unter Alle Zahlen.
