# 02 · Het scherm

*[Terug naar de README](../README.nl.md) · English: [02-screen.md](02-screen.md) · Deutsch: [02-screen.de.md](02-screen.de.md)*

De bedragen en waarden in de plaatjes zijn voorbeeldcijfers.

## Hoofdscherm

<p align="center"><img src="screenshots/nl/01-overzicht-uitleg.webp" width="95%" alt="Hoofdscherm met de nummers 1 tot en met 12"></p>

1. **Sturen**: de schakelaar tussen Schaduw en Sturen. In Schaduw rekent Pro mee en stuurt niets. Oranje met "wacht op batterijen" betekent dat Sturen aan staat, maar dat een batterij even geen waarden geeft. Pro wacht op die batterij; eventuele andere batterijen stuurt hij door.
2. **Aansluiten op EMS**: de koppeling met andere SatScan-apps, aan of uit. De stip toont de toestand; tik erop voor uitleg.
3. **Knoppen**: Meters, Opbrengst, Rapport, Advies, Instellingen en, rechts, Capaciteit. Elke knop opent een venster.
4. **Statuskaart**: haalt Pro meer uit de batterij dan Nul op de Meter? Met wat hij aan het leren is, wat hij het komende kwartier doet, of de auto laadt en of je afwezig bent. De (i) achter een regel legt hem uit.
5. **Briefing en plan**: wat er in de batterij zit, wat Pro dit kwartier doet, wat dat oplevert ten opzichte van Nul op de Meter en waarom.
6. **Regels**: laden van het net, vasthouden, ontladen, terugleveren, de auto en Afwezig.
7. **Waar Pro bijstuurt**: de blokken waarin het plan iets anders doet dan Nul op de Meter, met een kleur per actie en de prijs.
8. **Prijs nu**: wat je nu per kWh betaalt, de energieprijs met belasting en opslag van je contract. Vaste kosten, zoals netbeheer en het vaste maandbedrag, tellen niet mee; die betaal je toch. Daaronder de stroomkosten tot het einde van het venster van het plan.
9. **Nog te besparen** ten opzichte van Nul op de Meter, tot het einde van het venster.
10. **In de batterij nu**: de lading, het laadniveau en wat het plan voor dit moment verwachtte.
11. **Grafiek**: links van de lijn Nu de afgelopen 24 uur (gemeten lading doorgetrokken, verwachte lading gestippeld, de zonopbrengst gedempt paars), rechts het plan. Wijs of tik voor de details.
12. **Balk per kwartier**: wat Pro in dat kwartier doet.

De kleuren van de acties: blauw = laden van het net, paars = laden met zon, groen = ontladen, oranje = vasthouden voor later, roze = terugleveren, grijs = niet laden en niet ontladen.

## De statuskaart

<p align="center"><img src="screenshots/nl/15-kaart.webp" width="48%" alt="De statuskaart"></p>

## Meters

<p align="center"><img src="screenshots/nl/14-meters.webp" width="95%" alt="Meters"></p>

**Je ziet:** het actuele vermogen van huis, auto, zon en net, hoe lang de batterij nog meekan, de stroomverdeling en het verloop van de laatste 5 of 30 minuten. In Schaduw staat er ook wat Pro zou doen.

**Je doet:** controleer of de waarden kloppen met je huis. Klopt een meting niet, kies dan bij Instellingen, Sensoren de juiste sensor. Plus bij het net is afname, min is teruglevering.

## Opbrengst

<p align="center"><img src="screenshots/nl/11-opbrengst.webp" width="95%" alt="Opbrengst"></p>

**Je ziet:** per dag, week, maand, kwartaal of jaar wat Pro opleverde bovenop Nul op de Meter. ▲ is meer dan de periode ervoor, ▼ minder.

**Je doet:** perioden vergelijken, of de dagen als spreadsheet (CSV) opslaan. Er valt niets in te stellen.

## Rapport

<p align="center"><img src="screenshots/nl/10-rapport.webp" width="70%" alt="Rapport"></p>

**Je ziet:** de knop om het rapport te openen, de knop om iets te melden en een knop naar de SatScan Discord. Het rapport toont onder meer of Pro zijn kernwerk doet, het plan, de batterijen, wat Pro leest en wat hij deed.

**Je doet:** open het rapport als iets niet klopt. Het bevat sensornamen: lees het na voordat je het deelt.

## Advies

<p align="center"><img src="screenshots/nl/12-advies.webp" width="60%" alt="Advies"></p>

**Je ziet:** wat Pro over je verbruik leerde, hoe hij zijn plan koos en hoe je huis over de dag stroom gebruikt.

**Je doet:** alleen lezen. Pro past zijn eigen keuzes zelf aan.

