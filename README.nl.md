<p align="center"><img src="docs/images/logo.png" width="200" alt="Batterijplan Pro"></p>

<p align="center"><a href="https://github.com/satscan1/batterijplan-pro/releases"><img src="https://img.shields.io/github/v/release/satscan1/batterijplan-pro?include_prereleases" alt="Release"></a> <a href="https://github.com/satscan1/batterijplan-pro"><img src="https://img.shields.io/github/stars/satscan1/batterijplan-pro?style=flat&logo=github" alt="Stars"></a> <a href="https://ko-fi.com/satscan"><img src="https://img.shields.io/badge/Ko--fi-satscan-FF5E5B?logo=kofi&logoColor=white" alt="Support me on Ko-fi"></a></p>

# Batterijplan Pro

*English: [README.md](README.md) · Deutsch: [README.de.md](README.de.md)*

*Versie 1.2.3*

Batterijplan Pro stuurt je thuisbatterij. Pro maakt een plan zo ver vooruit als de energieprijzen bekend zijn, houdt rekening met je huisverbruik en de zonverwachting, en stuurt het plan zo nodig per kwartier bij. Daarnaast leert hij voortdurend je huisverbruik en de Nul-op-de-Meter-regeling op de P1-meter.

✨ **[Wat maakt Pro zo bijzonder?](docs/why-pro.nl.md)** Lees de zes kenmerken →

<p align="center"><img src="docs/images/infographic-nl.webp" width="100%" alt="Batterijplan Pro in tien punten"></p>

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

## Wat je ziet

<p align="center"><img src="docs/images/overview-numbered-nl.webp" width="95%" alt="Batterijplan Pro: het hoofdscherm met nummers"></p>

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

## Nieuw in 1.2.3

### Nieuw

- Je kunt een batterij **op pauze zetten**, met behoud van je gegevens. Pro stuurt hem dan niet, rekent er niet mee en meldt er niets over, ook niet als hij is losgekoppeld. Met **Weer aanzetten** doet hij weer mee.
- **Indevolt** en **EcoFlow PowerOcean**: Pro kan ze laden, ontladen en vasthouden. De PowerOcean alleen als hij je enige batterij is.
- Heeft je slimme meter een aparte sensor voor teruglevering? Pro vindt hem, of je kiest hem zelf.
- **Deel je batterijprofiel**: kent Pro je batterij nog niet goed, dan vraagt Pro of je het profiel wilt delen. Je leest alles eerst na en verstuurt het zelf.
- Marstek via Modbus: je ziet hoe goed de verbinding is. Bij de Venus A en D tellen zonnepanelen op de batterij mee als zon.

### Veranderd

- **Prijsverschil** toont eigen gebruik en terugleveren apart, elk met de prijs die echt telt.
- Groen in de grafiek heet nu **eigen gebruik**.

### Opgelost

- Kwartieren rond een herstart gaan niet meer verloren.
- Bij Zonneplan krijgt het kwartier waarin de zon opkomt nu de bonus voor overdag.

Alle wijzigingen staan in de [CHANGELOG](CHANGELOG.md) en de [release notes van 1.2.3](docs/release-notes-1.2.3.md) (Engels).

## Wat je nodig hebt

- Home Assistant 2026.11 of nieuwer.
- Een thuisbatterij die Pro in Home Assistant kan vinden. Pro herkent de gangbare merken en vraagt jou wat er ontbreekt.
- Een sensor met het vermogen van je netmeter (plus = afname, min = teruglevering).
- Je contract: dynamisch (met een prijssensor) of vast. Een zonvoorspelling mag erbij.

Battery Capacity Pro en EV-Control Pro zijn niet nodig, maar werken wel met Pro samen: zie [07](docs/07-ems.nl.md).

## Installeren

1. Vanaf Home Assistant 2026.11: **Instellingen → Marketplace → Add from link** → `satscan1/batterijplan-pro` (koppel zo nodig je GitHub-account). Kies **Downloaden**.
2. Herstart Home Assistant, ga dan naar Instellingen, Apparaten & diensten, **Integratie toevoegen**, **Batterijplan Pro**.
3. Laat Pro eerst een paar dagen in **Schaduw** meekijken. Daarna zet je hem zelf op **Sturen**.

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
| [06 · Veelgestelde vragen](docs/06-faq.nl.md) | Salderen, laden en ontladen, batterijen en meters |
| [07 · Samenwerken met andere SatScan-apps via EMS](docs/07-ems.nl.md) | De EMS-schakelaar, EV-Control Pro en Battery Capacity Pro |
| [08 · Contracten](docs/08-contracts.nl.md) | Dynamisch, vast, landen en Vlaanderen |
| [09 · Marstek Venus v3 of nieuwer aansluiten](docs/09-marstek-venus.nl.md) | Van netwerkkabel tot sturen met Pro, stap voor stap |
| [Roadmap](ROADMAP.md) | Wat er op de planning staat (Engels) |

## Vragen en problemen

Maak een melding aan op [GitHub Issues](https://github.com/satscan1/batterijplan-pro/issues), of vraag het op [Discord](https://discord.gg/eASY4eu7rF).

Alles draait binnen je eigen Home Assistant. De rapportpagina is alleen voor ingelogde beheerders.

Pro is software. Hij vervangt geen beveiliging van je installatie. Jij blijft verantwoordelijk voor de juiste instellingen en een veilige installatie.

## Steun dit project

Vind je Batterijplan Pro handig? Geef het een ⭐ op GitHub, dan vinden anderen het ook. Wil je iets meer doen? Steun me via [Ko-fi](https://ko-fi.com/satscan).

## Licentie

Code: [GPL-3.0](LICENSE). Logo en plaatjes: zie [LICENSE-ICONS.md](LICENSE-ICONS.md).
