# 06 · Veelgestelde vragen

*[Terug naar de README](../README.nl.md) · English: [06-faq.md](06-faq.md) · Deutsch: [06-faq.de.md](06-faq.de.md)*

Gaat er iets mis, bijvoorbeeld een batterij die niets doet of een rode melding? Kijk dan in [05 · Problemen oplossen](05-troubleshooting.nl.md).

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

In deze voorbeelden gaat bij laden en ontladen samen 20 procent verloren. Pro rekent met het rendement van je eigen batterij. Een kWh uit de batterij moet daarnaast 2 cent minimaal voordeel geven.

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

## Waarom reageert mijn batterij pas na 10 seconden?

Staat er bij je batterij een reactietijd van ongeveer 10 seconden, dan ligt dat meestal niet aan je P1-meter. Het getal zegt hoe lang het duurt voordat Pro ziet dat de batterij een nieuwe opdracht uitvoert. Pro wacht daarop voordat het opnieuw bijstuurt, anders gaat het regelen schommelen.

Vaak komt het door de integratie van je batterij: die leest het vermogen maar eens in de zoveel seconden uit. Bij Marstek Venus Modbus is dat standaard eens per 10 seconden, om je netwerk niet te zwaar te belasten. Om mee te sturen mag het sneller:

1. Ga in Home Assistant naar **Instellingen > Apparaten en diensten > Marstek Venus Modbus** en kies **Configureren**.
2. Kies **Polling-intervallen**.
3. Zet **High-prioriteit interval** van 10 op 5 seconden.

Lager dan 5 heeft weinig zin, want sneller stuurt Pro deze batterij niet bij. In Pro hoef je niets te veranderen: Pro meet de reactietijd zelf opnieuw. Het getal zakt pas na een aantal nieuwe metingen, dus niet meteen. Krijg je daarna meldingen dat de verbinding wegvalt, zet het dan terug op 10.

## Waarom ontlaadt de batterij niet?

Dat is vaak bewust. De meest voorkomende redenen:

- Pro staat op **Schaduw**: hij stuurt niets.
- Het plan **houdt de lading vast** voor een duurder moment.
- Het **prijsverschil is te klein**: er gaat een deel verloren bij laden en ontladen (het omzettingsverlies), en daarbovenop moet 2 cent per kWh minimaal voordeel overblijven, plus het bedrag voor slijtage als je dat laat meerekenen. Pro rekent dit zelf uit; wil je het zien, open dan Instellingen, kies de tegel **Sturen en regels**, open daar **Doet Pro zelf** en kijk bij **Prijsverschil om te ontladen**.
- Er is **zonoverschot**: dan plant Pro geen ontladen.
- De **auto laadt**: de batterij ontlaadt dan niet in de auto. Koos je in Instellingen, bij de tegel **EV en grootverbruikers**, een aan/uit-sensor of schakelaar, kijk dan of die alleen aan staat als de auto echt laadt. Blijft hij altijd aan, dan ontlaadt de batterij niet: kies daar dan Vermogen, met de vermogenssensor van je laadpaal.
- De batterij staat op de **laagste lading**, of de rest is je **reserve** (in Instellingen, bij de tegel **Batterijen**).
- **Terugleveren uit de batterij** staat uit (in Instellingen, bij de tegel **Sturen en regels**), of **Ontladen volgens het plan** staat uit (open daar **Meer**). Bij een nieuwe installatie staat terugleveren uit.
- Terugleveren zou geld kosten (negatieve terugleverprijs).
- Een meting ontbreekt: zonder netmeting of laadstand doet Pro niets met de batterij.

De briefing op het hoofdscherm en het rapport laten zien wat Pro doet.

## Waarom laadt Pro niet van het net?

Laden van het net loont alleen als opslaan en later gebruiken goedkoper is dan op dat latere moment inkopen. Het speelt vooral bij een dynamisch contract. Controleer ook of **Laden van het net** aan staat (in Instellingen, bij de tegel **Sturen en regels**).

## Moet ik mijn andere regeling verwijderen?

Nee. Zet hem uit, zodat hij niets meer naar de batterij schrijft, wacht 10 minuten en begin in **Schaduw**.

## Wat doe ik met de Marstek-app als Pro stuurt?

Zet de Marstek-app niet op handmatig: die stand gaat boven alles, ook boven Pro, en dan doet de batterij niets meer.

Je hoeft verder niets in de app te veranderen. Zet je Pro op **Sturen**, dan neemt Pro de batterij over en staat er in de app geen modus meer aangevinkt: dat is normaal. Zet je Sturen weer uit, dan zet Pro je oude stand terug.

