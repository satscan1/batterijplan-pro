# 05 · Problemen oplossen

*[Terug naar de README](../README.nl.md) · English: [05-troubleshooting.md](05-troubleshooting.md) · Deutsch: [05-troubleshooting.de.md](05-troubleshooting.de.md)*

## Sturen staat aan, maar de batterij doet niets

- Pro heeft de batterij zelf gevonden en je hebt bij “Mag Pro hem sturen?” nog niet op **Ja** gedrukt (in Instellingen, bij de tegel **Batterijen**).
- Iets anders stuurt de batterij. Pro begint pas na 10 minuten zonder opdracht van iets anders (na een overname tijdens het sturen: 30 minuten).
- Het plan heeft op dit moment niets te doen. De briefing zegt waarom.

## Ik heb zelf een vermogen ingesteld en nu stuurt Pro niet meer. Wat nu?

Pro is gestopt met sturen en laat staan wat jij hebt ingesteld. Na 10 minuten zonder andere opdracht vraagt Pro op je telefoon en op het overzicht of hij weer mag sturen.

- **Ja, neem over**: Pro stuurt meteen weer, ook als de batterij nog op gedwongen laden of ontladen staat.
- **Nee, laat zo**: Pro blijft eraf tot je **Sturen** zelf uit en weer aan zet.
- Geen antwoord: de vraag blijft staan. Staat de batterij in rust, dan begint Pro na 30 minuten vanzelf weer, hooguit één keer per dag.

De knoppen op het overzicht zijn er voor een beheerder van Home Assistant. Sturen uit en weer aan zetten doet hetzelfde als Ja.

## Pro stuurt geen batterij

Staat Sturen aan en stuurt Pro geen batterij, dan wordt de schakelaar in de knoppenbalk oranje en staat er “geen batterij gestuurd” (of “stuurt 1 van 2” als maar een deel gestuurd wordt). Tik op die tekst en Instellingen opent bij de tegel Batterijen. Het Rapport laat hetzelfde bovenaan de samenvatting zien, met de reden per batterij, en na 10 minuten stuurt Pro een melding naar je telefoon (eigen schakelaar: open Instellingen, kies de tegel **Meldingen** en open daar **Meer**). De redenen:

- **De besturingsentiteiten staan uit in de integratie.** Bij een Marstek Venus via Modbus zet de integratie vier besturingsentiteiten standaard uit: RS485 Control Mode, Force Mode, Set Charge Power en Set Discharge Power. Zet ze aan: Instellingen, Apparaten en diensten, Entiteiten, kies de entiteit en zet **Ingeschakeld** aan. Doe dit bij alle vier en laad daarna Pro opnieuw (Instellingen, Apparaten en diensten, Batterijplan Pro, drie puntjes, Opnieuw laden).
- **De besturingsentiteiten ontbreken.** Pro vindt niet alle entiteiten die hij nodig heeft om deze batterij te sturen. Controleer de integratie van de batterij.
- **Je hebt nog niet bevestigd dat Pro hem mag sturen.** Een batterij die Pro zelf vond, blijft op Schaduw tot je hem bevestigt (in Instellingen, bij de tegel **Batterijen**).
- **De stuurschakelaar van deze batterij staat uit.** Elke batterij heeft een eigen schakelaar; zet hem aan in Instellingen, bij de tegel **Batterijen**.
- **De richting klopt niet of is niet zeker.** Pro stuurt een batterij niet als plus en min verwisseld kunnen zijn. Open Instellingen en kies de tegel **Batterijen**: daar zet je het goed.
- **Een andere batterij gebruikt dezelfde besturing.** Pro stuurt er dan één. Werken ze samen op één regelaar, voeg ze dan toe als één batterij.
- **Alleen uitlezen, of gestuurd door je leverancier.** Pro kan deze batterij alleen uitlezen, of je leverancier stuurt hem; Pro stuurt hem niet.
- **Iets anders stuurt de batterij.** Op het overzicht staat wat je kunt doen.
- **Pro heeft geen batterij of netmeter gevonden.** Kijk in Instellingen, bij de tegels **Batterijen** en **Meter en zon**.

