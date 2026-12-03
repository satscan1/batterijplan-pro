<p align="center"><img src="docs/logo.webp" width="320" alt="Batterijplan Pro"></p>

# Batterijplan Pro

<p align="center"><a href="https://github.com/satscan1/batterijplan-pro/releases"><img src="https://img.shields.io/github/v/release/satscan1/batterijplan-pro?include_prereleases" alt="Release"></a> <a href="https://hacs.xyz"><img src="https://img.shields.io/badge/HACS-Custom-orange" alt="HACS"></a> <a href="https://github.com/satscan1/batterijplan-pro"><img src="https://img.shields.io/github/stars/satscan1/batterijplan-pro?style=flat&logo=github" alt="Stars"></a> <a href="https://ko-fi.com/satscan"><img src="https://img.shields.io/badge/Ko--fi-satscan-FF5E5B?logo=kofi&logoColor=white" alt="Support me on Ko-fi"></a></p>

*English: [README.md](README.md) · Deutsch: [README.de.md](README.de.md)*

*Versie 1.0.1*

Batterijplan Pro maakt een plan voor je thuisbatterij van 24 tot 48 uur vooruit en stelt dat zo nodig elk kwartier bij. Daarbij houdt hij de meter rond nul, en laadt of ontlaadt hij wanneer dat meer oplevert.

<p align="center"><img src="docs/screenshots/nl/01-main.webp" width="95%" alt="Batterijplan Pro: het hoofdscherm"></p>

De bedragen in het plaatje zijn voorbeeldcijfers.

1. **Schaduw / Sturen**: in Schaduw rekent Pro mee en stuurt niets. Op Sturen zet je hem zelf.
2. **Aansluiten op EMS**: de koppeling met andere SatScan-apps, aan of uit. De stip toont de toestand (grijs, groen, oranje of rood); tik erop voor uitleg.
3. **Knoppen**: Meters, Opbrengst, Rapport, Advies, Instellingen en, rechts, Capaciteit. Elke knop opent een venster.
4. **Statuskaart**: EMS-koppeling, Verbruik leren, Nul op de Meter, Komend kwartier en Auto. De (i) achter een regel legt hem uit.
5. **Briefing en plan**: wat er in de batterij zit, wat Pro dit kwartier doet, wat dat oplevert ten opzichte van Nul op de Meter en waarom.
6. **Regels**: laden van het net, vasthouden, ontladen, terugleveren en de auto.
7. **Waar Pro bijstuurt**: de blokken waarin het plan iets anders doet dan Nul op de Meter, met een kleur per actie en de prijs.
8. **Cijfers boven de grafiek**: de prijs nu en de stroomkosten, wat er nog te besparen is en wat er nu in de batterij zit.
9. **Grafiek**: prijs, zonverwachting, lading van Pro naast die van Nul op de Meter en per kwartier de actie. Wijs of tik voor de details.

<p align="center"><img src="docs/infographic-nl.webp" width="100%" alt="Batterijplan Pro in tien punten"></p>

## Wat Batterijplan Pro doet

- **Nul op de Meter.** Houdt de meter zo dicht mogelijk bij nul: zon opslaan en je huis voeden uit de batterij.
- **Slim laden en ontladen.** Maakt een plan van 24 tot 48 uur vooruit, stelt dat zo nodig elk kwartier bij, en wijkt van Nul op de Meter af als dat meer oplevert, na het verlies van de batterij.
- **Leert je verbruik.** Per uur van de dag, en daarna doorlopend verder.
- **Slijtage meerekenen.** Met de gemeten waarden van Marstek Capacity Monitor, of met een bedrag per kWh dat je zelf invult.
- **Auto en piek.** De batterij ontlaadt niet in je auto zolang die laadt; in Vlaanderen houdt Pro je maandpiek laag (peak shaving) voor het capaciteitstarief.
- **Laat zien wat het oplevert.** Per dag, week, maand, kwartaal en jaar, bovenop Nul op de Meter.
- **Rapport en meldingen.** Een rapportpagina en meldingen op je telefoon als iets niet klopt.
- **Begint veilig.** Eerst Schaduw; sturen doet Pro pas na jouw keuze en per batterij na jouw bevestiging.
- **Samen met andere SatScan-apps.** Via EMS met HESC en Marstek Capacity Monitor. Zonder die apps werkt Pro volledig zelfstandig.

**Andere schermen**

<p align="center"><img src="docs/screenshots/nl/02-meters.webp" width="48%" alt="Meters"> <img src="docs/screenshots/nl/03-earnings.webp" width="48%" alt="Opbrengst"> <img src="docs/screenshots/nl/04-advice.webp" width="48%" alt="Advies"> <img src="docs/screenshots/nl/05-settings.webp" width="48%" alt="Instellingen"> <img src="docs/screenshots/nl/06-capacity.webp" width="48%" alt="Capaciteit (experiment)"></p>

## Nieuw in 1.0.1

Marstek-batterijen worden ook via ESPHome en MQTT gevonden, een vast contract kan een terugleverprijs hebben die de beurs volgt, een optionele onderhoudslading houdt de batterij in conditie, de zonvoorspelling wordt ook uit Home Assistant gelezen, je kunt je eigen prijssensoren kiezen en de opbrengst per dag is gecorrigeerd. Alle wijzigingen staan in de [CHANGELOG](CHANGELOG.md); de [release notes](docs/release-notes-1.0.0.md) (Engels) horen bij de eerste release.

## Installatie

1. Vanaf Home Assistant 2026.11: **Instellingen → Marketplace → Add from link** → `satscan1/batterijplan-pro` (koppel zo nodig je GitHub-account). Kies **Downloaden**.
2. Nog op 2026.10? Gebruik HACS: de drie puntjes rechtsboven, **Aangepaste repositories**, adres `https://github.com/satscan1/batterijplan-pro`, categorie **Integratie**. Download daarna.
3. Herstart Home Assistant, ga dan naar Instellingen, Apparaten & diensten, **Integratie toevoegen**, **Batterijplan Pro**.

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
| [07 · Samenwerken met andere SatScan-apps via EMS](docs/07-ems.nl.md) | De EMS-schakelaar, HESC en Marstek Capacity Monitor |

## Status

Zet Pro eerst in Schaduw, kijk een paar dagen mee en meld wat je opvalt via [Issues](https://github.com/satscan1/batterijplan-pro/issues).

Alles draait binnen je eigen Home Assistant. De rapportpagina is alleen voor ingelogde beheerders.

Pro is software. Hij vervangt geen beveiliging van je installatie. Jij blijft verantwoordelijk voor de juiste instellingen en een veilige installatie.

## Licentie

Code: GPL-3.0 (`LICENSE`). Logo en iconen: zie `LICENSE-ICONS.md`.
