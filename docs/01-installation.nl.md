# 01 · Installatie

*[Terug naar de README](../README.nl.md) · English: [01-installation.md](01-installation.md) · Deutsch: [01-installation.de.md](01-installation.de.md)*

## Wat je nodig hebt

- Home Assistant 2026.10.1 of nieuwer.
- Eén tot negen thuisbatterijen die Pro in Home Assistant kan vinden. Pro herkent de gangbare merken en toont wat hij van jouw model weet; wat ontbreekt, vraagt hij aan jou. Pro stuurt een batterij pas na jouw bevestiging.
- Een sensor met het vermogen van je netmeter (plus = afname, min = teruglevering).
- Je contract: dynamisch (met een prijssensor) of vast. Een zonvoorspelling mag erbij.
- Niet nodig, wel mogelijk: Marstek Capacity Monitor en HESC, zie [07](07-ems.nl.md).

## Installeren

1. Open **HACS** en **zoek op "Batterijplan Pro"**. Kies **Downloaden**.
2. Niet gevonden bij het zoeken? Voeg deze opslagplaats met de hand toe: HACS, de drie puntjes rechtsboven, **Aangepaste repositories**, adres `https://github.com/satscan1/batterijplan-pro`, categorie **Integratie**. Download daarna.
3. Herstart Home Assistant.
4. Instellingen, Apparaten & diensten, **Integratie toevoegen**, **Batterijplan Pro**. In de zijbalk komt het tabblad *Batterijplan Pro* (alleen voor beheerders). De eerste start stelt daar de paar vragen.

## Hoe het begint

- Pro begint in **Schaduw**: hij rekent mee en stuurt niets. Op **Sturen** zet je hem zelf.
- Een nieuwe installatie begint voorzichtig: hooguit 800 W per batterij en niet terugleveren. Verhoog het vermogen bij Instellingen, Batterijen, en zet terugleveren aan wanneer je dat wilt.
- Pro zoekt de batterijen bij het starten. Heb je een batterij toegevoegd, herstart dan Home Assistant: daarna staat hij op het scherm.
- De eerste zeven dagen leert Pro je verbruik. Kijk die dagen mee in Schaduw.

Verder: [02 · Het scherm](02-screen.nl.md)