## Pro zegt Sturen aan, maar bij de tegel Batterijen staat alleen meerekenen

Staat de schakelaar op Sturen, maar laat de tegel **Batterijen** in Instellingen bij een batterij alleen zien dat Pro hem meerekent, en niet dat hij gestuurd wordt? Dan vindt Pro de besturingsentiteiten van die batterij niet. Bij een Marstek Venus via Modbus bestaan de vier besturingsentiteiten (RS485 Control Mode, Force Mode, Set Charge Power en Set Discharge Power) wel, maar ze staan standaard uitgeschakeld en Home Assistant verbergt ze. Zo zet je ze aan:

In Instellingen, bij de tegel **Batterijen**, staat dan bij die batterij “Benodigde entiteiten staan uit in de integratie”. Een beheerder drukt op **Aanzetten** (ook bij Controleer mijn installatie, boven de tegels van Instellingen). Pro zet alleen aan wat hij nodig heeft en wat de integratie zelf uit had staan (de besturingsentiteiten en de celtemperaturen), Home Assistant laadt de integratie opnieuw en daarna Pro (ongeveer 45 seconden). Druk daarna bij “Mag Pro hem sturen?” op **Ja**.

De celtemperatuur (“geen sensor”) los je met dezelfde knop op: bij een Marstek Venus via Modbus staan **Max. Celtemperatuur** en **Min. Celtemperatuur** standaard uit.

Heb je een entiteit zelf uitgezet? Dan laat Pro die uit. Zet hem aan bij Instellingen > Apparaten en diensten > de integratie > je batterij (tandwiel van de entiteit > **Ingeschakeld** > **Bijwerken**) en laad Pro opnieuw.

## Moet ik mijn andere regeling verwijderen?

Nee. Zet hem uit, zodat hij niets meer naar de batterij schrijft, wacht 10 minuten en begin in **Schaduw**.

## Wat doe ik met de Marstek-app als Pro stuurt?

Zet de Marstek-app niet op handmatig: die stand gaat boven alles, ook boven Pro, en dan doet de batterij niets meer.

Je hoeft verder niets in de app te veranderen. Zet je Pro op **Sturen**, dan neemt Pro de batterij over en staat er in de app geen modus meer aangevinkt: dat is normaal. Zet je Sturen weer uit, dan zet Pro je oude stand terug.

## Er is geen plan

Zonder prijzen maakt Pro bij een dynamisch contract geen plan. De briefing en het rapport zeggen waarom en wat je kunt doen. Controleer de prijsbron: open Instellingen, kies de tegel **Contract en prijzen** en open daar **Doet Pro zelf**. Kijk bij **Prijsbron**.

## De zonnesensor geeft 's nachts geen waarde

Geen probleem: tussen zonsondergang en zonsopkomst telt dat als 0 W, zonder melding.

## Melding dat de zonnemeting niet klopt

Lever je meer terug dan de zon en de batterijen samen kunnen verklaren, dan mist er waarschijnlijk een omvormer in de meting. Na 10 minuten leert Pro het huisverbruik niet meer bij, na 30 minuten krijg je een melding. Controleer de zonnesensor in Instellingen, bij de tegel **Meter en zon**.

## Waarom ontlaadt de batterij niet?

Dat is vaak bewust. De meest voorkomende redenen:

