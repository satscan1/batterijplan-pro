<p align="center"><img src="custom_components/batterijplan_pro/brand/icon.png" width="140" alt="Batterijplan Pro"></p>

# Batterijplan Pro

*English: [README.md](README.md) · Deutsch: [README.de.md](README.de.md)*

Batterijplan Pro maakt per kwartier een plan voor je thuisbatterij: de meter rond nul houden, en laden of ontladen wanneer dat meer oplevert. Voor huizen in Nederland, Duitsland en België (Vlaanderen).

<p align="center"><img src="docs/infographic-nl.webp" width="100%" alt="Batterijplan Pro in tien punten"></p>

## Installeren

1. Open **HACS** en **zoek op "Batterijplan Pro"**. Kies **Downloaden**.
2. Niet gevonden bij het zoeken? Voeg deze opslagplaats met de hand toe: HACS, de drie puntjes rechtsboven, **Aangepaste repositories**, adres `https://github.com/satscan1/batterijplan-pro`, categorie **Integratie**. Download daarna.
3. Herstart Home Assistant.
4. Instellingen, Apparaten & diensten, **Integratie toevoegen**, **Batterijplan Pro**. In de zijbalk komt het tabblad *Batterijplan Pro* (alleen voor beheerders). De eerste start stelt daar de paar vragen.

## Wat je nodig hebt

- Home Assistant 2026.10.1 of nieuwer.
- Een thuisbatterij die Pro in Home Assistant kan vinden. Marstek Venus-batterijen worden herkend; bij andere merken toont Pro wat hij van het model weet en vraagt wat ontbreekt. Pro stuurt een batterij pas na jouw bevestiging.
- Een sensor met het vermogen van je netmeter (plus = afname, min = teruglevering).
- Je contract: dynamisch (met een prijssensor) of vast. Een zonvoorspelling mag erbij.

## Hoe het begint

- Pro begint in **Schaduw**: hij rekent mee en stuurt niets. Op **Sturen** zet je hem zelf.
- Een nieuwe installatie begint voorzichtig: hooguit 800 W per batterij en niet terugleveren. Verhoog het vermogen bij Instellingen, Batterijen, en zet terugleveren aan wanneer je dat wilt.

## Schermen

Status, Briefing en plan, en de knoppen **Meters**, **Opbrengst**, **Rapport**, **Advies**, **Instellingen**, **Piek** (Vlaanderen) en **Capaciteit**. Elke regel met een (i) legt zichzelf uit. Talen: Nederlands, Engels, Duits.

## Veiligheid

- Pro stuurt niet zolang iets anders de batterij stuurt, en stapt terug als iets anders het overneemt. Na 30 rustige minuten begint hij vanzelf weer, hooguit één keer per dag.
- Een batterij met een ontbrekende of onmogelijke waarde gaat na 10 seconden op stop; de andere regelt door.
- Bij een stop van Home Assistant, herladen of terug naar Schaduw geeft Pro de batterijen terug.
- Pro is software. Hij vervangt geen beveiliging van je installatie. Jij blijft verantwoordelijk voor de juiste instellingen en een veilige installatie.

## Privacy

Alles draait binnen je eigen Home Assistant. De rapportpagina is alleen voor ingelogde beheerders.

## Vragen en problemen

[Meld het](https://github.com/satscan1/batterijplan-pro/issues), of gebruik de knop **Rapport** in Pro.

## Licentie

Code: GPL-3.0 (`LICENSE`). Logo en iconen: zie `LICENSE-ICONS.md`.
