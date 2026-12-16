# Changelog

## 1.0.9 — 16-12-2026
- Fix: after a restart of Home Assistant or an update the cards start by themselves; the message "Configuration error" no longer stays until you press Ctrl-R.
- Fix: the own purchase price sensor now also counts for the coming quarters, not only for the past.
- Fix: a price forecast never counts as a price.
- Fix: a price source without a price for the current quarter is not used as a reserve. When there is no price for today, Pro says so (briefing, (i) at the price, report and a message) and never shows a later day as now.
- New: the report and the (i) at the price show which price source is read, with its first and last quarter.
- Fix: the batteries of the integration that serves many brands (Voltdeer, Sunpura, Lunergy, AEG Solarcube, TSUN) are steered with the signed set point (plus charges, minus discharges), or else with the direction choice and the power slider. A hand-back writes 0 W and puts your work mode back.
- Fix: a battery that appears after Pro has started is picked up: Pro loads again by itself.
- Fix: a sensor that only means "connected" is not proposed for "Car charges", and a warning appears when one is set.
- Improvement: the cards are easier to read on a light theme, actions in the past stay visible in a muted colour and the "Now" line is clearer.
- Improvement: the window Capacity is as wide as the window Earnings, a day counts from 80 % of its quarters, and on screen you look back at most 3 years (about 5 years are kept and exported).
- New: the manual answers "How does Pro find my batteries?".

## 1.0.8 — 15-12-2026
- New: more batteries are recognised and steered: EcoFlow STREAM (the set point and the control mode), MyGrid ModuleTwo over MQTT (a set point in W, always 0 when Pro hands it back), Homevolt (local mode, battery mode and power) and GoodWe (limited: charging and discharging at a fixed speed, power cannot be set). Anker SOLIX with a signed set point is found too. The brands that sell a Fox ESS inverter under their own name were recognised already.
- Change: the app that publishes the charging session is called "EV-Control Pro" in every text you see. The table of the sources shows the real price source (the EMS, Nord Pool or the sensor itself) instead of always "Nord Pool".
- Change: the switch in the window Charger / car has a plain name ("Take the car into account") instead of its technical name.
- New: an (i) at the safety margin in the window Advice.
- New: the window Capacity has the build of the window Earnings: a choice of days, weeks, months, quarters or a year, a chart and totals that follow it, one tile per period (trend first, newest first, needed against available), and an export to a spreadsheet (CSV) with every stored day (about 5 years).
- New: Pro learns before the battery is there. Without a battery the battery counts as 0 W, so the house use is the grid plus the solar power; the window Capacity already shows something.
- Fix: the line "EMS available" in the window Sensors now stays inside the window.
- Fix: once you chose the version of a Venus E (v1, v2 or v3), the question is gone: it shows "Version: v2 (chosen by you)" with a button to change it.

## 1.0.7 — 15-12-2026
- New: batteries of the integration that serves many brands (Voltdeer, Sunpura, Lunergy, AEG Solarcube, TSUN and more) are recognised and steered by a power set point. Every device is its own battery. Pro keeps your work mode before its first command and puts back exactly that one when it hands the battery back. In a stack only the master can be steered; the other batteries are read only, and the window says so.
- New: for a battery Pro does not know, Pro reads all entities of the same Home Assistant device, anonymously (no names, no ids), and proposes the set point and the work mode. You only confirm. The list goes into "Report new device" and into the report.
- New: the chart also shows the solar yield of the past 24 hours, like the energy prices.
- New: every list of the first start can be searched over all power sensors (W/kW), without a limit of 12 and without a word like solar in the name (issue 21).
- Fix: with a single small battery Pro stopped at about 14%: the empty margin was a fixed 0.1 kWh, about 2% of a 5 kWh battery. It now scales with the battery, and the explanation says that Pro follows the lower limit of the battery itself (issue 20).
- Fix: a battery that can only be read no longer says "Pro may steer this battery: Yes" or "steers along", but that steering is not possible yet and why. The window title names the right brand instead of "Marstek".

## 1.0.6 — 14-12-2026
- Fix: a battery that Pro steers with a power command for a limited time (Marstek over its local interface) gets back its own operating mode when Pro hands it over; before, Pro always chose "Auto".
- New: the off-peak (night) hours of a day and night contract can be chosen; the standard of the country stays the default.
- New: a button to the SatScan Discord next to the report button.

