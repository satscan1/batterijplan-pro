# Changelog

## 1.1.1 — 20-12-2026
- New: alternate batteries on temperature. When a battery with a temperature sensor gets warmer than "Too warm from" (30 to 45 °C, standard 35), the other steered batteries take over its work, also a battery without a sensor. It comes back below that limit minus 5 degrees (standard 30 °C), and there are at least 30 minutes between two changes. A battery without a sensor is never sent away because of temperature. If all batteries with a sensor are too warm, a battery without a sensor leads first, else the coolest. Pro never delivers less because of it: when the demand is too large the batteries keep working together.
- New: you set "Too warm from" in the tile "Alternate batteries" (Expert); it shows with at least two batteries that Pro may steer, one of them with a temperature. The window Batteries shows the cell temperature per battery (or "no sensor") and "relieved: too warm".
- Change: the tile "Balance the wear" is called "Alternate batteries".
- New: with "Connect to EMS" on, Pro shares the profile of each battery (what it is, which entities it uses, what can be measured, capacity, warranty, whether Pro steers it and how) and its cell temperature with the other apps of the suite, and it reads the capacity and the cycles of Battery Capacity Pro through the device instead of through the short name.
- Change: the text of the tile "Connect to EMS" says what Pro shares and reads (also the profile and the cell temperature per battery, and that it reads the capacity and the cycles of Battery Capacity Pro), and the list "Found" shows the names of the apps of the suite.
- Fix: the message "Pro is more expensive than Zero Grid" now counts the value of the charge you stored. A day on which Pro kept charge in the battery no longer looks more expensive. The threshold is 0.25 euro for the past two days together (was 5 cent).
- Fix: Pro keeps the control mode of a steered battery on also when it rests or holds (Marstek RS485 control, the manual switch, the work mode of other brands). Before, the mode was only set while charging or discharging, so a battery with its control mode off followed its own mode or its CT while Pro showed "steered, rest". Handing a battery back is unchanged.
- New: the message "Battery does not follow Pro" (own switch under Notifications). When a steered battery charges or discharges more than 150 W differently from what Pro asks, also at rest, and this lasts 5 minutes, you get a message in NL/EN/DE: "Is a CT, the maker's app or another regulation switched on?" and a message when it is over. The report shows it in the actions.
- Fix: charge limits are shown in whole percents (the line "In use" of the tile Batteries showed values such as 16.0586 %). Only the display changed.

