# 04 · Onderhoud en bijwerken

*[Terug naar de README](../README.nl.md) · English: [04-maintenance.md](04-maintenance.md) · Deutsch: [04-maintenance.de.md](04-maintenance.de.md)*

## Wat je af en toe doet

- Kijk af en toe in het **Rapport**, bij 'Doet Pro zijn kernwerk?'.
- Controleer bij **Meters** of de metingen nog bij je huis passen.

## Onderhoudslading

Af en toe helemaal leeg en daarna helemaal vol is goed voor je batterij: de cellen blijven gelijk en hij weet beter hoe vol hij is. Open Instellingen, kies de tegel **Batterijen** en open daar **Meer**. Bij **Onderhoudslading** kies je: uit (standaard) of elke 1, 2, 3 of 4 weken. Is dat in die tijd niet vanzelf gebeurd, dan doet Pro één ronde. Eerst loopt de batterij leeg tot de laagste lading, meestal binnen 12 uur. De stroom gaat eerst naar je huis en de rest naar het net, op het moment dat het meest oplevert. Mag Pro niet terugleveren, dan gaat de stroom alleen naar je huis en duurt het hooguit 24 uur. Daarna laadt Pro hem op het goedkoopste moment tot 100 %: met de zon, van het net, of allebei. De minimale reserve en de hoogste lading gelden dan even niet. Met piekafvlakking blijft er altijd genoeg reserve voor je pieken. Kunnen andere batterijen die reserve niet vasthouden, dan laadt Pro de batterij alleen vol. Lukt helemaal leeg niet, bijvoorbeeld door veel zon, dan gaat hij zo ver mogelijk leeg. Heb je meer batterijen, dan doen ze de ronde om de beurt; de andere werken gewoon door. Staat in de batterij zelf een lagere bovengrens, dan verandert Pro die niet. De briefing zegt wanneer de ronde gepland is en welke stap loopt.

## Bijwerken

Werk Pro bij via de Marketplace en herstart daarna Home Assistant.

## Wanneer moet ik herstarten?

- Na het **installeren of bijwerken** van Pro: herstart Home Assistant.
- Zie je **"Nieuwe versie — tik om te verversen"**: tik erop; de pagina laadt dan opnieuw.
- Na een wijziging van **instellingen** is geen herstart nodig. Bij een andere bron of batterij laadt Pro zichzelf opnieuw.

Na een herstart onthoudt Pro Schaduw of Sturen. Bij Sturen wacht hij tot Home Assistant gestart is en de controles kloppen. Was Pro gestopt met sturen en wachtte hij op de schakelaar, dan begint hij in Schaduw. De grafiek van de laatste minuten begint opnieuw.

## Back-up

In Instellingen, bij de tegel **Systeem**, bewaar je de instellingen van Pro en zet je ze terug. Je ziet daar ook wanneer de laatste back-up is gemaakt. Voor het terugzetten laat Pro zien wat er verandert, en bewaart hij eerst een kopie van je instellingen van dat moment. Wat Pro mag sturen verandert een back-up nooit.

## Een batterij erbij of eraf

Herstart Home Assistant. Open daarna Instellingen, kies de tegel **Batterijen**, controleer de waarden en bevestig of Pro de batterij mag sturen. Een batterij weghalen of er zelf een toevoegen doe je daar ook: open **Meer** en kies **Batterijen toevoegen of weghalen**.

Heb je zelf een batterij toegevoegd en herkent Pro hem ook zelf? Dan staat bij die batterij de knop **Laat Pro hem herkennen**. Je laagste en hoogste lading blijven staan. Pro vraagt daarna of hij de batterij mag sturen.

## Verwijderen

Zet Pro eerst op **Schaduw**. Verwijder daarna de integratie bij Instellingen, Apparaten & diensten, en verwijder Pro in de Marketplace. Herstart Home Assistant.

Verder: [05 · Problemen oplossen](05-troubleshooting.nl.md)
