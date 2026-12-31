# 06 · Verträge

*[Zurück zur README](../README.de.md) · English: [06-contracts.md](06-contracts.md) · Nederlands: [06-contracts.nl.md](06-contracts.nl.md)*

## Wo du es einträgst

Öffne die Einstellungen und wähle die Kachel **Vertrag und Preise**. Dort stehen dein Lieferant, die Art des Vertrags (Dynamisch, Variabel oder Fest) und das Startdatum. Darunter steht, was du jetzt zahlst und zurückbekommst, und was noch fehlt. Kennt Pro deinen Vertrag nicht, steht dort auch, welche Werte noch Startwerte von Pro sind. Stimmt einer zufällig, tippe auf **Ja, das stimmt**. Ist dein Vertrag anders, öffne **Stimmt etwas nicht?**. Was Pro selbst einträgt (Preisquelle, was der Preis enthält, MwSt., Energiesteuer und Land), steht unter **Macht Pro selbst**. Ein gewählter Lieferant setzt die Anfangswerte. Die Art des Vertrags trägt Pro nur ein, wenn sie bei diesem Lieferanten sicher ist; sonst wählst du sie selbst. Prüfe sie immer mit deinem eigenen Vertrag.

Wechselst du die Vertragsart, stellt Pro die dazugehörigen Regeln um.

## Dynamischer Vertrag

- **Faktor auf den Marktpreis:** rechnet dein Vertrag mit dem Marktpreis mal einem Faktor, trage ihn unter Stimmt etwas nicht? ein, bei **Welchen Teil des Börsenpreises du zahlst** und **Welchen Teil des Börsenpreises du zurückbekommst** (1 = der ganze Börsenpreis). Wirkt nur, wenn die Preisquelle den reinen Marktpreis liefert.
- **Preis:** Pro sucht die Preisquelle selbst (Nord Pool und andere Quellen mit einer Preisliste in einem Sensor). Willst du eine andere, wähle sie bei Macht Pro selbst, **Preisquelle**.
- **Was der Preis enthält:** ohne MwSt., mit MwSt. oder All-in. Das steht unter Macht Pro selbst.
- **MwSt., Aufschlag und Energiesteuer:** Pro trägt die MwSt. und die Energiesteuer deines Landes ein; der Aufschlag heißt **Einkaufsaufschlag** und steht in deinem Vertrag. Weiß Pro ihn nicht von deinem Lieferanten, ist die Zeile sofort sichtbar. Ist etwas schon im Preis, lass das Feld auf 0.
- **Einspeisung:** was du je kWh zusätzlich bekommst oder verlierst, ein Prozentsatz oder ein Bonus, wenn dein Vertrag ihn hat. Jeder dieser Teile hat eine eigene Zeile unter Stimmt etwas nicht?

## Lieferantenprofile

Wählst du deinen Lieferanten, setzt das Profil alle Teile des Vertrags auf einmal auf die Startwerte dieses Lieferanten (Stand 22.12.2026). Vergleiche sie mit deinem eigenen Vertrag; ein Wert, den du selbst änderst, bleibt deiner. Bei manchen Lieferanten steht dabei, dass der Betrag nicht sicher ist: der Lieferant nennt ihn nicht öffentlich oder die Quellen unterscheiden sich.

- **Ab dem 1.1.2027** ändert sich ein Teil der Profile. Wer ein Profil wählt oder auf **Erneut anwenden** tippt, behält bis einschließlich 31.12.2026 die alten Werte und rechnet danach von selbst mit den neuen.
- **Hast du das Profil schon benutzt?** Dann ändert Pro nichts, und du bekommst einmal eine Meldung mit dem, was sich ändert. Du übernimmst es mit **Erneut anwenden**, unter Stimmt etwas nicht? Das setzt alle Werte des Profils zurück, auch einen Wert, den du selbst geändert hast.
- **Zonneplan:** ab dem 1.1.2027 ist die Einspeisung der reine Marktpreis ohne MwSt. Zwischen Sonnenaufgang und Sonnenuntergang, bis 7500 kWh pro Jahr, kommt die Einkaufsvergütung ohne MwSt. (1,65 Cent) dazu, und 10 Prozent auf die Summe, wenn sie positiv ist. Von 2027 bis einschließlich 2029 bekommst du mindestens die Hälfte von Marktpreis plus Einkaufsvergütung, außer wenn der Marktpreis negativ ist. Das gilt von selbst.