- Pro staat op **Schaduw**: hij stuurt niets.
- Het plan **houdt de lading vast** voor een duurder moment.
- Het **prijsverschil is te klein**: er gaat een deel verloren bij laden en ontladen, en daarbovenop moet minstens 2 cent per kWh overblijven, plus het bedrag voor slijtage als je dat laat meerekenen. Pro rekent dit zelf uit; wil je het zien, open dan Instellingen, kies de tegel **Sturen en regels**, open daar **Doet Pro zelf** en kijk bij **Prijsverschil om te ontladen**.
- Er is **zonoverschot**: dan plant Pro geen ontladen.
- De **auto laadt**: de batterij ontlaadt dan niet in de auto. Koos je in Instellingen, bij de tegel **EV en grootverbruikers**, een aan/uit-sensor of schakelaar, kijk dan of die alleen aan staat als de auto echt laadt. Blijft hij altijd aan, dan ontlaadt de batterij niet: kies daar dan Vermogen, met de vermogenssensor van je laadpaal.
- De batterij staat op de **laagste lading**, of de rest is je **reserve** (in Instellingen, bij de tegel **Batterijen**).
- **Terugleveren uit de batterij** staat uit (in Instellingen, bij de tegel **Sturen en regels**), of **Ontladen volgens het plan** staat uit (open daar **Meer**). Bij een nieuwe installatie staat terugleveren uit.
- Terugleveren zou geld kosten (negatieve terugleverprijs).
- Een meting ontbreekt: zonder netmeting of laadstand doet Pro niets met de batterij.

De briefing op het hoofdscherm en het rapport laten zien wat Pro doet.

## Waarom laadt Pro niet van het net?

Laden van het net loont alleen als opslaan en later gebruiken goedkoper is dan op dat latere moment inkopen. Het speelt vooral bij een dynamisch contract. Controleer ook of **Laden van het net** aan staat (in Instellingen, bij de tegel **Sturen en regels**).

## Mijn batterij komt in de winter nooit vol

Open Instellingen, kies de tegel **Batterijen**, open daar **Meer** en zet de **Onderhoudslading** aan. Je kiest elke 1, 2, 3 of 4 weken; standaard staat hij uit. Is de batterij in die tijd niet vanzelf helemaal leeg en daarna helemaal vol geweest, dan doet Pro één ronde: eerst leeg (voor je huis, en de rest naar het net), daarna door tot 100 %. Dat gebeurt ook als je hoogste lading lager staat. Pro kiest daarvoor het goedkoopste moment: met de zon, van het net, of allebei.

Zegt Battery Capacity Pro dat de SOC-meter ernaast zit? Laat de batterij dan eerst één keer leeglopen tot de laagste lading en daarna helemaal vol worden.

## Ik zie een rode melding

- **Sturen** in rood: geen fout. Pro stuurt de batterijen.
- **"Zonder netmeting staan de batterijen op stand-by"**: de sensor van je netmeter geeft geen waarde. Herstel die sensor of kies een andere in Instellingen, bij de tegel **Meter en zon**.
- Een bron met **ontbreekt**: zoek opnieuw of kies een andere sensor.
- **EMS-koppeling** rood: de koppeling staat aan, maar er wordt door fouten niets gedeeld. Controleer de andere app of zet de koppeling uit.
- Een rode kaart van Home Assistant dat een onderdeel niet bestaat, vlak na installeren of bijwerken: herstart Home Assistant en ververs de browser (op de telefoon: de app sluiten en opnieuw openen).

Oranje **Sturen geblokkeerd** betekent dat iets anders de batterij stuurt of dat Pro nog opstart. Zet de andere sturing uit. Is Pro daardoor gestopt met sturen, dan begint hij na 30 rustige minuten vanzelf weer, hooguit één keer per dag; daarna zet je de schakelaar zelf opnieuw op Sturen.

**Sessy en je leverancier.** Stuurt je energieleverancier je Sessy een tijdje, dan wacht Pro met die batterij. Een minuut nadat de leverancier klaar is, gaat Pro vanzelf verder. Je andere batterijen werken gewoon door. Je hoeft niets in te stellen. Geeft je Sessy dit niet door, bijvoorbeeld door oudere software? Dan stopt Pro en gaat hij na 30 rustige minuten verder, hooguit één keer per dag.

## Ik zie ‘Configuratiefout’ in plaats van de kaarten

