# 05 · Problemen oplossen

*[Terug naar de README](../README.nl.md) · English: [05-troubleshooting.md](05-troubleshooting.md) · Deutsch: [05-troubleshooting.de.md](05-troubleshooting.de.md)*

## Sturen staat aan, maar de batterij doet niets

- Pro heeft de batterij zelf gevonden en je hebt bij “Mag Pro hem sturen?” nog niet op **Ja** gedrukt (Instellingen, Batterijen).
- Iets anders stuurt de batterij. Pro begint pas na 10 minuten zonder opdracht van iets anders (na een overname tijdens het sturen: 30 minuten).
- Het plan heeft op dit moment niets te doen. De briefing zegt waarom.

## Pro stuurt geen batterij

Staat Sturen aan en stuurt Pro geen batterij, dan wordt de schakelaar in de knoppenbalk oranje en staat er “geen batterij gestuurd” (of “stuurt 1 van 2” als maar een deel gestuurd wordt). Tik op die tekst en Instellingen opent bij de tegel Batterijen. Het Rapport laat hetzelfde bovenaan de samenvatting zien, met de reden per batterij, en na 10 minuten stuurt Pro een melding naar je telefoon (eigen schakelaar bij Instellingen, Meldingen, Meer). De redenen:

- **De besturingsentiteiten staan uit in de integratie.** Bij een Marstek Venus via Modbus zet de integratie vier besturingsentiteiten standaard uit: RS485 Control Mode, Force Mode, Set Charge Power en Set Discharge Power. Zet ze aan: Instellingen, Apparaten en diensten, Entiteiten, kies de entiteit en zet **Ingeschakeld** aan. Doe dit bij alle vier en laad daarna Pro opnieuw (Instellingen, Apparaten en diensten, Batterijplan Pro, drie puntjes, Opnieuw laden).
- **De besturingsentiteiten ontbreken.** Pro vindt niet alle entiteiten die hij nodig heeft om deze batterij te sturen. Controleer de integratie van de batterij.
- **Je hebt nog niet bevestigd dat Pro hem mag sturen.** Een batterij die Pro zelf vond, blijft op Schaduw tot je hem bevestigt (Instellingen, Batterijen).
- **De stuurschakelaar van deze batterij staat uit.** Elke batterij heeft een eigen schakelaar; zet hem aan bij Instellingen, Batterijen.
- **Alleen uitlezen, of gestuurd door je leverancier.** Pro kan deze batterij alleen uitlezen, of je leverancier stuurt hem; Pro stuurt hem niet.

## Pro zegt Sturen aan, maar bij Instellingen > Batterijen staat alleen meerekenen

Staat de schakelaar op Sturen, maar laat Instellingen > Batterijen bij een batterij alleen zien dat Pro hem meerekent, en niet dat hij gestuurd wordt? Dan vindt Pro de besturingsentiteiten van die batterij niet. Bij een Marstek Venus via Modbus bestaan de vier besturingsentiteiten (RS485 Control Mode, Force Mode, Set Charge Power en Set Discharge Power) wel, maar ze staan standaard uitgeschakeld en Home Assistant verbergt ze. Zo zet je ze aan:

Bij Instellingen > Batterijen staat dan bij die batterij “Benodigde entiteiten staan uit in de integratie”. Een beheerder drukt op **Aanzetten** (ook bij Controleer mijn installatie, boven de tegels van Instellingen). Pro zet alleen aan wat hij nodig heeft en wat de integratie zelf uit had staan (de besturingsentiteiten en de celtemperaturen), Home Assistant laadt de integratie opnieuw en daarna Pro (ongeveer 45 seconden). Druk daarna bij “Mag Pro hem sturen?” op **Ja**.

De celtemperatuur (“geen sensor”) los je met dezelfde knop op: bij een Marstek Venus via Modbus staan **Max. Celtemperatuur** en **Min. Celtemperatuur** standaard uit.

Heb je een entiteit zelf uitgezet? Dan laat Pro die uit. Zet hem aan bij Instellingen > Apparaten en diensten > de integratie > je batterij (tandwiel van de entiteit > **Ingeschakeld** > **Bijwerken**) en laad Pro opnieuw.

