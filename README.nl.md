<p align="center"><img src="docs/logo.webp" width="320" alt="Batterijplan Pro"></p>

# Batterijplan Pro

<p align="center"><a href="https://github.com/satscan1/batterijplan-pro/releases"><img src="https://img.shields.io/github/v/release/satscan1/batterijplan-pro?include_prereleases" alt="Release"></a> <a href="https://github.com/satscan1/batterijplan-pro"><img src="https://img.shields.io/github/stars/satscan1/batterijplan-pro?style=flat&logo=github" alt="Stars"></a> <a href="https://ko-fi.com/satscan"><img src="https://img.shields.io/badge/Ko--fi-satscan-FF5E5B?logo=kofi&logoColor=white" alt="Support me on Ko-fi"></a></p>

*English: [README.md](README.md) · Deutsch: [README.de.md](README.de.md)*

*Versie 1.2.2*

Batterijplan Pro stuurt je thuisbatterij. Pro maakt een plan zo ver vooruit als de energieprijzen bekend zijn, houdt rekening met je huisverbruik en de zonverwachting, en stuurt het plan zo nodig per kwartier bij. Daarnaast leert hij voortdurend je huisverbruik en de Nul-op-de-Meter-regeling op de P1-meter.

✨ **[Wat maakt Pro zo bijzonder?](docs/why-pro.nl.md)** Lees de zes kenmerken →

<p align="center"><img src="docs/infographic-nl.webp" width="100%" alt="Batterijplan Pro in tien punten"></p>

## Wat Batterijplan Pro doet

- **Nul op de Meter.** Houdt de meter zo dicht mogelijk bij nul: zon opslaan en je huis voeden uit de batterij.
- **Slim laden en ontladen.** Maakt een plan zo ver vooruit als de energieprijzen bekend zijn, stuurt dat zo nodig per kwartier bij, en wijkt van Nul op de Meter af als dat meer oplevert, na het verlies van de batterij.
- **Leert je verbruik.** Per uur van de dag, en daarna doorlopend verder.
- **Slijtage meerekenen.** Met de gemeten waarden van Battery Capacity Pro, of met een bedrag per kWh dat je zelf invult.
- **Auto en piek.** De batterij ontlaadt niet in je auto zolang die laadt; in Vlaanderen houdt Pro je maandpiek laag (peak shaving) voor het capaciteitstarief.
- **Laat zien wat het oplevert.** Per dag, week, maand, kwartaal en jaar, bovenop Nul op de Meter.
- **Rapport en meldingen.** Een rapportpagina en meldingen op je telefoon als iets niet klopt.
- **Bewaakt je zekering.** Per fase, en ontlast een fase die te vol dreigt te raken.
- **Meer merken door elkaar.**
- **Begint veilig.** Eerst Schaduw; sturen doet Pro pas na jouw keuze en per batterij na jouw bevestiging.
- **Samen met andere SatScan-apps.** Via EMS met EV-Control Pro en Battery Capacity Pro. Zonder die apps werkt Pro volledig zelfstandig.

<p align="center"><img src="docs/screenshots/nl/01-overzicht-uitleg.webp" width="95%" alt="Batterijplan Pro: het hoofdscherm met nummers"></p>

De bedragen in het plaatje zijn voorbeeldcijfers.

1. **Sturen**: Schaduw of Sturen (oranje = wacht op batterijen).
2. **Aansluiten op EMS**: de koppeling met andere SatScan-apps.
3. **Knoppen**: Meters, Batterijen, Opbrengst, Rapport, Advies, Instellingen en Capaciteit.
4. **Statuskaart**: haalt Pro meer uit de batterij dan Nul op de Meter?
5. **Briefing en plan**: wat Pro doet, wat het oplevert en waarom.
6. **Regels**: wat Pro wel en niet mag.
7. **Waar Pro bijstuurt**: waar het plan afwijkt van Nul op de Meter.
8. **Prijs dit kwartier** (of **dit uur**, als je prijsbron uurprijzen geeft; per kWh, zonder vaste kosten) en de stroomkosten.
9. **Nog te besparen** ten opzichte van Nul op de Meter.
10. **In de batterij nu**.
11. **Grafiek**: 24 uur terug en het plan vooruit.
12. **Balk per kwartier**: wat Pro doet.

De uitleg per scherm staat in [02 · Het scherm](docs/02-screen.nl.md).

**Andere schermen**

**Instellingen.** Negen tegels, een zoekveld en alleen de regels die voor jou gelden. Op elke tegel zie je meteen hoe het ervoor staat, en bovenaan of je installatie in orde is.

<p align="center"><img src="docs/screenshots/nl/02-basis.webp" width="95%" alt="Instellingen in negen tegels"></p>

<p align="center"><img src="docs/screenshots/nl/14-meters.webp" width="48%" alt="Meters"> <img src="docs/screenshots/nl/11-opbrengst.webp" width="48%" alt="Opbrengst"> <img src="docs/screenshots/nl/12-advies.webp" width="48%" alt="Advies"> <img src="docs/screenshots/nl/03-standaard.webp" width="48%" alt="Contract en prijzen"> <img src="docs/screenshots/nl/07-batterijprofielen.webp" width="48%" alt="Instellingen, model en versie per batterij"> <img src="docs/screenshots/nl/13-capaciteit.webp" width="48%" alt="Capaciteit"></p>