## Hoe vindt Pro mijn batterijen?

Pro kijkt in Home Assistant zelf. Hij loopt de apparaten en entiteiten na die je integraties al hebben aangemaakt en herkent een batterij aan de integratie waar hij uit komt. Per integratie die Pro kent, weet hij welke entiteit het laadniveau is, welke het vermogen en welke de batterij stuurt. Merk en model komen uit het apparaatregister van Home Assistant.

Bij de eerste start zie je de batterijen die Pro vond en bevestig je ze. Staat de jouwe er niet tussen? Voeg hem dan zelf toe: Pro kijkt in de entiteiten van dat apparaat en doet een voorstel, en jij bevestigt het. Met **Nieuw apparaat** (Rapport, Iets melden) komt het apparaat in een volgende versie standaard in de lijst.

## Wat doet Pro bij een stroomuitval?

Valt de netmeter weg en meldt je batterij dat hij los van het net draait, dan stuurt Pro niets, zodat de batterij zijn eigen noodstroom regelt. Je krijgt dan de melding dat de batterijen op noodstroom draaien. Niet elke batterij geeft dit door aan Pro. Dan krijg je de melding dat de netmeter ontbreekt.

## Tibber heeft aparte sensoren voor afname en teruglevering. Welke kies ik?

Geen van beide: Pro heeft één sensor nodig die allebei laat zien, met plus voor afname en min voor teruglevering. Kies je alleen de sensor voor afname, dan ziet Pro 0 W als je teruglevert. Het zonoverschot gaat dan niet in de batterij.

Maak in Home Assistant een helper die de twee sensoren samenvoegt:

1. Ga naar **Instellingen > Apparaten en diensten > Helpers** en kies **Helper aanmaken**.
2. Kies **Template** en daarna **Sensor**.
3. Geef de sensor een naam, bijvoorbeeld "Netvermogen".
4. Vul bij de status (State) deze regel in, met de namen van je eigen twee sensoren:

   ```
   {{ states('sensor.afname') | float - states('sensor.teruglevering') | float }}
   ```

5. Kies als eenheid **W** en als apparaatklasse **Vermogen**, en sla op.
6. Open in Pro **Instellingen**, kies de tegel **Meter en zon** en kies de nieuwe sensor bij **Slimme meter**. Staat hij er niet bij, tik dan op **Zoek in alle sensoren** en typ de naam.

Voorbeeld: je neemt 0 W af en levert 520 W terug. De nieuwe sensor geeft dan −520 W. Controleer dat op een moment met zonoverschot: het getal moet onder nul staan. Geven je twee sensoren kW, kies dan **kW** als eenheid.

Dit werkt ook bij andere meters met een aparte sensor voor afname en teruglevering.

## Waarom is mijn dagopbrengst soms negatief?

Dat kan. Op een dag waarop Pro vooral bijlaadt voor later, telt de extra lading in de batterij mee, maar tegen de laagste inkoopprijs van het plan. Laden kost meer en er gaat wat verloren bij het laden. Het voordeel komt op de dag dat die lading de dure kwartieren dekt.

De melding “Besparing onder Nul op de Meter” telt de waarde van de lading die je bewaarde mee: een dag waarop Pro lading in de batterij hield, lijkt niet duurder dan Nul op de Meter. Hij komt als de afgelopen twee dagen samen meer dan 0,10 euro duurder waren.

In versie 1.0.0 zat ook een rekenfout: Pro begon elke dag opnieuw bij de echte lading van de batterij. Een verschil tussen het eind van de ene dag en het begin van de volgende telde daardoor nergens mee. Dit is opgelost in 1.0.1: de berekening loopt door van dag tot dag, en na de update worden alle dagen eenmalig opnieuw berekend.

## Waarom vraagt Pro om mijn batterijprofiel?

Kent Pro je batterij nog niet, of is dit type nog niet genoeg in de praktijk getest, dan vraagt Pro één keer of je het profiel wilt delen. Delen is vrijwillig. Je ziet eerst het hele bericht; daarna opent Pro het formulier op GitHub en druk je zelf op versturen. Pro verstuurt nooit iets uit zichzelf. Zonder GitHub-account kun je het bericht kopiëren en op de SatScan Discord plakken. Met Later vraagt Pro het na een week nog eens, met Niet meer vragen niet meer voor dit type. De knop Deel mijn batterijprofiel blijft staan bij je batterij onder Alle cijfers.
