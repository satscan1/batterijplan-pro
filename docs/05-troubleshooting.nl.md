# 05 · Problemen oplossen

*[Terug naar de README](../README.nl.md) · English: [05-troubleshooting.md](05-troubleshooting.md) · Deutsch: [05-troubleshooting.de.md](05-troubleshooting.de.md)*

## Sturen staat aan, maar de batterij doet niets

- Je hebt bij de batterij nog niet bevestigd: **Pro mag deze batterij sturen**.
- Iets anders stuurt de batterij. Pro begint pas na 10 minuten zonder opdracht van iets anders (na een overname tijdens het sturen: 30 minuten).
- Het plan heeft op dit moment niets te doen. De briefing zegt waarom.

## Moet ik mijn andere regeling verwijderen?

Nee. Zet hem uit, zodat hij niets meer naar de batterij schrijft, wacht 10 minuten en begin in **Schaduw**.

## Wat doe ik met de Marstek-app als Pro stuurt?

Zet de Marstek-app niet op handmatig: die stand gaat boven alles, ook boven Pro, en dan doet de batterij niets meer.

Je hoeft verder niets in de app te veranderen. Zet je Pro op **Sturen**, dan neemt Pro de batterij over en staat er in de app geen modus meer aangevinkt: dat is normaal. Zet je Sturen weer uit, dan zet Pro je oude stand terug.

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

Sinds 1.0.9 starten de kaarten vanzelf na een herstart of update; blijft de melding staan, doe dan het volgende. Je browser of app heeft de kaarten van Pro nog niet geladen. Dat gebeurt als de pagina al openstond toen je Pro toevoegde of bijwerkte. Herstart Home Assistant als je dat nog niet deed, laad de pagina opnieuw (F5), of sluit de app helemaal en open hem weer. Vanaf 1.0.2 opent het dashboard altijd: bovenaan staat wat Pro nog mist, ook zonder de kaarten.

## Hoe vindt Pro mijn batterijen?

Pro kijkt in Home Assistant zelf. Hij loopt de apparaten en entiteiten na die je integraties al hebben aangemaakt en herkent een batterij aan de integratie waar hij uit komt. Per integratie die Pro kent, weet hij welke entiteit het laadniveau is, welke het vermogen en welke de batterij stuurt. Merk en model komen uit het apparaatregister van Home Assistant.

Bij de eerste start zie je de batterijen die Pro vond en bevestig je ze. Staat de jouwe er niet tussen? Voeg hem dan zelf toe: Pro kijkt in de entiteiten van dat apparaat en doet een voorstel, en jij bevestigt het. Met **Nieuw apparaat** (Rapport, Iets melden) komt het apparaat in een volgende versie standaard in de lijst.

## Pro vindt mijn batterij, netmeter of zonnepanelen niet

Pro zoekt de batterijen bij het starten. Herstart Home Assistant eerst.

- **Netmeter en zon:** Instellingen, Standaard, Sensoren. Pro toont daar een lijst met de meest logische sensoren bovenaan. Staat de jouwe er niet tussen? Typ dan een deel van de naam, dan zoekt Pro door al je sensoren. Ook de eerste start heeft onder elke lijst een zoekveld: dat zoekt door alle vermogenssensoren (W/kW), ook een sensor zonder woord als zon in de naam, zonder grens aan het aantal.
- **Batterij:** Pro herkent een Marstek automatisch langs drie routes: via Modbus TCP/IP (vanaf V3, zonder extra hardware), via een ESP32-bordje (ESPHome, RS485) of via MQTT, ook als je de sensoren een andere naam gaf. Bij Modbus TCP/IP moeten de stuur-entiteiten in de integratie aan staan; Pro noemt welke nog uit staan. Wordt er verder niets gevonden, dan neemt Pro elke batterij die een laadniveau en een batterijvermogen meldt, alleen uitlezen. Bij een andere koppeling voeg je hem zelf toe via Instellingen, Standaard, Batterijprofielen, **Apparaat van een onbekend model toevoegen**.
- **Melden:** meld het daarna via Rapport, Iets melden, **Nieuw apparaat**. Je melding komt op GitHub terecht met alle entiteiten van het apparaat, anoniem: geen namen en geen ids. Zo werkt het in een volgende versie wel vanzelf.

## De melding “Batterij volgt Pro niet”

Pro stuurt hem als een batterij die Pro stuurt 5 minuten lang meer dan 150 W anders laadt of ontlaadt dan Pro vraagt, ook als Pro om rust vraagt. Een batterij die in de goede richting minder levert dan gevraagd telt niet (hij is vol, leeg of zit tegen een grens). Meestal stuurt iets anders de batterij: een CT van de batterij zelf, de app van de fabrikant (zet hem niet op handmatig) of een andere regeling. Zet dat uit; Pro meldt het als de batterij weer volgt. Het rapport toont het moment bij Acties. Je kunt deze melding uitzetten bij Instellingen, Basis, Meldingen.

## Mijn dagopbrengst is negatief op een dag dat Pro veel heeft geladen

Dat kan. Op een dag waarop Pro vooral bijlaadt voor later, telt de extra lading in de batterij mee, maar tegen de laagste inkoopprijs van het plan. Laden kost meer en er gaat wat verloren bij het laden. Het voordeel komt op de dag dat die lading de dure kwartieren dekt.

De melding “Besparing onder Nul op de Meter” telt de waarde van de lading die je bewaarde mee: een dag waarop Pro lading in de batterij hield, lijkt niet duurder dan Nul op de Meter. Hij komt als de afgelopen twee dagen samen meer dan 0,25 euro duurder waren.

In versie 1.0.0 zat ook een rekenfout: Pro begon elke dag opnieuw bij de echte lading van de batterij. Een verschil tussen het eind van de ene dag en het begin van de volgende telde daardoor nergens mee. Dit is opgelost in 1.0.1: de berekening loopt door van dag tot dag, en na de update worden alle dagen eenmalig opnieuw berekend.

## Melden

Kom je er niet uit? [Meld het](https://github.com/satscan1/batterijplan-pro/issues), of gebruik de knop **Rapport** in Pro. Het rapport bevat sensornamen: lees het na voordat je het deelt.

Vragen of meepraten? Kom naar de [SatScan Discord](https://discord.gg/eASY4eu7rF).

Verder: [06 · Contracten](06-contracts.nl.md)
