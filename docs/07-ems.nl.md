# 07 · Samenwerken met andere SatScan-apps via EMS

*[Terug naar de README](../README.nl.md) · English: [07-ems.md](07-ems.md) · Deutsch: [07-ems.de.md](07-ems.de.md)*

## Samenwerken met andere apps: de EMS-schakelaar

Je vindt hem bij Instellingen, **Aansluiten op EMS**. Standaard staat hij uit. Vindt Pro een app waarmee hij kan samenwerken, dan vraagt hij of hij mag aansluiten.

Dezelfde schakelaar, **Aansluiten op EMS**, staat bovenaan in de knoppenrij, naast Schaduw / Sturen.

## EMS uit

Pro staat los. Hij gebruikt zijn eigen metingen en instellingen en de sensoren die je zelf kiest. Hij leest niets van andere apps en maakt geen extra sensoren om te delen. Hij kijkt alleen of er een andere app is, om te kunnen vragen of hij mag aansluiten.

## EMS aan

Pro laadt zichzelf opnieuw en werkt dan zo:

**Pro deelt** (als sensoren die beginnen met `sensor.batterijplan_pro_ems_`): het plan, het voordeel vandaag en totaal, de ruimte in de batterijen, wat opslaan nu waard is en de prijs van nu.

**Pro leest:**

- van **Marstek Capacity Monitor**: de gemeten capaciteit per batterij (het plan rekent daarmee) en het aantal cycli (voor slijtage en garantie);
- van **EV-Control Pro**: of de auto laadt. Een aan/uit-sensor van de auto die je zelf koos, gaat voor.

**Contract met EV-Control Pro:** staat de EMS-schakelaar in beide apps aan, dan vul je het contract op één plek in, in Pro. EV-Control Pro neemt het over. Wijzig je het contract in EV-Control Pro, dan komt die wijziging in Pro terecht; het rapport van Pro noemt EV-Control Pro dan bij Acties.

Ontbreekt een gedeeld gegeven of is het niet actueel, dan gebruikt Pro zijn eigen waarde.

## Marstek Capacity Monitor en je batterijen

Pro zoekt bij elke batterij de bijbehorende batterij van Marstek Capacity Monitor: aan een sensor of apparaat dat ze delen, anders aan dezelfde naam (mt1 voor de eerste). Controleer in de (i) van de regel EMS-koppeling of de waarden bij de goede batterij staan. Voor Slijtage meerekenen leest Pro ook de leeftijd van de batterij uit die app: vul daar de aankoopdatum in.

## De regel EMS-koppeling

Op de statuskaart staat de regel **EMS-koppeling**:

- **Grijs:** de koppeling staat uit.
- **Groen:** de koppeling staat aan, de gedeelde gegevens zijn in orde en er is minstens één andere SatScan-app (EV-Control Pro of Marstek Capacity Monitor).
- **Oranje:** de koppeling staat aan, maar een gedeeld gegeven is geblokkeerd of ontbreekt, een waarde geeft een fout, of er is geen andere SatScan-app gevonden.
- **Rood:** de koppeling staat aan, maar er wordt door fouten niets gedeeld.

Tik op de (i) voor de details.