## Moet ik mijn andere regeling verwijderen?

Nee. Zet hem uit, zodat hij niets meer naar de batterij schrijft, wacht 10 minuten en begin in **Schaduw**.

## Wat doe ik met de Marstek-app als Pro stuurt?

Zet de Marstek-app niet op handmatig: die stand gaat boven alles, ook boven Pro, en dan doet de batterij niets meer.

Je hoeft verder niets in de app te veranderen. Zet je Pro op **Sturen**, dan neemt Pro de batterij over en staat er in de app geen modus meer aangevinkt: dat is normaal. Zet je Sturen weer uit, dan zet Pro je oude stand terug.

## Er is geen plan

Zonder prijzen maakt Pro bij een dynamisch contract geen plan. De briefing en het rapport zeggen waarom en wat je kunt doen. Controleer de prijsbron bij Instellingen, Contract en prijzen, Doet Pro zelf, **Prijsbron**.

## De zonnesensor geeft 's nachts geen waarde

Geen probleem: tussen zonsondergang en zonsopkomst telt dat als 0 W, zonder melding.

## Melding dat de zonnemeting niet klopt

Lever je meer terug dan de zon en de batterijen samen kunnen verklaren, dan mist er waarschijnlijk een omvormer in de meting. Na 10 minuten leert Pro het huisverbruik niet meer bij, na 30 minuten krijg je een melding. Controleer de zonnesensor bij Instellingen, Meter en zon.

## Waarom ontlaadt de batterij niet?

Dat is vaak bewust. De meest voorkomende redenen:

- Pro staat op **Schaduw**: hij stuurt niets.
- Het plan **houdt de lading vast** voor een duurder moment.
- Het **prijsverschil is te klein**: er gaat een deel verloren bij laden en ontladen, en daarbovenop moet minstens 2 cent per kWh overblijven, plus het bedrag voor slijtage als je dat laat meerekenen. Pro rekent dit zelf uit; je ziet het bij Instellingen, Sturen en regels, Doet Pro zelf, **Prijsverschil om te ontladen**.
- Er is **zonoverschot**: dan plant Pro geen ontladen.
- De **auto laadt**: de batterij ontlaadt dan niet in de auto. Koos je bij Instellingen, EV en grootverbruikers een aan/uit-sensor of schakelaar, kijk dan of die alleen aan staat als de auto echt laadt. Blijft hij altijd aan, dan ontlaadt de batterij niet: kies daar dan Vermogen, met de vermogenssensor van je laadpaal.
- De batterij staat op de **laagste lading**, of de rest is je **reserve** (Instellingen, Batterijen).
- **Terugleveren uit de batterij** staat uit (Instellingen, Sturen en regels), of **Ontladen volgens het plan** staat uit (daar onder Meer). Bij een nieuwe installatie staat terugleveren uit.
- Terugleveren zou geld kosten (negatieve terugleverprijs).
- Een meting ontbreekt: zonder netmeting of laadstand doet Pro niets met de batterij.

De briefing op het hoofdscherm en het rapport laten zien wat Pro doet.

## Waarom laadt Pro niet van het net?

Laden van het net loont alleen als opslaan en later gebruiken goedkoper is dan op dat latere moment inkopen. Het speelt vooral bij een dynamisch contract. Controleer ook of **Laden van het net** aan staat (Instellingen, Sturen en regels).

## Mijn batterij komt in de winter nooit vol

Zet de **Onderhoudslading** aan bij Instellingen, Batterijen, Meer. Je kiest elke 1, 2, 3 of 4 weken; standaard staat hij uit. Is de batterij in die tijd niet helemaal vol geweest, dan plant Pro één volle lading in. Pro kiest daarvoor het goedkoopste moment: met de zon, van het net, of allebei. Hij rekent mee wat je huis zelf nodig heeft.

Zet de **hoogste lading** van je batterij op 100 %, anders wordt hij niet echt vol.

Zegt Battery Capacity Pro dat de SOC-meter ernaast zit? Laat de batterij dan eerst één keer leeglopen tot de laagste lading en daarna helemaal vol worden.

