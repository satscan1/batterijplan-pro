# 02 · Het scherm

*[Terug naar de README](../README.nl.md) · English: [02-screen.md](02-screen.md) · Deutsch: [02-screen.de.md](02-screen.de.md)*

De bedragen en waarden in de plaatjes zijn voorbeeldcijfers.

## Hoofdscherm

<p align="center"><img src="screenshots/nl/01-overzicht-uitleg.webp" width="95%" alt="Hoofdscherm met de nummers 1 tot en met 12"></p>

1. **Sturen**: de schakelaar tussen Schaduw en Sturen. In Schaduw rekent Pro mee en stuurt niets. Oranje met "wacht op batterijen" betekent dat Sturen aan staat, maar dat een batterij even geen waarden geeft. Pro wacht op die batterij; eventuele andere batterijen stuurt hij door.
2. **Aansluiten op EMS**: de koppeling met andere SatScan-apps, aan of uit. De stip toont de toestand; tik erop voor uitleg.
3. **Knoppen**: Meters, Batterijen, Opbrengst, Rapport, Advies, Instellingen en Capaciteit. Elke knop opent een venster. Daarnaast staan **Iets melden** (alleen voor beheerders) en **Discord**. Discord opent de SatScan Discord in een nieuw tabblad. Zet je het experiment Auto uit thuisbatterij aan, dan komt die knop er rechts bij, met een blauwe rand.
4. **Statuskaart**: haalt Pro meer uit de batterij dan Nul op de Meter? Met wat hij aan het leren is, wat hij het komende kwartier doet, of de auto laadt en of je afwezig bent. De (i) achter een regel legt hem uit.
5. **Briefing en plan**: wat er in de batterij zit, wat Pro dit kwartier doet, wat dat oplevert ten opzichte van Nul op de Meter en waarom.
6. **Regels**: laden van het net, vasthouden, ontladen, terugleveren, de auto en Afwezig.
7. **Waar Pro bijstuurt**: de blokken waarin het plan iets anders doet dan Nul op de Meter, met een kleur per actie en de prijs.
8. **Prijs dit kwartier** (bij uurprijzen **Prijs dit uur**; in de Briefing ook "Kwartier 20:00" of "Uur 20:00"): wat je nu per kWh betaalt, de energieprijs met belasting en opslag van je contract. Vaste kosten, zoals netbeheer en het vaste maandbedrag, tellen niet mee; die betaal je toch. Daaronder de stroomkosten tot het einde van het venster van het plan, en de zon: wat er tot nu was en wat er verwacht wordt.
9. **Nog te besparen** ten opzichte van Nul op de Meter, tot het einde van het venster.
10. **In de batterij nu**: de lading, het laadniveau en wat het plan voor dit moment verwachtte.
11. **Grafiek**: links van de lijn Nu de afgelopen 24 uur (gemeten lading doorgetrokken, verwachte lading gestippeld, de gemeten zon oranje, de verwachte zon paars), rechts het plan. Wijs of tik voor de details.
12. **Balk per kwartier**: gekleurd waar Pro in dat kwartier iets anders doet dan Nul op de Meter.

De kleuren van de acties: blauw = laden van het net, paars = laden met zon, groen = eigen gebruik, oranje = vasthouden voor later, roze = terugleveren, grijs = niet laden en niet ontladen. De grafiek kleurt alleen waar Pro iets anders doet dan Nul op de Meter. Groen is dan extra ontladen voor je huis. Geen kleur betekent: Pro volgt Nul op de Meter.

## De statuskaart

<p align="center"><img src="screenshots/nl/15-kaart.webp" width="48%" alt="De statuskaart"></p>

## Meters

<p align="center"><img src="screenshots/nl/14-meters.webp" width="95%" alt="Meters"></p>

**Je ziet:** het actuele vermogen van huis, auto, zon en net, hoe lang de batterij nog meekan, de stroomverdeling en het verloop van de laatste 5 of 30 minuten. In Schaduw staat er ook wat Pro zou doen.

**Je doet:** controleer of de waarden kloppen met je huis. Klopt een meting niet, kies dan de juiste sensor in Instellingen, bij de tegel **Meter en zon** (voor de laadpaal: bij de tegel **EV en grootverbruikers**). Plus bij het net is afname, min is teruglevering.

## Batterijen

<p align="center"><img src="screenshots/nl/16-batterijen.webp" width="95%" alt="Batterijen"></p>