## Nieuw in 1.2.2

### Nieuw

- Verandert iets anders je batterij, bijvoorbeeld een vermogen dat je per ongeluk verschuift? Dan stopt Pro met sturen, zegt wat er gebeurde en vraagt na 10 rustige minuten of hij weer mag. Je antwoordt op je telefoon of op het overzicht.
- **Batterijen afwisselen** kan nu ook per half uur. Dan gaat bij ontladen de volste batterij voor en bij laden de leegste. Handig als je veel kleine batterijen hebt.
- Heb je zelf een batterij toegevoegd die Pro ook zelf herkent? Dan staat daar de knop **Laat Pro hem herkennen**. Je laagste en hoogste lading blijven staan, en Pro vraagt eerst of hij mag sturen.
- EcoFlow STREAM heeft een eigen profiel, naast PowerOcean.

### Veranderd

- Heb je twee batterijen, dan staan ze in het venster Batterijen naast elkaar als er plaats is. Op je telefoon zijn de tijden bij de strook nu goed leesbaar.
- De onderhoudslading is een volledige ronde: eerst leeg tot het laagste niveau, dan vol tot 100 %, op het moment dat je het minst kost. Heb je meer batterijen, dan gaan ze om de beurt en werken de andere gewoon door.
- Stuurt Pro even niet, dan zie je op het overzicht waarom. Bijvoorbeeld: "Batterij 1 staat nog op gedwongen laden." Je leest er ook wat je kunt doen of wanneer Pro weer begint.
- Minder meldingen, en wat je krijgt klopt: na een herstart is Pro een kwartier stil, en lukt een opdracht niet, dan probeert Pro het eerst drie keer. Lukt het echt niet, dan lees je waarom.
- Op je telefoon staan de knoppen bovenaan het overzicht nu naast elkaar.
- Bij een stroomuitval zegt Pro dat de batterijen op noodstroom draaien, als je batterij dat doorgeeft.
- Victron: Pro herhaalt zijn opdracht elke 5 seconden, zodat de batterij hem blijft volgen.
- Pro gebruikt elke batterij nu tot de laagste lading die je instelt. De extra 1 % is weg.
- Is je Marstek gekoppeld via de API van Marstek? Dan raadt Pro sturen op die manier af, omdat een laadopdracht kan wegvallen. Sturen blijft mogelijk.

### Opgelost

- Je kreeg soms de melding **Batterij volgt Pro niet** terwijl alles goed ging.
- Heb je zonnepanelen en een vast contract, dan werd de onderhoudslading soms steeds een dag uitgesteld. Nu gaat hij wel door.
- Stelde je zelf een vermogen in, dan kon de batterij zo blijven staan en begon Pro nooit meer. Dat is opgelost.
- Het verlies in je omvormer telde mee als verbruik van je huis. Pro laat het nu weg als het dat verlies kent.
- Bij Zonneplan leest Pro nu de kwartierprijzen als de integratie die aanbiedt.
- Noemt de naam van je Marstek het model niet? Dan kun je nu zelf model en versie kiezen.

## Nieuw in 1.2.1

### Veranderd

- De vernieuwde sturing zat nog niet in v1.2.0. Met deze quickfix krijg je hem alsnog, voor alle batterijen. Pro leert hoe snel jouw batterij reageert en stuurt bij in het tempo dat daarbij past.

## Nieuw in 1.2.0

### Nieuw

