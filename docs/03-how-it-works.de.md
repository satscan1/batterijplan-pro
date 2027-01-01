# 03 · So funktioniert es

*[Zurück zur README](../README.de.md) · English: [03-how-it-works.md](03-how-it-works.md) · Nederlands: [03-how-it-works.nl.md](03-how-it-works.nl.md)*

## Der Plan

Pro macht einen Plan so weit im Voraus, wie die Energiepreise bekannt sind, berücksichtigt deinen Hausverbrauch und die Solarprognose und passt den Plan bei Bedarf je Viertelstunde an. Außerdem lernt er laufend deinen Hausverbrauch und die Null-am-Zähler-Regelung am P1-Zähler.

<p align="center"><img src="screenshots/de/01-overzicht.webp" width="95%" alt="Die Hauptansicht mit dem Plan"></p>

## Wie Pro entscheidet

Pro schaut so weit voraus, wie die Preise bekannt sind, mit deinem erwarteten Hausverbrauch und der Solarprognose je Viertelstunde, und passt je Viertelstunde an. Für jede kWh stellt er vier Fragen:

1. **Wie viel Sonne kommt?** Was die Sonne übrig hat, geht in die Batterie und deckt später dein Haus. Das ist Null am Zähler, der Ausgangspunkt. In einer Viertelstunde mit Sonnenüberschuss entlädt Pro nie.
2. **Lohnt günstiges Nachladen für den Eigenverbrauch?** Nur wenn der Preisunterschied größer ist als der Umwandlungsverlust (nach dem gemessenen Wirkungsgrad deiner Batterien) plus 2 Cent je kWh Mindestvorteil. Nutzt du den Strom selbst, zählt der Preis, den du sonst für Strom aus dem Netz zahlst. Lässt du den Verschleiß einrechnen, kommt er noch dazu. Was die Sonne später noch liefert, lädt Pro nicht aus dem Netz.
3. **Lohnt Einspeisen?** Dein Haus geht vor. Pro verkauft nur die kWh, die mehr bringen als das Aufheben, nach dem Umwandlungsverlust, den 2 Cent Mindestvorteil und dem Verschleiß, wenn du ihn einrechnen lässt. Speist du ein, zählt, was dein Anbieter dir dafür zahlt.
4. **Bringt der Plan mehr als nur Null am Zähler?** Wenn nicht, macht Pro Null am Zähler. Der Unterschied in Euro steht im Briefing.

Im Diagramm hat jede Aktion eine Farbe: blau = aus dem Netz laden, lila = Laden mit Sonne, grün = Eigenverbrauch, orange = für später halten, pink = einspeisen, grau = nicht laden und nicht entladen. Das Diagramm färbt nur, wo Pro etwas anderes macht als Null am Zähler. Grün ist dann zusätzliches Entladen für dein Haus. Keine Farbe bedeutet: Pro folgt Null am Zähler. Willst du etwas nicht, schalte es in den Einstellungen unter der Kachel **Steuern und Regeln** aus.

## Warum verkauft Pro manchmal fast den ganzen Speicher?

Das wirkt vielleicht seltsam. Schließlich hast du einen Heimspeicher, um möglichst viel eigenen Strom zu nutzen. Manchmal bringt es aber finanziell mehr, den Speicher vorübergehend zu verkaufen und später günstigeren Strom aus dem Netz zu beziehen.

Pro trifft diese Abwägung für jede kWh in deinem Speicher. Dabei vergleicht er zwei Möglichkeiten:

- **Selbst nutzen:** du sparst den Strompreis, den du sonst deinem Energieversorger zahlen würdest, einschließlich Steuern, Aufschlag und Mehrwertsteuer.
- **Einspeisen:** du erhältst die Vergütung, die dein Energieversorger für eingespeisten Strom zahlt.

Pro rechnet so weit voraus, wie die Preise bekannt sind, und trifft diese Abwägung je Viertelstunde. Dabei berücksichtigt er auch den Wirkungsgrad des Speichers: beim Laden und Entladen geht immer etwas Energie verloren.

