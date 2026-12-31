# 09 · Marstek Venus v3 of nieuwer aansluiten

*[Terug naar de README](../README.nl.md) · English: [09-marstek-venus.md](09-marstek-venus.md) · Deutsch: [09-marstek-venus.de.md](09-marstek-venus.de.md)*

Zo koppel je een Marstek Venus v3 of nieuwer aan Home Assistant en laat je Batterijplan Pro hem sturen. Je hebt alleen een netwerkkabel nodig. Een extra kastje of ESP-bordje is niet nodig, en alles loopt via je eigen netwerk.

Heb je een v1 of v2? Die heeft geen eigen netwerkaansluiting voor Modbus. Daarvoor heb je een kastje nodig dat RS485 omzet naar je netwerk, of een ESP32-bordje. Met zo'n kastje zijn de stappen vanaf stap 3 hetzelfde.

## Wat je nodig hebt

- Een Marstek Venus v3 of nieuwer, met een netwerkaansluiting.
- De nieuwste firmware. Werk de batterij eerst bij in de Marstek-app.
- Een netwerkkabel van de batterij naar je router of switch. Via wifi werkt deze koppeling niet.
- Home Assistant 2026.11 of nieuwer.
- Batterijplan Pro.

## Stap 1. Sluit de batterij aan op je netwerk

1. Steek de netwerkkabel in de batterij en in je router of switch.
2. Zoek in je router het IP-adres van de batterij, bijvoorbeeld 192.168.1.50. Staat de batterij er twee keer in, via wifi en via de kabel? Neem dan het adres van de kabel. Trek je de kabel even los, dan zie je welk adres verdwijnt.
3. Geef de batterij in je router een vast adres (DHCP-reservering). Anders kan het adres later veranderen en valt de verbinding weg.

## Stap 2. Zet de Marstek-app goed

Zet de batterij in de Marstek-app op **Anti-Feed** (Nul op de Meter). Pro neemt de batterij over zodra je op Sturen zet.

- Kies niet **handmatig**: die stand gaat voor op Pro.
- Kies ook niet de **AI-stand**: dan maakt de Marstek-app een eigen plan, en dat loopt niet gelijk met dat van Pro.

Kijk ook welk maximaal vermogen in de app staat, bijvoorbeeld 800 of 2500 W. Pro werkt binnen die grens. Kies alleen een hoger vermogen als je aansluiting daarvoor geschikt is.

## Stap 3. Installeer de Modbus-integratie

1. Ga in Home Assistant naar **Instellingen > Marketplace**.
2. Zoek op **Marstek Venus Modbus**.
3. Kies **Downloaden**.
4. Herstart Home Assistant.

## Stap 4. Voeg de batterij toe

Ga naar **Instellingen > Apparaten en diensten > Integratie toevoegen** en kies **Marstek Venus Modbus**. Vul in:

| Veld | Wat je invult |
|---|---|
| IP-adres | het adres uit stap 1 |
| Poort | 502 |
| Unit-ID | 1 |
| Apparaatversie | jouw type, zie hieronder |

Kies bij **Apparaatversie** het type dat je hebt. De lijst in de integratie laat zien welke types op dit moment worden ondersteund, bijvoorbeeld E v3 of E Max. Die lijst kan veranderen als Marstek nieuwe types uitbrengt.

Staat jouw type er niet bij? Werk dan eerst de integratie bij in de Marketplace en kijk opnieuw. Kies geen ander type: de waarden en het vermogen kunnen dan verkeerd zijn.

Geef het apparaat daarna een naam met het type erin, bijvoorbeeld "Marstek Venus E v3". Zo herkent Pro het model.

Heb je twee batterijen met elk een eigen netwerkkabel? Voeg de integratie dan twee keer toe, elk met het eigen IP-adres. Geef elke batterij een eigen naam, dan houd je ze uit elkaar.

## Stap 5. Laat de integratie sneller uitlezen

Standaard leest de integratie het vermogen eens per 10 seconden. Voor sturen is 5 seconden beter:

1. Ga naar **Instellingen > Apparaten en diensten > Marstek Venus Modbus** en kies **Configureren**.
2. Kies **Polling-intervallen**.
3. Zet **High-prioriteit interval** van 10 op 5 seconden.

Krijg je daarna meldingen dat de verbinding wegvalt, zet het dan terug op 10.

## Stap 6. Zet hem aan in Batterijplan Pro

1. Herstart Home Assistant. Pro zoekt je batterijen bij het starten.
2. Open Batterijplan Pro, ga naar **Instellingen** en kies de tegel **Batterijen**. Je Marstek staat erbij.
3. Staat er "Benodigde entiteiten staan uit in de integratie"? Druk op **Aanzetten**. Pro zet dan de vier besturingen aan: RS485 Control Mode, Force Mode, Set Charge Power en Set Discharge Power. Wacht ongeveer 45 seconden.
4. Druk bij "Mag Pro hem sturen?" op **Ja**.
5. Kijk of de lading klopt met de Marstek-app en stel de laagste en hoogste lading in.
6. Kijk een paar dagen mee in **Schaduw** als Pro nieuw is: Pro rekent dan mee en stuurt niets. Na drie dagen kent Pro je verbruik grof. Zet de schakelaar bovenaan daarna op **Sturen**.

Zodra Pro stuurt, staat er in de Marstek-app geen stand meer aangevinkt. Dat is normaal. Zet je Sturen weer uit, dan zet Pro je oude stand terug.

## Werkt het niet?

| Wat je ziet | Wat je doet |
|---|---|
| De integratie kan geen verbinding maken | Controleer het IP-adres. Gebruik het adres van de kabel, niet dat van wifi. Kijk ook of de nieuwste firmware erop staat. |
| De verbinding valt steeds weg | Zet het interval terug op 10 seconden en geef de batterij een vast adres. |
| Pro vindt de batterij niet | Herstart Home Assistant en kijk opnieuw bij de tegel **Batterijen**. |
| Pro rekent de batterij alleen mee | Druk op **Aanzetten** en bevestig daarna dat Pro hem mag sturen. |
| De batterij luistert niet naar Pro | Controleer of de Marstek-app op Anti-Feed staat en of niets anders de batterij stuurt. |
| De batterij staat er twee keer in | Je hebt ook een koppeling via de Marstek API. Antwoord **Ja** als Pro vraagt of het dezelfde batterij is, en zet de oude koppeling uit. |