- De regels van 2027. Salderen stopt op 1-1-2027 (je leverancier vergoedt daarna tot 2030 minstens 50 % van het kale leveringstarief), en Pro rekent elk kwartier met de regels van die dag, ook in een plan over de jaarwisseling.
- De leveranciersprofielen vanaf 1-1-2027 (stand 22-12-2026), met Vattenfall. Pro verandert niets vanzelf: wie al een profiel gebruikt krijgt een keer een voorstel en neemt het over met **Opnieuw toepassen**.
- Pro kent de energiebelasting van België, Duitsland en Oostenrijk, en een nieuwe installatie in België begint met 6 % btw. Een bestaande installatie houdt haar eigen bedragen.
- "Controleer mijn installatie", een balk met het bruikbare deel per batterij, en een melding als Sturen aanstaat maar geen batterij wordt gestuurd.
- De instellingen staan nu per onderwerp, in negen tegels, met een zoekveld en alleen de regels die voor jou gelden. Je instellingen blijven staan; alleen de plek verandert. Zie [02 · Het scherm](docs/02-screen.nl.md#instellingen).
- Een knop die meer dan één ding verandert, laat eerst zien wat er verandert, van oud naar nieuw. Na een gewone wijziging kun je ongeveer 10 seconden op **Ongedaan maken** tikken. Een gekozen sensor blijft staan tot je echt een andere kiest.
- Onder veel instellingen staat wat Pro zeker weet, zoals de DSMR-versie van je slimme meter. De eerste start vraagt ook hoeveel kWp je zonnepanelen samen hebben.
- **Contract en prijzen** is eenvoudiger: je leverancier, het soort contract (Dynamisch, Variabel of Vast) en de ingangsdatum. Daaronder staat in gewone woorden wat je nu betaalt en terugkrijgt, wat er op 1 januari verandert en wat er nog mist.
- Met een donker thema is Pro donkerblauw. Je thema zelf verandert niet. Zie je liever de kleuren van je thema, zet dan bij Systeem **Volg de kleuren van Home Assistant** aan.
- **Iets melden** voegt anonieme gegevens toe waarmee een probleem snel te vinden is. Je leest ze vooraf, je kunt ze weglaten en je verstuurt de melding zelf. Zie [05 · Problemen oplossen](docs/05-troubleshooting.nl.md#melden).
- In het venster Batterijen heeft elke batterij een knop **Instellen**, die je meteen bij de goede batterij brengt.

### Veranderd

- Alle uitleg achter de (i) is opnieuw geschreven in gewone woorden, met een voorbeeld. Je leest alleen wat voor jou geldt.
- Bij een Marstek Venus E die 12 % als laagste lading meldt, rekent Pro met 11 % als laagste lading in plaats van 12 %. Een veiligheidsmarge of reserve komt daar nog bovenop.
- De experimenten "Auto uit thuisbatterij" en "Batterijen afwisselen" staan standaard uit. Ze staan samen in de nieuwe tegel Experimenten.

### Opgelost

- Bij weinig vraag blijven niet meer alle batterijen ontladen, en de batterij met het laagste vermogen gaat voor.
- **Terug naar standaard** bij de belastingen volgt weer de tabel van jouw land. Eerder werd de energiebelasting 0 en de btw 21 %. Gebruikte je die knop, tik er dan nog een keer op.
- Een iPhone zoomt niet meer in als je in een veld typt, en Terug en het kruisje blijven in beeld, onder de klok.

Alle wijzigingen staan in de [CHANGELOG](CHANGELOG.md) en de release notes van [1.2.2](docs/release-notes-1.2.2.md), [1.2.1](docs/release-notes-1.2.1.md) en [1.2.0](docs/release-notes-1.2.0.md) (Engels).

## Installatie

1. Vanaf Home Assistant 2026.11: **Instellingen → Marketplace → Add from link** → `satscan1/batterijplan-pro` (koppel zo nodig je GitHub-account). Kies **Downloaden**.
2. Herstart Home Assistant, ga dan naar Instellingen, Apparaten & diensten, **Integratie toevoegen**, **Batterijplan Pro**.

Details en wat je nodig hebt: [01 · Installatie](docs/01-installation.nl.md).

## Documentatie

| | |
|---|---|
| [Wat maakt Pro zo bijzonder?](docs/why-pro.nl.md) | De zes kenmerken van Pro |
| [01 · Installatie](docs/01-installation.nl.md) | Wat je nodig hebt, installeren, de eerste dagen |
| [02 · Het scherm](docs/02-screen.nl.md) | Wat elk scherm laat zien en wat je doet |
| [03 · Hoe het werkt](docs/03-how-it-works.nl.md) | Het plan, slijtage, meer batterijen, leren, veiligheid |
| [04 · Onderhoud en bijwerken](docs/04-maintenance.nl.md) | Bijwerken, herstarten, back-up, verwijderen |
| [05 · Problemen oplossen](docs/05-troubleshooting.nl.md) | Als er iets misgaat, rode meldingen, melden |
| [06 · Contracten](docs/06-contracts.nl.md) | Dynamisch, vast, landen en Vlaanderen |
| [07 · Samenwerken met andere SatScan-apps via EMS](docs/07-ems.nl.md) | De EMS-schakelaar, EV-Control Pro en Battery Capacity Pro |
| [08 · Veelgestelde vragen](docs/08-faq.nl.md) | Salderen, laden en ontladen, batterijen en meters |
| [09 · Marstek Venus v3 of nieuwer aansluiten](docs/09-marstek-venus.nl.md) | Van netwerkkabel tot sturen met Pro, stap voor stap |
| [Roadmap](ROADMAP.md) | Wat er op de planning staat (Engels) |

## Status

Zet Pro eerst in Schaduw, kijk een paar dagen mee en meld wat je opvalt via [Issues](https://github.com/satscan1/batterijplan-pro/issues).

Vragen of meepraten? Kom naar de [SatScan Discord](https://discord.gg/eASY4eu7rF).

Alles draait binnen je eigen Home Assistant. De rapportpagina is alleen voor ingelogde beheerders.

Pro is software. Hij vervangt geen beveiliging van je installatie. Jij blijft verantwoordelijk voor de juiste instellingen en een veilige installatie.

## Licentie

Code: GPL-3.0 (`LICENSE`). Logo en iconen: zie `LICENSE-ICONS.md`.
