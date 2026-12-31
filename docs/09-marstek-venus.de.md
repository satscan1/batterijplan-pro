# 09 · Eine Marstek Venus v3 oder neuer anschließen

*[Zurück zur README](../README.de.md) · Nederlands: [09-marstek-venus.nl.md](09-marstek-venus.nl.md) · English: [09-marstek-venus.md](09-marstek-venus.md)*

So verbindest du eine Marstek Venus v3 oder neuer mit Home Assistant und lässt Batterijplan Pro sie steuern. Du brauchst nur ein Netzwerkkabel. Ein zusätzlicher Adapter oder ein ESP-Board ist nicht nötig, und alles läuft über dein eigenes Netzwerk.

Hast du eine v1 oder v2? Die hat keinen eigenen Netzwerkanschluss für Modbus. Dafür brauchst du einen Adapter, der RS485 auf dein Netzwerk umsetzt, oder ein ESP32-Board. Mit so einem Adapter sind die Schritte ab Schritt 3 gleich.

## Was du brauchst

- Eine Marstek Venus v3 oder neuer, mit Netzwerkanschluss.
- Die neueste Firmware. Aktualisiere die Batterie zuerst in der Marstek-App.
- Ein Netzwerkkabel von der Batterie zu deinem Router oder Switch. Über WLAN funktioniert diese Verbindung nicht.
- Home Assistant 2026.11 oder neuer.
- Batterijplan Pro.

## Schritt 1. Schließe die Batterie an dein Netzwerk an

1. Stecke das Netzwerkkabel in die Batterie und in deinen Router oder Switch.
2. Suche in deinem Router die IP-Adresse der Batterie, zum Beispiel 192.168.1.50. Steht die Batterie zweimal da, über WLAN und über das Kabel? Dann nimm die Adresse des Kabels. Ziehst du das Kabel kurz ab, siehst du, welche Adresse verschwindet.
3. Gib der Batterie in deinem Router eine feste Adresse (DHCP-Reservierung). Sonst kann sich die Adresse später ändern und die Verbindung bricht ab.

## Schritt 2. Stelle die Marstek-App richtig ein

Stelle die Batterie in der Marstek-App auf **Anti-Feed** (Null am Zähler). Pro übernimmt die Batterie, sobald du auf Steuern stellst.

- Wähle nicht **manuell**: Diese Einstellung steht über Pro.
- Wähle auch nicht den **KI-Modus**: Dann macht die Marstek-App einen eigenen Plan, und der stimmt nicht mit dem Plan von Pro überein.

Prüfe auch, welche maximale Leistung in der App steht, zum Beispiel 800 oder 2500 W. Pro arbeitet innerhalb dieser Grenze. Wähle nur dann eine höhere Leistung, wenn dein Anschluss dafür geeignet ist.

## Schritt 3. Installiere die Modbus-Integration

1. Gehe in Home Assistant zu **Einstellungen > Marketplace**.
2. Suche nach **Marstek Venus Modbus**.
3. Wähle **Herunterladen**.
4. Starte Home Assistant neu.

## Schritt 4. Füge die Batterie hinzu

Gehe zu **Einstellungen > Geräte & Dienste > Integration hinzufügen** und wähle **Marstek Venus Modbus**. Trage ein:

| Feld | Was du einträgst |
|---|---|
| IP-Adresse | die Adresse aus Schritt 1 |
| Port | 502 |
| Unit ID | 1 |
| Geräteversion | dein Typ, siehe unten |

Wähle bei **Geräteversion** den Typ, den du hast. Die Liste in der Integration zeigt, welche Typen im Moment unterstützt werden, zum Beispiel E v3 oder E Max. Diese Liste kann sich ändern, wenn Marstek neue Typen herausbringt.

Steht dein Typ nicht dabei? Dann aktualisiere zuerst die Integration im Marketplace und schau noch einmal nach. Wähle keinen anderen Typ: Die Werte und die Leistung können dann falsch sein.

Gib dem Gerät danach einen Namen, in dem der Typ steht, zum Beispiel „Marstek Venus E v3“. So erkennt Pro das Modell.

Hast du zwei Batterien mit je einem eigenen Netzwerkkabel? Dann füge die Integration zweimal hinzu, jeweils mit der eigenen IP-Adresse. Gib jeder Batterie einen eigenen Namen, dann kannst du sie auseinanderhalten.

## Schritt 5. Lass die Integration schneller auslesen

Standardmäßig liest die Integration die Leistung alle 10 Sekunden. Zum Steuern sind 5 Sekunden besser:

1. Gehe zu **Einstellungen > Geräte & Dienste > Marstek Venus Modbus** und wähle **Konfigurieren**.
2. Wähle **Polling-Intervalle**.
3. Stelle **High-Priorität Intervall** von 10 auf 5 Sekunden.

Bekommst du danach Meldungen, dass die Verbindung abbricht, stelle den Wert wieder auf 10.

## Schritt 6. Schalte sie in Batterijplan Pro ein

1. Starte Home Assistant neu. Pro sucht deine Batterien beim Start.
2. Öffne Batterijplan Pro, gehe zu den **Einstellungen** und wähle die Kachel **Batterien**. Deine Marstek steht dort.
3. Steht dort „Benötigte Entitäten sind in der Integration deaktiviert“? Drücke auf **Aktivieren**. Pro aktiviert dann die vier Steuerungen: RS485 Control Mode, Force Mode, Set Charge Power und Set Discharge Power. Warte ungefähr 45 Sekunden.
4. Drücke bei „Darf Pro sie steuern?“ auf **Ja**.
5. Prüfe, ob die Ladung mit der Marstek-App übereinstimmt, und stelle die niedrigste und höchste Ladung ein.
6. Ist Pro neu für dich, schau ein paar Tage im **Schatten** mit: Pro rechnet dann mit und steuert nichts. Nach drei Tagen kennt Pro deinen Verbrauch grob. Stelle den Schalter oben danach auf **Steuern**.

Sobald Pro steuert, ist in der Marstek-App kein Modus mehr angehakt. Das ist normal. Schaltest du Steuern wieder aus, stellt Pro deine alte Einstellung wieder her.

## Funktioniert es nicht?

| Was du siehst | Was du tust |
|---|---|
| Die Integration kann keine Verbindung herstellen | Prüfe die IP-Adresse. Nimm die Adresse des Kabels, nicht die vom WLAN. Prüfe auch, ob die neueste Firmware installiert ist. |
| Die Verbindung bricht immer wieder ab | Stelle das Intervall wieder auf 10 Sekunden und gib der Batterie eine feste Adresse. |
| Pro findet die Batterie nicht | Starte Home Assistant neu und schau wieder bei der Kachel **Batterien**. |
| Pro rechnet die Batterie nur mit | Drücke auf **Aktivieren** und bestätige danach, dass Pro sie steuern darf. |
| Die Batterie hört nicht auf Pro | Prüfe, ob die Marstek-App auf Anti-Feed steht und ob nichts anderes die Batterie steuert. |
| Die Batterie steht zweimal da | Du hast auch eine Verbindung über die Marstek API. Antworte mit **Ja**, wenn Pro fragt, ob es dieselbe Batterie ist, und schalte die alte Verbindung aus. |