## 1.1.0 — 18-12-2026
- New: the window Batteries (next to Meters): per battery the charge level, the power now, the maximum charge and discharge power, whether Pro steers it or only watches (Shadow), and a thin strip of charging, discharging, resting and stopping over 5 or 30 minutes, with what was asked and what was delivered per moment. An (i) explains it in Dutch, English and German.
- New, experiment: "Car from home battery". Pro works out how much the car may take from the home battery during the off-peak hours of the night (the standard of your country or the hours you set; for every contract): the house first, then the car, then selling; only what the sun brings back the next day and what earns more than it costs. Pro shares the number (also as a shared value for other apps) and shows it in the report and in its own window. When the experiment is on and Pro is on Steer, Pro really lets the home battery discharge for the house and the car in the quarters in which EV-Control Pro plans the car from the home battery (it reads its charge plan: only current, healthy values of at most 30 minutes old count), also when "While the car charges" is set to "Do not discharge". It goes up to the released power and the released kWh of the night; the house always goes first, within the phase guard and the other limits, and Pro never feeds in for the car; it stops when the kWh are used up or at the lower limit of the battery. When the experiment is off or Pro is in Shadow, Pro only calculates and the window and the report say so. Without a usable plan or release, or outside the off-peak hours of the night, nothing changes. The Actions in the report show one line per quarter with the kWh. It is the experiment in the menu now, with the blue edge.
- Change: the window Capacity is a plain button now, no longer an experiment.
- New: the solar forecast is adjusted with the measurement. When the measured sun stays clearly behind (or ahead of) the forecast during the day so far, Pro scales the rest of the day along, within limits and not when there is little sun. The report shows it.
- New: Pro compares the feed-in price of your supplier (when it shows one) with its own calculation and says so in the report when the difference stays. Pro keeps using its own price.
- New: the profile of the HomeWizard Plug-In Battery (reading the charge level and the power; read only) and of the Hoymiles MS-A2 over MQTT (reading the charge level and the power; read only).
- Change: as few batteries as possible work at the same time (one at low demand, the next above a limit), always. The switch is called "Alternate batteries" now and only decides which battery leads per day or per week; an (i) explains why fewer batteries at the same time is better. Your setting is kept.
- New: after a restart or an update the gap in the charts is filled afterwards from the history of Home Assistant (grid, solar, charge level and power per battery), as far as it is there; what cannot be found stays empty.
- Improvement: the window Batteries shows "Steered" in the green of the Steer switch, "Shadow" in grey and "Offline" in red, a thinner and softer strip, and a grid of up to three columns for many batteries.
- Improvement: the settings of the solar forecast say that Pro uses the forecast per half hour (the attribute detailedForecast) of that sensor, not the day total.
- Change: the text of the message "Pro is more expensive than Zero Grid" speaks of the past two days instead of yesterday.
- New: the big chart shows the solar yield of today as an orange area and the forecast of today as it was at the time as a purple area (the future shows the forecast of now); when the forecast is adjusted with the measurement, the adjusted forecast is a dotted line on top. Under the electricity cost it says "solar so far … kWh · expected … kWh" (the whole day).
- Improvement: everything that says "Steer" or "Steered" (the line above the cards, the windows, the status card) has the green of the Steer switch; red stays for faults.
- Improvement: the experiment "Car from home battery" says why it releases nothing: "sun tomorrow too low (x kWh expected)" when there is a forecast that stays under the house use, and "no solar forecast" only when there is none.
- Improvement: a shared value that is an experiment and only watches no longer turns the line "EMS connection" orange; its fault stays visible behind the (i), marked experiment. Behind the (i) every shared value also shows its last fault with the moment, also after it is healthy again and after a restart.
- Fix: filling the gap of a restart from the history waits until the recorder is ready and tries again (after 30 seconds and later), and it also fills the bar with what Pro did (charging or discharging, from the change of the charge level).
- Change: a battery with a low maximum power now works to about 96 % of that maximum before the next battery joins (500 W: 480 W, 1000 W: 960 W, 1500 W: 1440 W; 2500 W stays 2000 W discharging and 2400 W charging). After a peak the extra batteries leave after 3 minutes of lower demand instead of 10 minutes after the last switch; a shortage still brings a battery in at once.
- New: the manual answers "What do I do with the Marstek app when Pro steers?": do not set the app to manual (that overrules Pro), change nothing else, and Pro puts your old setting back when you switch Steer off.
- Fix: only the firmware version number counts as firmware. A new build time of the same version (every recompilation of the battery's ESPHome configuration) no longer makes Pro measure the reaction time again, and two batteries that swap their versions at the same moment are no news.
- Fix: the check of the feed-in price takes the saldering into account. Pro's own price contains the energy tax back (up to the own consumption, until 31-12-2026), the price your supplier shows does not: that difference is no longer called a lasting difference. The report says "Difference because of saldering, not a fault"; only what is left over counts.
- Fix: the report section about the adjusted solar forecast shows the same numbers as the main card ("today so far x kWh measured, y kWh forecast"), takes a fresh look instead of the last plan, and says "too little sun yet to compare" instead of 0,0 against 0,0.
- Change: the night of the experiment "Car from home battery" is no longer fixed at 23:00-07:00 but follows the off-peak hours Pro already knows (the standard of the country or the hours you set), for every contract and without the weekend rule. A night that has begun keeps its hours when you change the setting. Without off-peak hours (begin equals end) nothing is released: reason "no off-peak hours set". The values from and till of the shared release follow the hours.
- Change: the report is less technical. It starts with a status ("Everything works", or one line per problem with a button that jumps to that part); the buttons at the top turn orange (have a look) or red (a fault) with the reason when you point at them, no colour means in order (the hidden options never get a colour); every part has one plain sentence; the technical parts (log of the regulation, actions, what Pro reads, calculation units, hidden options) are folded under "For support" and open by themselves when you jump to them. The table per day starts with the total of the last 7 days and explains that charging and using can run over two days.
- New: Away can be given afterwards. Under the Away switch "Add days that are over" takes a first and last day (at most 35 days back, the days Pro still keeps). Those days stay out of everything Pro learns (advice, price difference, capacity) and Pro builds the house profile again from the kept quarters without them, in time order, so a holiday no longer weighs on the forecast after you are back. When too little is left, nothing changes. A line in the actions of the report notes it. Service: batterijplan_pro.afwezig_achteraf.
- New: the minimum reserve can be dynamic (setting "Reserve: fixed or dynamic", the standard stays fixed and changes nothing). Dynamic: every evening at the start of the off-peak hours Pro sets the reserve for that night and the next day from the sun expected after the night, counted like the release for the car: enough sun to fill the battery completely gives 0.3 times your number, almost no sun 1.2 times, linear in between; never above 100 % and never below the lowest level of the battery itself. The window Batteries and the report show "Reserve tonight x % (tomorrow y kWh of sun expected)" with an (i). With the peak rule on (Flanders) peak shaving always goes first and may use the reserve; everything else (the house, Zero Grid, feeding in, the car) stays above it. Without the peak rule the reserve is a floor.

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
- Include wear: the measured values of Battery Capacity Pro, or your own amount per kWh.
- The switch Connect to EMS in the button row: optional, with EV-Control Pro and Battery Capacity Pro.
- English, Dutch and German.
- A new issue gets its label by the title the report button makes.
