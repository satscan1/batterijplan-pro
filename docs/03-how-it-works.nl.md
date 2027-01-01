# 03 · Hoe het werkt

*[Terug naar de README](../README.nl.md) · English: [03-how-it-works.md](03-how-it-works.md) · Deutsch: [03-how-it-works.de.md](03-how-it-works.de.md)*

## Het plan

Pro maakt een plan zo ver vooruit als de energieprijzen bekend zijn, houdt rekening met je huisverbruik en de zonverwachting, en stuurt het plan zo nodig per kwartier bij. Daarnaast leert hij voortdurend je huisverbruik en de Nul-op-de-Meter-regeling op de P1-meter.

<p align="center"><img src="screenshots/nl/01-overzicht.webp" width="95%" alt="Het hoofdscherm met het plan"></p>

## Hoe Pro beslist

Pro kijkt zo ver vooruit als de prijzen bekend zijn, met per kwartier je verwachte huisverbruik en de zonverwachting, en stuurt per kwartier bij. Voor elke kWh stelt hij vier vragen:

1. **Hoeveel zon komt er?** Wat de zon over heeft gaat de batterij in en dekt later je huis. Dat is Nul op de Meter, het vertrekpunt. In een kwartier met zonoverschot ontlaadt Pro nooit.
2. **Loont goedkoop bijladen voor eigen gebruik?** Alleen als het prijsverschil groter is dan het omzettingsverlies (volgens het gemeten rendement van je eigen batterijen) plus 2 cent per kWh minimaal voordeel. Gebruik je de stroom zelf, dan telt de prijs die je anders voor stroom van het net betaalt. Laat je slijtage meerekenen, dan komt die er nog bij. Wat de zon later nog aanvult, laadt Pro niet van het net.
3. **Loont terugleveren?** Je huis gaat voor. Pro verkoopt alleen de kWh die meer opleveren dan bewaren, na het omzettingsverlies, de 2 cent minimaal voordeel en de slijtage als je die laat meerekenen. Lever je terug, dan telt wat je leverancier je ervoor betaalt.
4. **Levert het plan meer op dan alleen Nul op de Meter?** Zo niet, dan doet Pro Nul op de Meter. Het verschil in euro staat in de briefing.

In de grafiek heeft elke actie een kleur: blauw = laden van het net, paars = laden met zon, groen = eigen gebruik, oranje = vasthouden voor later, roze = terugleveren, grijs = niet laden en niet ontladen. De grafiek kleurt alleen waar Pro iets anders doet dan Nul op de Meter. Groen is dan extra ontladen voor je huis. Geen kleur betekent: Pro volgt Nul op de Meter. Wil je iets niet, dan zet je het uit in Instellingen, bij de tegel **Sturen en regels**.

## Waarom verkoopt Pro soms bijna de hele batterij?

Dat lijkt misschien vreemd. Je hebt immers een thuisbatterij om zoveel mogelijk je eigen stroom te gebruiken. Maar soms levert het financieel meer op om de batterij tijdelijk te verkopen en later goedkopere stroom van het net te halen.

Pro maakt die afweging voor iedere kWh in je batterij. Daarbij vergelijkt hij twee mogelijkheden:

- **Zelf gebruiken:** je bespaart de stroomprijs die je anders aan je energieleverancier zou betalen, inclusief energiebelasting, opslag en btw.
- **Terugleveren:** je ontvangt de vergoeding die je energieleverancier geeft voor de stroom die je teruglevert.

Pro rekent zo ver vooruit als de prijzen bekend zijn en maakt deze afweging per kwartier. Daarbij houdt hij ook rekening met het rendement van de batterij: bij laden en ontladen gaat immers energie verloren.

**Een voorbeeld.** Is de terugleverprijs op een bepaald moment uitzonderlijk hoog, terwijl je later veel goedkoper stroom kunt inkopen? Dan kan het voordeliger zijn om de batterij tijdens die prijspiek te ontladen en later weer goedkoop te laden. Zijn de prijsverschillen kleiner? Dan is het vaak verstandiger om de energie in de batterij te bewaren voor je eigen verbruik tijdens de duurdere uren.

**En hoe zit het met Nul op de Meter?** Pro vergelijkt zijn berekende strategie voortdurend met de situatie waarin je de batterij alleen inzet om je eigen verbruik zoveel mogelijk af te dekken (Nul op de Meter). Levert de slimme strategie financieel minder op dan deze basisstrategie, dan kiest Pro voor Nul op de Meter. Je batterij wordt dus niet zomaar leegverkocht. Pro doet dat alleen wanneer de berekende opbrengst hoger is dan de waarde van de energie die je voor je eigen verbruik zou bewaren.

