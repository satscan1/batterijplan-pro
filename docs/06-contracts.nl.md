# 06 · Contracten

*[Terug naar de README](../README.nl.md) · English: [06-contracts.md](06-contracts.md) · Deutsch: [06-contracts.de.md](06-contracts.de.md)*

## Waar je het invult

Open Instellingen en kies de tegel **Contract en prijzen**. Daar staan je leverancier, het soort contract (Dynamisch, Variabel of Vast) en de ingangsdatum. Daaronder staat wat je nu betaalt en terugkrijgt, en wat er nog ontbreekt. Kent Pro je contract niet, dan staat er ook welke waarden nog beginwaarden van Pro zijn. Klopt er een toevallig, tik dan op **Ja, dat klopt**. Is jouw contract anders, open dan **Klopt er iets niet?**. Wat Pro zelf invult (prijsbron, wat de prijs bevat, btw, energiebelasting en land) staat onder **Doet Pro zelf**. Een gekozen leverancier zet de beginwaarden klaar. Het soort contract vult Pro alleen in als dat bij die leverancier zeker is; anders kies je het zelf. Controleer die altijd met je eigen contract.

Wissel je van soort contract, dan zet Pro de regels die daarbij horen om.

## Dynamisch contract

- **Factor op de beursprijs:** rekent je contract met de beursprijs keer een factor, vul die dan in onder Klopt er iets niet?, bij **Welk deel van de beursprijs je betaalt** en **Welk deel van de beursprijs je terugkrijgt** (1 = de hele beursprijs). Werkt alleen als de prijsbron de kale marktprijs geeft.
- **Prijs:** Pro zoekt zelf de prijsbron (Nord Pool en andere bronnen met een prijslijst in een sensor). Wil je een andere, kies die dan bij Doet Pro zelf, **Prijsbron**.
- **Wat de prijs bevat:** zonder btw, met btw of all-in. Dit staat onder Doet Pro zelf.
- **Btw, opslag en energiebelasting:** Pro vult de btw en de energiebelasting van je land in; de opslag heet **Inkoopvergoeding** en staat op je contract. Weet Pro hem niet van je leverancier, dan staat de regel meteen in beeld. Zit iets al in je prijs, laat dat vak dan op 0.
- **Teruglevering:** wat je per kWh extra krijgt of kwijt bent, een percentage of een bonus als je contract die heeft. Elk van deze onderdelen heeft een eigen regel onder Klopt er iets niet?

## Leveranciersprofielen

Kies je je leverancier, dan zet het profiel alle onderdelen van het contract in een keer op de beginwaarden van die leverancier (stand 22-12-2026). Vergelijk ze met je eigen contract; een waarde die je zelf aanpast blijft van jou. Bij sommige leveranciers staat erbij dat het bedrag niet zeker is: de leverancier noemt het niet openbaar of bronnen verschillen erover.

- **Vanaf 1-1-2027** verandert een deel van de profielen. Wie een profiel kiest of op **Opnieuw toepassen** tikt, houdt tot en met 31-12-2026 de oude waarden en rekent daarna vanzelf met de nieuwe.
- **Gebruikte je het profiel al?** Dan verandert Pro niets en krijg je een keer een melding met wat er anders wordt. Overnemen doe je met **Opnieuw toepassen**, onder Klopt er iets niet? Dat zet alle waarden van het profiel terug, ook een waarde die je zelf hebt aangepast.
- **Zonneplan:** vanaf 1-1-2027 is de teruglevering de kale marktprijs zonder btw. Tussen zonsopkomst en zonsondergang, tot 7500 kWh per jaar, komt daar de inkoopvergoeding zonder btw (1,65 cent) bij, en 10 procent over het totaal als dat positief is. Van 2027 tot en met 2029 krijg je minstens de helft van marktprijs plus inkoopvergoeding, behalve als de marktprijs negatief is. Dat gaat vanzelf in.

## Salderen stopt op 1-1-2027 (Nederland)

Tot en met 31-12-2026 krijg je bij salderen de energiebelasting terug over wat je teruglevert, tot je eigen verbruik. Vanaf 1-1-2027 kan dat niet meer. Je leverancier vergoedt dan tot 2030 minstens 50 procent van het kale leveringstarief (de prijs zonder energiebelasting en btw). Zelf gebruiken wat je opwekt levert daarna dus meer op. Pro rekent per kwartier met de regels van die dag, ook in een plan over de jaarwisseling. Heb je een vast contract, kijk dan na of je terugleverprijs in 2027 anders wordt en pas hem aan bij **Contract en prijzen**.