**Ein Beispiel.** Ist die Einspeisevergütung zu einem Zeitpunkt außergewöhnlich hoch, während du später viel günstiger Strom einkaufen kannst? Dann kann es sich lohnen, den Speicher während dieser Preisspitze zu entladen und später wieder günstig zu laden. Sind die Preisunterschiede kleiner? Dann ist es meist klüger, die Energie im Speicher für deinen eigenen Verbrauch in den teureren Stunden zu behalten.

**Und was ist mit Null am Zähler?** Pro vergleicht seine berechnete Strategie ständig mit der Situation, in der du den Speicher nur nutzt, um deinen eigenen Verbrauch so weit wie möglich zu decken (Null am Zähler). Bringt die schlaue Strategie finanziell weniger als diese Grundstrategie, wählt Pro Null am Zähler. Dein Speicher wird also nicht einfach leer verkauft. Pro tut das nur, wenn der berechnete Ertrag höher ist als der Wert der Energie, die du für deinen eigenen Verbrauch behalten würdest.

## Der Preisunterschied zum Entladen

Laden oder Entladen nach Preis lohnt sich nur, wenn etwas übrig bleibt. Pro bestimmt selbst, wie viel Preisunterschied dafür nötig ist; du musst nichts einstellen. Er zählt drei Dinge zusammen:

