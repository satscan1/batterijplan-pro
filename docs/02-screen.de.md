# 02 · Die Ansichten

*[Zurück zur README](../README.de.md) · English: [02-screen.md](02-screen.md) · Nederlands: [02-screen.nl.md](02-screen.nl.md)*

Die Beträge und Werte in den Bildern sind Beispielwerte.

## Hauptansicht

<p align="center"><img src="screenshots/de/01-overzicht-uitleg.webp" width="95%" alt="Hauptansicht mit den Nummern 1 bis 12"></p>

1. **Steuern**: der Schalter zwischen Schatten und Steuern. Im Schatten rechnet Pro mit und steuert nichts. Orange mit „wartet auf Batterien“ heißt: Steuern ist an, aber eine Batterie liefert gerade keine Werte. Pro wartet auf diese Batterie und steuert die anderen weiter.
2. **Mit EMS verbinden**: die Verbindung mit anderen SatScan-Apps, an oder aus. Der Punkt zeigt den Zustand; tippe darauf für die Erklärung.
3. **Schaltflächen**: Messwerte, Batterien, Ertrag, Bericht, Empfehlung, Einstellungen und Kapazität. Jede öffnet ein Fenster. Daneben stehen **Etwas melden** (nur für Administratoren) und **Discord**. Discord öffnet den SatScan Discord in einem neuen Tab. Schaltest du das Experiment Auto aus Heimspeicher ein, kommt rechts dessen Schaltfläche mit blauem Rand dazu.
4. **Statuskarte**: Holt Pro mehr aus der Batterie als Null am Zähler? Mit dem, was er gerade lernt, was er in der nächsten Viertelstunde tut, ob das Auto lädt und ob du abwesend bist. Das (i) hinter einer Zeile erklärt sie.
5. **Briefing und Plan**: was in der Batterie ist, was Pro in dieser Viertelstunde tut, was das gegenüber Null am Zähler bringt und warum.
6. **Regeln**: aus dem Netz laden, halten, entladen, einspeisen, das Auto und Abwesend.
7. **Wo Pro nachsteuert**: die Blöcke, in denen der Plan etwas anderes tut als Null am Zähler, mit einer Farbe je Aktion und dem Preis.
8. **Preis dieser Viertelstunde** (bei Stundenpreisen **Preis dieser Stunde**; das Briefing sagt entsprechend "Viertelstunde 20:00" oder "Stunde 20:00"): was du jetzt je kWh bezahlst, der Energiepreis mit den Steuern und Aufschlägen deines Vertrags. Feste Kosten wie Netzentgelt und monatliche Grundgebühr zählen nicht mit; die zahlst du ohnehin. Darunter die Stromkosten bis zum Ende des Planfensters und die Sonne: was es bisher gab und was erwartet wird.
9. **Noch zu sparen** gegenüber Null am Zähler, bis zum Ende des Fensters.
10. **Jetzt in der Batterie**: die Ladung, der Ladestand und was der Plan für diesen Moment erwartet hat.
11. **Diagramm**: links der Linie Jetzt die letzten 24 Stunden (gemessene Ladung durchgezogen, erwartete Ladung gepunktet, die gemessene Sonne orange, die erwartete Sonne violett), rechts der Plan. Zeigen oder tippen für Einzelheiten.
12. **Balken je Viertelstunde**: farbig, wo Pro in dieser Viertelstunde etwas anderes macht als Null am Zähler.

Die Farben der Aktionen: blau = aus dem Netz laden, lila = Laden mit Sonne, grün = Eigenverbrauch, orange = für später halten, pink = einspeisen, grau = nicht laden und nicht entladen. Das Diagramm färbt nur, wo Pro etwas anderes macht als Null am Zähler. Grün ist dann zusätzliches Entladen für dein Haus. Keine Farbe bedeutet: Pro folgt Null am Zähler.

## Die Statuskarte

<p align="center"><img src="screenshots/de/15-kaart.webp" width="48%" alt="Die Statuskarte"></p>

## Messwerte

<p align="center"><img src="screenshots/de/14-meters.webp" width="95%" alt="Messwerte"></p>

**Du siehst:** die aktuelle Leistung von Haus, Auto, Solar und Netz, wie lange die Batterie noch reicht, den Leistungsfluss und die letzten 5 oder 30 Minuten. Im Schatten steht auch da, was Pro tun würde.

**Du tust:** prüfe, ob die Werte zu deinem Haus passen. Stimmt eine Messung nicht, wähle den richtigen Sensor in den Einstellungen unter der Kachel **Zähler und Solar** (für die Ladestation: unter der Kachel **E-Auto und Großverbraucher**). Plus beim Netz ist Bezug, Minus ist Einspeisung.

## Batterien

<p align="center"><img src="screenshots/de/16-batterijen.webp" width="95%" alt="Batterien"></p>