Wat je precies terugkrijgt en wat Pro daarmee doet, met voorbeelden, staat in [05 · Problemen oplossen](05-troubleshooting.nl.md#salderen-is-gestopt-wat-krijg-ik-nog-terug-en-wat-doet-pro-daarmee).

## Vast contract

Kies enkel of dubbel tarief, en vul je prijs (of je normaal- en daltarief) en je terugleververgoeding in. De daluren staan op de standaard van je land; bij dubbel tarief kies je andere uren onder Klopt er iets niet?, bij **Daluren van en tot** (bijvoorbeeld dal vanaf 21:00). Weekend en feestdagen volgen je land. Bij een vast contract doet Pro hetzelfde als Nul op de Meter, behalve bij het laden van je auto, piekafvlakking en de onderhoudslading. Voor een variabel contract geldt hetzelfde; verandert je prijs, vul dan de nieuwe in.

**Teruglevering volgt de beurs.** Sommige vaste contracten betalen een terugleverprijs die de beurs volgt. Zet onder Klopt er iets niet?, bij **Waarover je teruglevering betaald krijgt**, **Vast contract: volgt de beurs** aan (standaard uit). Vul daarna bij **Welk deel van de beursprijs je terugkrijgt** de factor in (standaard 1,00) en bij **Bedrag erbij of eraf bij teruglevering** de opslag in cent per kWh (mag negatief zijn). Pro rekent dan elk kwartier: marktprijs (zonder btw) maal de factor plus de opslag. Voorbeeld: factor 0,94 en opslag −1,133 ct. De prijs die je betaalt voor wat je van het net afneemt blijft vast. Is de uitkomst negatief, dan levert de batterij niet terug en gaat het zonne-overschot de batterij in.

## Eigen prijssensoren

Voor een contract dat Pro nog niet kent. Open Instellingen, kies de tegel **Contract en prijzen** en open daar **Klopt er iets niet?**. Bij **Eigen prijssensoren, voor inkoop en teruglevering** kies je een sensor voor de inkoopprijs, voor de terugleverprijs of voor allebei (standaard leeg). Een gekozen sensor vervangt Pro's eigen berekening voor die kant. De prijs telt zoals de sensor hem geeft, alles inbegrepen: Pro rekent er geen belasting, opslag, bonus of btw bij. Pro heeft de prijzen vooruit nodig, dus de sensor moet ze in zijn attributen hebben (een lijst per uur of per kwartier voor vandaag en morgen, zoals Nord Pool en ENTSO-e; EUR/kWh, ct/kWh en EUR/MWh worden omgezet). Heeft de sensor geen prijzen vooruit, dan gebruikt Pro hem niet, meldt "Deze sensor geeft geen prijzen vooruit, kies een andere" in de briefing en rekent zoals gewoonlijk. Een kwartier dat de sensor niet noemt, rekent Pro ook zoals gewoonlijk. Het werkt bij een dynamisch en een vast contract; bij een vast contract gaat de terugleversensor voor "volgt de beurs". Bij een negatieve terugleverprijs levert de batterij niet terug en gaat het zonne-overschot de batterij in. De briefing meldt welke prijzen uit een eigen sensor komen.

## Land

Het land bepaalt de btw, de daluren en de feestdagen. Automatisch volgt het land van Home Assistant. Je vindt het bij Contract en prijzen, Doet Pro zelf, **Land**.

- **Btw op stroom voor een gezin:** Nederland 21 %, België 6 %, Duitsland 19 %, Oostenrijk 20 %. Een nieuwe installatie begint daarmee.
- **Energiebelasting per kWh zonder btw:** Nederland 0,09161 (2026) en 0,08802 (2027), België 0,0422 en 0,0392, Duitsland 0,04996 en 0,03721 (stroombelasting plus de drie heffingen), Oostenrijk 0,001 en 0,015. Een nieuwe installatie krijgt het bedrag van het jaar en volgt het op 1 januari. Een eigen bedrag blijft staan.
- **Terug naar standaard** bij Doet Pro zelf zet de btw op die van jouw land en maakt de energiebelasting leeg. Leeg betekent: Pro volgt zijn eigen tabel, per land en per jaar. Vóór 1.2.0 zette deze knop de energiebelasting op 0 en de btw op 21 %. Gebruikte je hem toen, tik er dan nog een keer op; Pro laat eerst zien wat er verandert.
- **Had je Pro al in België, Duitsland of Oostenrijk?** Dan houdt Pro het bedrag waarmee het rekende (vaak 0) en krijg je een keer een melding met het voorstel. Zit de belasting al in je opslag, dan hoef je niets te doen. Anders haal je haar uit je opslag en vul je het bedrag in bij Contract en prijzen, Doet Pro zelf, **Energiebelasting**. Staat er bij de btw "eigen waarde (Pro: 6)", dan verwacht Pro voor jouw land 6 %.
- **Duitsland:** een vaste terugleververgoeding is mogelijk, ook de regel zonder vergoeding bij een negatieve beursprijs. Die regel en de invoedgrens vind je zo: open Instellingen, kies de tegel **Contract en prijzen** en open daar **Klopt er iets niet?**. Voor de invoedgrens gebruikt Pro het piekvermogen van je panelen (in Instellingen, bij de tegel **Meter en zon**).
- **België (Vlaanderen):** open Instellingen, kies de tegel **Aansluiting** en zet **Vlaanderen: capaciteitstarief en piekafvlakking** aan. Open daar **Meer** voor je eigen grens. Pro probeert onder de grens te blijven: de hoogste van je eigen grens en de piek van deze maand, minstens 2,5 kW. De knop **Piek** toont de stand.

Verder: [07 · Samenwerken met andere SatScan-apps via EMS](07-ems.nl.md)
