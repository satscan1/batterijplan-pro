# 05 · Problemen oplossen

*[Terug naar de README](../README.nl.md) · English: [05-troubleshooting.md](05-troubleshooting.md) · Deutsch: [05-troubleshooting.de.md](05-troubleshooting.de.md)*

## Sturen staat aan, maar de batterij doet niets

- Je hebt bij de batterij nog niet bevestigd: **Pro mag deze batterij sturen**.
- Iets anders stuurt de batterij. Pro begint pas na 10 minuten zonder opdracht van iets anders (na een overname tijdens het sturen: 30 minuten).
- Het plan heeft op dit moment niets te doen. De briefing zegt waarom.

## Moet ik mijn andere regeling verwijderen?

Nee. Zet hem uit, zodat hij niets meer naar de batterij schrijft, wacht 10 minuten en begin in **Schaduw**.

## Er is geen plan

Zonder prijzen maakt Pro bij een dynamisch contract geen plan. De briefing en het rapport zeggen waarom en wat je kunt doen. Controleer de prijssensor bij Instellingen, Sensoren.

## De zonnesensor geeft 's nachts geen waarde

Geen probleem: tussen zonsondergang en zonsopkomst telt dat als 0 W, zonder melding.

## Melding dat de zonnemeting niet klopt

Lever je meer terug dan de zon en de batterijen samen kunnen verklaren, dan mist er waarschijnlijk een omvormer in de meting. Na 10 minuten leert Pro het huisverbruik niet meer bij, na 30 minuten krijg je een melding. Controleer de zonnesensor.

## Waarom ontlaadt de batterij niet?

Dat is vaak bewust. De meest voorkomende redenen:

- Pro staat op **Schaduw**: hij stuurt niets.
- Het plan **houdt de lading vast** voor een duurder moment.
- Het **prijsverschil is te klein**: er gaat een deel verloren bij laden en ontladen, en daarbovenop moet minstens 2 cent per kWh overblijven.
- Er is **zonoverschot**: dan plant Pro geen ontladen.
- De **auto laadt**: de batterij ontlaadt dan niet in de auto.
- De batterij staat op de **laagste lading**, of de rest is je **minimale reserve**.
- De regel **Ontladen** of **Terugleveren** staat uit. Bij een nieuwe installatie staat terugleveren uit.
- Terugleveren zou geld kosten (negatieve terugleverprijs).
- Een meting ontbreekt: zonder netmeting of laadstand doet Pro niets met de batterij.

De briefing op het hoofdscherm en het rapport laten zien wat Pro doet.

## Waarom laadt Pro niet van het net?

Laden van het net loont alleen als opslaan en later gebruiken goedkoper is dan op dat latere moment inkopen. Het speelt vooral bij een dynamisch contract. Controleer ook of de regel **Laden** aan staat.

## Ik zie een rode melding

- **Sturen** in rood: geen fout. Pro stuurt de batterijen.
- **"Zonder netmeting staan de batterijen op stand-by"**: de sensor van je netmeter geeft geen waarde. Herstel die sensor of kies een andere bij Instellingen, Sensoren.
- Een bron met **ontbreekt**: zoek opnieuw of kies een andere sensor.
- **EMS-koppeling** rood: de koppeling staat aan, maar er wordt door fouten niets gedeeld. Controleer de andere app of zet de koppeling uit.
- Een rode kaart van Home Assistant dat een onderdeel niet bestaat, vlak na installeren of bijwerken: herstart Home Assistant en ververs de browser (op de telefoon: de app sluiten en opnieuw openen).

Oranje **Sturen geblokkeerd** betekent dat iets anders de batterij stuurt of dat Pro nog opstart. Zet de andere sturing uit. Is Pro tijdens het sturen uitgestapt, dan begint hij na 30 rustige minuten vanzelf weer, hooguit één keer per dag; daarna zet je de schakelaar zelf opnieuw op Sturen.

## Ik zie ‘Configuratiefout’ in plaats van de kaarten

Je browser of app heeft de kaarten van Pro nog niet geladen. Dat gebeurt als de pagina al openstond toen je Pro toevoegde of bijwerkte. Herstart Home Assistant als je dat nog niet deed, laad de pagina opnieuw (F5), of sluit de app helemaal en open hem weer. Vanaf 1.0.2 opent het dashboard altijd: bovenaan staat wat Pro nog mist, ook zonder de kaarten.

## Pro vindt mijn batterij, netmeter of zonnepanelen niet

Pro zoekt de batterijen bij het starten. Herstart Home Assistant eerst.