Sinds 1.0.9 starten de kaarten vanzelf na een herstart of update; blijft de melding staan, doe dan het volgende. Je browser of app heeft de kaarten van Pro nog niet geladen. Dat gebeurt als de pagina al openstond toen je Pro toevoegde of bijwerkte. Herstart Home Assistant als je dat nog niet deed, laad de pagina opnieuw (F5), of sluit de app helemaal en open hem weer. Vanaf 1.0.2 opent het dashboard altijd: bovenaan staat wat Pro nog mist, ook zonder de kaarten.

## Hoe vindt Pro mijn batterijen?

Pro kijkt in Home Assistant zelf. Hij loopt de apparaten en entiteiten na die je integraties al hebben aangemaakt en herkent een batterij aan de integratie waar hij uit komt. Per integratie die Pro kent, weet hij welke entiteit het laadniveau is, welke het vermogen en welke de batterij stuurt. Merk en model komen uit het apparaatregister van Home Assistant.

Bij de eerste start zie je de batterijen die Pro vond en bevestig je ze. Staat de jouwe er niet tussen? Voeg hem dan zelf toe: Pro kijkt in de entiteiten van dat apparaat en doet een voorstel, en jij bevestigt het. Met **Nieuw apparaat** (Rapport, Iets melden) komt het apparaat in een volgende versie standaard in de lijst.

## Mijn Marstek is gekoppeld via de API van Marstek

Die koppeling is niet stabiel: de batterij kan een laadopdracht na korte tijd loslaten. We raden sturen via de API daarom af. Pro stuurt hem wel als je dat bevestigt. Zo stap je over op Modbus TCP:

1. Sluit de batterij aan op je netwerk. Een v3 krijgt een netwerkkabel. Een v1 of v2 krijgt een kastje dat RS485 omzet naar je netwerk.
2. Voeg in Home Assistant de Modbus-integratie voor je batterij toe.
3. Zet de vier stuur-entiteiten aan: RS485 Control Mode, Force Mode, Set Charge Power en Set Discharge Power (Instellingen, Apparaten en diensten, Entiteiten, **Ingeschakeld**).
4. Herstart Home Assistant en bevestig in Pro dat hij de batterij mag sturen.
5. Haal de oude batterij uit Pro. Vraagt Pro of het dezelfde batterij is, antwoord dan **Ja**. Komt die vraag niet, open dan Instellingen, kies de tegel **Batterijen**, open **Meer** en kies **Batterijen toevoegen of weghalen**.
6. Zet de oude API-integratie uit.

## Pro vindt mijn batterij, netmeter of zonnepanelen niet

Pro zoekt de batterijen bij het starten. Herstart Home Assistant eerst.

- **Netmeter en zon:** open Instellingen en kies de tegel **Meter en zon**. Pro toont hooguit tien sensoren die goed passen, met een voorstel bovenaan als Pro zeker genoeg is. Staat de juiste er niet bij? Tik dan op **Zoek in alle sensoren** en typ een deel van de naam. Dan zoekt Pro ook tussen sensoren zonder woord als zon in de naam. In de eerste start werkt het net zo.
- **Batterij:** Pro herkent een Marstek automatisch langs drie routes: via Modbus TCP/IP (vanaf V3, zonder extra hardware), via een ESP32-bordje (RS485) of via MQTT, ook als je de sensoren een andere naam gaf. Bij Modbus TCP/IP moeten de stuur-entiteiten in de integratie aan staan; Pro noemt welke nog uit staan. Wordt er verder niets gevonden, dan neemt Pro elke batterij die een laadniveau en een batterijvermogen meldt, alleen uitlezen. Bij een andere koppeling voeg je hem zelf toe: open Instellingen, kies de tegel **Batterijen**, open daar **Meer** en kies **Batterijen toevoegen of weghalen**. Daar staat ook een apparaat van een onbekend model toevoegen.
- **Melden:** meld het daarna via Rapport, Iets melden, **Nieuw apparaat**. Je melding komt op GitHub terecht met alle entiteiten van het apparaat, anoniem: geen namen en geen ids. Zo werkt het in een volgende versie wel vanzelf.

