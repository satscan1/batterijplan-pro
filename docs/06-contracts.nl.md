# 06 · Contracten

*[Terug naar de README](../README.nl.md) · English: [06-contracts.md](06-contracts.md) · Deutsch: [06-contracts.de.md](06-contracts.de.md)*

## Waar je het invult

Instellingen, Basis, **Contract**: vast of dynamisch, de ingangsdatum, je leverancier en je prijzen. Onder Expert, **Contractmodel** staat het contract in bouwstenen; een gekozen leverancier zet de beginwaarden klaar. Controleer die altijd met je eigen contract.

Wissel je van soort contract, dan zet Pro de regels die daarbij horen om.

## Dynamisch contract

- **Prijs:** laat de prijssensor leeg en Pro zoekt zelf de prijsbron (Nord Pool en andere bronnen met een prijslijst in een sensor), of kies een sensor.
- **Wat in de prijs zit:** zonder btw, met btw of all-in.
- **Btw, opslag en energiebelasting:** vul in wat er op je contract staat. Zit iets al in je prijs, laat dat vak dan op 0.
- **Teruglevering:** wat je per kWh extra krijgt of kwijt bent, een percentage of een bonus als je contract die heeft.

## Vast contract

Kies enkel tarief of dag en nacht, en vul de prijzen en de terugleverprijs in. De daluren volgen je land. Bij een vast contract doet Pro hetzelfde als Nul op de Meter, behalve bij het laden van je auto en piekafvlakking.

## Land

Het land bepaalt de btw, de daluren en de feestdagen. Automatisch volgt het land van Home Assistant.

- **Nederland:** een nieuwe installatie begint met de energiebelasting van 2026. Die verandert elk jaar.
- **Duitsland:** een vaste terugleververgoeding is mogelijk, ook de regel zonder vergoeding bij een negatieve marktprijs.
- **België (Vlaanderen):** zet **Vlaanderen** aan voor het capaciteitstarief. Pro probeert onder de grens te blijven: de hoogste van je eigen grens en de piek van deze maand, minstens 2,5 kW. De knop **Piek** toont de stand.

Verder: [07 · Samenwerken met andere SatScan-apps via EMS](07-ems.nl.md)