- **Netmeter en zon:** Instellingen, Standaard, Sensoren. Pro toont daar een lijst met de meest logische sensoren bovenaan. Staat de jouwe er niet tussen? Typ dan een deel van de naam, dan zoekt Pro door al je sensoren.
- **Batterij:** Pro herkent een Marstek automatisch langs drie routes: via Modbus TCP/IP (vanaf V3, zonder extra hardware), via een ESP32-bordje (ESPHome, RS485) of via MQTT, ook als je de sensoren een andere naam gaf. Bij Modbus TCP/IP moeten de stuur-entiteiten in de integratie aan staan; Pro noemt welke nog uit staan. Wordt er verder niets gevonden, dan neemt Pro elke batterij die een laadniveau en een batterijvermogen meldt, alleen uitlezen. Bij een andere koppeling voeg je hem zelf toe via Instellingen, Standaard, Batterijprofielen, **Apparaat van een onbekend model toevoegen**.
- **Melden:** meld het daarna via Rapport, Iets melden, **Nieuw apparaat**. Je melding komt op GitHub terecht, met je koppeling en de namen van je sensoren. Zo werkt het in een volgende versie wel vanzelf.

## Mijn dagopbrengst is negatief op een dag dat Pro veel heeft geladen

Dat kan. Op een dag waarop Pro vooral bijlaadt voor later, telt de extra lading in de batterij mee, maar tegen de laagste inkoopprijs van het plan. Laden kost meer en er gaat wat verloren bij het laden. Het voordeel komt op de dag dat die lading de dure kwartieren dekt.

In versie 1.0.0 zat ook een rekenfout: Pro begon elke dag opnieuw bij de echte lading van de batterij. Een verschil tussen het eind van de ene dag en het begin van de volgende telde daardoor nergens mee. Dit is opgelost in 1.0.1: de berekening loopt door van dag tot dag, en na de update worden alle dagen eenmalig opnieuw berekend.

## Vragen en antwoorden

### Heb ik een slimme laadpaal of een omvormer met Modbus nodig?

Nee. Voor de auto is een kWh-meter op de laadpaal genoeg. Kies die bij Instellingen, Standaard, Sensoren als sensor van de laadpaal. Pro ziet dan zelf dat de auto laadt zodra het vermogen boven de drempel komt. Of de auto is aangesloten, hoeft Pro niet te weten. Pro stuurt de laadpaal niet, maar zorgt dat je thuisbatterij niet in de auto verdwijnt (Expert, **Auto laadt**). Voor de zon is een kWh-meter achter de omvormer genoeg.

### Werkt Pro op zichzelf, of heb ik nog een andere regeling nodig?

Pro werkt helemaal op zichzelf. Het heeft een eigen planner en een eigen aansturing. Een andere regeling is niet nodig, en mag ook niet tegelijk sturen (zie *Moet ik mijn andere regeling verwijderen?*).

### Moet ik bij een Marstek de RS485-stand zelf aanzetten?

Nee. In **Schaduw** schrijft Pro niets naar je batterij. Zet je Pro op **Sturen**, dan zet Pro zelf de RS485-stand aan. Vóór de eerste opdracht onthoudt Pro hoe je batterij stond. Stop je met sturen, dan zet Pro die stand terug. Daarna bedien je de batterij weer gewoon met de app van de fabrikant.

### Hoe laad ik de batterij een keer handmatig?

Zet Pro op **Schaduw**. Pro stuurt dan niets meer en zet de batterij terug zoals hij stond. Laad daarna met de eigen bediening van je batterij in Home Assistant, of met de app van de fabrikant. Is de batterij vol genoeg, zet Pro dan weer op **Sturen**. Laat Pro niet op Sturen staan terwijl je zelf laadt: dan werken de twee elkaar tegen.

### Kan Pro al leren voordat mijn batterij er is?

Nog niet. Pro berekent je verbruik uit de netmeter, de zon en de batterij. Zonder batterij leert Pro nog niets, en het scherm meldt *Geen batterij gevonden*. Zodra je batterij in Home Assistant staat, vindt Pro hem vanzelf en begint het te leren.

## Melden

Kom je er niet uit? [Meld het](https://github.com/satscan1/batterijplan-pro/issues), of gebruik de knop **Rapport** in Pro. Het rapport bevat sensornamen: lees het na voordat je het deelt.

Vragen of meepraten? Kom naar de [SatScan Discord](https://discord.gg/eASY4eu7rF).

Verder: [06 · Contracten](06-contracts.nl.md)