## Het prijsverschil om te ontladen

Laden of ontladen op prijs loont alleen als er iets overblijft. Pro bepaalt zelf hoeveel prijsverschil daarvoor nodig is; je hoeft niets in te stellen. Hij telt drie dingen op:

- het omzettingsverlies bij laden en ontladen, zoals Pro dat bij je eigen batterijen meet;
- 2 cent per kWh minimaal voordeel;
- het bedrag voor slijtage dat je zelf invult, als je slijtage laat meerekenen. Rekent Pro met de gemeten waarden van Battery Capacity Pro, dan telt de slijtage op een andere manier mee (zie [hieronder](#slijtage-meerekenen)).

Wil je de waarden van nu zien? Open Instellingen, kies de tegel **Sturen en regels** en open daar **Doet Pro zelf**. Ze staan bij **Prijsverschil om te ontladen**. Die regel is alleen om te lezen.

In oudere versies kon je zelf een prijsverschil invullen, of Pro het laten leren. Dat doet niet meer mee in het rekenen en staat daarom niet meer op het scherm. De twee entiteiten `number.batterijplan_pro_prijsverschil` en `switch.batterijplan_pro_prijsverschil_auto` blijven in Home Assistant bestaan, zodat je eigen automatiseringen geen fout geven. Ze hebben geen effect.

## Slijtage meerekenen

Standaard uit: alleen het omzettingsverlies en de 2 cent minimaal voordeel tellen. Zet je **Slijtage meerekenen** aan (open Instellingen, kies de tegel **Batterijen** en open daar **Meer**), dan zijn er twee manieren:

- **Met Battery Capacity Pro en Aansluiten op EMS aan** gebruikt Pro de gemeten waarden van die app: de cycli en de leeftijd van elke batterij. Pro houdt het plan dan binnen het cyclusbudget van de garantie. De kleinste winsten vallen het eerst af; stroom voor je huis wordt nooit beperkt. Vul in die app de aankoopdatum van elke batterij in.
- **Zonder die waarden** vul je zelf het **bedrag per kWh** in, in cent. Standaard 0. Pro telt dat bedrag op bij de 2 cent.

De som voor dat bedrag: aankoopbedrag / gegarandeerde cycli / capaciteit in kWh. Voorbeeld: € 1500 / 6000 / 5,12 kWh = ongeveer 5 cent. Pro rekent dit niet zelf uit.

## Meer batterijen

- Je kunt batterijen van verschillende merken door elkaar gebruiken. Pro kent per batterij zijn eigen vermogen en grenzen.
- Bij weinig vraag werkt één batterij. Bij meer vraag komen er batterijen bij.
- Bij ontladen gaat de batterij met het laagste maximale vermogen voor; een grotere komt erbij als de vraag hoger is. De beurt wisselt alleen tussen batterijen met hetzelfde vermogen. Bij laden blijft de beurt zoals hij is.
- Geeft een batterij minder dan Pro vraagt (koud, bijna leeg of bijna vol), dan springt de volgende bij. Pro rekent maar een paar minuten met dat lagere vermogen en probeert het dan opnieuw, één batterij tegelijk. Bij een trage batterij wacht Pro eerst de geleerde reactietijd af.
- Welke batterij voorgaat, wisselt per half uur, per dag of per week als je **Batterijen afwisselen** aanzet (in Instellingen, bij de tegel **Experimenten**). Per half uur gaat op de lading: bij ontladen de volste eerst, bij laden de leegste. Zo blijven ze ongeveer even vol en houd je langer genoeg vermogen over. Een batterij die al werkt, wordt pas afgelost bij een verschil van minstens 5 procentpunt, en er zit minimaal 10 minuten tussen twee wissels.
- Een batterij met temperatuursensor die warmer wordt dan **Te warm vanaf** (standaard 35 °C; open Instellingen, kies de tegel **Batterijen** en open daar **Meer**) wordt ontlast: de andere nemen zijn werk over, tot hij onder die grens min 5 graden is. Minimaal 30 minuten tussen twee wissels. Pro levert er nooit minder door.
- Zolang Pro een batterij stuurt, houdt Pro de besturingsstand van die batterij aan, ook als hij rust of vasthoudt. Anders volgt de batterij zijn eigen stand of een CT in plaats van Pro.
- Kent Pro de cycli van alle batterijen en kunnen ze evenveel vermogen leveren, dan gaat de batterij met de minste cycli vaker voorop.
- Elke batterij stopt bij zijn eigen laagste en hoogste lading; de andere gaan door.
- Per batterij kies je of Pro hem mag sturen (in Instellingen, bij de tegel **Batterijen**).
- Op het scherm Meters toont de tekening vier batterijen en telt de rest erbij.

## Welke batterijen

Pro stuurt elke batterij waarvan de integratie stuur-entiteiten heeft: Marstek, Zendure SolarFlow, Anker SOLIX (officiële integratie), Sessy, EcoFlow STREAM, MyGrid ModuleTwo, Homevolt, Indevolt (officiële integratie), Huawei LUNA2000, Sungrow, Fox ESS als je integratie de keuze “Force Charge Mode” heeft (ook bij de merken die dezelfde omvormer onder eigen naam verkopen), Sigenergy SigenStor en Victron GX. Een Solis herkent Pro niet zelf: die voeg je zelf toe, en dan kan Pro hem sturen. Bij Homevolt staat de sensor voor het vermogen eerst uit; Pro vraagt je om hem aan te zetten. Bij GoodWe hangt het van je integratie af. Kan de integratie het vermogen instellen, dan stuurt Pro in watt. Kan ze alleen laden en ontladen op vaste snelheid, dan stuurt Pro beperkt. Kan ze geen van beide, dan leest Pro de batterij alleen uit. Schijnt de zon volop terwijl de batterij ontlaadt, dan kan de omvormer je zonnepanelen tijdelijk begrenzen. Ook batterijen van de integratie die veel merken bedient (bijvoorbeeld Voltdeer, Sunpura, Lunergy, AEG Solarcube en TSUN) worden herkend, elk apparaat als een eigen batterij. Pro stuurt elke batterij pas na jouw bevestiging.

Een Indevolt geeft zijn waarden elke 30 seconden door. Pro stuurt hem daarom rustiger bij dan een batterij die elke seconde meldt, en controleert hem eerst.

**EcoFlow PowerOcean.** Pro kan hem laden, ontladen en vasthouden via de integratie van EcoFlow op je eigen netwerk.
- Zet in de app van EcoFlow de regelwijze op Modbus.
- Pro stuurt hem alleen als hij de enige batterij is die meedoet; naast een andere batterij leest Pro hem alleen uit.
- Voor het eerst sturen controleert Pro kort of laden, ontladen en vasthouden werken. Gaat dat niet goed, dan geeft Pro hem terug en stuurt hem niet.
- Vraagt je plan niets bijzonders, dan staat de batterij in zijn eigen stand. Bij vasthouden geeft Pro een instelpunt van 1 W; komt er dan zon over, dan gaat hij terug naar zijn eigen stand om die op te slaan.
- Je noodstroomreserve leest Pro alleen; daaronder plant Pro niet.
- We hebben zelf geen PowerOcean. Kijk de eerste dagen mee. De PowerOcean Plus kan bij grote sprongen in het verbruik schommelen.

**Een Marstek stuurt Pro langs drie routes:**

- via **Modbus TCP/IP** (vanaf V3, zonder extra hardware);
- via een **ESP32-bordje** (RS485);
- via **MQTT**.

Sturen via de **API van Marstek** raden we af: die is niet stabiel en de batterij kan een laadopdracht na korte tijd loslaten. Het kan nog wel, na je bevestiging. Stap liever over op Modbus TCP; de stappen staan in hoofdstuk 05, bij **Mijn Marstek is gekoppeld via de API van Marstek**.

**Alleen uitlezen:** een batterij die je leverancier stuurt en een batterij waarvan de integratie geen vermogen kan instellen. In het venster Batterijen en in Instellingen, bij de tegel **Batterijen**, staat dan dat sturen nog niet kan en waarom; je kunt het sturen daar niet aanzetten. In een stapel batterijen is alleen de hoofdbatterij (master) te sturen.

**Pro stuurt de batterijen van die integratie met veel merken** met een instelpunt in vermogen (plus is laden, min is ontladen, 0 is rust). Pro bewaart je werkmodus (bijvoorbeeld de AI-modus of Manual) vóór de eerste opdracht en zet precies die terug als Pro de batterij teruggeeft. Pro bewaart nooit een stand die Pro zelf veroorzaakte: is er niets bewaard, dan kiest Pro er geen.

**Een batterij die Pro niet kent:** Pro leest alle entiteiten van hetzelfde apparaat anoniem uit (geen namen, geen ids) en doet een voorstel voor het instelpunt en de werkmodus. Jij bevestigt alleen; Pro stuurt nooit zonder jouw bevestiging. De lijst gaat ook mee in "Nieuw apparaat melden" en in het rapport.

Staan stuur-entiteiten in de integratie uit, dan noemt Pro welke je aan moet zetten, met de knop **Aanzetten** in Instellingen, bij de tegel **Batterijen**. Bij Sigenergy mag de integratie niet op alleen-lezen staan.

## Een nieuw merk: Pro controleert eerst

Kent Pro een merk nog maar kort, dan controleert hij je batterij één keer voordat hij gaat sturen. Dat gebeurt nadat jij hebt bevestigd dat Pro mag sturen. Pro laat de batterij kort laden, kort ontladen en stoppen, en kijkt of hij dat ook echt doet. Pro wacht op een rustig moment: het huis vraagt weinig, de batterij is tussen 20 en 80 % vol en je auto laadt niet. Tot de uitslag goed is, rekent Pro alleen mee; je andere batterijen stuurt hij gewoon. Is de uitslag niet duidelijk, dan probeert Pro het later nog eens. Gaat het niet goed, dan zet Pro de batterij terug op zijn eigen stand en lees je bij de tegel **Batterijen** wat er misging. Daar vind je ook de knoppen **Opnieuw proberen** en **Dit melden**.

## Het vermogen dat in je batterij is ingesteld

Veel batterijen kunnen meer dan je in de app van de fabrikant hebt ingesteld, bijvoorbeeld 800 W in plaats van 2.500 W. Niet elke batterij geeft die instelling door. Dan meet Pro hem zelf. Bij een nieuwe batterij vraagt Pro na de controle kort het hoogste vermogen en kijkt wat eruit komt. Dat doet Pro alleen als je mag terugleveren. Batterijen die Pro al stuurde, leert hij kennen tijdens het gewone gebruik. Laden leert Pro altijd tijdens het gewone gebruik. Heb je in Pro zelf een lager vermogen ingesteld, dan gaat Pro daar nooit boven, ook niet om te meten. Open Instellingen, kies de tegel **Batterijen** en kijk bij **Hoe Pro hem aanstuurt**: daar staat het gemeten vermogen. Verander je het in de app van de fabrikant, dan merkt Pro dat vanzelf, meestal binnen een week.

## Waarom staat Pro op Schaduw?

Pro begint altijd in Schaduw: hij rekent mee en laat zien wat hij zou doen, maar stuurt niets. Wil je dat Pro stuurt, zet dan zelf de schakelaar op **Sturen** en bevestig. Zorg dat niets anders tegelijk de batterij stuurt (een andere regeling of de app van de fabrikant). Pro stuurt een batterij pas na jouw bevestiging van die batterij.

Ook na een overname door iets anders kan Pro in Schaduw staan: zet de schakelaar dan opnieuw op Sturen.

## Hoe vaak stuurt Pro een batterij bij?

Pro stuurt bij in het tempo van de traagste van drie: je meter, de gemeten reactietijd van je batterij en het snelste tempo waarvan bekend is dat het veilig is voor jouw merk. Zo schrijft Pro nooit vaker naar een batterij dan goed is voor die batterij. Meer batterijen van verschillende merken werken samen in het tempo van de traagste. Tot de reactietijd gemeten is, begint Pro rustig, en bij sommige merken blijft het elke 30 seconden of elke minuut. Een batterij die alleen een werkmodus aanneemt, stuurt Pro één keer per kwartier bij.

Schommelt het bijsturen, of valt de verbinding steeds weg? Dan kiest Pro zelf een rustiger tempo, tot er weer een goede meting is. Een stop gaat altijd meteen door. Kom je boven je grens voor afname, teruglevering of een fase, dan stuurt Pro bij sommige merken sneller bij dan in het gewone tempo. Open Instellingen en kies de tegel **Batterijen**. Bij **Hoe Pro hem aanstuurt** zie je het tempo van je eigen batterij, en of de reactietijd gemeten of geschat is.

## Wat betekent "Lerend"?

Op de statuskaart staan twee dingen die leren:

- **Verbruik leren**: Pro leert per uur van de dag hoeveel je huis gebruikt. Na drie dagen kent hij je verbruik grof, na zeven dagen goed; daarna leert hij gewoon door. Minder dan drie dagen staat er "aan het leren", vanaf drie dagen "grof geleerd" (dan kun je op Sturen zetten), vanaf zeven dagen "continu leren".
- **Nul op de Meter**: Pro leert hoe strak hij het net op nul houdt. Eerst "aan het meten", dan "Lerend" met een oordeel (redelijk, goed, zeer goed) en later "Afgesteld". Leren telt alleen in uren waarin Nul op de Meter echt kon.

Je hoeft niets te doen. Tik op de (i) voor de details.

**Reactietijd**. Pro meet hoe snel je batterij volgt, aan gewone veranderingen van het gevraagde vermogen. Zijn dat er te weinig, dan doet Pro op een rustig moment een korte proef: drie keer 30 seconden tot een minuut met 150 W meer laden of minder ontladen, steeds één batterij tegelijk. Geeft je batterij geen bruikbaar vermogen, dan leest Pro het af aan je netmeter. Tot hij gemeten is, rekent Pro met een schatting.

## Kan Pro al leren voordat mijn batterij er is?

Ja. Zonder batterij telt Pro de batterij als 0 W: het verbruik van je huis is dan het net plus de zonnestroom. Pro leert dus al hoeveel je huis per uur van de dag verbruikt, en het venster Capaciteit toont al wat de dure kwartieren nodig hadden. Is de batterij er, dan vindt Pro hem en gaat verder met wat hij geleerd heeft.

## Veiligheid

- Pro stuurt niet zolang iets anders de batterij stuurt, en stopt met sturen als iets anders het overneemt. Na 30 rustige minuten begint hij vanzelf weer, hooguit één keer per dag.
- Een batterij met een ontbrekende of onmogelijke waarde gaat na 10 seconden op stop; de andere regelt door.
- Bij een stop van Home Assistant, herladen of terug naar Schaduw geeft Pro de batterijen terug. Ook als je een batterij niet meer laat sturen. Pro zet dan de werkmodus en de grenzen terug die vóór zijn eerste opdracht golden; heeft Pro die niet bewaard, dan stopt hij alleen zijn eigen lopende opdracht. Een batterij die Pro stuurt met een vermogensopdracht voor een beperkte tijd, krijgt de werkstand van vóór de eerste opdracht terug; heeft Pro die niet bewaard, dan kiest hij er geen en stopt de opdracht vanzelf binnen 5 minuten. Een batterij die door iets anders is overgenomen, laat Pro met rust.
- Pro is software. Hij vervangt geen beveiliging van je installatie. Jij blijft verantwoordelijk voor de juiste instellingen en een veilige installatie.

## Fasebewaking

Pro bewaakt je hoofdzekering per fase, als je slimme meter elke fase meet (of als je 1 fase hebt).

- Per fase is de ruimte: hoofdzekering × 230 V, min wat het huis op die fase gebruikt. Daarbij telt de hoogste belasting van de laatste 10 seconden.
- Batterijen op dezelfde fase delen die ruimte naar hun vermogen. Zonder meting stelt Pro geen grens.
- Een warmtepomp of laadpaal telt vanzelf mee, want die zit in de meting van de slimme meter.
- De hoofdzekering stel je in in Instellingen, bij de tegel **Aansluiting**. Kies je niets, dan rekent Pro met 25 A.

**Op welke fase zit je batterij?** Open Instellingen, kies de tegel **Aansluiting** en open daar **Meer**. Kies bij **Op welke fase zit elke batterij** fase 1, 2 of 3, of laat **Weet niet** staan. Dan doet Pro zelf een korte proefstap: als hij stuurt, het huis rustig is en de lading tussen 20 en 80 % zit, laadt die batterij 30 seconden 600 W meer en ontlaadt daarna 30 seconden 600 W meer (samen 2 minuten met de pauzes). Pro kijkt welke fase meebeweegt. Is er geen duidelijke uitslag, dan probeert hij het na 10 minuten opnieuw, hooguit 6 keer per dag. Een afgebroken proefstap telt niet. Zolang de fase onbekend is, rekent Pro met de drukste fase en remt hij alleen af.

**Actief ontlasten.** Komt een fase boven 95 % van de hoofdzekering, dan stoppen de batterijen op die fase eerst met laden en ontladen ze zo veel als nodig. Bij te veel teruglevering gaat het andersom. Dit gaat voor het plan en voor de regel bij een ladende auto, en werkt alleen bij batterijen waarvan de fase bekend is.

**Je installatie is plan A, Pro is plan B.** Sluit je batterijen aan op een eigen groep, of stel op een gedeelde groep het toegestane vermogen in. Dat doe je in de app van de fabrikant.

**De zonvoorspelling.** Pro zoekt hem zelf, in deze volgorde: de sensor die je koos (in Instellingen, bij de tegel **Meter en zon**), dan een zonvoorspelling die Pro aan zijn sensoren herkent, dan de zonvoorspelling van het energiedashboard van Home Assistant. Zo vindt Pro de gangbare zonvoorspellingen vanzelf.

Verder: [04 · Onderhoud en bijwerken](04-maintenance.nl.md)