**Du siehst:** pro Batterie den Ladestand, die Leistung jetzt (Plus ist Laden, Minus ist Entladen), die maximale Lade- und Entladeleistung und ob Pro die Batterie steuert oder nur zuschaut. Unter jeder Batterie steht ein dünner Streifen mit dem, was die Batterie getan hat: Laden, Entladen, Ruhe oder Stopp. Auch die Zelltemperatur jeder Batterie steht dabei (oder "kein Sensor", wenn die Batterie keinen hat), mit "entlastet: zu warm", wenn Pro die anderen Batterien ihre Arbeit übernehmen lässt (siehe [03](03-how-it-works.de.md#mehrere-speicher)). Steht die Reserve auf Dynamisch, steht oben die Reserve für heute Nacht.

Pro Batterie siehst du „Jetzt 58 %“, einen Balken von 0 bis 100 %, gefüllt bis zum Ladestand, und darunter den niedrigsten und den höchsten Ladestand. Der Balken hat Fächer: die Untergrenze der Batterie selbst (10 %, wenn die Batterie keine meldet, 11 % bei einer Marstek Venus E oder einer Marstek, deren Modell Pro nicht kennt), die Reserve (mit der Spitzenregel „Reserve u. a. für Spitzen“, sonst „Reserve“), die Sicherheitsmarge und das, was frei nutzbar ist. Ein Fach von 0 wird nicht gezeichnet. Liegt eine ruhende Batterie unter ihrer eigenen Untergrenze, ist das fehlende Stück gedimmt graublau und eine Zeile unter dem Balken sagt, wie viel es ist: „1 % unter der Untergrenze: Die Batterie verbraucht selbst auch etwas Strom“. Unter den Batterien steht, was Pro jetzt über dem niedrigsten Ladestand zurückhält, zum Beispiel „Darüber hält Pro noch 0,5 kWh Reserve und 0,1 kWh Sicherheitsmarge zurück, für alle Batterien zusammen.“ Eine Legende und ein (i) erklären es für alle Batterien zusammen. Nur Anzeige.

**Du tust:** prüfe, ob jede Batterie die Werte liefert, die du erwartest. Weicht eine ab oder willst du etwas ändern, tippe bei dieser Batterie auf **Einstellen**: Die Kachel Batterien öffnet sich bei der richtigen Batterie (oder bei der Gruppe, zu der sie gehört), und Zurück bringt dich wieder hierher. Dieses Fenster selbst ist nur zum Ansehen.

## Ertrag

<p align="center"><img src="screenshots/de/11-opbrengst.webp" width="95%" alt="Ertrag"></p>

**Du siehst:** je Tag, Woche, Monat, Quartal oder Jahr, was Pro zusätzlich zu Null am Zähler gebracht hat. ▲ ist mehr als im Zeitraum davor, ▼ weniger.

**Du tust:** Zeiträume vergleichen oder die Tage als Tabelle (CSV) speichern. Einzustellen gibt es nichts.

## Bericht

<p align="center"><img src="screenshots/de/10-rapport.webp" width="70%" alt="Bericht"></p>

Der Teil über die Batterien zeigt pro Batterie das erkannte Modell und die Zelltemperatur oder "kein Sensor" mit dem Grund. Auch die Integration, die die Batterie ausliest, steht dabei. Eine Quelle, die du nicht hast (Solaranlage, Auto), steht grau als "nicht eingerichtet (deine Wahl)", nicht als Fehler.

**Du siehst:** die Schaltfläche, um den Bericht zu öffnen, die, um etwas zu melden, und eine zum SatScan Discord. Der Bericht beginnt mit einem Status: „Alles funktioniert“ oder je Problem eine Zeile mit einem Link zu diesem Teil. Die Schaltflächen oben werden orange (bitte ansehen) oder rot (ein Fehler) mit einem kurzen Grund, wenn du darauf zeigst; keine Farbe heißt in Ordnung. Darunter hat jeder Teil einen Satz in einfacher Sprache. Die technischen Teile (das Protokoll der Regelung, was Pro liest, die Aktionen) sind unter „Für den Support“ eingeklappt. Der Bericht zeigt auch, ob Pro seine Kernaufgabe erfüllt, den Plan und die Batterien. Der Bericht merkt sich je Browser den Teil, bei dem du zuletzt warst, und öffnet beim nächsten Mal dort (nur in deinem eigenen Browser, nichts geht an Home Assistant).

**Du tust:** öffne den Bericht, wenn etwas nicht stimmt. Er enthält Sensornamen: lies ihn, bevor du ihn teilst.

## Empfehlung

<p align="center"><img src="screenshots/de/12-advies.webp" width="60%" alt="Empfehlung"></p>

**Du siehst:** was Pro über deinen Verbrauch gelernt hat, wie er seinen Plan gewählt hat und wie dein Haus über den Tag Strom nutzt. Bei **Sicherheitsmarge** siehst du, wie viele kWh jetzt eingestellt sind und wie zuverlässig die Prognose deines Verbrauchs ist.

**Du tust:** nur lesen. Pro passt seine Entscheidungen selbst an.

## Einstellungen

Alles stellst du in der App ein, mit der Schaltfläche **Einstellungen**. Die Seite von Batterijplan Pro in Home Assistant selbst (Geräte & Dienste) verweist nur noch auf die App.

Es gibt neun Kacheln, eine je Thema. Tippe auf eine Kachel und ändere den Wert; Pro wendet ihn sofort an. Auf der Kachel selbst steht kurz, wie es steht.

<p align="center"><img src="screenshots/de/02-basis.webp" width="95%" alt="Einstellungen"></p>

| Kachel | Das findest du dort |
|---|---|
| [Batterien](#batterien-einstellungen) | Steuern, wie tief und wie hoch, Reserve, Verschleiß |
| [Vertrag und Preise](#vertrag-und-preise) | Lieferant, Tarife, Einspeisung, Preisquelle |
| [Zähler und Solar](#zähler-und-solar) | Stromzähler, Solaranlage, Solarprognose |
| [Steuern und Regeln](#steuern-und-regeln) | Laden aus dem Netz, Einspeisen, abwesend, Null am Zähler |
| [E-Auto und Großverbraucher](#e-auto-und-großverbraucher) | Ladestation, was die Batterie tut, wenn das Auto lädt, Wärmepumpe |
| [Benachrichtigungen](#benachrichtigungen) | Telefone, Benachrichtigungstypen, tägliches Update |
| [Anschluss](#anschluss) | Phasen, Sicherung, Spitzenkappung in Flandern |
| [System](#system) | EMS, Sicherung, erster Start |
| [Experimente](#experimente) | Neue Funktionen zum Ausprobieren: Auto aus Heimspeicher, Batterien abwechseln |

Warst du die vorige Aufteilung mit drei Reitern gewohnt? Alle deine Einstellungen sind noch da. Die neue Aufteilung ändert keinen Wert, nur den Platz. Weißt du nicht, wo etwas steht, tippe den Namen in das Suchfeld. Eines stellst du nicht mehr ein: Den Preisunterschied zum Entladen rechnet Pro selbst aus (siehe [Steuern und Regeln](#steuern-und-regeln)).

### So funktioniert es

- **Suchen.** Oben steht ein Suchfeld. Tippe zum Beispiel „Reserve“, „MwSt.“ oder „Sicherung“, dann bist du sofort bei der richtigen Zeile, auch wenn sie unter Mehr steht.
- **Meine Installation prüfen** steht über den Kacheln, als eine Zeile: alles in Ordnung, oder was fehlt. Ein grüner Haken, dort und auf den Kacheln, bedeutet, dass es wirklich in Ordnung ist. Siehe [unten](#meine-installation-prüfen).
- **Drei Ebenen.** Jede Kachel beginnt mit dem, was fast jeder braucht: das ist **sofort sichtbar**. Unter **Mehr** steht, was du nur brauchst, wenn deine Situation anders ist; bei Vertrag und Preise heißt diese Ebene **Stimmt etwas nicht?**. Unter **Macht Pro selbst** steht, was Pro selbst einträgt, mit dem Wert dabei. Du kannst ihn fast immer anpassen und mit einem Tippen wieder auf automatisch stellen. Eine Kachel ohne solche Zeilen hat diese Ebene nicht. Mehr hat einen violetten Rand: das stellst du selbst ein. Macht Pro selbst ist grau: darum kümmert sich Pro.
- **Nur was für dich gilt.** Zeilen, die nicht zu deinem Land, deinem Vertrag oder deiner Installation gehören, siehst du nicht, auch nicht über das Suchfeld. In Vertrag und Preise zeigt **Alles zeigen**, ganz unten, sie an, bis du das Fenster schließt.
- **Zurück auf Standard** gilt je Block, zum Beispiel nur für die Reserve. Es steht unten in jeder Kachel, nur mit den Blöcken, bei denen es etwas zurückzusetzen gibt, und bei jedem Block steht genau, was zurückgesetzt wird. Gibt es nichts zurückzusetzen, steht dort nur „Alles steht auf Standard.“. Der Block, der auch löscht, was Pro gelernt hat (Null am Zähler), ist rot und steht hinter Mehr. Bei deinem Vertrag verschwinden dann die Preise, die du selbst eingetragen hast. Deine Sensoren, dein Lieferant, das Startdatum und die Spitzenleistung deiner Module bleiben stehen, und auch, welche Batterien Pro steuern darf.
- **Zuerst eine Frage.** Eine Schaltfläche, die auf einmal etwas ändert, hat einen orangefarbenen Rand. Nach dem Tippen zeigt Pro zuerst, was sich ändert, von alt nach neu, zum Beispiel „Ein- oder Zweitarif: Zweitarif wird Eintarif“. Es passiert erst nach Ja; Abbrechen ändert nichts. Ein roter Rand bedeutet, dass es sich nicht rückgängig machen lässt.
- **Rückgängig machen.** Ein normaler Schalter, eine Auswahl, Plus oder Minus gilt sofort. Unten im Fenster steht dann etwa 10 Sekunden, was sich geändert hat, mit der Schaltfläche **Rückgängig machen**. Tippst du schnell hintereinander auf Plus oder Minus, gehst du auf einmal zum Wert vor dem ersten Tippen zurück. Die Schaltfläche kommt erst, wenn die Änderung wirklich gelungen ist. Lehnt Home Assistant eine Änderung ab oder ist die Verbindung weg, steht unten auf dem Bildschirm „Nicht geändert“ mit dem Grund.
- **Eine Zahl eintippen.** Tippe auf die Zahl. Die Einheit steht hinter dem Feld. Eine Zahl, die nicht stimmen kann, wird nicht gesendet: das Feld bleibt offen, mit rotem Rand und dem Satz, was möglich ist, zum Beispiel „Gib eine Zahl von 0 bis 100 kWp ein.“. Sieht sie nach einer anderen Einheit aus, fragt Pro nach, zum Beispiel „Meinst du 7,7 kWp (7.700 Wp)?“. Pro rechnet sie nie von selbst um. Schließt du das Fenster sofort, verarbeitet Pro zuerst, was du eingetippt hast.
- **Steuern ausschalten** fragt zuerst, in der Schaltflächenleiste, bei Steuern und Regeln und pro Batterie. Pro steuert dann nicht mehr und gibt die Batterie an ihre eigene Regelung zurück.
- **Experimente** haben einen blauen Rand und sind standardmäßig aus. Sie stehen zusammen in der Kachel [Experimente](#experimente).
- **Das (i)** hinter einer Zeile erklärt sie.

<p align="center"><img src="screenshots/de/04-expert.webp" width="95%" alt="Einstellungen, eine Kachel mit mehr Zeilen"></p>

**Die zweite Zeile unter dem Namen.** Bei vielen Einstellungen steht eine ruhige zweite Zeile mit dem, was Pro sicher weiß. Das kommt aus einem Sensor, aus der Integration oder aus einer eigenen Messung von Pro. Weiß Pro es nicht sicher, steht dort nichts: Pro schätzt nicht. Seriennummern und Zählernummern stehen dort nie. Du siehst zum Beispiel:

- beim Stromzähler: Marke und Modell, wie oft ein neuer Wert kommt und die DSMR-Version;
- bei der Solaranlage: die Spitzenleistung, und woher diese Zahl kommt;
- bei der Solarprognose: den Namen der Quelle, was sie heute und morgen erwartet und wann sie aktualisiert wurde;
- bei einer Batterie: Marke und Modell, Kapazität, Firmware, die Integration, die sie ausliest, die Phase und die gemessene Reaktionszeit;
- beim Auto: Marke und Modell der Ladestation, ob das Auto gerade lädt und mit welcher Leistung;
- bei den Preisen: die Quelle, und bis wann die Preise bekannt sind;
- beim Anschluss: wie viele Phasen dein Zähler misst;
- bei den Benachrichtigungen: die letzte Benachrichtigung, mit der Uhrzeit;
- beim System: die Version, die letzte Sicherung und die verbundenen Apps.

### Batterien (Einstellungen)

<p align="center"><img src="screenshots/de/20-batterijen-tegel.webp" width="40%" alt="Einstellungen, Batterien"></p>

**Sofort sichtbar.** Je Batterie siehst du, wie viel nutzbar ist, was sie jetzt tut, was Pro sie tun lässt und die Zelltemperatur. Unter **Alle Zahlen** steht eine Tabelle: was jetzt gilt (niedrigster und höchster Ladestand, Lade- und Entladeleistung), der Stand, bei dem Pro mit dem Entladen aufhört, der Verschleiß der letzten 30 Tage und die durchschnittliche tatsächliche Lade- und Entladeleistung. Mit Battery Capacity Pro stehen dort auch die Zyklen, die echte Kapazität und der Zustand. Gleiche Batterien kannst du zusammen oder einzeln einstellen.

- **Steuern an oder aus.** Pro steuert eine Batterie erst, wenn du das bestätigst. Ist ihre Steuerung in der Integration ausgeschaltet, steht hier der Knopf **Aktivieren**. Kennt Pro ein Gerät noch nicht, macht er hier einen Vorschlag, den du übernehmen oder melden kannst.
- **Niedrigster und höchster Ladestand.** Ein Balken je Batterie, mit der Untergrenze, der Reserve, der Marge und dem, was frei nutzbar ist. Verschiebe den niedrigsten und den höchsten Ladestand, dann siehst du sofort, was das bewirkt. Der niedrigste Ladestand ist nur der Wert der Batterie selbst. Was du einstellst, steht da. Eine Reserve und eine Sicherheitsmarge kommen einmal obendrauf. Hast du eine davon oder beide, sagt eine Zeile unter dem Balken, wie viel das jetzt ist, zum Beispiel „Darüber hält Pro noch 0,5 kWh Reserve und 0,1 kWh Sicherheitsmarge zurück, für alle Batterien zusammen.“ Bei einer dynamischen Reserve ist das die Reserve von diesem Moment. Wo Pro genau mit dem Entladen aufhört, steht unter Alle Zahlen. Eine Marstek Venus E meldet ab Werk 12 % als niedrigsten Ladestand. Pro rechnet bei ihr mit 11 % als niedrigstem Ladestand statt mit 12 %, auch wenn sie nichts meldet. Eine Sicherheitsmarge oder Reserve kommt noch obendrauf. Meldet die Batterie mehr als 12 %, dann gilt das. Trägst du selbst einen Wert ein, bleibt er gültig; bei einer Venus E, die 12 % meldet, darf er auch 11 % sein, nicht niedriger. Bleibt die Batterie doch bei 12 % stehen, ist das in Ordnung: Pro sieht sie als leer an, bis sie wieder geladen wurde, und eine andere Batterie übernimmt. Pro ändert nichts an der Batterie selbst.
- **Reserve für alle Batterien zusammen.** Fest oder dynamisch, siehe unten.

**Eine Batterie pausieren.** Nutzt du eine Batterie eine Zeit lang nicht oder willst du sie abklemmen, dann pausiere sie unten auf ihrer Karte mit **Pausieren**. Pro steuert sie dann nicht mehr, rechnet sie nicht in den Plan ein und meldet nichts über sie, auch nicht, wenn sie nicht erreichbar ist. Deine Einstellungen und Zahlen bleiben erhalten. Die Batterie folgt danach ihrem eigenen Modus; soll sie ganz aus sein, schalte sie selbst aus, sobald „pausiert“ dasteht. Abklemmen ist meist nicht nötig: Solange eine Batterie angeschlossen bleibt, kann sie sich oft selbst in gutem Zustand halten. Sieh in der Anleitung deiner Batterie nach, was dort gilt. Mit **Wieder einschalten** macht sie wieder mit, ohne dass Pro erneut um Erlaubnis fragt. Sind alle Batterien pausiert, macht Pro keinen Plan; das Lernen deines Verbrauchs läuft weiter.

<p align="center"><img src="screenshots/de/17-reserve.webp" width="60%" alt="Reserve für alle Batterien zusammen"></p>

**Die Reserve: fest oder dynamisch.** Fest (der Standard) behält die Zahl, die du einträgst, jeden Tag. Dynamisch: jeden Abend zu Beginn der Talzeit legt Pro die Reserve für diese Nacht und den nächsten Tag aus der morgen erwarteten Sonne fest. Genug Sonne, um die Batterie ganz zu füllen: 0,3-mal deine Zahl. Fast keine Sonne: 1,2-mal deine Zahl. Dazwischen folgt sie. Nie über 80 % der Batterie und nie unter ihrem eigenen Mindestniveau. Ist deine Reserve 0 kWh, tut Dynamisch nichts. Das Fenster Batterien und der Bericht sagen „Reserve heute Nacht x % (morgen y kWh Sonne erwartet)“. Ohne Spitzenregel geht Pro nicht unter die Reserve. Mit der Spitzenregel (Flandern) geht die Spitzenkappung immer vor und darf die Reserve nutzen: die Reserve ist dann für die Spitze da und für nichts anderes (nicht für das Haus, Null am Zähler, Einspeisen oder das Auto).

**Mehr.**

- **Lade- und Entladeleistung begrenzen**, je Batterie.
- **Sicherheitsmarge**: Strom, den Pro immer in der Batterie lässt, zusätzlich zum niedrigsten Ladestand und zur Reserve. Stelle sie auf 0, wenn du alles nutzen willst. Die Zahl gilt für alle Batterien zusammen. Mit der Spitzenregel (Flandern) darf nur die Spitzenkappung ihn trotzdem nutzen.
- **Zu warm ab**, siehe unten.
- **Wartungsladung**: ab und zu ganz leer und danach ganz voll, siehe [04](04-maintenance.de.md#wartungsladung).
- **Verschleiß einrechnen**, mit dem Betrag pro kWh, siehe [03](03-how-it-works.de.md#verschleiß-einrechnen).
- **Batterien hinzufügen oder entfernen**: auch ein Gerät eines Modells, das Pro nicht kennt.

**Zu warm ab.** Das funktioniert auch, wenn das Abwechseln aus ist. Du siehst die Zeile, wenn es zwei oder mehr Batterien gibt und mindestens eine eine Temperatur meldet; sie wirkt, wenn Pro mindestens zwei davon steuert. Wähle 30 bis 45 °C (Standard 35). Wird eine Batterie wärmer, wird sie entlastet: Die anderen gesteuerten Batterien übernehmen ihre Arbeit, auch eine Batterie ohne Sensor. Sie kommt zurück unter der Grenze minus 5 Grad (Standard 30 °C), und zwischen zwei Wechseln liegen mindestens 30 Minuten. Pro liefert dadurch nie weniger: Ist die Nachfrage zu groß, arbeiten die Batterien weiter zusammen.

**Macht Pro selbst.** Je Batterie das Modell und die Version, die Kapazität, die Garantie, den Standby-Verbrauch und den gemessenen Wirkungsgrad, dazu die Leistung für eine Batterie, die sie nicht meldet.

<p align="center"><img src="screenshots/de/06-batterij.webp" width="50%" alt="Was Pro je Batterie weiß"></p>

<p align="center"><img src="screenshots/de/07-batterijprofielen.webp" width="50%" alt="Modell und Version je Batterie"></p>

Unbekanntes steht als „unbekannt, eintragen“ da; so eine Zeile rückt von selbst ganz nach oben in der Kachel. Kann Pro die Version einer Batterie nicht auslesen, wählst du sie bei **Modell und Version** selbst (zum Beispiel v1, v2 oder v3 bei einer Venus E). Dort sagst du bei Bedarf auch, ob Plus Laden oder Entladen bedeutet.

### Vertrag und Preise

<p align="center"><img src="screenshots/de/03-standaard.webp" width="95%" alt="Einstellungen, Vertrag und Preise"></p>

Pro fragt nur, was es nicht wissen kann. Alles über Verträge steht in [08](08-contracts.de.md).

- **Drei Fragen.** Dein Lieferant (wähle aus der Liste oder tippe selbst einen Namen), die Art des Vertrags mit drei Schaltflächen (**Dynamisch**, **Variabel** oder **Fest**) und das Startdatum. Weiß Pro nicht sicher, welche Art du hast, fragt es danach und trägt nichts ein.
- **Was Pro weiß.** Darunter steht ein Feld mit dem, was du jetzt je kWh zahlst und zurückbekommst, und woraus das besteht. Hast du einen Bonus oder ändert sich etwas am 1. Januar, steht das auch dort. Ein grüner Haken bedeutet, dass alles ausgefüllt ist. Fehlt noch etwas, steht dort, was. Hast du Werte deines Lieferanten geändert, nennt das Feld sie.
- **Was Pro noch fragt.** Bei einem festen oder variablen Vertrag: Ein- oder Zweitarif, dein Preis und deine Einspeisevergütung. Bei einem dynamischen Vertrag nur, was das Profil nicht weiß, meistens der **Einkaufsaufschlag**. Ohne Profil auch, wonach deine Einspeisung bezahlt wird.
- **Stimmt etwas nicht?** Hier stehen nur die Zeilen, die zu deinem Land, deinem Vertrag und deinem Lieferanten gehören, mit dem Wert deines Lieferanten schon eingetragen. Hast du einen geändert, setzt eine Schaltfläche bei dieser Zeile ihn auf den Wert des Lieferanten zurück. **Erneut anwenden** setzt das ganze Profil zurück.
- **Macht Pro selbst:** die Preisquelle, was der Preis enthält, MwSt., Energiesteuer und Land.

### Zähler und Solar

<p align="center"><img src="screenshots/de/05-sensoren.webp" width="80%" alt="Einstellungen, Zähler und Solar"></p>

**Sofort sichtbar:** der Stromzähler, die Solaranlage und die Solarprognose für heute und morgen. Bei jeder Zeile steht, was sie jetzt meldet, woher es kommt und ob es aktuell ist. Stimmt ein Sensor nicht, wähle einen anderen oder lass Pro erneut suchen. Die Liste zeigt höchstens zehn Sensoren, die gut passen; mit **In allen Sensoren suchen** siehst du den Rest. Der jetzige Sensor bleibt stehen, bis du wirklich einen anderen wählst, auch beim ersten Start.

- **Die DSMR-Version deines Stromzählers.** Das ist die Version der P1-Schnittstelle niederländischer und belgischer Zähler, zum Beispiel DSMR 5.0 oder DSMR 4.2. Pro zeigt sie, wenn die Integration deines Zählers sie liefert. Das ist so bei den meisten P1-Lesern, auch bei denen von HomeWizard und Zonneplan. Die eigene DSMR-Integration von Home Assistant liefert sie nur bei belgischen Zählern. Hat die Integration diesen Sensor ausgeschaltet, steht dort „DSMR-Version: in der Integration aus“ mit dem Knopf **Aktivieren**. Pro schaltet ihn nie von selbst ein. Hast du den Sensor selbst ausgeschaltet oder gibt es ihn nicht, steht dort nichts.
- **Die Spitzenleistung deiner Solaranlage**, in kWp. 1.000 Wp sind 1 kWp: 12 Module mit 430 Wp sind 5,16 kWp. Sie steht auf dem Angebot oder der Rechnung deiner Module. Kennt die Solarprognose sie schon, schlägt Pro diese Zahl vor und du bestätigst sie. Sonst steht dort ein ruhiges „eintragen“. Du darfst sie leer lassen. Außerhalb Deutschlands dient sie nur zur Anzeige: sie ändert nichts an dem, was Pro rechnet. In Deutschland rechnet Pro damit, für die Einspeisegrenze und um eine unmögliche Solarmessung zu erkennen.

**Mehr:** ein eigener Zähler und Solarsensor, falls EMS ausfällt (zu sehen, wenn das EMS an ist oder wenn du einen gewählt hast).

### Steuern und Regeln

<p align="center"><img src="screenshots/de/09-regels.webp" width="50%" alt="Einstellungen, Steuern und Regeln"></p>

**Sofort sichtbar.** Steuern oder Schatten (steht auch in der Schaltflächenleiste), Laden aus dem Netz, für später halten, Entladen nach Plan, Einspeisen aus der Batterie, Null am Zähler, die gewünschte Netzleistung (Standard 0 W; nur änderbar, wenn Null am Zähler an ist) und Abwesend.

**Abwesend**: wähle 1 bis 21 Tage. In diesen Tagen lernt Pro deinen normalen Verbrauch nicht dazu, die Tage zählen nicht für die Empfehlung, und danach geht der Schalter von selbst aus. Vergessen einzuschalten? Unter dem Schalter nimmt „Vergangene Tage angeben“ einen ersten und letzten Tag (höchstens 35 Tage zurück): diese Tage bleiben außerhalb von allem, was Pro lernt, und Pro baut das Hausprofil ohne sie neu auf.

**Mehr.** Die Stundenhistorie aufbewahren, für die Tabelle im Bericht. Und unten die rote Schaltfläche **Zurück auf Standard** für Null am Zähler: sie setzt die Einstellungen zurück und löscht, was Pro gelernt hat; Pro beginnt dann neu zu lernen. Pro fragt immer zuerst.

**Macht Pro selbst.**

- **Preisunterschied zum Entladen**: wie viel Preisunterschied nötig ist, bevor sich Laden oder Entladen nach Preis lohnt. Das ist der gemessene Umwandlungsverlust deiner Batterie plus 2 Cent je kWh Mindestvorteil, plus der Betrag für Verschleiß, wenn du ihn einrechnen lässt. Pro rechnet das selbst aus; du kannst es nur lesen. Siehe [03](03-how-it-works.de.md#der-preisunterschied-zum-entladen).
- **Feineinstellung von Null am Zähler**: die sieben Werte der Regelung, mit dem, was Pro gelernt hat. Pro stellt sie selbst ein.

### E-Auto und Großverbraucher

**Sofort sichtbar.** Unter **Auto**:

- **Das Auto berücksichtigen**: an oder aus.
- **Wie Pro sieht, dass das Auto lädt**: mit dem Leistungssensor deiner Ladestation oder mit einem Ein/Aus-Sensor, einem Schalter oder einem Schalter-Helfer (binary_sensor, switch oder input_boolean). An muss bedeuten, dass das Auto wirklich lädt; bleibt ein Schalter immer an, entlädt die Batterie nicht und der Leistungssensor ist die bessere Wahl. Pro liest den Schalter nur und bedient ihn nie. Wählst du Leistung, bleibt dein Ein/Aus-Sensor gespeichert: mit Ein/Aus nutzt Pro ihn wieder. Darunter steht, wie Pro es jetzt sieht. Mit dem Ladestationssensor nimmt Pro auch den Verbrauch des Autos aus dem Hausverbrauch heraus.
- **Während das Auto lädt**: **Nicht entladen** (Standard) oder **Haus aus der Batterie**. Bei der zweiten Wahl lädt das Auto aus dem Netz und die Batterie liefert nur, was das Haus ohne das Auto verbraucht.

Unter **Wärmepumpe**: der **Wärmepumpensensor**. Wähle den Leistungssensor deiner Wärmepumpe, dann siehst du, was sie verbraucht, auch getrennt im Fenster Messwerte. Das zählt zum Hausverbrauch. Pro regelt damit (noch) nichts.

**Mehr:** wann es als Laden zählt (ab und unter wie viel Watt, und wie lange; nur wenn Pro auf die Leistung schaut), und ein eigener Ladestationssensor, falls EMS ausfällt.

### Benachrichtigungen

<p align="center"><img src="screenshots/de/19-meldingen.webp" width="80%" alt="Einstellungen, Benachrichtigungen"></p>

**Sofort sichtbar:** die Telefone, die eine Meldung bekommen, mit einer Testmeldung, und das tägliche Update mit der Uhrzeit. **Mehr:** ein Schalter je Benachrichtigungstyp.

Pro meldet ein Problem einmal, nach einer Wartezeit, und meldet es wieder, wenn es vorbei ist. Nach einem Neustart von Home Assistant bleibt Pro eine Viertelstunde still, weil dann noch alles startet. Beginnt etwas anderes deine Batterie zu steuern, erfährst du das sofort. Vier Typen, die du kennen solltest:

- **Steuern gestoppt**: Etwas anderes hat eine Batterie geändert, und Pro hört auf zu steuern, damit nicht zwei gleichzeitig steuern. Die Meldung sagt, was sich geändert hat. Bleibt es danach 10 Minuten ruhig, fragt Pro, ob es wieder steuern darf, mit den Schaltflächen **Ja, übernehmen** und **Nein, so lassen**. Dieselbe Frage steht in der Übersicht.
- **Pro steuert keine Batterie**: Steuern ist an, aber 10 Minuten lang wird keine Batterie gesteuert. Die Meldung nennt je Batterie den Grund, siehe [Probleme lösen](05-troubleshooting.de.md#pro-steuert-keine-batterie). Fällt bei einer deiner Batterien die Steuerung weg, meldet Pro auch das. Nicht, wenn du den Schalter dieser Batterie selbst ausgeschaltet hast.
- **Batterie folgt Pro nicht**: Eine gesteuerte Batterie tut 5 Minuten lang etwas anderes, als Pro verlangt, oder steht still, obwohl sie arbeiten kann. Pro versucht es zuerst dreimal. Ist eine Batterie voll, leer oder zu kalt, bekommst du diese Meldung nicht. Prüfe, ob ein CT, die App des Herstellers oder eine andere Regelung eingeschaltet ist.
- **Ersparnis unter Null am Zähler**: die letzten zwei Tage zusammen mehr als 0,10 Euro teurer als Null am Zähler. Der Wert der gespeicherten Ladung zählt mit, sodass ein Tag, an dem Pro Ladung im Speicher hielt, nicht teurer aussieht. Ein Tag mit einer Wartungsladung zählt nicht mit, denn die kostet absichtlich etwas mehr.

### Anschluss

<p align="center"><img src="screenshots/de/08-aansluiting.webp" width="50%" alt="Einstellungen, Anschluss"></p>

- **Hauptsicherung** (je Phase): wähle einen Wert oder trage selbst 6 bis 250 A ein. Solange du nichts wählst, rechnet Pro mit 25 A. Ein höherer Wert zählt erst, nachdem du bestätigt hast, dass du für eine sichere Installation verantwortlich bist; ein niedrigerer zählt sofort.
- **Flandern: Kapazitätstarif und Spitzenkappung**: zwei Schalter beieinander, mit der höchsten Spitze dieses Monats und der Grenze jetzt. Du siehst sie in Belgien; sonst findest du sie mit dem Suchfeld.
- **Mehr**: an welcher **Phase** jede Batterie hängt: 1, 2, 3 oder **Weiß nicht** (siehe [03](03-how-it-works.de.md#phasenüberwachung)). Für Flandern auch der Tarif pro kW, deine eigene Bezugsgrenze und ein Sensor für die Monatsspitze.
- **Macht Pro selbst**: die **Anzahl Phasen**. Weiß nicht (Pro schaut selbst auf den Zähler), 1 oder 3. Hier steht auch die **Phasenüberwachung**: was Pro verwendet und ob er gerade begrenzt.

### System

**Sofort sichtbar:** Mit dem EMS verbinden (steht auch in der Schaltflächenleiste, siehe [07](07-ems.de.md)) und die Sicherung erstellen oder wiederherstellen (siehe [04](04-maintenance.de.md#sicherung)).

**Mehr:** den ersten Start erneut durchlaufen und die Feineinstellung zurück zum Standard. Beim erneuten ersten Start sucht Pro, was er selbst finden kann, und fragt nur den Rest; was du eingestellt hast, bleibt, bis du es selbst änderst.

**Die Farben.** Mit einem dunklen Theme in Home Assistant ist Pro dunkelblau: die Karten, die Fenster, die Diagramme und der Bericht sowie der Hintergrund seines eigenen Dashboards. Dein Theme selbst ändert sich nicht, und andere Dashboards behalten ihren Hintergrund. Magst du lieber die Farben deines Themes? Dann schalte unter Mehr **Den Farben von Home Assistant folgen** ein. Bei einem hellen Theme macht es keinen Unterschied.

### Experimente

<p align="center"><img src="screenshots/de/18-experimenten.webp" width="50%" alt="Einstellungen, Experimente"></p>

Neue Funktionen zum Ausprobieren. Sie funktionieren, können sich aber noch ändern. Gefällt dir eine nicht, schalte sie einfach wieder aus. Auf der Kachel steht, wie viele an sind. Jedes Experiment hat einen eigenen Block mit blauem Rand, mit allem, was dazugehört, und ist standardmäßig aus.

**Auto aus Heimspeicher.** Das Auto lädt nachts aus dem Heimspeicher, wenn die Sonne ihn am nächsten Tag wieder auffüllt. Der Schalter ist standardmäßig aus und bestimmt auch, ob die Schaltfläche im Menü steht. Hier stellst du auch das Nachtfenster ein (von und bis, Standard 23:00 bis 07:00; unabhängig von deinen Niedertarifzeiten). Steht Pro auf Steuern, lässt Pro den Heimspeicher in diesem Nachtfenster wirklich für das Haus und das Auto entladen. Das Fenster zeigt, wie viele kWh für das Auto frei sind, in welchen Stunden, die höchste Leistung und was in jeder Viertelstunde passiert. Ist das Experiment aus oder steht Pro im Schatten, rechnet Pro nur. Hast du kein Auto (keine Ladestation und kein EV-Control Pro), ist die Schaltfläche nicht da, rechnet Pro dafür nichts und teilt nichts. Kommt später eine Ladestation oder EV-Control Pro dazu, kommt alles von selbst zurück. Siehe [07](07-ems.de.md#experiment-auto-aus-dem-heimspeicher).

<p align="center"><img src="screenshots/de/21-auto-uit-thuisbatterij.webp" width="95%" alt="Auto aus dem Heimspeicher (Experiment)"></p>

**Batterien abwechseln.** Das ist ein Experiment und deshalb standardmäßig aus. So wenige Batterien wie möglich arbeiten gleichzeitig; dieser Schalter entscheidet nur, welche Batterie vorangeht. Bei **Pro halbe Stunde** schaut Pro jede halbe Stunde auf den Ladestand: Beim Entladen geht die vollste voran, beim Laden die leerste. Wähle das, wenn du viele kleine Batterien hast, die nicht gleich schnell leer werden. Bei **Pro Tag** und **Pro Woche** wechseln sie sich ab. Beim Entladen wechselt die Reihenfolge nur zwischen Batterien mit gleicher Leistung; die niedrigste Leistung geht voran.

Geht etwas bei dir noch nicht, steht in einer Zeile, was dafür nötig ist: Auto aus Heimspeicher funktioniert, wenn Pro weiß, wann das Auto lädt (mit einem Ladestationssensor oder mit EV-Control Pro), Batterien abwechseln mit zwei oder mehr Batterien.

### Meine Installation prüfen

Diese Zeile steht über den Kacheln. Tippe darauf, dann siehst du je Teil grün, orange oder rot mit kurzer Erklärung und wo du es behebst: P1-Zähler, Preisquelle und Vertrag, Solarprognose, je Batterie Lesen und Steuern, Phase (bei drei Phasensensoren), Meldungen und die EMS-Verbindung. Darunter stehen alle Quellen, mit der Herkunft jeder Messung und ob sie aktuell ist. Es wird nur angesehen; der Knopf **Aktivieren** ist für deaktivierte Entitäten.

## Spitze (Flandern)

**Du siehst:** die Viertelstundenleistung, die Monatsspitze und die Grenze, unter der Pro zu bleiben versucht. Die Schaltfläche gibt es nur, wenn Flandern an ist.

**Du tust:** öffne die Einstellungen, wähle die Kachel **Anschluss** und schalte den Kapazitätstarif ein. Öffne dort **Mehr** für deine eigene Grenze und den Tarif pro kW.

## Kapazität

<p align="center"><img src="screenshots/de/13-capaciteit.webp" width="60%" alt="Kapazität"></p>

Ein Tag zählt, wenn mindestens 80 % seiner Viertelstunden vorliegen. Auf dem Bildschirm schaust du höchstens 3 Jahre zurück; etwa 5 Jahre werden gespeichert und exportiert.

**Du siehst:** wie viel Speicher verfügbar war und wie viel nötig, und je Zeitraum, wie gut deine Batterie passt. Unter dem Diagramm stehen die Zahlen des neuesten Zeitraums. Eine Kachel zeigt, was nötig war, was deine Batterie liefern konnte und was sie einbrachte; hätte eine andere Größe mehr eingebracht, steht dieser Betrag dahinter. Die Sätze darunter sagen auch, an wie vielen Tagen weniger verfügbar war als benötigt, und an wie vielen Tagen der beste Plan weniger als 85 % der Batterie nutzte. Der beste Plan ist der Tag im Nachhinein neu berechnet, mit dem echten Verbrauch, der echten Sonne und den echten Preisen. An einem Tag kann beides stimmen: Es wurde viel benötigt, aber die ganze Batterie zu nutzen ging nicht oder lohnte sich nicht.

**Du tust:** nutze es als Hilfe bei der Frage, ob mehr oder weniger Speicher sinnvoll ist. Die Zahlen werden besser, je mehr Tage Pro kennt.

Weiter: [03 · So funktioniert es](03-how-it-works.de.md)
