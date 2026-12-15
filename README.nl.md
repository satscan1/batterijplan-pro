<p align="center"><img src="docs/logo.webp" width="320" alt="Batterijplan Pro"></p>

# Batterijplan Pro

<p align="center"><a href="https://github.com/satscan1/batterijplan-pro/releases"><img src="https://img.shields.io/github/v/release/satscan1/batterijplan-pro?include_prereleases" alt="Release"></a> <a href="https://github.com/satscan1/batterijplan-pro"><img src="https://img.shields.io/github/stars/satscan1/batterijplan-pro?style=flat&logo=github" alt="Stars"></a> <a href="https://ko-fi.com/satscan"><img src="https://img.shields.io/badge/Ko--fi-satscan-FF5E5B?logo=kofi&logoColor=white" alt="Support me on Ko-fi"></a></p>

*English: [README.md](README.md) · Deutsch: [README.de.md](README.de.md)*

*Versie 1.0.8*

Batterijplan Pro stuurt je thuisbatterij. Pro maakt een plan zo ver vooruit als de energieprijzen bekend zijn, houdt rekening met je huisverbruik en de zonverwachting, en stuurt het plan zo nodig per kwartier bij. Daarnaast leert hij voortdurend je huisverbruik en de Nul-op-de-Meter-regeling op de P1-meter.

<p align="center"><img src="docs/screenshots/nl/01-overzicht-uitleg.webp" width="95%" alt="Batterijplan Pro: het hoofdscherm met nummers"></p>

De bedragen in het plaatje zijn voorbeeldcijfers.

1. **Sturen**: Schaduw of Sturen (oranje = wacht op batterijen).
2. **Aansluiten op EMS**: de koppeling met andere SatScan-apps.
3. **Knoppen**: Meters, Opbrengst, Rapport, Advies, Instellingen en Capaciteit.
4. **Statuskaart**: haalt Pro meer uit de batterij dan Nul op de Meter?
5. **Briefing en plan**: wat Pro doet, wat het oplevert en waarom.
6. **Regels**: wat Pro wel en niet mag.
7. **Waar Pro bijstuurt**: waar het plan afwijkt van Nul op de Meter.
8. **Prijs nu** (per kWh, zonder vaste kosten) en de stroomkosten.
9. **Nog te besparen** ten opzichte van Nul op de Meter.
10. **In de batterij nu**.
11. **Grafiek**: 24 uur terug en het plan vooruit.
12. **Balk per kwartier**: wat Pro doet.

De uitleg per scherm staat in [02 · Het scherm](docs/02-screen.nl.md).

<p align="center"><img src="docs/infographic-nl.webp" width="100%" alt="Batterijplan Pro in tien punten"></p>

## Wat Batterijplan Pro doet

- **Nul op de Meter.** Houdt de meter zo dicht mogelijk bij nul: zon opslaan en je huis voeden uit de batterij.
- **Slim laden en ontladen.** Maakt een plan zo ver vooruit als de energieprijzen bekend zijn, stuurt dat zo nodig per kwartier bij, en wijkt van Nul op de Meter af als dat meer oplevert, na het verlies van de batterij.
- **Leert je verbruik.** Per uur van de dag, en daarna doorlopend verder.
- **Slijtage meerekenen.** Met de gemeten waarden van Marstek Capacity Monitor, of met een bedrag per kWh dat je zelf invult.
- **Auto en piek.** De batterij ontlaadt niet in je auto zolang die laadt; in Vlaanderen houdt Pro je maandpiek laag (peak shaving) voor het capaciteitstarief.
- **Laat zien wat het oplevert.** Per dag, week, maand, kwartaal en jaar, bovenop Nul op de Meter.
- **Rapport en meldingen.** Een rapportpagina en meldingen op je telefoon als iets niet klopt.
- **Bewaakt je zekering.** Per fase, en ontlast een fase die te vol dreigt te raken.
- **Meer merken door elkaar.**
- **Begint veilig.** Eerst Schaduw; sturen doet Pro pas na jouw keuze en per batterij na jouw bevestiging.
- **Samen met andere SatScan-apps.** Via EMS met EV-Control Pro en Marstek Capacity Monitor. Zonder die apps werkt Pro volledig zelfstandig.