## 1.0.5 — 14-12-2026
- New: a link to the SatScan Discord (one server for all apps) in the README and the manual.
- New: the chart of the plan also shows the energy price of the past 24 hours, from the prices Pro keeps itself.
- Fix: with the price basis "All-in" the feed-in price was far too high (VAT and energy tax counted twice), so Pro could feed in and charge again at the same price. Pro now works the bare market price out first. A notice shows when mark-up and energy tax are both 0.
- Fix: the guard per phase finds the phase sensors better: on the grid meter from the energy settings of Home Assistant, also when the entities were renamed.

## 1.0.4 — 13-12-2026
- Fix: Pro starts again after the update to 1.0.3 when a battery was found automatically.

## 1.0.3 — 13-12-2026

### Steering
- Change: Pro steers every battery whose integration has control entities.
- New: a Marstek is steered over Modbus TCP/IP (from V3, without extra hardware), next to an ESP32 board (ESPHome, RS485) and MQTT.
- New: Sigenergy SigenStor and Victron GX are steered, a Victron with three phases too.
- New: a Marstek over the Local API integration is steered when that integration offers its action to force a power.
- New: capacity, maximum charge and maximum discharge are read from the integration, also the released power (for example 800 or 2500 W); else the factory value of the model. Factory values for Zendure SolarFlow 2400 AC and Anker SOLIX Solarbank Max AC.
- Change: the value of a power limit entity now counts as the released power, not only its maximum.
- New: when control entities are switched off in the integration, Pro names the ones to switch on.
- Change: a confirmation given while Pro could only read such a battery is cleared once: confirm it again.
- Removed: Pro's own Modbus connection for Anker SOLIX. Use the official Anker SOLIX integration. A stored connection is cleared away. Pro writes no registers itself.

### Fixes
- Fix: Pro no longer stops steering because of its own command, an old value an integration still reports, a rounded number or a change of an attribute only. A change by a user or an automation still stops Pro at once; a value the integration reports by itself counts when it happens twice or stays for 90 seconds.
- Fix: every found battery can be removed, also one without a place in Pro.
- Fix: no empty second battery any more when you have one battery; its entities are removed.
- Fix: the same battery through two integrations (same hardware address or serial number) is one battery.
- Fix: on the screen Meters the hour is shown with the right abbreviation in English and German.

## 1.0.2 — 13-12-2026

- Change: Home Assistant 2026.11 or newer is needed.

