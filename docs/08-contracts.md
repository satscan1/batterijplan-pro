# 08 · Contracts

*[Back to the README](../README.md) · Nederlands: [08-contracts.nl.md](08-contracts.nl.md) · Deutsch: [08-contracts.de.md](08-contracts.de.md)*

## Where you fill it in

Open Settings and choose the **Contract and prices** tile. There you find your supplier, the kind of contract (Dynamic, Variable or Fixed) and the start date. Below that you see what you pay and get back now, and what is still missing. When Pro does not know your contract, it also says which values are still start values of Pro. If one happens to be correct, tap **Yes, that is right**. If your contract is different, open **Is something not right?**. What Pro fills in itself (price source, what the price contains, VAT, energy tax and country) is under **Pro does this itself**. A chosen supplier sets the starting values. Pro only fills in the kind of contract when it is certain for that supplier; otherwise you choose it. Always check them against your own contract.

When you change the kind of contract, Pro switches the rules that belong to it.

## Dynamic contract

- **Factor on the market price:** if your contract uses the market price times a factor, fill it in under Is something not right?, at **Which part of the market price you pay** and **Which part of the market price you get back** (1 = the whole market price). Only works when the price source gives the bare market price.
- **Price:** Pro finds the price source itself (Nord Pool and other sources with a price list in a sensor). If you want another one, choose it at Pro does this itself, **Price source**.
- **What the price contains:** without VAT, with VAT or all-in. This is under Pro does this itself.
- **VAT, mark-up and energy tax:** Pro fills in the VAT and the energy tax of your country; the mark-up is called **Purchase fee** and is on your contract. When Pro does not know it from your supplier, the line is visible right away. If something is already in your price, leave that field at 0.
- **Feeding in:** what you get extra or lose per kWh, a percentage or a bonus if your contract has one. Each of these parts has its own line under Is something not right?

## Supplier profiles

When you choose your supplier, the profile sets every part of the contract to the start values of that supplier in one go (as of 22-12-2026). Compare them with your own contract; a value you change yourself stays yours. With some suppliers it says that the amount is not certain: the supplier does not publish it or sources differ about it.

- **From 1-1-2027** some of the profiles change. Who chooses a profile or taps **Apply again** keeps the old values up to and including 31-12-2026 and calculates with the new ones by itself after that.
- **Did you use the profile already?** Then Pro changes nothing and you get one message that says what changes. You take it over with **Apply again**, under Is something not right? That puts back every value of the profile, also a value you changed yourself.
- **Zonneplan:** from 1-1-2027 feed-in is the bare market price without VAT. Between sunrise and sunset, up to 7500 kWh a year, the purchase fee without VAT (1.65 cents) is added, plus 10 percent over the total when that is positive. From 2027 up to and including 2029 you get at least half of the market price plus purchase fee, except when the market price is negative. That goes in by itself.

## Net metering stops on 1-1-2027 (the Netherlands)

Up to and including 31-12-2026 net metering (in Dutch: salderen) gives the energy tax back on what you feed in, up to your own consumption. From 1-1-2027 that ends. Your supplier then pays at least 50 percent of the bare supply tariff (the price without energy tax and VAT) until 2030. Using what you generate yourself earns more from then on. Pro calculates every quarter with the rules of that day, also in a plan over New Year. With a fixed contract, check whether your feed-in price changes in 2027 and adjust it under **Contract and prices**.

