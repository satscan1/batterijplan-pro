# 06 · Verträge

*[Zurück zur README](../README.de.md) · English: [06-contracts.md](06-contracts.md) · Nederlands: [06-contracts.nl.md](06-contracts.nl.md)*

## Wo du es einträgst

Einstellungen, Basis, **Vertrag**: fest oder dynamisch, das Startdatum, dein Anbieter und deine Preise. Unter Experte, **Vertragsmodell** steht der Vertrag in Bausteinen; ein gewählter Anbieter setzt die Anfangswerte. Prüfe sie immer mit deinem eigenen Vertrag.

Wechselst du die Vertragsart, stellt Pro die dazugehörigen Regeln um.

## Dynamischer Vertrag

- **Faktor auf den Marktpreis:** rechnet dein Vertrag mit dem Marktpreis mal einem Faktor, trage ihn ein, getrennt für Bezug und Einspeisung (1 = kein Faktor). Wirkt nur, wenn die Preisquelle den reinen Marktpreis liefert.
- **Preis:** lass den Preissensor leer, dann sucht Pro die Preisquelle selbst (Nord Pool und andere Quellen mit einer Preisliste in einem Sensor), oder wähle einen Sensor.
- **Was im Preis steckt:** ohne MwSt., mit MwSt. oder All-in.
- **MwSt., Aufschlag und Energiesteuer:** trage ein, was in deinem Vertrag steht. Ist etwas schon im Preis, lass das Feld auf 0.
- **Einspeisung:** was du je kWh zusätzlich bekommst oder verlierst, ein Prozentsatz oder ein Bonus, wenn dein Vertrag ihn hat.

## Fester Vertrag

Wähle Einfachtarif oder Tag und Nacht und trage die Preise und den Einspeisepreis ein. Die Niedertarifzeiten stehen auf dem Standard deines Landes; bei Tag und Nacht wählst du andere Zeiten unter **Niedertarif ab** und **Niedertarif bis** (zum Beispiel Niedertarif ab 21:00). Wochenende und Feiertage folgen deinem Land. Bei einem festen Vertrag tut Pro dasselbe wie Null am Zähler, außer wenn dein Auto lädt und bei der Spitzenglättung.

**Einspeisung folgt der Börse.** Manche festen Verträge zahlen einen Einspeisepreis, der der Börse folgt. Schalte **Einspeisung folgt der Börse** ein (Standard aus) und trage den Faktor (Standard 1,00) und den Aufschlag in Cent pro kWh ein (darf negativ sein). Pro rechnet dann jede Viertelstunde: Marktpreis (ohne MwSt.) mal Faktor plus Aufschlag. Beispiel: Faktor 0,94 und Aufschlag −1,133 ct. Der Preis, den du für den Strombezug aus dem Netz zahlst, bleibt fest. Ist das Ergebnis negativ, speist die Batterie nicht ein und der Solarüberschuss geht in die Batterie.

## Eigene Preissensoren

Für einen Vertrag, den Pro noch nicht kennt. Unter **Vertrag** wählst du **Eigener Sensor Bezugspreis** und **Eigener Sensor Einspeisepreis** (beide standardmäßig leer). Ein gewählter Sensor ersetzt Pros eigene Berechnung für diese Seite. Der Preis gilt so, wie der Sensor ihn liefert, alles inklusive: Pro rechnet keine Steuer, keinen Aufschlag, keinen Bonus und keine MwSt. dazu. Pro braucht die Preise im Voraus, also muss der Sensor sie in seinen Attributen haben (eine Liste pro Stunde oder Viertelstunde für heute und morgen, wie Nord Pool und ENTSO-e; EUR/kWh, ct/kWh und EUR/MWh werden umgerechnet). Hat der Sensor keine Preise im Voraus, nutzt Pro ihn nicht, meldet im Briefing "Dieser Sensor liefert keine Preise im Voraus, wähle einen anderen" und rechnet wie gewohnt. Eine Viertelstunde, die der Sensor nicht nennt, rechnet Pro ebenfalls wie gewohnt. Es funktioniert bei einem dynamischen und einem festen Vertrag; bei einem festen Vertrag geht der Einspeisesensor vor "Einspeisung folgt der Börse". Bei negativem Einspeisepreis speist die Batterie nicht ein und der Solarüberschuss geht in die Batterie. Das Briefing zeigt, welche Preise aus einem eigenen Sensor kommen.

## Land

Das Land bestimmt MwSt., Niedertarifzeiten und Feiertage. Automatisch folgt dem Land von Home Assistant.

- **Niederlande:** Pro trägt die Energiesteuer des Jahres selbst aus seiner Tabelle ein und folgt ihr am 1. Januar. Ein eigener Betrag bleibt stehen.
- **Deutschland:** eine feste Einspeisevergütung ist möglich, auch die Regel ohne Vergütung bei negativem Marktpreis.
- **Belgien (Flandern):** schalte **Flandern** ein für den Kapazitätstarif. Pro versucht unter der Grenze zu bleiben: die höhere aus deiner eigenen Grenze und der Spitze dieses Monats, mindestens 2,5 kW. Die Schaltfläche **Spitze** zeigt den Stand.

Weiter: [07 · Zusammenarbeit mit anderen SatScan-Apps über das EMS](07-ems.de.md)