### Phases and main fuse
- New: a phase per battery (Don't know, 1, 2 or 3). With "Don't know" Pro finds it itself while it steers, the house is quiet and the charge is between 20 and 80 %: the battery charges 600 W more for 30 seconds and then discharges 600 W more for 30 seconds. Without a clear result it tries again after 10 minutes, at most 6 times a day. The test only starts when it fits in the running quarter. Needs a smart meter that measures each phase.
- New: active relief. Above 95 % of the main fuse the batteries on that phase stop charging and discharge as much as needed; with too much feed-in the other way round. This goes before the plan. An unknown phase only holds back.
- New: choose the main fuse (6 to 250 A) and the number of phases under Settings, Standard, Grid connection, and at the first start. Without a choice Pro counts with 25 A; a higher value only counts after your confirmation.

### Away, car and prices
- New: the switch Away (1 to 21 days). Those days are not learned and do not count for the advice; Pro learns separately what the empty house uses. Also as services.
- New: Car charges, choice "House from the battery": the car charges from the grid, the battery only delivers what the house uses without the car. "Do not discharge" stays the standard.
- New: a factor on the market price, separately for import and feed-in.
- New: a Belgian price integration and the price list of Zonneplan are read.
- New: energy tax 2027 for the Netherlands; a new installation follows the amount of the year.
- Change: Zonneplan from 1 January 2027: the purchase fee on feed-in is part of the sun bonus.
- Fix: the price source is read again every minute, also a sensor that appears after the start; without prices Pro reads another source, and says why there is no plan.

### Batteries
- New: Sigenergy SigenStor and Victron GX are recognised (read only).
- New: a Marstek is also recognised through more Marstek integrations (read only). When nothing known is found, a battery with a charge level and a battery power is read, never steered.
- New: remove a found battery and add it again under Battery profiles.
- New: several brands side by side.
- Change: Anker SOLIX over Modbus is read only until steering has had a field test. Use the official integration to steer.
- Change: when Pro hands a battery back it puts back the work mode and limits that applied before its first command, also after a restart.
- Change: a Venus E of 5.12 kWh is no longer taken for v3 when the version cannot be seen: you choose v1, v2 or v3.
- Fix: in the window of equal batteries a choice on the second tab was written to the first battery.
- Fix: the Yes/No buttons "Pro may steer this battery" show again.
- Fix: a battery line without a battery says "not found"; the add form says what is wrong under the field.
- Fix: the variant of the Anker profile is translated.

### Screens
- New: the chart starts 24 hours back: measured charge, what the plan expected, and what Pro did.
- New: the charge level in % in the chart and under "In the battery now".
- New: the top of the dashboard says what Pro still misses, also when the cards are not loaded.
- New: minus and plus buttons beside the sliders on a phone.
- Change: the price box is called "Price now": what you pay per kWh, with the tax and mark-up of your contract.
- Change: the closing sentence of the briefing about when Pro charges or feeds in is gone.
- Change: the Sensors window has two columns on a wide screen. A heat pump is part of the house use: there is nothing to set up.
- Change: Away is visible in the status card, the briefing and the Rules tile; the Rules tile counts all rules you see.
- Change: "Priority" is only shown when something coordinates it.

### Solar, learning and more
- Change: Pro knows your house use roughly after three days (was four) and well after seven days.
- Fix: a solar sensor that drops out at night counts as 0 W without a message; a missing inverter is reported.
- Change: a new installation only makes what the first start needs; the rest follows, only for the batteries that are there.
- Change: the services of Pro are only for administrators.
- Change: the downloaded report names no user.
- Change: "Report new device" sends more about the device (never names, addresses or serial numbers).

## 1.0.1

- New: a Marstek battery that Home Assistant knows through ESPHome or MQTT is found by itself, whatever the device is called. If Pro finds no control entities, it only reads the battery and says so. If the battery has one combined power sensor, you can turn the sign round (charging or discharging) in Settings, Standard, Battery profiles.
- New: with a fixed contract you can choose "Feed-in follows the market", with a factor and an add-on in cents per kWh (it may be negative). Pro then works out the feed-in price every quarter from the market price. The price you pay for electricity from the grid stays fixed. At a negative feed-in price the battery does not feed back and the solar surplus goes into the battery.
- New: "Maintenance charge" (off, or every 1, 2, 3 or 4 weeks). If the battery was not at 100 % in that time, Pro plans one full charge: with solar panels on the day with the least sun, without panels on the cheapest quarters with a dynamic contract and at night with a fixed contract. The briefing says when.
- New: the solar forecast is also read from the standard solar forecast of Home Assistant (the energy dashboard), after the sensor you chose and Solcast. So Forecast.Solar and similar integrations are found by themselves.
- Fix: the earnings per day (Earnings, Days). Pro started each day again from the measured battery level, so a difference between the end of one day and the start of the next was not counted anywhere. The battery level of Pro's side of the comparison now carries over from day to day, like the Zero Grid reference, and the days are calculated again once from the stored quarters. This also changes the weeks, months, quarters, years, the contract year and the best day.
- New: own price sensors. In Contract you can choose "Own sensor purchase price" and "Own sensor feed-in price" (standard empty), for a contract Pro does not know yet. Pro takes the price as the sensor gives it (everything included) and adds no tax, mark-up or VAT. The sensor must list the prices ahead (per hour or per quarter, like Nord Pool and ENTSO-e). If it does not, Pro does not use it, says so in the briefing and calculates as usual. It works with a dynamic and a fixed contract.
- Fix: the message "Saving below Zero Grid" no longer judges yesterday alone. Pro sometimes spends on one day (charging, holding) to earn on the next, which gave a false message. Yesterday and the day before are now judged together, and the message only comes when those two days together were more than 5 cents dearer than Zero Grid. On the first day after the installation only yesterday counts.
- New: when Pro finds no home battery, the status card says "No battery found" and points to Settings, Standard, Battery profiles, instead of showing empty lines. Pro no longer falls back on a battery that is not there.

## 1.0.0

First public release.

- A plan 24 to 48 hours ahead, adjusted every quarter of an hour when needed, with Zero Grid as its base; dynamic and fixed contracts.
- Include wear: the measured values of Marstek Capacity Monitor, or your own amount per kWh.
- The switch Connect to EMS in the button row: optional, with HESC and Marstek Capacity Monitor.
- English, Dutch and German.
- A new issue gets its label by the title the report button makes.