What exactly you get back and what Pro does with it, with examples, is in [06 · Frequently asked questions](06-faq.md#net-metering-has-ended-in-the-netherlands-what-do-i-still-get-back-and-what-does-pro-do-with-that).

## Fixed contract

Choose single or dual rate, and fill in your price (or your normal and off-peak rate) and your feed-in price. The off-peak hours start on the standard of your country; with a dual rate you can choose other hours under Is something not right?, at **Off-peak hours from and until** (for example off-peak from 21:00). Weekends and holidays follow your country. With a fixed contract Pro does the same as Zero Grid, except when your car charges, for peak shaving and for the maintenance charge. The same goes for a variable contract; when your price changes, fill in the new one.

**Feed-in follows the market.** Some fixed contracts pay a feed-in price that follows the market. Under Is something not right?, at **What your feed-in is paid on**, switch on **Fixed contract: follows the market** (standard off). Then fill in the factor at **Which part of the market price you get back** (standard 1.00) and the add-on in cents per kWh at **Amount added or taken off for feed-in** (may be negative). Every quarter Pro then works out: market price (excluding VAT) times the factor plus the add-on. Example: factor 0.94 and add-on −1.133 ct. The price you pay for what you take from the grid stays fixed. When the result is negative, the battery does not feed back and the solar surplus goes into the battery.

## Own price sensors

For a contract Pro does not know yet. Open Settings, choose the **Contract and prices** tile and open **Is something not right?** there. At **Own price sensors, for consumption and feed-in** you choose a sensor for the purchase price, for the feed-in price or for both (standard empty). A chosen sensor replaces Pro's own calculation for that side. The price counts as the sensor gives it, everything included: Pro adds no tax, mark-up, bonus or VAT. Pro needs the prices ahead, so the sensor must list them in its attributes (a list per hour or per quarter for today and tomorrow, like Nord Pool and ENTSO-e; EUR/kWh, ct/kWh and EUR/MWh are converted). If the sensor lists no prices ahead, Pro does not use it, says "This sensor gives no prices ahead, choose another one" in the briefing and calculates as usual. A quarter the sensor does not list is calculated as usual too. It works with a dynamic and a fixed contract; with a fixed contract the feed-in sensor goes before "follows the market". At a negative feed-in price the battery does not feed back and the solar surplus goes into the battery. The briefing says which prices come from an own sensor.

## Country

The country sets the VAT, the off-peak hours and the holidays. Automatic follows the country of Home Assistant. You find it under Contract and prices, Pro does this itself, **Country**.

- **VAT on electricity for a household:** the Netherlands 21 %, Belgium 6 %, Germany 19 %, Austria 20 %. A new installation starts with it.
- **Energy tax per kWh without VAT:** the Netherlands 0.09161 (2026) and 0.08802 (2027), Belgium 0.0422 and 0.0392, Germany 0.04996 and 0.03721 (electricity tax plus the three levies), Austria 0.001 and 0.015. A new installation gets the amount of the year and follows it on 1 January. An amount you enter yourself stays.
- **Back to standard** at Pro does this itself sets the VAT to that of your country and makes the energy tax empty. Empty means: Pro follows its own table, per country and per year. Before 1.2.0 this button set the energy tax to 0 and the VAT to 21 %. If you used it then, use it once more; Pro first shows what changes.
- **Did you already use Pro in Belgium, Germany or Austria?** Then Pro keeps the amount it calculated with (often 0) and you get one message with the proposal. If the tax is already in your mark-up, there is nothing to do. Otherwise take it out of your mark-up and enter the amount under Contract and prices, Pro does this itself, **Energy tax**. When it says "own value (Pro: 6)" at the VAT, Pro expects 6 % for your country.
- **Germany:** a fixed feed-in compensation is possible, also the rule of no compensation at a negative market price. To find that rule and the feed-in limit, open Settings, choose the **Contract and prices** tile and open **Is something not right?** there. For the feed-in limit Pro uses the peak power of your panels (in Settings, under the **Meter and solar** tile).
- **Belgium (Flanders):** open Settings, choose the **Grid connection** tile and switch on **Flanders: capacity tariff and peak shaving**. Open **More** there for your own limit. Pro tries to stay below the limit: the highest of your own limit and the peak of this month, at least 2.5 kW. The button **Peak** shows the state.

Next: [09 · Connecting a Marstek Venus v3 or newer](09-marstek-venus.md)