## De melding “Batterij volgt Pro niet”

Pro stuurt hem als een batterij 5 minuten lang iets anders doet dan Pro vraagt: de verkeerde kant op, vermogen terwijl Pro om rust vraagt, veel meer dan gevraagd, of stilstaan terwijl hij kan werken. Pro heeft het dan al drie keer opnieuw geprobeerd. Is een batterij vol, leeg of te koud, dan krijg je deze melding niet. Meestal stuurt iets anders de batterij: een CT van de batterij zelf, de app van de fabrikant (zet hem niet op handmatig) of een andere regeling. Zet dat uit; Pro meldt het als de batterij weer volgt. Het rapport toont het moment bij Acties. Wil je deze melding uitzetten, open dan Instellingen, kies de tegel **Meldingen** en open daar **Meer**.

## Wat doet Pro bij een stroomuitval?

Valt de netmeter weg en meldt je batterij dat hij los van het net draait, dan stuurt Pro niets, zodat de batterij zijn eigen noodstroom regelt. Je krijgt dan de melding dat de batterijen op noodstroom draaien. Niet elke batterij geeft dit door aan Pro. Dan krijg je de melding dat de netmeter ontbreekt.

## Mijn dagopbrengst is negatief op een dag dat Pro veel heeft geladen

Dat kan. Op een dag waarop Pro vooral bijlaadt voor later, telt de extra lading in de batterij mee, maar tegen de laagste inkoopprijs van het plan. Laden kost meer en er gaat wat verloren bij het laden. Het voordeel komt op de dag dat die lading de dure kwartieren dekt.

De melding “Besparing onder Nul op de Meter” telt de waarde van de lading die je bewaarde mee: een dag waarop Pro lading in de batterij hield, lijkt niet duurder dan Nul op de Meter. Hij komt als de afgelopen twee dagen samen meer dan 0,10 euro duurder waren.

In versie 1.0.0 zat ook een rekenfout: Pro begon elke dag opnieuw bij de echte lading van de batterij. Een verschil tussen het eind van de ene dag en het begin van de volgende telde daardoor nergens mee. Dit is opgelost in 1.0.1: de berekening loopt door van dag tot dag, en na de update worden alle dagen eenmalig opnieuw berekend.

## Waarom reageert mijn batterij pas na 10 seconden?

Staat er bij je batterij een reactietijd van ongeveer 10 seconden, dan ligt dat meestal niet aan je P1-meter. Het getal zegt hoe lang het duurt voordat Pro ziet dat de batterij een nieuwe opdracht uitvoert. Pro wacht daarop voordat het opnieuw bijstuurt, anders gaat het regelen schommelen.

Vaak komt het door de integratie van je batterij: die leest het vermogen maar eens in de zoveel seconden uit. Bij Marstek Venus Modbus is dat standaard eens per 10 seconden, om je netwerk niet te zwaar te belasten. Om mee te sturen mag het sneller:

1. Ga in Home Assistant naar **Instellingen > Apparaten en diensten > Marstek Venus Modbus** en kies **Configureren**.
2. Kies **Polling-intervallen**.
3. Zet **High-prioriteit interval** van 10 op 5 seconden.

Lager dan 5 heeft weinig zin, want sneller stuurt Pro deze batterij niet bij. In Pro hoef je niets te veranderen: Pro meet de reactietijd zelf opnieuw. Het getal zakt pas na een aantal nieuwe metingen, dus niet meteen. Krijg je daarna meldingen dat de verbinding wegvalt, zet het dan terug op 10.

## Salderen is gestopt. Wat krijg ik nog terug, en wat doet Pro daarmee?

Tot en met 31 december 2026 kreeg je met salderen voor je teruggeleverde stroom ongeveer evenveel terug als je betaalde, tot je eigen verbruik. Vanaf 1 januari 2027 krijg je de energiebelasting niet meer terug. Zelf gebruiken levert daardoor bijna altijd meer op dan terugleveren.

