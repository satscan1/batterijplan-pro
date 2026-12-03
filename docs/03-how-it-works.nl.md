# 03 · Hoe het werkt

*[Terug naar de README](../README.nl.md) · English: [03-how-it-works.md](03-how-it-works.md) · Deutsch: [03-how-it-works.de.md](03-how-it-works.de.md)*

## Het plan

Pro maakt een plan van 24 tot 48 uur vooruit en stelt dat zo nodig elk kwartier bij. De basis is **Nul op de Meter**: de meter zo dicht mogelijk bij nul houden. Alleen als iets anders meer oplevert, wijkt Pro daarvan af: laden van het net, vasthouden voor later, ontladen of terugleveren.

Handelen op prijs loont pas als het prijsverschil groter is dan wat bij laden en ontladen verloren gaat (het gemeten rendement van je eigen batterijen) plus 2 cent per kWh.

## Waarom verkoopt Pro soms bijna de hele batterij?

Dat lijkt misschien vreemd. Je hebt immers een thuisbatterij om zoveel mogelijk je eigen stroom te gebruiken. Maar soms levert het financieel meer op om de batterij tijdelijk te verkopen en later goedkopere stroom van het net te halen.

Pro maakt die afweging voor iedere kWh in je batterij. Daarbij vergelijkt hij twee mogelijkheden:

- **Zelf gebruiken:** je bespaart de stroomprijs die je anders aan je energieleverancier zou betalen, inclusief energiebelasting, opslag en btw.
- **Terugleveren:** je ontvangt de vergoeding die je energieleverancier geeft voor de stroom die je teruglevert.

Pro rekent 24 tot 48 uur vooruit en maakt deze afweging per kwartier. Daarbij houdt hij ook rekening met het rendement van de batterij: bij laden en ontladen gaat immers energie verloren.

**Een voorbeeld.** Is de terugleverprijs op een bepaald moment uitzonderlijk hoog, terwijl je later veel goedkoper stroom kunt inkopen? Dan kan het voordeliger zijn om de batterij tijdens die prijspiek te ontladen en later weer goedkoop te laden. Zijn de prijsverschillen kleiner? Dan is het vaak verstandiger om de energie in de batterij te bewaren voor je eigen verbruik tijdens de duurdere uren.

**En hoe zit het met Nul op de Meter?** Pro vergelijkt zijn berekende strategie voortdurend met de situatie waarin je de batterij alleen inzet om je eigen verbruik zoveel mogelijk af te dekken (Nul op de Meter). Levert de slimme strategie financieel minder op dan deze basisstrategie, dan kiest Pro voor Nul op de Meter. Je batterij wordt dus niet zomaar leegverkocht. Pro doet dat alleen wanneer de berekende opbrengst hoger is dan de waarde van de energie die je voor je eigen verbruik zou bewaren.

## Slijtage meerekenen

Standaard uit: alleen het rendement en de 2 cent tellen. Zet je de schakelaar aan (Instellingen, Expert, Batterij en plan), dan zijn er twee manieren:

- **Met Marstek Capacity Monitor en Aansluiten op EMS aan** gebruikt Pro de gemeten waarden van die app: de cycli en de leeftijd van elke batterij. Pro houdt het plan dan binnen het cyclusbudget van de garantie. De kleinste winsten vallen het eerst af; stroom voor je huis wordt nooit beperkt. Vul in die app de aankoopdatum van elke batterij in.
- **Zonder die waarden** vul je zelf **Slijtage per kWh** in, in cent. Standaard 0. Pro telt dat bedrag op bij de 2 cent.

De som voor dat bedrag: aankoopbedrag / gegarandeerde cycli / capaciteit in kWh. Voorbeeld: € 1500 / 6000 / 5,12 kWh = ongeveer 5 cent. Pro rekent dit niet zelf uit.

## Meer batterijen

- Bij weinig vraag werkt één batterij. Bij meer vraag komen er batterijen bij.
- Welke batterij voorgaat, wisselt per dag of per week (Instellingen, Expert, Slijtage verdelen).
- Kent Pro de cycli van alle batterijen en kunnen ze evenveel vermogen leveren, dan gaat de batterij met de minste cycli vaker voorop.
- Elke batterij stopt bij zijn eigen laagste en hoogste lading; de andere gaan door.
- Per batterij kies je of Pro hem mag sturen.
- Op het scherm Meters toont de tekening vier batterijen en telt de rest erbij.

## Waarom staat Pro op Schaduw?

Pro begint altijd in Schaduw: hij rekent mee en laat zien wat hij zou doen, maar stuurt niets. Wil je dat Pro stuurt, zet dan zelf de schakelaar op **Sturen** en bevestig. Zorg dat niets anders tegelijk de batterij stuurt (een andere regeling of de app van de fabrikant). Pro stuurt een batterij pas na jouw bevestiging van die batterij.

Ook na een overname door iets anders kan Pro in Schaduw staan: zet de schakelaar dan opnieuw op Sturen.

## Wat betekent "Lerend"?

Op de statuskaart staan twee dingen die leren:

- **Verbruik leren**: Pro leert per uur van de dag hoeveel je huis gebruikt. Na drie dagen kent hij je verbruik grof, na zeven dagen goed; daarna leert hij gewoon door.
- **Nul op de Meter**: Pro leert hoe strak hij het net op nul houdt. Eerst "aan het meten", dan "Lerend" met een oordeel (redelijk, goed, zeer goed) en later "Afgesteld". Leren telt alleen in uren waarin Nul op de Meter echt kon.

Je hoeft niets te doen. Tik op de (i) voor de details.

## Veiligheid

- Pro stuurt niet zolang iets anders de batterij stuurt, en stapt terug als iets anders het overneemt. Na 30 rustige minuten begint hij vanzelf weer, hooguit één keer per dag.
- Een batterij met een ontbrekende of onmogelijke waarde gaat na 10 seconden op stop; de andere regelt door.
- Bij een stop van Home Assistant, herladen of terug naar Schaduw geeft Pro de batterijen terug.
- Pro is software. Hij vervangt geen beveiliging van je installatie. Jij blijft verantwoordelijk voor de juiste instellingen en een veilige installatie.

Verder: [04 · Onderhoud en bijwerken](04-maintenance.nl.md)

**De zonvoorspelling.** Pro zoekt hem zelf, in deze volgorde: de sensor die je koos, dan Solcast, dan de standaard zonvoorspelling van Home Assistant (het energiedashboard). Zo worden ook Forecast.Solar en vergelijkbare integraties gevonden.
