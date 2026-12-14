# 06 · Contracts

*[Back to the README](../README.md) · Nederlands: [06-contracts.nl.md](06-contracts.nl.md) · Deutsch: [06-contracts.de.md](06-contracts.de.md)*

## Where you fill it in

Settings, Basic, **Contract**: fixed or dynamic, the start date, your supplier and your prices. Under Expert, **Contract model** holds the contract in building blocks; a chosen supplier sets the starting values. Always check them against your own contract.

When you change the kind of contract, Pro switches the rules that belong to it.

## Dynamic contract

- **Factor on the market price:** if your contract uses the market price times a factor, fill it in, separately for import and feed-in (1 = no factor). Only works when the price source gives the bare market price.
- **Price:** leave the price sensor empty and Pro finds the price source itself (Nord Pool and other sources with a price list in a sensor), or choose a sensor.
- **What the price contains:** without VAT, with VAT or all-in.
- **VAT, markup and energy tax:** fill in what your contract says. If something is already in your price, leave that field at 0.
- **Feeding in:** what you get extra or lose per kWh, a percentage or a bonus if your contract has one.

## Fixed contract

Choose a single tariff or day and night, and fill in the prices and the feed-in price. The off-peak hours start on the standard of your country; with day and night you can choose other hours under **Off-peak from** and **Off-peak until** (for example off-peak from 21:00). Weekends and holidays follow your country. With a fixed contract Pro does the same as Zero Grid, except when your car charges and for peak shaving.

**Feed-in follows the market.** Some fixed contracts pay a feed-in price that follows the market. Switch on **Feed-in follows the market** (standard off) and fill in the factor (standard 1.00) and the add-on in cents per kWh (may be negative). Every quarter Pro then works out: market price (excluding VAT) times the factor plus the add-on. Example: factor 0.94 and add-on −1.133 ct. The price you pay for what you take from the grid stays fixed. When the result is negative, the battery does not feed back and the solar surplus goes into the battery.

## Own price sensors

For a contract Pro does not know yet. In **Contract** you can choose **Own sensor purchase price** and **Own sensor feed-in price** (both standard empty). A chosen sensor replaces Pro's own calculation for that side. The price counts as the sensor gives it, everything included: Pro adds no tax, mark-up, bonus or VAT. Pro needs the prices ahead, so the sensor must list them in its attributes (a list per hour or per quarter for today and tomorrow, like Nord Pool and ENTSO-e; EUR/kWh, ct/kWh and EUR/MWh are converted). If the sensor lists no prices ahead, Pro does not use it, says "This sensor gives no prices ahead, choose another one" in the briefing and calculates as usual. A quarter the sensor does not list is calculated as usual too. It works with a dynamic and a fixed contract; with a fixed contract the feed-in sensor goes before "Feed-in follows the market". At a negative feed-in price the battery does not feed back and the solar surplus goes into the battery. The briefing says which prices come from an own sensor.

## Country

The country sets the VAT, the off-peak hours and the holidays. Automatic follows the country of Home Assistant.

- **Netherlands:** Pro fills in the energy tax of the year from its own table and follows it on 1 January. An amount you enter yourself stays.
- **Germany:** a fixed feed-in compensation is possible, also the rule of no compensation at a negative market price.
- **Belgium (Flanders):** switch **Flanders** on for the capacity tariff. Pro tries to stay below the limit: the highest of your own limit and the peak of this month, at least 2.5 kW. The button **Peak** shows the state.

Next: [07 · Working with other SatScan apps via the EMS](07-ems.md)
