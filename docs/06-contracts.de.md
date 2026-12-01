# 06 · Verträge

*[Zurück zur README](../README.de.md) · English: [06-contracts.md](06-contracts.md) · Nederlands: [06-contracts.nl.md](06-contracts.nl.md)*

## Wo du es einträgst

Einstellungen, Basis, **Vertrag**: fest oder dynamisch, das Startdatum, dein Anbieter und deine Preise. Unter Experte, **Vertragsmodell** steht der Vertrag in Bausteinen; ein gewählter Anbieter setzt die Anfangswerte. Prüfe sie immer mit deinem eigenen Vertrag.

Wechselst du die Vertragsart, stellt Pro die dazugehörigen Regeln um.

## Dynamischer Vertrag

- **Preis:** lass den Preissensor leer, dann sucht Pro die Preisquelle selbst (Nord Pool und andere Quellen mit einer Preisliste in einem Sensor), oder wähle einen Sensor.
- **Was im Preis steckt:** ohne MwSt., mit MwSt. oder All-in.
- **MwSt., Aufschlag und Energiesteuer:** trage ein, was in deinem Vertrag steht. Ist etwas schon im Preis, lass das Feld auf 0.
- **Einspeisung:** was du je kWh zusätzlich bekommst oder verlierst, ein Prozentsatz oder ein Bonus, wenn dein Vertrag ihn hat.

## Fester Vertrag

Wähle Einfachtarif oder Tag und Nacht und trage die Preise und den Einspeisepreis ein. Die Niedertarifzeiten folgen deinem Land. Bei einem festen Vertrag tut Pro dasselbe wie Null am Zähler, außer wenn dein Auto lädt und bei der Spitzenglättung.

## Land

Das Land bestimmt MwSt., Niedertarifzeiten und Feiertage. Automatisch folgt dem Land von Home Assistant.

- **Niederlande:** eine neue Installation beginnt mit der Energiesteuer von 2026. Sie ändert sich jedes Jahr.
- **Deutschland:** eine feste Einspeisevergütung ist möglich, auch die Regel ohne Vergütung bei negativem Marktpreis.
- **Belgien (Flandern):** schalte **Flandern** ein für den Kapazitätstarif. Pro versucht unter der Grenze zu bleiben: die höhere aus deiner eigenen Grenze und der Spitze dieses Monats, mindestens 2,5 kW. Die Schaltfläche **Spitze** zeigt den Stand.

Weiter: [07 · Zusammenarbeit mit anderen SatScan-Apps über das EMS](07-ems.de.md)