**Je ziet:** per batterij de laadstand, het vermogen nu (plus is laden, min is ontladen), het maximale laden en ontladen en of Pro de batterij stuurt of alleen meekijkt. Onder elke batterij staat een dunne strook met wat de batterij deed: laden, ontladen, rust of stop. Ook de celtemperatuur van elke batterij staat erbij (of "geen sensor" als de batterij er geen heeft), met "ontlast: te warm" als Pro de andere batterijen zijn werk laat overnemen (zie [03](03-how-it-works.nl.md#meer-batterijen)). Staat de reserve op Dynamisch, dan staat bovenaan de reserve van vannacht.

Per batterij zie je “Nu 58 %”, een balk van 0 tot 100 % gevuld tot de laadstand, en daaronder de laagste en de hoogste lading. De balk heeft vakken: de ondergrens van de batterij zelf (10 % als de batterij er geen doorgeeft, 11 % bij een Marstek Venus E of een Marstek waarvan Pro het model niet kent), de reserve (met de piekregel “Reserve voor o.a. pieken”, anders “Reserve”), de veiligheidsmarge en wat vrij te gebruiken is. Een vak van 0 wordt niet getekend. Staat een batterij in rust onder haar eigen ondergrens, dan is het ontbrekende stuk gedimd grijsblauw en zegt een regel onder de balk hoeveel het is: “1 % onder de ondergrens: de batterij verbruikt zelf ook wat stroom”. Onder de batterijen staat wat Pro nu boven de laagste lading overhoudt, bijvoorbeeld “Pro houdt daarboven nog 0,5 kWh reserve en 0,1 kWh veiligheidsmarge over, voor alle batterijen samen.” Eén legenda en één (i) leggen het uit voor alle batterijen samen. Alleen weergave.

**Je doet:** controleer of elke batterij de waarden geeft die je verwacht. Wijkt er een af, of wil je iets veranderen, tik dan bij die batterij op **Instellen**: de tegel Batterijen opent bij de goede batterij (of bij de groep waar hij in zit), en Terug brengt je weer hier. Dit venster zelf is alleen om te kijken.

## Opbrengst

<p align="center"><img src="screenshots/nl/11-opbrengst.webp" width="95%" alt="Opbrengst"></p>

**Je ziet:** per dag, week, maand, kwartaal of jaar wat Pro opleverde bovenop Nul op de Meter. ▲ is meer dan de periode ervoor, ▼ minder.

**Je doet:** perioden vergelijken, of de dagen als spreadsheet (CSV) opslaan. Er valt niets in te stellen.

## Rapport

<p align="center"><img src="screenshots/nl/10-rapport.webp" width="70%" alt="Rapport"></p>

Het onderdeel over de batterijen toont per batterij het herkende model en de celtemperatuur, of "geen sensor" met de reden. Ook staat de integratie erbij die de batterij uitleest. Een bron die je niet hebt (zonnepanelen, auto) staat grijs als "niet ingesteld (keuze)", niet als fout.

**Je ziet:** de knop om het rapport te openen, de knop om iets te melden en een knop naar de SatScan Discord. Het rapport begint met een status: "Alles werkt", of per probleem één regel met een link naar dat onderdeel. De knoppen bovenaan worden oranje (kijk even) of rood (een fout) met een korte reden als je erop wijst; geen kleur is in orde. Eronder heeft elk onderdeel één zin in gewone taal. De technische delen (het logboek van de regeling, wat Pro leest, de acties) staan ingeklapt onder "Voor ondersteuning". Het rapport toont ook of Pro zijn kernwerk doet, het plan en de batterijen. Het rapport onthoudt per browser het onderdeel waar je het laatst was en opent de volgende keer daar (alleen in je eigen browser, niets gaat naar Home Assistant).

**Je doet:** open het rapport als iets niet klopt. Het bevat sensornamen: lees het na voordat je het deelt.

## Advies

<p align="center"><img src="screenshots/nl/12-advies.webp" width="60%" alt="Advies"></p>

**Je ziet:** wat Pro over je verbruik leerde, hoe hij zijn plan koos en hoe je huis over de dag stroom gebruikt. Bij **Veiligheidsmarge** zie je hoeveel kWh nu is ingesteld en hoe betrouwbaar de voorspelling van je verbruik is.

**Je doet:** alleen lezen. Pro past zijn eigen keuzes zelf aan.

## Instellingen

Alles stel je in de app in, met de knop **Instellingen**. Het scherm van Batterijplan Pro in Home Assistant zelf (Apparaten & diensten) verwijst alleen nog naar de app.

Er zijn negen tegels, één per onderwerp. Tik op een tegel en wijzig de waarde; Pro past het direct toe. Op de tegel zelf staat kort hoe het ervoor staat.

<p align="center"><img src="screenshots/nl/02-basis.webp" width="95%" alt="Instellingen"></p>

| Tegel | Daar vind je |
|---|---|
| [Batterijen](#batterijen-instellingen) | Sturen, hoe laag en hoe hoog, reserve, slijtage |
| [Contract en prijzen](#contract-en-prijzen) | Leverancier, tarieven, teruglevering, prijsbron |
| [Meter en zon](#meter-en-zon) | Slimme meter, zonnepanelen, zonvoorspelling |
| [Sturen en regels](#sturen-en-regels) | Laden van het net, terugleveren, afwezig, Nul op de Meter |
| [EV en grootverbruikers](#ev-en-grootverbruikers) | Laadpaal, wat de batterij doet als de auto laadt, warmtepomp |
| [Meldingen](#meldingen) | Telefoons, type meldingen, dagelijkse update |
| [Aansluiting](#aansluiting) | Fasen, zekering, piekafvlakking in Vlaanderen |
| [Systeem](#systeem) | EMS, back-up, eerste start |
| [Experimenten](#experimenten) | Nieuwe functies om te proberen: auto uit thuisbatterij, batterijen afwisselen |

Was je de vorige indeling met drie tabbladen gewend? Al je instellingen staan er nog. De nieuwe indeling verandert geen enkele waarde, alleen de plek. Weet je niet waar iets staat, typ dan de naam in het zoekveld. Eén ding stel je niet meer in: het prijsverschil om te ontladen rekent Pro zelf uit (zie [Sturen en regels](#sturen-en-regels)).

### Zo werkt het

- **Zoeken.** Bovenaan staat een zoekveld. Typ bijvoorbeeld "reserve", "btw" of "zekering" en je staat meteen op de goede regel, ook als die onder Meer zit.
- **Controleer mijn installatie** staat boven de tegels, als één regel: alles in orde, of wat er mist. Een groen vinkje, daar en op de tegels, betekent dat het echt in orde is. Zie [hieronder](#controleer-mijn-installatie).
- **Drie lagen.** Elke tegel begint met wat bijna iedereen nodig heeft: dat is **meteen zichtbaar**. Onder **Meer** staat wat je alleen nodig hebt als jouw situatie anders is; bij Contract en prijzen heet die laag **Klopt er iets niet?**. Onder **Doet Pro zelf** staat wat Pro zelf invult, met de waarde erbij. Die kun je bijna altijd aanpassen, en met één tik weer op automatisch zetten. Een tegel zonder zulke regels heeft die laag niet. Meer heeft een paarse rand: dat stel je zelf in. Doet Pro zelf is grijs: dat regelt Pro.
- **Alleen wat voor jou geldt.** Regels die niet bij je land, contract of installatie horen, zie je niet, ook niet via het zoekveld. In Contract en prijzen laat **Toon alles**, helemaal onderaan, ze zien tot je het venster sluit.
- **Terug naar standaard** werkt per blok, bijvoorbeeld alleen de reserve. Het staat onderaan elke tegel, met alleen de blokken waar iets terug te zetten valt, en bij elk blok staat precies wat er teruggaat. Valt er niets terug te zetten, dan staat er alleen "Alles staat op standaard.". Het blok dat ook wist wat Pro leerde (Nul op de Meter) is rood en staat achter Meer. Bij je contract verdwijnen dan ook de prijzen die je zelf hebt ingevuld. Je sensoren, je leverancier, de ingangsdatum en het piekvermogen van je panelen blijven staan, en ook welke batterijen Pro mag sturen.
- **Eerst een vraag.** Een knop die in één keer iets verandert, heeft een oranje rand. Na een tik laat Pro eerst zien wat er verandert, van oud naar nieuw, bijvoorbeeld "Enkel of dubbel tarief: Dubbel wordt Enkel". Het gebeurt pas na Ja; Annuleren verandert niets. Een rode rand betekent dat het niet terug te draaien is.
- **Ongedaan maken.** Een gewone schakelaar, keuze, plus of min gaat meteen in. Onderin het venster staat dan ongeveer 10 seconden wat er veranderd is, met de knop **Ongedaan maken**. Tik je snel achter elkaar op plus of min, dan ga je in één keer terug naar de waarde van voor de eerste tik. De knop komt pas als de wijziging echt gelukt is. Weigert Home Assistant een wijziging of is de verbinding weg, dan staat onderin het scherm "Niet gewijzigd" met de reden.
- **Een getal typen.** Tik op het getal. De eenheid staat achter het veld. Kan een getal niet, dan gaat het niet weg: het veld blijft open met een rode rand en de zin wat er wel kan, bijvoorbeeld "Vul een getal in van 0 tot 100 kWp.". Lijkt het op een andere eenheid, dan vraagt Pro het, bijvoorbeeld "Bedoel je 7,7 kWp (7.700 Wp)?". Pro rekent het nooit zelf om. Sluit je het venster meteen, dan verwerkt Pro eerst wat je getypt hebt.
- **Sturen uitzetten** vraagt eerst, in de knoppenbalk, bij Sturen en regels en per batterij. Pro stuurt dan niet meer en geeft de batterij terug aan haar eigen regeling.
- **Experimenten** hebben een blauwe rand en staan standaard uit. Ze staan samen in de tegel [Experimenten](#experimenten).
- **De (i)** achter een regel legt hem uit.

<p align="center"><img src="screenshots/nl/04-expert.webp" width="95%" alt="Instellingen, een tegel met meer regels"></p>

**De tweede regel onder de naam.** Bij veel instellingen staat een rustige tweede regel met wat Pro zeker weet. Dat komt uit een sensor, uit de integratie of uit een meting van Pro zelf. Weet Pro het niet zeker, dan staat er niets: Pro schat niet. Serienummers en meternummers staan er nooit. Je kunt bijvoorbeeld zien:

- bij de slimme meter: merk en model, hoe vaak er een nieuwe waarde komt en de DSMR-versie;
- bij de zonnepanelen: het piekvermogen, en waar dat getal vandaan komt;
- bij de zonvoorspelling: de naam van de bron, wat hij vandaag en morgen verwacht en wanneer hij is bijgewerkt;
- bij een batterij: merk en model, capaciteit, firmware, de integratie die hem uitleest, de fase en de gemeten reactietijd;
- bij de auto: merk en model van de laadpaal, of de auto nu laadt en met welk vermogen;
- bij de prijzen: de bron, en tot wanneer de prijzen bekend zijn;
- bij de aansluiting: hoeveel fasen je meter meet;
- bij de meldingen: de laatste melding, met de tijd;
- bij het systeem: de versie, de laatste back-up en de gekoppelde apps.

### Batterijen (instellingen)

<p align="center"><img src="screenshots/nl/20-batterijen-tegel.webp" width="40%" alt="Instellingen, Batterijen"></p>

**Meteen zichtbaar.** Per batterij zie je hoeveel er bruikbaar is, wat hij nu doet, wat Pro hem laat doen en de celtemperatuur. Onder **Alle cijfers** staat één tabel: wat er nu geldt (laagste en hoogste lading, laad- en ontlaadvermogen), de stand waar Pro stopt met ontladen, de slijtage van 30 dagen en het gemiddelde werkelijke laad- en ontlaadvermogen. Met Battery Capacity Pro staan daar ook de cycli, de echte capaciteit en de gezondheid. Gelijke batterijen kun je samen instellen of per stuk.

- **Sturen aan of uit.** Pro stuurt een batterij pas als jij dat bevestigt. Staat de besturing uit in de integratie, dan staat hier de knop **Aanzetten**. Kent Pro een apparaat nog niet, dan doet hij hier een voorstel dat je kunt overnemen of melden.
- **Laagste en hoogste lading.** Een balk per batterij, met de ondergrens, de reserve, de marge en wat vrij te gebruiken is. Verschuif de laagste en de hoogste lading en je ziet meteen wat dat doet. De laagste lading is alleen de waarde van de batterij zelf. Wat je instelt, staat er. Een reserve en een veiligheidsmarge komen daar een keer bovenop. Heb je er een van of allebei, dan zegt een regel onder de balk hoeveel dat nu is, bijvoorbeeld “Pro houdt daarboven nog 0,5 kWh reserve en 0,1 kWh veiligheidsmarge over, voor alle batterijen samen.” Bij een dynamische reserve is dat de reserve van dit moment. Waar Pro precies stopt met ontladen, staat bij Alle cijfers. Een Marstek Venus E meldt vanaf de fabriek 12 % als laagste lading. Pro rekent bij hem met 11 % als laagste lading in plaats van 12 %, ook als hij niets doorgeeft. Een veiligheidsmarge of reserve komt daar nog bovenop. Meldt de batterij meer dan 12 %, dan geldt dat. Vul je zelf een waarde in, dan blijft die gelden; bij een Venus E die 12 % meldt mag dat ook 11 % zijn, niet lager. Blijft de batterij toch op 12 % staan, dan is dat goed: Pro ziet hem als leeg tot hij weer is bijgeladen, en een andere batterij neemt het over. Pro verandert niets in de batterij zelf.
- **Reserve voor alle batterijen samen.** Vast of dynamisch, zie hieronder.

**Op pauze zetten.** Gebruik je een batterij een tijd niet, of wil je hem loskoppelen, dan zet je hem onderaan zijn kaart **Op pauze**. Pro stuurt hem dan niet meer, rekent er niet mee in het plan en geeft er geen meldingen over, ook niet als hij niet bereikbaar is. Je instellingen en cijfers blijven bewaard. De batterij volgt daarna zijn eigen stand; wil je hem helemaal uit hebben, zet hem dan zelf uit zodra er "op pauze" staat. Loskoppelen hoeft meestal niet: zolang een batterij aangesloten blijft, kan hij zichzelf vaak in conditie houden. Kijk in de handleiding van je batterij wat daar geldt. Met **Weer aanzetten** doet hij weer mee, zonder opnieuw toestemming te vragen. Staan alle batterijen op pauze, dan maakt Pro geen plan; het leren van je verbruik gaat door.

<p align="center"><img src="screenshots/nl/17-reserve.webp" width="60%" alt="Reserve voor alle batterijen samen"></p>

**De reserve: vast of dynamisch.** Vast (de standaard) houdt het getal dat je invult, elke dag. Dynamisch: elke avond aan het begin van de daltijd zet Pro de reserve voor die nacht en de volgende dag, uit de zon die morgen wordt verwacht. Genoeg zon om de batterij helemaal te vullen: 0,3 keer je getal. Bijna geen zon: 1,2 keer je getal. Daartussen loopt het mee. Nooit boven 80 % van de batterij en nooit onder haar eigen ondergrens. Is je reserve 0 kWh, dan doet Dynamisch niets. Het venster Batterijen en het rapport zeggen "Reserve vannacht x % (morgen y kWh zon verwacht)". Zonder piekregel gaat Pro niet onder de reserve. Met de piekregel (Vlaanderen) gaat de piekafvlakking altijd voor en mag zij de reserve gebruiken: de reserve is dan er voor de piek en voor niets anders (niet voor het huis, Nul op de Meter, terugleveren of de auto).

**Meer.**

- **Laad- en ontlaadvermogen begrenzen**, per batterij.
- **Veiligheidsmarge**: stroom die Pro altijd in de batterij laat staan, bovenop de laagste lading en de reserve. Zet hem op 0 als je alles wilt gebruiken. Het getal geldt voor alle batterijen samen. Met de piekregel (Vlaanderen) mag alleen piekafvlakking er toch aan komen.
- **Te warm vanaf**, zie hieronder.
- **Onderhoudslading**: af en toe helemaal leeg en daarna helemaal vol, zie [04](04-maintenance.nl.md#onderhoudslading).
- **Slijtage meerekenen**, met het bedrag per kWh, zie [03](03-how-it-works.nl.md#slijtage-meerekenen).
- **Batterijen toevoegen of weghalen**: ook een apparaat van een model dat Pro niet kent.

**Te warm vanaf.** Dit werkt ook als afwisselen uit staat. Je ziet de regel als er twee of meer batterijen zijn en minstens één een temperatuur doorgeeft; hij werkt als Pro er minstens twee stuurt. Kies 30 tot 45 °C (standaard 35). Wordt een batterij warmer, dan wordt hij ontlast: de andere gestuurde batterijen nemen zijn werk over, ook een batterij zonder sensor. Hij komt terug onder de grens min 5 graden (standaard 30 °C), en er zit minimaal 30 minuten tussen twee wissels. Pro levert er nooit minder door: is de vraag te groot, dan blijven de batterijen samen werken.

**Doet Pro zelf.** Per batterij het model en de versie, de capaciteit, de garantie, het standby-verbruik en het gemeten rendement, plus het vermogen voor een batterij die dat niet doorgeeft.

<p align="center"><img src="screenshots/nl/06-batterij.webp" width="50%" alt="Wat Pro per batterij weet"></p>

<p align="center"><img src="screenshots/nl/07-batterijprofielen.webp" width="50%" alt="Model en versie per batterij"></p>

Wat niet bekend is, staat er als "onbekend, vul in"; zo'n regel staat vanzelf bovenaan de tegel. Kan Pro de versie van een batterij niet uitlezen, dan kies je die bij **Model en versie** zelf (bijvoorbeeld v1, v2 of v3 bij een Venus E). Daar zeg je zo nodig ook of plus laden of ontladen betekent.

### Contract en prijzen

<p align="center"><img src="screenshots/nl/03-standaard.webp" width="95%" alt="Instellingen, Contract en prijzen"></p>

Pro vraagt alleen wat het niet kan weten. Alle uitleg over contracten staat in [08](08-contracts.nl.md).

- **Drie vragen.** Je leverancier (kies uit de lijst of typ zelf een naam), het soort contract met drie knoppen (**Dynamisch**, **Variabel** of **Vast**) en de ingangsdatum. Weet Pro niet zeker welke soort je hebt, dan vraagt het dat en vult het niets in.
- **Wat Pro weet.** Daaronder staat een vak met wat je nu per kWh betaalt en terugkrijgt, en waaruit dat bestaat. Heb je een bonus of verandert er iets op 1 januari, dan staat dat er ook. Een groen vinkje betekent dat alles is ingevuld. Mist er nog iets, dan staat er wat. Heb je zelf waarden van je leverancier gewijzigd, dan noemt het vak welke.
- **Wat Pro nog vraagt.** Bij een vast of variabel contract: enkel of dubbel tarief, je prijs en je terugleververgoeding. Bij een dynamisch contract alleen wat het profiel niet weet, meestal de **inkoopvergoeding**. Zonder profiel ook waarover je teruglevering betaald krijgt.
- **Klopt er iets niet?** Hier staan alleen de regels die bij jouw land, contract en leverancier horen, met de waarde van je leverancier al ingevuld. Heb je er een gewijzigd, dan zet een knop bij die regel hem terug naar de waarde van de leverancier. **Opnieuw toepassen** zet het hele profiel terug.
- **Doet Pro zelf:** de prijsbron, wat de prijs bevat, btw, energiebelasting en land.

### Meter en zon

<p align="center"><img src="screenshots/nl/05-sensoren.webp" width="80%" alt="Instellingen, Meter en zon"></p>

**Meteen zichtbaar:** de slimme meter, de zonnepanelen en de zonvoorspelling voor vandaag en morgen. Bij elke regel staat wat hij nu meldt, waar het vandaan komt en of het actueel is. Klopt een sensor niet, kies dan een andere of laat Pro opnieuw zoeken. De lijst toont hooguit tien sensoren die goed passen; met **Zoek in alle sensoren** zie je de rest. De sensor van nu blijft staan tot je echt een andere kiest, ook in de eerste start.

- **De DSMR-versie van je slimme meter.** Dat is de versie van de P1-poort, bijvoorbeeld DSMR 5.0 of DSMR 4.2. Pro toont hem als de integratie van je meter hem geeft. Dat is zo bij de meeste P1-lezers, ook bij die van HomeWizard en Zonneplan. De eigen DSMR-integratie van Home Assistant geeft hem alleen bij Belgische meters. Heeft de integratie die sensor uit staan, dan staat er "DSMR-versie: uit in de integratie" met de knop **Aanzetten**. Pro zet hem nooit vanzelf aan. Heb je de sensor zelf uitgezet, of bestaat hij niet, dan staat er niets.
- **Het piekvermogen van je zonnepanelen**, in kWp. 1.000 Wp is 1 kWp: 12 panelen van 430 Wp zijn 5,16 kWp. Dat staat op de offerte of factuur van je panelen. Weet de zonvoorspelling het al, dan stelt Pro dat getal voor en bevestig jij het. Anders staat er een rustig "vul in". Je mag het leeg laten. Buiten Duitsland is het alleen om te tonen: het verandert niets aan wat Pro rekent. In Duitsland rekent Pro er wel mee, voor de invoedgrens en om een onmogelijke zonmeting te herkennen.

**Meer:** een eigen meter en zonnesensor, voor als EMS wegvalt (te zien als EMS aan staat of als je er een koos).

### Sturen en regels

<p align="center"><img src="screenshots/nl/09-regels.webp" width="50%" alt="Instellingen, Sturen en regels"></p>

**Meteen zichtbaar.** Sturen of Schaduw (staat ook in de knoppenbalk), laden van het net, vasthouden voor later, ontladen volgens het plan, terugleveren uit de batterij, Nul op de Meter, het gewenste netvermogen (standaard 0 W; alleen te wijzigen als Nul op de Meter aan staat) en Afwezig.

**Afwezig**: kies 1 tot 21 dagen. In die dagen leert Pro je gewone verbruik niet bij, die dagen tellen niet mee voor het advies, en na afloop gaat de schakelaar vanzelf uit. Vergeten aan te zetten? Onder de schakelaar neemt "Achteraf opgeven" een eerste en laatste dag (hoogstens 35 dagen terug): die dagen blijven buiten alles wat Pro leert en Pro bouwt het huisprofiel opnieuw op zonder die dagen.

**Meer.** De uurgeschiedenis bewaren, voor de tabel in het Rapport. En onderaan de rode knop **Terug naar standaard** voor Nul op de Meter: die zet de instellingen terug en wist wat Pro leerde; Pro begint dan opnieuw met leren. Pro vraagt het altijd eerst.

**Doet Pro zelf.**

- **Prijsverschil om te ontladen**: hoeveel prijsverschil er nodig is voordat laden of ontladen op prijs loont. Dat is het gemeten omzettingsverlies van je batterij plus 2 cent per kWh minimaal voordeel, plus het bedrag voor slijtage als je dat laat meerekenen. Pro rekent dit zelf uit; je kunt het alleen lezen. Zie [03](03-how-it-works.nl.md#het-prijsverschil-om-te-ontladen).
- **Fijnafstelling van Nul op de Meter**: de zeven waarden van de regeling, met wat Pro heeft geleerd. Pro stelt ze zelf af.

### EV en grootverbruikers

**Meteen zichtbaar.** Onder **Auto**:

- **Rekening houden met de auto**: aan of uit.
- **Hoe ziet Pro dat de auto laadt**: met de vermogenssensor van je laadpaal, of met een aan/uit-sensor, schakelaar of invoerschakelaar (binary_sensor, switch of input_boolean). Aan moet betekenen dat de auto echt laadt; blijft een schakelaar altijd aan, dan ontlaadt de batterij niet en kies je beter de vermogenssensor. Pro leest de schakelaar alleen en bedient hem nooit. Kies je Vermogen, dan blijft je aan/uit-sensor bewaard: met Aan/uit gebruikt Pro hem weer. Eronder staat hoe Pro het nu ziet. Met de laadpaalsensor haalt Pro ook het verbruik van de auto uit het huisverbruik.
- **Als de auto laadt**: **Niet ontladen** (standaard) of **Huis uit batterij**. Bij de tweede keuze laadt de auto uit het net en levert de batterij alleen wat het huis zonder de auto gebruikt.

Onder **Warmtepomp**: de **warmtepompsensor**. Kies de vermogenssensor van je warmtepomp, dan zie je wat hij verbruikt, ook apart in het venster Meters. Dat telt mee in het huisverbruik. Pro regelt er (nog) niets mee.

**Meer:** wanneer het telt als laden (vanaf en onder hoeveel watt, en hoe lang; alleen als Pro naar het vermogen kijkt), en een eigen laadpaalsensor, voor als EMS wegvalt.

### Meldingen

<p align="center"><img src="screenshots/nl/19-meldingen.webp" width="80%" alt="Instellingen, Meldingen"></p>

**Meteen zichtbaar:** de telefoons die een bericht krijgen, met een testmelding, en de dagelijkse update met het tijdstip. **Meer:** een schakelaar per type melding.

Pro meldt een probleem één keer, na een wachttijd, en meldt het weer als het voorbij is. Na een herstart van Home Assistant is Pro een kwartier stil, want dan is alles nog aan het opstarten. Gaat iets anders je batterij sturen, dan hoor je dat wel meteen. Vier typen die je wilt kennen:

- **Sturen gestopt**: iets anders veranderde een batterij, en Pro stopt met sturen, zodat er niet twee tegelijk sturen. De melding zegt wat er veranderde. Is het daarna 10 minuten stil, dan vraagt Pro of hij weer mag sturen, met de knoppen **Ja, neem over** en **Nee, laat zo**. Dezelfde vraag staat op het overzicht.
- **Pro stuurt geen batterij**: Sturen staat aan maar 10 minuten lang wordt geen batterij gestuurd. De melding noemt per batterij de reden, zie [Problemen oplossen](05-troubleshooting.nl.md#pro-stuurt-geen-batterij). Valt bij één van je batterijen de besturing weg, dan meldt Pro dat ook. Heb je de schakelaar van die batterij zelf uitgezet, dan niet.
- **Batterij volgt Pro niet**: een gestuurde batterij doet 5 minuten lang iets anders dan Pro vraagt, of staat stil terwijl hij kan werken. Pro probeert het eerst drie keer. Is een batterij vol, leeg of te koud, dan krijg je deze melding niet. Kijk of er een CT, de app van de fabrikant of een andere regeling aan staat.
- **Besparing onder Nul op de Meter**: de afgelopen twee dagen samen meer dan 0,10 euro duurder dan Nul op de Meter. De waarde van de lading die je bewaarde telt mee, zodat een dag waarop Pro lading in de batterij hield niet duurder lijkt. Een dag met een onderhoudslading telt niet mee, want die kost met opzet wat extra.

### Aansluiting

<p align="center"><img src="screenshots/nl/08-aansluiting.webp" width="50%" alt="Instellingen, Aansluiting"></p>

- **Hoofdzekering** (per fase): kies een waarde of vul zelf 6 tot 250 A in. Zolang je niets kiest, rekent Pro met 25 A. Een hogere waarde telt pas nadat je bevestigt dat je zelf verantwoordelijk bent voor een veilige installatie; een lagere telt meteen.
- **Vlaanderen: capaciteitstarief en piekafvlakking**: twee schakelaars bij elkaar, met de hoogste piek van deze maand en de grens van nu. Je ziet ze in België; elders vind je ze met het zoekveld.
- **Meer**: op welke **fase** elke batterij zit: 1, 2, 3 of **Weet niet** (zie [03](03-how-it-works.nl.md#fasebewaking)). Voor Vlaanderen ook het tarief per kW, je eigen afnamegrens en een sensor voor de maandpiek.
- **Doet Pro zelf**: het **aantal fasen**. Weet niet (Pro kijkt zelf naar de meter), 1 of 3. Hier staat ook de **fasebewaking**: wat Pro gebruikt en of hij nu inhoudt.

### Systeem

**Meteen zichtbaar:** Aansluiten op EMS (staat ook in de knoppenbalk, zie [07](07-ems.nl.md)) en de back-up maken of terugzetten (zie [04](04-maintenance.nl.md#back-up)).

**Meer:** de eerste start opnieuw doorlopen, en de afstelling terug naar standaard. Bij de eerste start opnieuw zoekt Pro wat hij zelf kan vinden en vraagt hij alleen de rest; wat je instelde blijft staan tot je het zelf wijzigt.

**De kleuren.** Met een donker thema in Home Assistant is Pro donkerblauw: de kaarten, de vensters, de grafieken en het rapport, en de achtergrond van zijn eigen dashboard. Je thema zelf verandert niet, en andere dashboards houden hun eigen achtergrond. Zie je liever de kleuren van je thema? Zet dan onder Meer **Volg de kleuren van Home Assistant** aan. Bij een licht thema maakt het niets uit.

### Experimenten

<p align="center"><img src="screenshots/nl/18-experimenten.webp" width="50%" alt="Instellingen, Experimenten"></p>

Nieuwe functies om te proberen. Ze werken, maar kunnen nog veranderen. Bevalt er een niet, zet hem dan gewoon weer uit. Op de tegel staat hoeveel er aan staan. Elk experiment heeft een eigen blok met een blauwe rand, met alles wat erbij hoort, en staat standaard uit.

**Auto uit thuisbatterij.** De auto laadt 's nachts uit de thuisbatterij als de zon dat de volgende dag weer aanvult. De schakelaar staat standaard uit en bepaalt ook of de knop in het menu staat. Hier stel je ook het nachtvenster in (van en tot, standaard 23:00 tot 07:00; los van je daluren). Staat Pro op Sturen, dan laat Pro de thuisbatterij in dat nachtvenster echt ontladen voor het huis en de auto. Het venster laat zien hoeveel kWh er vrij is voor de auto, in welke uren, het hoogste vermogen en per kwartier wat er gebeurt. Staat het experiment uit of staat Pro in Schaduw, dan rekent Pro alleen. Heb je geen auto (geen laadpaal en geen EV-Control Pro), dan staat de knop er niet, rekent Pro hier niets voor uit en deelt hij niets. Komt er later een laadpaal of EV-Control Pro bij, dan komt alles vanzelf terug. Zie [07](07-ems.nl.md#experiment-auto-uit-de-thuisbatterij).

<p align="center"><img src="screenshots/nl/21-auto-uit-thuisbatterij.webp" width="95%" alt="Auto uit thuisbatterij (experiment)"></p>

**Batterijen afwisselen.** Dit is een experiment en staat dus standaard uit. Zo min mogelijk batterijen werken tegelijk; deze schakelaar bepaalt alleen welke batterij voorgaat. Bij **Per half uur** kijkt Pro elk half uur naar de lading: bij ontladen gaat de volste voor, bij laden de leegste. Kies dat als je veel kleine batterijen hebt die niet even snel leeg raken. Bij **Per dag** en **Per week** gaan ze om de beurt. Bij ontladen wisselt de beurt alleen tussen batterijen met hetzelfde vermogen; het laagste vermogen gaat voor.

Kan iets bij jou nog niet, dan staat er in één regel wat ervoor nodig is: Auto uit thuisbatterij werkt als Pro weet wanneer de auto laadt (met een laadpaalsensor of met EV-Control Pro), Batterijen afwisselen met twee of meer batterijen.

### Controleer mijn installatie

Deze regel staat boven de tegels. Tik erop en je ziet per onderdeel groen, oranje of rood met een korte uitleg en waar je het oplost: P1-meter, prijsbron en contract, zonvoorspelling, per batterij lezen en sturen, fase (bij drie fasesensoren), meldingen en de EMS-koppeling. Eronder staan alle bronnen, met waar elke meting vandaan komt en of hij actueel is. Het kijkt alleen; de knop **Aanzetten** is er voor uitgeschakelde entiteiten.

## Piek (Vlaanderen)

**Je ziet:** het kwartiervermogen, de maandpiek en de grens waar Pro onder probeert te blijven. De knop is er alleen als Vlaanderen aan staat.

**Je doet:** open Instellingen, kies de tegel **Aansluiting** en zet het capaciteitstarief aan. Open daar **Meer** voor je eigen grens en het tarief per kW.

## Capaciteit

<p align="center"><img src="screenshots/nl/13-capaciteit.webp" width="60%" alt="Capaciteit"></p>

Een dag telt mee als minstens 80 % van de kwartieren er is. In beeld kijk je hooguit 3 jaar terug; ongeveer 5 jaar wordt bewaard en geëxporteerd.

**Je ziet:** hoeveel opslag beschikbaar was en hoeveel nodig, en per periode hoe goed je batterij past. Onder de grafiek staan de getallen van de nieuwste periode. Op een tegel staat wat er nodig was, wat je batterij kon leveren en wat hij opbracht; had een andere maat meer opgebracht, dan staat dat bedrag erachter. De zinnen eronder zeggen ook op hoeveel dagen er minder beschikbaar was dan nodig, en op hoeveel dagen het beste plan minder dan 85 % van de batterij gebruikte. Het beste plan is de dag achteraf nagerekend, met het echte verbruik, de echte zon en de echte prijzen. Op één dag kan allebei waar zijn: er was veel nodig, maar de batterij helemaal gebruiken kon niet of loonde niet.

**Je doet:** gebruik het als hulp bij de vraag of meer of minder opslag zin heeft. De cijfers worden beter naarmate Pro meer dagen kent.

Verder: [03 · Hoe het werkt](03-how-it-works.nl.md)