## Ik zie een rode melding

- **Sturen** in rood: geen fout. Pro stuurt de batterijen.
- **"Zonder netmeting staan de batterijen op stand-by"**: de sensor van je netmeter geeft geen waarde. Herstel die sensor of kies een andere bij Instellingen, Meter en zon.
- Een bron met **ontbreekt**: zoek opnieuw of kies een andere sensor.
- **EMS-koppeling** rood: de koppeling staat aan, maar er wordt door fouten niets gedeeld. Controleer de andere app of zet de koppeling uit.
- Een rode kaart van Home Assistant dat een onderdeel niet bestaat, vlak na installeren of bijwerken: herstart Home Assistant en ververs de browser (op de telefoon: de app sluiten en opnieuw openen).

Oranje **Sturen geblokkeerd** betekent dat iets anders de batterij stuurt of dat Pro nog opstart. Zet de andere sturing uit. Is Pro tijdens het sturen uitgestapt, dan begint hij na 30 rustige minuten vanzelf weer, hooguit één keer per dag; daarna zet je de schakelaar zelf opnieuw op Sturen.

## Ik zie ‘Configuratiefout’ in plaats van de kaarten

Sinds 1.0.9 starten de kaarten vanzelf na een herstart of update; blijft de melding staan, doe dan het volgende. Je browser of app heeft de kaarten van Pro nog niet geladen. Dat gebeurt als de pagina al openstond toen je Pro toevoegde of bijwerkte. Herstart Home Assistant als je dat nog niet deed, laad de pagina opnieuw (F5), of sluit de app helemaal en open hem weer. Vanaf 1.0.2 opent het dashboard altijd: bovenaan staat wat Pro nog mist, ook zonder de kaarten.

## Hoe vindt Pro mijn batterijen?

Pro kijkt in Home Assistant zelf. Hij loopt de apparaten en entiteiten na die je integraties al hebben aangemaakt en herkent een batterij aan de integratie waar hij uit komt. Per integratie die Pro kent, weet hij welke entiteit het laadniveau is, welke het vermogen en welke de batterij stuurt. Merk en model komen uit het apparaatregister van Home Assistant.

Bij de eerste start zie je de batterijen die Pro vond en bevestig je ze. Staat de jouwe er niet tussen? Voeg hem dan zelf toe: Pro kijkt in de entiteiten van dat apparaat en doet een voorstel, en jij bevestigt het. Met **Nieuw apparaat** (Rapport, Iets melden) komt het apparaat in een volgende versie standaard in de lijst.

## Pro vindt mijn batterij, netmeter of zonnepanelen niet

Pro zoekt de batterijen bij het starten. Herstart Home Assistant eerst.

- **Netmeter en zon:** Instellingen, Meter en zon. Pro toont hooguit tien sensoren die goed passen, met een voorstel bovenaan als Pro zeker genoeg is. Staat de juiste er niet bij? Tik dan op **Zoek in alle sensoren** en typ een deel van de naam. Dan zoekt Pro ook tussen sensoren zonder woord als zon in de naam. In de eerste start werkt het net zo.
- **Batterij:** Pro herkent een Marstek automatisch langs drie routes: via Modbus TCP/IP (vanaf V3, zonder extra hardware), via een ESP32-bordje (RS485) of via MQTT, ook als je de sensoren een andere naam gaf. Bij Modbus TCP/IP moeten de stuur-entiteiten in de integratie aan staan; Pro noemt welke nog uit staan. Wordt er verder niets gevonden, dan neemt Pro elke batterij die een laadniveau en een batterijvermogen meldt, alleen uitlezen. Bij een andere koppeling voeg je hem zelf toe via Instellingen, Batterijen, Meer, **Batterijen toevoegen of weghalen**: daar staat ook een apparaat van een onbekend model toevoegen.
- **Melden:** meld het daarna via Rapport, Iets melden, **Nieuw apparaat**. Je melding komt op GitHub terecht met alle entiteiten van het apparaat, anoniem: geen namen en geen ids. Zo werkt het in een volgende versie wel vanzelf.