## Die Saldierung endet am 1.1.2027 (Niederlande)

Bis einschließlich 31.12.2026 bekommst du bei der Saldierung (niederländisch: salderen) die Energiesteuer auf deine Einspeisung zurück, bis zu deinem eigenen Verbrauch. Ab dem 1.1.2027 geht das nicht mehr. Dein Lieferant vergütet dann bis 2030 mindestens 50 Prozent des reinen Liefertarifs (der Preis ohne Energiesteuer und MwSt.). Selbst zu verbrauchen, was du erzeugst, bringt ab dann mehr. Pro rechnet jede Viertelstunde mit den Regeln dieses Tages, auch in einem Plan über den Jahreswechsel. Hast du einen festen Vertrag, prüfe, ob dein Einspeisepreis 2027 anders wird, und passe ihn unter **Vertrag und Preise** an.

Was du genau zurückbekommst und was Pro damit macht, mit Beispielen, steht in [05 · Probleme lösen](05-troubleshooting.de.md#die-saldierung-in-den-niederlanden-ist-beendet-was-bekomme-ich-noch-zurück-und-was-macht-pro-damit).

## Fester Vertrag

Wähle Ein- oder Zweitarif und trage deinen Preis (oder deinen Normal- und Niedertarif) und deine Einspeisevergütung ein. Die Niedertarifzeiten stehen auf dem Standard deines Landes; beim Zweitarif wählst du andere Zeiten unter Stimmt etwas nicht?, bei **Niedertarifzeiten von und bis** (zum Beispiel Niedertarif ab 21:00). Wochenende und Feiertage folgen deinem Land. Bei einem festen Vertrag tut Pro dasselbe wie Null am Zähler, außer wenn dein Auto lädt, bei der Spitzenkappung und bei der Wartungsladung. Für einen variablen Vertrag gilt dasselbe; ändert sich dein Preis, trage den neuen ein.

**Einspeisung folgt der Börse.** Manche festen Verträge zahlen einen Einspeisepreis, der der Börse folgt. Schalte unter Stimmt etwas nicht?, bei **Wonach deine Einspeisung bezahlt wird**, **Fester Vertrag: folgt der Börse** ein (Standard aus). Trage danach bei **Welchen Teil des Börsenpreises du zurückbekommst** den Faktor ein (Standard 1,00) und bei **Betrag dazu oder ab bei Einspeisung** den Aufschlag in Cent pro kWh (darf negativ sein). Pro rechnet dann jede Viertelstunde: Marktpreis (ohne MwSt.) mal Faktor plus Aufschlag. Beispiel: Faktor 0,94 und Aufschlag −1,133 ct. Der Preis, den du für den Strombezug aus dem Netz zahlst, bleibt fest. Ist das Ergebnis negativ, speist die Batterie nicht ein und der Solarüberschuss geht in die Batterie.

## Eigene Preissensoren

Für einen Vertrag, den Pro noch nicht kennt. Öffne die Einstellungen, wähle die Kachel **Vertrag und Preise** und öffne dort **Stimmt etwas nicht?**. Bei **Eigene Preissensoren, für Bezug und Einspeisung** wählst du einen Sensor für den Bezugspreis, für den Einspeisepreis oder für beide (standardmäßig leer). Ein gewählter Sensor ersetzt Pros eigene Berechnung für diese Seite. Der Preis gilt so, wie der Sensor ihn liefert, alles inklusive: Pro rechnet keine Steuer, keinen Aufschlag, keinen Bonus und keine MwSt. dazu. Pro braucht die Preise im Voraus, also muss der Sensor sie in seinen Attributen haben (eine Liste pro Stunde oder Viertelstunde für heute und morgen, wie Nord Pool und ENTSO-e; EUR/kWh, ct/kWh und EUR/MWh werden umgerechnet). Hat der Sensor keine Preise im Voraus, nutzt Pro ihn nicht, meldet im Briefing "Dieser Sensor liefert keine Preise im Voraus, wähle einen anderen" und rechnet wie gewohnt. Eine Viertelstunde, die der Sensor nicht nennt, rechnet Pro ebenfalls wie gewohnt. Es funktioniert bei einem dynamischen und einem festen Vertrag; bei einem festen Vertrag geht der Einspeisesensor vor "folgt der Börse". Bei negativem Einspeisepreis speist die Batterie nicht ein und der Solarüberschuss geht in die Batterie. Das Briefing zeigt, welche Preise aus einem eigenen Sensor kommen.

## Land

Das Land bestimmt MwSt., Niedertarifzeiten und Feiertage. Automatisch folgt dem Land von Home Assistant. Du findest es unter Vertrag und Preise, Macht Pro selbst, **Land**.

- **MwSt. auf Strom für einen Haushalt:** Niederlande 21 %, Belgien 6 %, Deutschland 19 %, Österreich 20 %. Eine neue Installation beginnt damit.
- **Energiesteuer pro kWh ohne MwSt.:** Niederlande 0,09161 (2026) und 0,08802 (2027), Belgien 0,0422 und 0,0392, Deutschland 0,04996 und 0,03721 (Stromsteuer plus die drei Umlagen), Österreich 0,001 und 0,015. Eine neue Installation bekommt den Betrag des Jahres und folgt ihm am 1. Januar. Ein eigener Betrag bleibt stehen.
- **Zurück auf Standard** bei Macht Pro selbst setzt die MwSt. auf die deines Landes und leert die Energiesteuer. Leer heißt: Pro folgt seiner eigenen Tabelle, je Land und je Jahr. Vor 1.2.0 setzte diese Schaltfläche die Energiesteuer auf 0 und die MwSt. auf 21 %. Hast du sie damals benutzt, tippe noch einmal darauf; Pro zeigt zuerst, was sich ändert.
- **Hattest du Pro schon in Belgien, Deutschland oder Österreich?** Dann behält Pro den Betrag, mit dem es rechnete (oft 0), und du bekommst einmal eine Meldung mit dem Vorschlag. Ist die Steuer schon in deinem Aufschlag enthalten, musst du nichts tun. Sonst nimmst du sie aus deinem Aufschlag und trägst den Betrag unter Vertrag und Preise, Macht Pro selbst, **Energiesteuer** ein. Steht bei der MwSt. "eigener Wert (Pro: 6)", erwartet Pro für dein Land 6 %.
- **Deutschland:** eine feste Einspeisevergütung ist möglich, auch die Regel ohne Vergütung bei negativem Marktpreis. Diese Regel und die Einspeisegrenze findest du so: Öffne die Einstellungen, wähle die Kachel **Vertrag und Preise** und öffne dort **Stimmt etwas nicht?**. Für die Einspeisegrenze nutzt Pro die Spitzenleistung deiner Module (in den Einstellungen unter der Kachel **Zähler und Solar**).
- **Belgien (Flandern):** Öffne die Einstellungen, wähle die Kachel **Anschluss** und schalte **Flandern: Kapazitätstarif und Spitzenkappung** ein. Öffne dort **Mehr** für deine eigene Grenze. Pro versucht unter der Grenze zu bleiben: die höhere aus deiner eigenen Grenze und der Spitze dieses Monats, mindestens 2,5 kW. Die Schaltfläche **Spitze** zeigt den Stand.

Weiter: [07 · Zusammenarbeit mit anderen SatScan-Apps über das EMS](07-ems.de.md)
