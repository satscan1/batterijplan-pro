# 01 · Installatie

*[Terug naar de README](../README.nl.md) · English: [01-installation.md](01-installation.md) · Deutsch: [01-installation.de.md](01-installation.de.md)*

## Wat je nodig hebt

- Home Assistant 2026.11 of nieuwer.
- Thuisbatterijen die Pro in Home Assistant kan vinden. Pro herkent de gangbare merken en toont wat hij van jouw model weet; wat ontbreekt, vraagt hij aan jou. Pro stuurt een batterij pas na jouw bevestiging.
- Een sensor met het vermogen van je netmeter (plus = afname, min = teruglevering).
- Je contract: dynamisch (met een prijssensor) of vast. Een zonvoorspelling mag erbij.
- Niet nodig, wel mogelijk: Marstek Capacity Monitor en EV-Control Pro, zie [07](07-ems.nl.md).

## Installeren

1. Vanaf Home Assistant 2026.11: **Instellingen → Marketplace → Add from link** → `satscan1/batterijplan-pro` (koppel zo nodig je GitHub-account). Kies **Downloaden**.
2. Herstart Home Assistant.
3. Instellingen, Apparaten & diensten, **Integratie toevoegen**, **Batterijplan Pro**. In de zijbalk komt het tabblad *Batterijplan Pro* (alleen voor beheerders). De eerste start stelt daar de paar vragen.

## Hoe het begint

Pro maakt een plan zo ver vooruit als de energieprijzen bekend zijn, houdt rekening met je huisverbruik en de zonverwachting, en stuurt het plan zo nodig per kwartier bij. Daarnaast leert hij voortdurend je huisverbruik en de Nul-op-de-Meter-regeling op de P1-meter.

- Pro begint in **Schaduw**: hij rekent mee en stuurt niets. Op **Sturen** zet je hem zelf.
- Een nieuwe installatie begint voorzichtig: hooguit 800 W per batterij en niet terugleveren. Verhoog het vermogen bij Instellingen, Batterijen, en zet terugleveren aan wanneer je dat wilt.
- Pro zoekt de batterijen bij het starten. Heb je een batterij toegevoegd, herstart dan Home Assistant: daarna staat hij op het scherm.
- Na drie dagen kent Pro je verbruik grof en kun je op Sturen zetten. Na zeven dagen kent hij het goed, daarna leert hij gewoon door. Kijk tot dan mee in Schaduw.

Verder: [02 · Het scherm](02-screen.nl.md)