## Instellingen

De instellingen staan in drie tabbladen met tegels. Tik op een tegel en wijzig de waarde; Pro past het direct toe.

### Basis

<p align="center"><img src="screenshots/nl/02-basis.webp" width="95%" alt="Instellingen, Basis"></p>

Contract, laadpaal of auto, batterijen, aansluiten op EMS en meldingen.

- **Contract**: vast of dynamisch, met je prijzen. Bij een dynamisch contract kun je een **factor op de marktprijs** invullen, apart voor afname en teruglevering (standaard 1 = geen factor). Zie [06](06-contracts.nl.md).
- **Laadpaal / auto**: onder Expert, **Auto laadt**, kies je wat de batterij doet als de auto laadt: **Niet ontladen** (standaard) of **Huis uit batterij**. Bij de tweede keuze laadt de auto uit het net en levert de batterij alleen wat het huis zonder de auto gebruikt.

### Standaard

<p align="center"><img src="screenshots/nl/03-standaard.webp" width="95%" alt="Instellingen, Standaard"></p>

Bronnen, sensoren, batterijprofielen, batterij, aansluiting, regels en back-up.

#### Sensoren

<p align="center"><img src="screenshots/nl/05-sensoren.webp" width="80%" alt="Sensoren"></p>

Op een breed scherm staan de sensoren in twee kolommen, op een telefoon onder elkaar. Een warmtepomp stel je niet apart in: die hoort bij het huisverbruik.

#### Batterij

<p align="center"><img src="screenshots/nl/06-batterij.webp" width="50%" alt="Batterijen"></p>

Per batterij zie je de bruikbare capaciteit, wat Pro hem nu laat doen en de slijtage. Hier kies je ook of Pro hem mag sturen en op welke **fase** hij zit: 1, 2, 3 of **Weet niet** (zie [03](03-how-it-works.nl.md#fasebewaking)).

#### Batterijprofielen

<p align="center"><img src="screenshots/nl/07-batterijprofielen.webp" width="50%" alt="Batterijprofielen"></p>

Per batterij het merk en wat Pro van het model weet. Wat niet bekend is, staat er als "onbekend, vul in". Kan Pro de versie van een batterij niet uitlezen, dan kies je die hier zelf (bijvoorbeeld v1, v2 of v3 bij een Venus E).

#### Aansluiting

<p align="center"><img src="screenshots/nl/08-aansluiting.webp" width="50%" alt="Aansluiting"></p>

- **Aantal fasen**: Weet niet (Pro kijkt zelf naar de meter), 1 of 3.
- **Hoofdzekering per fase**: kies een waarde of vul zelf 6 tot 250 A in. Zolang je niets kiest, rekent Pro met 25 A. Een hogere waarde telt pas nadat je bevestigt dat je zelf verantwoordelijk bent voor een veilige installatie; een lagere telt meteen.
- **Fasebewaking**: de regel toont wat Pro gebruikt en of hij nu inhoudt.

#### Regels

<p align="center"><img src="screenshots/nl/09-regels.webp" width="50%" alt="Regels"></p>

Laden van het net, vasthouden voor later, ontladen, terugleveren en (in Vlaanderen) piekafvlakking. **Afwezig**: kies 1 tot 21 dagen. In die dagen leert Pro je gewone verbruik niet bij, die dagen tellen niet mee voor het advies en het prijsverschil, en na afloop gaat de schakelaar vanzelf uit.

### Expert

<p align="center"><img src="screenshots/nl/04-expert.webp" width="95%" alt="Instellingen, Expert"></p>

Voor gevorderden: batterij en plan, slijtage verdelen, minimale reserve, auto laadt, Nul op de Meter en experimenten. Verander deze alleen als je weet waarom.

## Piek (Vlaanderen)

**Je ziet:** het kwartiervermogen, de maandpiek en de grens waar Pro onder probeert te blijven. De knop is er alleen als Vlaanderen aan staat.

**Je doet:** stel bij Instellingen het capaciteitstarief en je eigen grens in.

## Capaciteit (experiment)

<p align="center"><img src="screenshots/nl/13-capaciteit.webp" width="60%" alt="Capaciteit (experiment)"></p>

Een dag telt mee als minstens 80 % van de kwartieren er is. In beeld kijk je hooguit 3 jaar terug; ongeveer 5 jaar wordt bewaard en geëxporteerd.

**Je ziet:** hoeveel opslag beschikbaar was en hoeveel nodig, en per periode hoe goed je batterij past.

**Je doet:** gebruik het als hulp bij de vraag of meer of minder opslag zin heeft. De cijfers worden beter naarmate Pro meer dagen kent.

Verder: [03 · Hoe het werkt](03-how-it-works.nl.md)
