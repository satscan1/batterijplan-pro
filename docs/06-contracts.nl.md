# 06 · Contracten

*[Terug naar de README](../README.nl.md) · English: [06-contracts.md](06-contracts.md) · Deutsch: [06-contracts.de.md](06-contracts.de.md)*

## Waar je het invult

Instellingen, Basis, **Contract**: vast of dynamisch, de ingangsdatum, je leverancier en je prijzen. Onder Expert, **Contractmodel** staat het contract in bouwstenen; een gekozen leverancier zet de beginwaarden klaar. Controleer die altijd met je eigen contract.

Wissel je van soort contract, dan zet Pro de regels die daarbij horen om.

## Dynamisch contract

- **Factor op de marktprijs:** rekent je contract met de marktprijs keer een factor, vul die dan in, apart voor afname en teruglevering (1 = geen factor). Werkt alleen als de prijsbron de kale marktprijs geeft.
- **Prijs:** laat de prijssensor leeg en Pro zoekt zelf de prijsbron (Nord Pool en andere bronnen met een prijslijst in een sensor), of kies een sensor.
- **Wat in de prijs zit:** zonder btw, met btw of all-in.
- **Btw, opslag en energiebelasting:** vul in wat er op je contract staat. Zit iets al in je prijs, laat dat vak dan op 0.
- **Teruglevering:** wat je per kWh extra krijgt of kwijt bent, een percentage of een bonus als je contract die heeft.

## Vast contract

Kies enkel tarief of dag en nacht, en vul de prijzen en de terugleverprijs in. De daluren staan op de standaard van je land; bij dag en nacht kies je andere uren bij **Daluren vanaf** en **Daluren tot** (bijvoorbeeld dal vanaf 21:00). Weekend en feestdagen volgen je land. Bij een vast contract doet Pro hetzelfde als Nul op de Meter, behalve bij het laden van je auto en piekafvlakking.

**Teruglevering volgt de beurs.** Sommige vaste contracten betalen een terugleverprijs die de beurs volgt. Zet **Teruglevering volgt de beurs** aan (standaard uit) en vul de factor (standaard 1,00) en de opslag in cent per kWh in (mag negatief zijn). Pro rekent dan elk kwartier: marktprijs (zonder btw) maal de factor plus de opslag. Voorbeeld: factor 0,94 en opslag −1,133 ct. De prijs die je betaalt voor wat je van het net afneemt blijft vast. Is de uitkomst negatief, dan levert de batterij niet terug en gaat het zonne-overschot de batterij in.

## Eigen prijssensoren

Voor een contract dat Pro nog niet kent. Bij **Contract** kies je **Eigen sensor inkoopprijs** en **Eigen sensor terugleverprijs** (allebei standaard leeg). Een gekozen sensor vervangt Pro's eigen berekening voor die kant. De prijs telt zoals de sensor hem geeft, alles inbegrepen: Pro rekent er geen belasting, opslag, bonus of btw bij. Pro heeft de prijzen vooruit nodig, dus de sensor moet ze in zijn attributen hebben (een lijst per uur of per kwartier voor vandaag en morgen, zoals Nord Pool en ENTSO-e; EUR/kWh, ct/kWh en EUR/MWh worden omgezet). Heeft de sensor geen prijzen vooruit, dan gebruikt Pro hem niet, meldt "Deze sensor geeft geen prijzen vooruit, kies een andere" in de briefing en rekent zoals gewoonlijk. Een kwartier dat de sensor niet noemt, rekent Pro ook zoals gewoonlijk. Het werkt bij een dynamisch en een vast contract; bij een vast contract gaat de terugleversensor voor "Teruglevering volgt de beurs". Bij een negatieve terugleverprijs levert de batterij niet terug en gaat het zonne-overschot de batterij in. De briefing meldt welke prijzen uit een eigen sensor komen.

## Land

Het land bepaalt de btw, de daluren en de feestdagen. Automatisch volgt het land van Home Assistant.

- **Nederland:** Pro vult de energiebelasting van het jaar zelf in uit zijn tabel en volgt die op 1 januari. Een eigen bedrag blijft staan.
- **Duitsland:** een vaste terugleververgoeding is mogelijk, ook de regel zonder vergoeding bij een negatieve marktprijs.
- **België (Vlaanderen):** zet **Vlaanderen** aan voor het capaciteitstarief. Pro probeert onder de grens te blijven: de hoogste van je eigen grens en de piek van deze maand, minstens 2,5 kW. De knop **Piek** toont de stand.

Verder: [07 · Samenwerken met andere SatScan-apps via EMS](07-ems.nl.md)
