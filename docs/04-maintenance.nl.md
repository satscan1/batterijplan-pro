# 04 · Onderhoud en bijwerken

*[Terug naar de README](../README.nl.md) · English: [04-maintenance.md](04-maintenance.md) · Deutsch: [04-maintenance.de.md](04-maintenance.de.md)*

## Wat je af en toe doet

- Kijk af en toe in het **Rapport**, bij 'Doet Pro zijn kernwerk?'.
- Controleer bij **Meters** of de metingen nog bij je huis passen.

## Onderhoudslading

Een batterij blijft het best in conditie als hij af en toe helemaal vol gaat. Bij Instellingen, Batterijen, Meer, **Onderhoudslading** kies je: uit (standaard) of elke 1, 2, 3 of 4 weken. Is de batterij in die tijd niet op 100 % geweest, dan plant Pro één volle lading in. Met zonnepanelen is dat op de dag met de minste zon in de voorspelling; zonder zonnepanelen bij een dynamisch contract op de goedkoopste kwartieren en bij een vast contract 's nachts. Wanneer de batterij voor het laatst vol was, komt van Pro zelf, of van Battery Capacity Pro als die er is. De briefing zegt wanneer de lading gepland is.

## Bijwerken

Werk Pro bij via de Marketplace en herstart daarna Home Assistant.

## Wanneer moet ik herstarten?

- Na het **installeren of bijwerken** van Pro: herstart Home Assistant.
- Zie je **"Nieuwe versie — tik om te verversen"**: tik erop; de pagina laadt dan opnieuw.
- Na een wijziging van **instellingen** is geen herstart nodig. Bij een andere bron of batterij laadt Pro zichzelf opnieuw.

Na een herstart onthoudt Pro Schaduw of Sturen. Bij Sturen wacht hij tot Home Assistant gestart is en de controles kloppen. Was Pro uitgestapt en wachtte hij op de schakelaar, dan begint hij in Schaduw. De grafiek van de laatste minuten begint opnieuw.

## Back-up

Bij Instellingen, Systeem bewaar je de instellingen van Pro en zet je ze terug. Je ziet daar ook wanneer de laatste back-up is gemaakt. Voor het terugzetten laat Pro zien wat er verandert, en bewaart hij eerst een kopie van je instellingen van dat moment. Wat Pro mag sturen verandert een back-up nooit.

## Een batterij erbij of eraf

Herstart Home Assistant. Controleer daarna bij Instellingen, Batterijen de waarden en bevestig of Pro de batterij mag sturen. Een batterij weghalen of er zelf een toevoegen doe je daar onder Meer, **Batterijen toevoegen of weghalen**.

## Verwijderen

Zet Pro eerst op **Schaduw**. Verwijder daarna de integratie bij Instellingen, Apparaten & diensten, en verwijder Pro in de Marketplace. Herstart Home Assistant.

Verder: [05 · Problemen oplossen](05-troubleshooting.nl.md)