**Andere schermen**

<p align="center"><img src="docs/screenshots/nl/14-meters.webp" width="48%" alt="Meters"> <img src="docs/screenshots/nl/11-opbrengst.webp" width="48%" alt="Opbrengst"> <img src="docs/screenshots/nl/12-advies.webp" width="48%" alt="Advies"> <img src="docs/screenshots/nl/03-standaard.webp" width="48%" alt="Instellingen"> <img src="docs/screenshots/nl/07-batterijprofielen.webp" width="48%" alt="Batterijprofielen"> <img src="docs/screenshots/nl/13-capaciteit.webp" width="48%" alt="Capaciteit (experiment)"></p>

## Nieuw in 1.0.8

- Nieuw: meer batterijen worden herkend en gestuurd: EcoFlow STREAM, MyGrid ModuleTwo, Homevolt en GoodWe (beperkt: laden en ontladen op vaste snelheid, vermogen niet instelbaar).
- Gewijzigd: de tabel met bronnen toont de echte prijsbron; de app die de laadsessie levert heet EV-Control Pro; de schakelaar in het venster Laadpaal / auto heeft een gewone naam; de veiligheidsmarge heeft een (i).
- Nieuw: het venster Capaciteit heeft een keuze uit dagen, weken, maanden, kwartalen of een jaar, tegels per periode en een export van elke bewaarde dag (CSV). Pro leert ook al voordat de batterij er is.
- Hersteld: de regel "EMS beschikbaar" blijft binnen het venster Sensoren; na het kiezen van de versie van een Venus E is de vraag weg.

Alle wijzigingen staan in de [CHANGELOG](CHANGELOG.md) en de [release notes](docs/release-notes-1.0.8.md) (Engels).

## Installatie

1. Vanaf Home Assistant 2026.11: **Instellingen → Marketplace → Add from link** → `satscan1/batterijplan-pro` (koppel zo nodig je GitHub-account). Kies **Downloaden**.
2. Herstart Home Assistant, ga dan naar Instellingen, Apparaten & diensten, **Integratie toevoegen**, **Batterijplan Pro**.

Details en wat je nodig hebt: [01 · Installatie](docs/01-installation.nl.md).

## Documentatie

| | |
|---|---|
| [01 · Installatie](docs/01-installation.nl.md) | Wat je nodig hebt, installeren, de eerste dagen |
| [02 · Het scherm](docs/02-screen.nl.md) | Wat elk scherm laat zien en wat je doet |
| [03 · Hoe het werkt](docs/03-how-it-works.nl.md) | Het plan, slijtage, meer batterijen, leren, veiligheid |
| [04 · Onderhoud en bijwerken](docs/04-maintenance.nl.md) | Bijwerken, herstarten, back-up, verwijderen |
| [05 · Problemen oplossen](docs/05-troubleshooting.nl.md) | Waarom Pro iets niet doet, rode meldingen, melden |
| [06 · Contracten](docs/06-contracts.nl.md) | Dynamisch, vast, landen en Vlaanderen |
| [07 · Samenwerken met andere SatScan-apps via EMS](docs/07-ems.nl.md) | De EMS-schakelaar, EV-Control Pro en Marstek Capacity Monitor |
| [Roadmap](ROADMAP.md) | Wat er op de planning staat (Engels) |

## Status

Zet Pro eerst in Schaduw, kijk een paar dagen mee en meld wat je opvalt via [Issues](https://github.com/satscan1/batterijplan-pro/issues).

Vragen of meepraten? Kom naar de [SatScan Discord](https://discord.gg/eASY4eu7rF).

Alles draait binnen je eigen Home Assistant. De rapportpagina is alleen voor ingelogde beheerders.

Pro is software. Hij vervangt geen beveiliging van je installatie. Jij blijft verantwoordelijk voor de juiste instellingen en een veilige installatie.

## Licentie

Code: GPL-3.0 (`LICENSE`). Logo en iconen: zie `LICENSE-ICONS.md`.
