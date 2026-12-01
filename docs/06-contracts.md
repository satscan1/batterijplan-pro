# 06 · Contracts

*[Back to the README](../README.md) · Nederlands: [06-contracts.nl.md](06-contracts.nl.md) · Deutsch: [06-contracts.de.md](06-contracts.de.md)*

## Where you fill it in

Settings, Basic, **Contract**: fixed or dynamic, the start date, your supplier and your prices. Under Expert, **Contract model** holds the contract in building blocks; a chosen supplier sets the starting values. Always check them against your own contract.

When you change the kind of contract, Pro switches the rules that belong to it.

## Dynamic contract

- **Price:** leave the price sensor empty and Pro finds the price source itself (Nord Pool and other sources with a price list in a sensor), or choose a sensor.
- **What the price contains:** without VAT, with VAT or all-in.
- **VAT, markup and energy tax:** fill in what your contract says. If something is already in your price, leave that field at 0.
- **Feeding in:** what you get extra or lose per kWh, a percentage or a bonus if your contract has one.

## Fixed contract

Choose a single tariff or day and night, and fill in the prices and the feed-in price. The off-peak hours follow your country. With a fixed contract Pro does the same as Zero Grid, except when your car charges and for peak shaving.

## Country

The country sets the VAT, the off-peak hours and the holidays. Automatic follows the country of Home Assistant.

- **Netherlands:** a new installation starts with the energy tax of 2026. It changes every year.
- **Germany:** a fixed feed-in compensation is possible, also the rule of no compensation at a negative market price.
- **Belgium (Flanders):** switch **Flanders** on for the capacity tariff. Pro tries to stay below the limit: the highest of your own limit and the peak of this month, at least 2.5 kW. The button **Peak** shows the state.

Next: [07 · Working with other SatScan apps via the EMS](07-ems.md)