- den Umwandlungsverlust beim Laden und Entladen, so wie Pro ihn bei deinen eigenen Batterien misst;
- 2 Cent je kWh Mindestvorteil;
- den Betrag für Verschleiß, den du selbst einträgst, wenn du den Verschleiß einrechnen lässt. Rechnet Pro mit den gemessenen Werten von Battery Capacity Pro, zählt der Verschleiß auf andere Weise mit (siehe [unten](#verschleiß-einrechnen)).

Möchtest du die Werte von jetzt sehen? Öffne die Einstellungen, wähle die Kachel **Steuern und Regeln** und öffne dort **Macht Pro selbst**. Sie stehen bei **Preisunterschied zum Entladen**. Diese Zeile ist nur zum Lesen.

In älteren Versionen konntest du selbst einen Preisunterschied eintragen oder Pro ihn lernen lassen. Das rechnet nicht mehr mit und steht deshalb nicht mehr auf dem Bildschirm. Die zwei Entitäten `number.batterijplan_pro_prijsverschil` und `switch.batterijplan_pro_prijsverschil_auto` bleiben in Home Assistant bestehen, damit deine eigenen Automationen keinen Fehler melden. Sie haben keine Wirkung.

## Verschleiß einrechnen

Standardmäßig aus: nur der Umwandlungsverlust und die 2 Cent Mindestvorteil zählen. Ist **Verschleiß einrechnen** eingeschaltet (öffne die Einstellungen, wähle die Kachel **Batterien** und öffne dort **Mehr**), gibt es zwei Wege:

- **Mit Battery Capacity Pro und eingeschaltetem „Mit dem EMS verbinden“** nutzt Pro die gemessenen Werte dieser App: die Zyklen und das Alter jedes Speichers. Pro hält den Plan dann im Zyklenbudget der Garantie. Die kleinsten Gewinne fallen zuerst weg; Strom für dein Haus wird nie begrenzt. Trage in dieser App das Kaufdatum jedes Speichers ein.
- **Ohne diese Werte** trägst du den **Betrag je kWh** selbst ein, in Cent. Standard 0. Pro zählt den Betrag zu den 2 Cent dazu.

Die Rechnung für diesen Betrag: Kaufpreis / Garantiezyklen / Kapazität in kWh. Beispiel: € 1500 / 6000 / 5,12 kWh = ungefähr 5 Cent. Pro rechnet das nicht selbst aus.

## Mehrere Speicher

- Du kannst Speicher verschiedener Marken gemeinsam nutzen. Pro kennt je Speicher seine Leistung und Grenzen.
- Bei wenig Bedarf arbeitet ein Speicher. Bei mehr Bedarf kommen Speicher dazu.
- Beim Entladen geht der Speicher mit der niedrigsten maximalen Leistung voran; ein größerer kommt dazu, wenn der Bedarf höher ist. Die Reihenfolge wechselt nur zwischen Speichern mit gleicher Leistung. Beim Laden bleibt die Reihenfolge, wie sie ist.
- Gibt ein Speicher weniger, als Pro verlangt (kalt, fast leer oder fast voll), springt der nächste ein. Pro rechnet nur einige Minuten mit dieser niedrigeren Leistung und versucht es dann erneut, einen Speicher nach dem anderen. Bei einem langsamen Speicher wartet Pro zuerst die gelernte Reaktionszeit ab.
- Welcher Speicher vorangeht, wechselt pro halbe Stunde, pro Tag oder pro Woche, wenn du **Batterien abwechseln** einschaltest (in den Einstellungen unter der Kachel **Experimente**). Pro halbe Stunde richtet sich nach dem Ladestand: Beim Entladen zuerst der vollste, beim Laden der leerste. So bleiben sie ungefähr gleich voll und du behältst länger genug Leistung. Ein Speicher, der schon arbeitet, wird erst ab einem Unterschied von mindestens 5 Prozentpunkten abgelöst, und zwischen zwei Wechseln liegen mindestens 10 Minuten.
- Eine Batterie mit Temperatursensor, die wärmer wird als **Zu warm ab** (Standard 35 °C; öffne die Einstellungen, wähle die Kachel **Batterien** und öffne dort **Mehr**), wird entlastet: Die anderen übernehmen ihre Arbeit, bis sie unter dieser Grenze minus 5 Grad ist. Mindestens 30 Minuten zwischen zwei Wechseln. Pro liefert dadurch nie weniger.
- Solange Pro eine Batterie steuert, hält Pro ihren Steuermodus an, auch wenn sie ruht oder hält. Sonst folgt die Batterie ihrem eigenen Modus oder einem CT statt Pro.
- Kennt Pro die Zyklen aller Speicher und können sie gleich viel Leistung liefern, geht der Speicher mit den wenigsten Zyklen öfter voran.
- Jeder Speicher stoppt bei seinem eigenen niedrigsten und höchsten Ladestand; die anderen machen weiter.
- Je Speicher wählst du, ob Pro ihn steuern darf (in den Einstellungen unter der Kachel **Batterien**).
- In der Ansicht Messwerte zeigt die Zeichnung vier Speicher und zählt den Rest dazu.

## Welche Batterien

Pro steuert jede Batterie, deren Integration Steuer-Entitäten hat: Marstek, Zendure SolarFlow, Anker SOLIX (offizielle Integration), Sessy, EcoFlow STREAM, MyGrid ModuleTwo, Homevolt, Indevolt (offizielle Integration), Huawei LUNA2000, Sungrow, Fox ESS, wenn deine Integration die Auswahl „Force Charge Mode“ hat (auch bei den Marken, die denselben Wechselrichter unter eigenem Namen verkaufen), Sigenergy SigenStor und Victron GX. Eine Solis erkennt Pro nicht selbst: Du fügst sie selbst hinzu, dann kann Pro sie steuern. Bei Homevolt ist der Leistungssensor zuerst aus; Pro bittet dich, ihn einzuschalten. Bei GoodWe hängt es von deiner Integration ab. Kann die Integration die Leistung einstellen, steuert Pro in Watt. Kann sie nur mit fester Geschwindigkeit laden und entladen, steuert Pro eingeschränkt. Kann sie beides nicht, liest Pro die Batterie nur aus. Scheint die Sonne kräftig, während die Batterie entlädt, kann der Wechselrichter deine Solarmodule vorübergehend begrenzen. Auch Batterien der Integration, die viele Marken bedient (zum Beispiel Voltdeer, Sunpura, Lunergy, AEG Solarcube und TSUN), werden erkannt, jedes Gerät als eigene Batterie. Pro steuert jede Batterie erst nach deiner Bestätigung.

Eine Indevolt gibt ihre Werte alle 30 Sekunden weiter. Deshalb steuert Pro sie ruhiger nach als eine Batterie, die jede Sekunde meldet, und prüft sie zuerst.

**EcoFlow PowerOcean.** Pro kann sie über die EcoFlow-Integration in deinem eigenen Netzwerk laden, entladen und halten.
- Stelle in der EcoFlow-App die Steuerungsart auf Modbus.
- Pro steuert sie nur, wenn sie als einzige Batterie mitmacht; neben einer anderen Batterie liest Pro sie nur aus.
- Vor dem ersten Steuern prüft Pro kurz, ob Laden, Entladen und Halten funktionieren. Wenn nicht, gibt Pro sie zurück und steuert sie nicht.
- Verlangt dein Plan nichts Besonderes, ist die Batterie in ihrem eigenen Modus. Zum Halten gibt Pro einen Sollwert von 1 W; gibt es dann Solarüberschuss, wechselt sie zurück in ihren eigenen Modus, um ihn zu speichern.
- Deine Notstromreserve liest Pro nur; darunter plant Pro nicht.
- Wir haben selbst keine PowerOcean. Schau die ersten Tage mit. Die PowerOcean Plus kann bei großen Verbrauchssprüngen schwanken.

**Einen Marstek steuert Pro auf drei Wegen:**

- über **Modbus TCP/IP** (ab V3, ohne zusätzliche Hardware);
- über ein **ESP32-Board** (RS485);
- über **MQTT**.

Vom Steuern über die **API von Marstek** raten wir ab: Sie ist nicht stabil, und die Batterie kann einen Ladebefehl nach kurzer Zeit fallen lassen. Es geht weiterhin, nach deiner Bestätigung. Steige besser auf Modbus TCP um; die Schritte stehen in Kapitel 05 unter **Mein Marstek ist über die API von Marstek verbunden**.

**Nur auslesen:** eine Batterie, die dein Anbieter steuert, und eine Batterie, deren Integration keine Leistung setzen kann. Im Fenster Batterien und in den Einstellungen unter der Kachel **Batterien** steht dann, dass Steuern noch nicht möglich ist und warum; du kannst das Steuern dort nicht einschalten. In einem Batteriestapel ist nur die Hauptbatterie (Master) steuerbar.

**Pro steuert die Batterien dieser Integration mit vielen Marken** mit einem Leistungs-Sollwert (Plus ist Laden, Minus ist Entladen, 0 ist Ruhe). Pro merkt sich deinen Betriebsmodus (zum Beispiel den KI-Modus oder Manual) vor dem ersten Befehl und stellt genau diesen wieder ein, wenn es die Batterie zurückgibt. Pro merkt sich nie einen Modus, den es selbst verursacht hat: ist nichts gemerkt, wählt Pro keinen.

**Eine Batterie, die Pro nicht kennt:** Pro liest alle Entitäten desselben Geräts anonym aus (keine Namen, keine IDs) und macht einen Vorschlag für den Sollwert und den Betriebsmodus. Du bestätigst nur; Pro steuert nie ohne deine Bestätigung. Die Liste geht auch in "Neues Gerät melden" und in den Bericht.

Sind Steuer-Entitäten in der Integration ausgeschaltet, nennt Pro die, die du einschalten musst, mit dem Knopf **Aktivieren** in den Einstellungen unter der Kachel **Batterien**. Bei Sigenergy darf die Integration nicht auf Nur-Lesen stehen.

## Eine neue Marke: Pro prüft zuerst

Kennt Pro eine Marke noch nicht lange, prüft es deine Batterie einmal, bevor es sie steuert. Das passiert, nachdem du bestätigt hast, dass Pro steuern darf. Pro lässt die Batterie kurz laden, kurz entladen und stoppen und schaut, ob sie das auch wirklich tut. Pro wartet auf einen ruhigen Moment: Das Haus braucht wenig, die Batterie ist zwischen 20 und 80 % geladen und dein Auto lädt nicht. Bis das Ergebnis gut ist, rechnet Pro nur mit; deine anderen Batterien steuert es ganz normal. Ist das Ergebnis nicht klar, versucht Pro es später noch einmal. Geht es nicht gut, stellt Pro die Batterie auf ihren eigenen Modus zurück, und du liest bei der Kachel **Batterien**, was schiefging. Dort findest du auch die Knöpfe **Erneut versuchen** und **Das melden**.

## Die Leistung, die in deiner Batterie eingestellt ist

Viele Batterien können mehr, als du in der App des Herstellers eingestellt hast, zum Beispiel 800 W statt 2.500 W. Nicht jede Batterie gibt diese Einstellung weiter. Dann misst Pro sie selbst. Bei einer neuen Batterie verlangt Pro nach der Prüfung kurz die höchste Leistung und schaut, was herauskommt. Das tut Pro nur, wenn du das Einspeisen erlaubst. Batterien, die Pro schon gesteuert hat, lernt es im normalen Betrieb kennen. Das Laden lernt Pro immer im normalen Betrieb. Hast du in Pro selbst eine niedrigere Leistung eingestellt, geht Pro nie darüber, auch nicht zum Messen. Öffne die Einstellungen, wähle die Kachel **Batterien** und schau bei **Wie Pro sie steuert**: Dort steht die gemessene Leistung. Änderst du sie in der App des Herstellers, merkt Pro das von selbst, meist innerhalb einer Woche.

## Warum steht Pro auf Schatten?

Pro beginnt immer im Schatten: er rechnet mit und zeigt, was er tun würde, steuert aber nichts. Soll Pro steuern, stelle den Schalter selbst auf **Steuern** und bestätige. Sorge dafür, dass nichts anderes gleichzeitig die Batterie steuert (eine andere Regelung oder die App des Herstellers). Pro steuert eine Batterie erst, nachdem du diese Batterie bestätigt hast.

Pro kann auch im Schatten stehen, nachdem etwas anderes übernommen hat: stelle den Schalter dann erneut auf Steuern.

## Wie oft steuert Pro eine Batterie nach?

Pro steuert im Tempo des Langsamsten von dreien nach: dein Zähler, die gemessene Reaktionszeit deiner Batterie und das schnellste Tempo, das für deine Marke als sicher bekannt ist. So schreibt Pro nie öfter an eine Batterie, als gut für sie ist. Mehrere Batterien verschiedener Marken arbeiten zusammen im Tempo der langsamsten. Bis die Reaktionszeit gemessen ist, beginnt Pro ruhig, und bei manchen Marken bleibt es bei alle 30 Sekunden oder jede Minute. Eine Batterie, die nur einen Arbeitsmodus annimmt, steuert Pro einmal pro Viertelstunde nach.

Schwingt die Regelung, oder fällt die Verbindung immer wieder weg? Dann wählt Pro selbst ein ruhigeres Tempo, bis es wieder eine gute Messung gibt. Ein Stopp geht immer sofort durch. Überschreitest du deine Grenze für Bezug, Einspeisung oder eine Phase, steuert Pro manche Marken schneller nach als im normalen Tempo. Öffne die Einstellungen und wähle die Kachel **Batterien**. Bei **Wie Pro sie steuert** siehst du das Tempo deiner eigenen Batterie, und ob die Reaktionszeit gemessen oder geschätzt ist.

## Was bedeutet „Lernend“?

Auf der Statuskarte lernen zwei Dinge:

- **Verbrauch lernen**: Pro lernt je Tagesstunde, wie viel dein Haus verbraucht. Nach drei Tagen kennt er deinen Verbrauch grob, nach sieben Tagen gut; danach lernt er einfach weiter. Unter drei Tagen steht dort, dass er noch lernt, ab drei Tagen "grob gelernt" (dann kannst du auf Steuern schalten), ab sieben Tagen, dass er laufend lernt.
- **Null am Zähler**: Pro lernt, wie straff er das Netz bei null hält. Zuerst „misst noch“, dann „Lernend“ mit einem Urteil (ordentlich, gut, sehr gut) und später „Abgestimmt“. Lernen zählt nur in Stunden, in denen Null am Zähler wirklich möglich war.

Du musst nichts tun. Tippe auf das (i) für die Einzelheiten.

**Reaktionszeit**. Pro misst, wie schnell deine Batterie folgt, an normalen Änderungen der angeforderten Leistung. Gibt es davon zu wenige, macht Pro in einem ruhigen Moment einen kurzen Test: dreimal 30 Sekunden bis eine Minute mit 150 W mehr Laden oder weniger Entladen, immer nur eine Batterie. Meldet deine Batterie keine brauchbare Leistung, liest Pro sie an deinem Netzzähler ab. Bis sie gemessen ist, rechnet Pro mit einer Schätzung.

## Kann Pro schon lernen, bevor meine Batterie da ist?

Ja. Ohne Batterie zählt Pro die Batterie als 0 W: der Verbrauch deines Hauses ist dann das Netz plus der Solarstrom. Pro lernt also schon, wie viel dein Haus pro Tagesstunde verbraucht, und das Fenster Kapazität zeigt schon, was die teuren Viertelstunden brauchten. Ist die Batterie da, findet Pro sie und macht mit dem Gelernten weiter.

## Sicherheit

- Pro steuert nicht, solange etwas anderes den Speicher steuert, und hört auf zu steuern, wenn etwas anderes übernimmt. Nach 30 ruhigen Minuten beginnt er von selbst wieder, höchstens einmal am Tag.
- Ein Speicher mit fehlendem oder unmöglichem Wert wird nach 10 Sekunden gestoppt; die anderen regeln weiter.
- Beim Stoppen von Home Assistant, beim Neuladen oder zurück im Schatten gibt Pro die Speicher zurück. Ebenso, wenn du Pro einen Speicher nicht mehr steuern lässt. Pro stellt dann den Arbeitsmodus und die Grenzen wieder her, die vor seinem ersten Befehl galten; hat Pro sie nicht gespeichert, stoppt er nur seinen eigenen laufenden Befehl. Ein Speicher, den Pro mit einem zeitlich begrenzten Leistungsbefehl steuert, erhält den Betriebsmodus von vor dem ersten Befehl zurück; hat Pro ihn nicht gespeichert, wählt er keinen und der Befehl endet von selbst innerhalb von 5 Minuten. Einen Speicher, den etwas anderes übernommen hat, lässt Pro in Ruhe.
- Pro ist Software. Er ersetzt keine Absicherung deiner Anlage. Du bleibst für die richtigen Einstellungen und eine sichere Anlage verantwortlich.

## Phasenüberwachung

Pro überwacht deine Hauptsicherung je Phase, wenn dein Smart Meter jede Phase misst (oder wenn du 1 Phase hast).

- Je Phase ist der Platz: Hauptsicherung × 230 V, minus was das Haus auf dieser Phase verbraucht. Es zählt die höchste Last der letzten 10 Sekunden.
- Batterien auf derselben Phase teilen diesen Platz nach ihrer Leistung. Ohne Messung setzt Pro keine Grenze.
- Eine Wärmepumpe oder Ladestation zählt von selbst mit, denn sie steckt in der Messung des Smart Meters.
- Die Hauptsicherung stellst du in den Einstellungen unter der Kachel **Anschluss** ein. Wählst du nichts, rechnet Pro mit 25 A.

**Auf welcher Phase sitzt deine Batterie?** Öffne die Einstellungen, wähle die Kachel **Anschluss** und öffne dort **Mehr**. Wähle bei **An welcher Phase jede Batterie hängt** Phase 1, 2 oder 3, oder lass **Weiß nicht** stehen. Dann macht Pro selbst einen kurzen Testschritt: wenn er steuert, das Haus ruhig ist und der Ladestand zwischen 20 und 80 % liegt, lädt diese Batterie 30 Sekunden lang 600 W mehr und entlädt danach 30 Sekunden lang 600 W mehr (zusammen 2 Minuten mit den Pausen). Pro sieht, welche Phase mitgeht. Ohne klares Ergebnis versucht er es nach 10 Minuten erneut, höchstens 6-mal am Tag. Ein abgebrochener Testschritt zählt nicht. Solange die Phase unbekannt ist, rechnet Pro mit der am stärksten belasteten Phase und bremst nur.

**Aktiv entlasten.** Kommt eine Phase über 95 % der Hauptsicherung, hören die Batterien auf dieser Phase zuerst auf zu laden und entladen dann so viel wie nötig. Bei zu viel Einspeisung geht es umgekehrt. Das geht vor dem Plan und vor der Regel bei ladendem Auto und wirkt nur bei Batterien, deren Phase bekannt ist.

**Deine Installation ist Plan A, Pro ist Plan B.** Schließe Batterien an einen eigenen Stromkreis an oder stelle auf einem gemeinsamen Kreis die erlaubte Leistung ein. Das machst du in der App des Herstellers.

**Die Solarprognose.** Pro sucht sie selbst, in dieser Reihenfolge: der Sensor, den du gewählt hast (in den Einstellungen unter der Kachel **Zähler und Solar**), dann eine Solarprognose, die Pro an ihren Sensoren erkennt, dann die Solarprognose des Energie-Dashboards von Home Assistant. So findet Pro die üblichen Solarprognosen von selbst.

Weiter: [04 · Wartung und Aktualisieren](04-maintenance.de.md)