**Voorbeeld: Zonneplan, dynamisch contract.** Je krijgt de kale marktprijs, zonder btw en energiebelasting. Tussen zonsopkomst en zonsondergang komt daar 1,65 cent bij, en 10 procent over het totaal. Dat geldt ook als het bewolkt is.

| Je betaalt per kWh | Je krijgt overdag | Je krijgt in het donker |
|---|---|---|
| 16,7 ct | 5,5 ct | 3,3 ct |
| 25,0 ct | 13,0 ct | 10,2 ct |
| 28,7 ct | 16,4 ct | 13,3 ct |
| 57,7 ct | 42,8 ct | 37,2 ct |

De extra vergoeding overdag geldt tot 7.500 kWh per jaar, en alleen als de marktprijs plus 1,65 cent boven nul ligt. Heb je een andere leverancier, dan gelden andere bedragen. Pro rekent met het contract dat je hebt ingevuld.

### Wat doet Pro?

In deze voorbeelden gaat bij laden en ontladen samen 20 procent verloren. Pro rekent met het rendement van je eigen batterij. Een kWh uit de batterij moet daarnaast minstens 2 cent voordeel geven.

**1. De zon schijnt en je houdt stroom over: Pro bewaart die.**
Terugleveren geeft 5,5 cent per kWh. Bewaar je die kWh, dan houd je na het verlies 0,8 kWh over voor de avond. Bij een avondprijs van 28,7 cent bespaart dat 23 cent. Pas als de batterij vol is, gaat de rest naar het net.

**2. Een gewone avond: Pro gebruikt de batterij voor je huis.**
Zelf gebruiken bespaart 28,7 cent per kWh en terugleveren geeft 13,3 cent. Pro levert dus niet terug uit de batterij en bewaart wat over is voor later. Met salderen kon verkopen op zo'n avond nog wel lonen.

**3. Een nacht zonder zon in het vooruitzicht: Pro laadt goedkoop bij voor je eigen verbruik.**
Je laadt voor 16,7 cent. Met het verlies kost een kWh uit de batterij 20,9 cent, en met de 2 cent erbij 22,9 cent. Kost stroom overdag of 's avonds 28,7 cent, dan loont het. Kost de nachtstroom 25 cent, dan kom je met het verlies al op 31,3 cent en laadt Pro niet bij.

**4. Een uitzonderlijk dure avond: Pro levert soms toch terug.**
Stroom kost 57,7 cent en terugleveren geeft in het donker 37,2 cent. Eerst krijgt je huis stroom uit de batterij. Is er meer over dan je huis in die dure uren nodig heeft, dan vergelijkt Pro: verkopen geeft 37,2 cent, bewaren voor na de piek bespaart 32,7 cent. Verkopen is dan beter.

### Moet ik iets instellen?

Bij Zonneplan niet: heb je Zonneplan als leverancier gekozen, dan rekent Pro vanaf 1 januari vanzelf met de nieuwe regels. Bij een andere leverancier kijk je bij **Instellingen > Contract en prijzen** of de terugleverprijs klopt met je contract. Kreeg je een melding dat je leveranciersprofiel verandert, tik dan daar onder **Klopt er iets niet?** op **Opnieuw toepassen**. Let op: dat zet ook de waarden terug die je zelf hebt aangepast.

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
- **Vanuit een waarschuwing:** open Instellingen en tik op **Controleer mijn installatie**. Daar staat bij elke regel die niet in orde is de knop **Dit melden**.

Alleen een beheerder van Home Assistant kan de gegevens meesturen. Het rapport zelf (**Rapport openen**) bevat wel sensornamen: lees het na voordat je het deelt. Alle meldingen staan op [GitHub](https://github.com/satscan1/batterijplan-pro/issues).

Vragen of meepraten? Kom naar de [SatScan Discord](https://discord.gg/eASY4eu7rF).

Verder: [06 · Contracten](06-contracts.nl.md)