## De melding “Batterij volgt Pro niet”

Pro stuurt hem als een batterij die Pro stuurt 5 minuten lang meer dan 150 W anders laadt of ontlaadt dan Pro vraagt, ook als Pro om rust vraagt. Een batterij die in de goede richting minder levert dan gevraagd telt niet (hij is vol, leeg of zit tegen een grens). Meestal stuurt iets anders de batterij: een CT van de batterij zelf, de app van de fabrikant (zet hem niet op handmatig) of een andere regeling. Zet dat uit; Pro meldt het als de batterij weer volgt. Het rapport toont het moment bij Acties. Je kunt deze melding uitzetten bij Instellingen, Meldingen, Meer.

## Mijn dagopbrengst is negatief op een dag dat Pro veel heeft geladen

Dat kan. Op een dag waarop Pro vooral bijlaadt voor later, telt de extra lading in de batterij mee, maar tegen de laagste inkoopprijs van het plan. Laden kost meer en er gaat wat verloren bij het laden. Het voordeel komt op de dag dat die lading de dure kwartieren dekt.

De melding “Besparing onder Nul op de Meter” telt de waarde van de lading die je bewaarde mee: een dag waarop Pro lading in de batterij hield, lijkt niet duurder dan Nul op de Meter. Hij komt als de afgelopen twee dagen samen meer dan 0,10 euro duurder waren.

In versie 1.0.0 zat ook een rekenfout: Pro begon elke dag opnieuw bij de echte lading van de batterij. Een verschil tussen het eind van de ene dag en het begin van de volgende telde daardoor nergens mee. Dit is opgelost in 1.0.1: de berekening loopt door van dag tot dag, en na de update worden alle dagen eenmalig opnieuw berekend.

## Melden

Kom je er niet uit? Meld het vanuit Pro zelf: **Rapport**, **Iets melden**. Dan stuurt Pro de gegevens mee waarmee een probleem snel te vinden is.

<p align="center"><img src="screenshots/nl/22-iets-melden.webp" width="50%" alt="Iets melden"></p>

1. Kies **Bug** en vul in wat er mis ging.
2. Kies wanneer: **Nu**, of **Datum en tijd**. Pro bewaart de metingen een halfuur en zijn acties een dag, dus meld het zo snel mogelijk.
3. Laat het vinkje **Gegevens voor de maker meesturen** aan. Onder **Lees alles wat meegaat** staat vooraf precies wat dat is.
4. Tik op **Openen op GitHub**. Past de lijst niet in de link, dan zet Pro hem op je klembord en plak je hem op de lege plek. Lukt kopiëren niet, dan zegt Pro dat. Tik dan op **Opslaan als bestand** en voeg het bestand toe aan je melding.
5. Druk op GitHub zelf op versturen. Pro verstuurt nooit iets.

- **Openbaar:** iedereen kan een melding op GitHub lezen, en je hebt er een gratis account voor nodig. Geen account? Tik op **Kopieer voor Discord** en plak de korte samenvatting in de [SatScan Discord](https://discord.gg/eASY4eu7rF).
- **Wat gaat er mee?** Versies, je soort contract, je batterijen, de bronnen, de instellingen die afwijken van standaard, het plan, en de acties en metingen rond dat moment.
- **Wat gaat er nooit mee?** Namen, sensornamen, serienummers, adressen en wachtwoorden. Een leverancier die je zelf typte, heet in de gegevens "eigen invoer".
- **Vanuit een waarschuwing:** bij Instellingen, Controleer mijn installatie, staat bij elke regel die niet in orde is de knop **Dit melden**.

Alleen een beheerder van Home Assistant kan de gegevens meesturen. Het rapport zelf (**Rapport openen**) bevat wel sensornamen: lees het na voordat je het deelt. Alle meldingen staan op [GitHub](https://github.com/satscan1/batterijplan-pro/issues).

Vragen of meepraten? Kom naar de [SatScan Discord](https://discord.gg/eASY4eu7rF).

Verder: [06 · Contracten](06-contracts.nl.md)
