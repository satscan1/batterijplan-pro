# Changelog

## 1.2.3 — 01-01-2027

### New

- You can pause a battery. Pro then does not steer it, does not count on it and sends no messages about it, not even when it is unplugged. Your settings, figures and history are kept. With Resume it takes part again.
- Indevolt: Pro recognises these batteries through the official integration of Home Assistant and steers them after your confirmation.
- EcoFlow PowerOcean: Pro can charge, discharge and hold it when it is the only battery. Next to another battery Pro only reads it.
- A battery of a make that is new to Pro is checked once before Pro steers it: charge briefly, discharge briefly, stop. If something is wrong, you read what it is, with the buttons "Try again" and "Report this".
- If a battery does not pass on the power that is set in it, Pro measures it and uses it as the limit. You see it in Settings, under the Batteries tile, at "How Pro steers it".
- Share your battery profile: for a battery Pro does not know yet, or a type that needs more experience from practice, Pro asks administrators whether they want to share its profile. You read the whole message first and send it yourself; nothing personal is in it.
- A smart meter with a separate sensor for feed-in is recognised, or you choose that sensor yourself. Pro says so when feed-in seems to be missing.
- Marstek over Modbus: Pro shows how good the connection with the battery is (good, poor, lost).
- Marstek Venus A and D: Pro counts the solar panels connected to the battery as solar.
- With Zonneplan, "fed in this year before Pro" is filled in from Zonneplan's own sensor.

### Changed

- The price difference line shows own use and feeding in as two separate sums, each with its own price.
- Conversion loss, minimum gain and wear are shown apart.
- The green action is called "own use" instead of "discharge".
- Marstek over Modbus: Pro also takes the model from the version chosen when setting up the integration. The model can change, and with it the capacity and the lowest charge.
- The sentence about Zonneplan is only shown when Zonneplan is your supplier.

### Fixed

- Where Pro feeds in, the feed-in price is shown instead of the purchase price.
- With Zonneplan, the quarter-hour in which the sun rises gets the daytime bonus.
- Quarter-hours that fall in a restart are no longer lost: Pro fills them in from the Home Assistant history.
- After a restart, the current quarter-hour is included in the comparison again. The report mentions quarter-hours that are not included calmly and names the right day for Zero Grid.
- The board no longer stays dark grey when Home Assistant reports the theme late.

### Manual

- Pausing a battery, EcoFlow PowerOcean, the check of a new make, the power that is set in your battery, and why Pro asks for your battery profile.

## 1.2.2 — 01-01-2027

### New

- A battery you added yourself, while Pro recognises it and can steer it, shows the button "Let Pro recognise it" in Settings, under the Batteries tile, and in "Check my installation" (administrators only). The lowest and highest charge, your own maximums and what Pro learned stay; Pro asks again whether it may steer.
- EcoFlow STREAM has a profile of its own, next to PowerOcean.
- When something else changes a battery, Pro stops steering and says what changed: on the overview and on your phone. After 10 quiet minutes it asks whether it may steer again, with Yes and No. New type of notification "Steering stopped", on by default.
- "Alternate batteries", which you find in Settings under the Experiments tile, has a third choice, "Per half hour", first in the list: every half hour the fullest battery goes first when discharging and the emptiest when charging, so they stay about equally full. "Per day" stays the default.
- Pro shares more with your other SatScan apps, for example what the batteries did in the last 24 hours and how full they are now. This only happens when "Connect to EMS" is on, and the other apps can only read it.
- Also shared then: the outcome of "Check my installation", the figures of the report, and what the windows Capacity and Advice show.
- The shared plan also says in which quarters Pro steers differently from Zero Grid. With an open notification Pro also shares the cause, if Pro is certain of it.
- With Connect to EMS on, Pro now also shares who feeds whom at this moment and how long the battery still lasts or takes to fill.
- When you add a battery yourself, you can choose one number for the charging power and another for the discharging power. If your battery has one number for both, choose the same one twice.
- The button row now also has "Report something" (administrators only) and "Discord". Both are still in the window Report too.

### Changed

- The maintenance charge is a full round: first empty to the lowest level, then to 100 %, at the lowest cost for both together. Emptying goes to the house first and the rest to the grid, normally within 12 hours; without feed-in only to the house, for 24 hours at most. The minimum reserve and the highest level do not apply during the round.
- Two or more batteries do the round one at a time; the others keep working as usual.
- With peak shaving the reserve for peaks stays available; if other batteries cannot hold it, the battery is only charged full.
- Victron: while Pro steers, it repeats the last command every 5 seconds.
- Notifications: "kinds of notifications" is now "types of notifications".
- The window Batteries shows two batteries next to each other when there is room. The strip with the last 5 or 30 minutes has the same height and letters everywhere, also on a phone.
- When Pro does not steer for a while, the overview and the report show why. For example: "Battery 1 is still set to forced charging." They also say what you can do or when Pro starts again.
- After a restart Pro sends no messages about problems for 15 minutes, except when something else starts to steer.
- When a command does not work, Pro first tries three times in 5 minutes. Only then you get a message, with the reason. If Steer is on and no battery is steered, you always hear why. You also hear it when the control of one of several batteries drops out, but not when you switched that battery off yourself.
- A message comes only when a problem lasts: the grid meter 5 minutes, the charger 10 minutes, no prices for today 45 minutes. The batteries still go to standby at once without a grid meter.
- A power cut has its own message, when the battery tells Pro that it runs on emergency power.
- A day with a maintenance charge does not count for the message "dearer than Zero Grid".
- On a phone the buttons at the top of the overview stand next to each other.
- A new installation no longer starts at 800 W per battery. Pro uses the power that the current setting of your battery allows. If you already have 800 W, it stays that way.
- GoodWe: if your integration can set the power of the battery, Pro now steers in watts. If it can only charge and discharge at a fixed speed, Pro does that. If it can do neither, Pro says so and only reads the battery.
- Sessy: when Pro takes over it sets "Power Strategy" to "api", and afterwards it puts your own strategy back. You no longer have to choose whether plus is charging or discharging.
- Two batteries that use the same control no longer get two different commands. Pro steers one of them and says which one. You cannot add a second battery with the same control.
- If plus and minus are swapped on a battery of which Pro knows the direction, for example Zendure, Sessy or Sungrow, Pro does not steer it. One tap on "Correct the direction" solves it.
- Sungrow: Pro now knows whether plus is charging or discharging. You no longer have to choose it.
- EcoFlow PowerOcean: Pro reads this battery and calculates with it, but does not steer it.
- If Pro cannot see the power of a battery, it does not steer that battery and says why. If the integration keeps the power sensor switched off, you switch it on with one tap.
- The window Capacity now says over how many days the ideal capacity is calculated.
- Pro now advises against steering a Marstek through the Marstek API, because a charging command can drop. Steering stays possible. If Pro also finds a Marstek through Modbus TCP, it asks whether it is the same battery.
- Sharing with the other SatScan apps is quieter: a change is shared at once, and when nothing changes Pro repeats its values every five minutes.
- The shared benefit is now the same amount as in the window Earnings, also when it is below zero.
- Pro now discharges every battery down to its set lowest charge, plus your reserve and safety margin. The extra 1 % is gone. A battery that delivers nothing just above that level counts as empty until it has been charged again.
- Sessy: when your energy supplier takes over the battery for a while, Pro waits and goes on by itself afterwards. Your other batteries keep working.

### Fixed

- If you have solar panels and a fixed contract, the maintenance charge was sometimes put off by a day again and again. Now it goes ahead.
- The briefing shows the maintenance charge and the lines about your own price sensors.
- You sometimes got the message "Battery does not follow Pro" while everything was fine. A full, empty or cold battery no longer gives this message either.
- After you set a power yourself, a battery could stay on forced charging or discharging and Pro never started again. Answer Yes to Pro's question, or switch Steer off and on again, and Pro takes the battery over. When Pro lets go later, the old command does not come back.
- On an iPhone, a tap next to a window of the Settings tiles closes it again.
- "Open on GitHub" in Report something did nothing when an emoji was exactly at the cut-off of the title.
- When feeding in or charging from the grid ended, another battery could start charging or discharging for a moment. Pro now takes into account what the stopping battery is still doing.
- "Latest message" showed the problem even when the message said it was solved. Now it says, for example, "battery follows Pro again".
- Anker: after discharging stopped, Pro could show "steering blocked" while nothing else was steering. Pro now keeps steering. Were you blocked by this? After the update Pro goes on by itself.
- Fox ESS: Pro now reads the power of the battery and can charge, discharge and hold it. When Pro stops steering, the inverter regulates itself again.
- Sungrow: Pro said it was steering, but without a choice for the direction it never charged or discharged the battery. Now it does.
- Homevolt: Pro can now charge, discharge and hold the battery. When Pro stops, it no longer clears your own power limit.
- When you or another app changes a control of the battery, Pro responds right away. Before, this could take up to 10 seconds.
- Pro charges each battery to its own highest level. Before, charging stopped for all batteries as soon as they were almost full together.
- With Zonneplan, Pro now reads the quarter-hourly prices when the integration offers them, instead of the hourly prices.
- After a restart the report shows the measured hours right away, not only once Pro has started to steer.
- In the chart the yellow line of Zero Grid started at the wrong charge at Now, so it dropped straight down. The amounts were right.
- The home battery line in the Zero Grid chart now shows the power at the grid side of the inverter, the same as the power flow above it.
- With Connect to EMS on, the shared benefit of today no longer counts as a fault just after midnight.
- A Marstek whose name does not say the model now also offers "Model and version". Pro recognises a Venus E by the capacity the battery reports or by its model code.
- Inverter losses no longer count as house use when Pro knows them: from a sensor of the battery, or because Pro learned them. The use Pro already stored is corrected once.
- While charging, the "Battery remaining" tile now shows how much still fits. Before, it showed what was already stored, next to "full in".
- The window Today now follows your language. Before, it was always in Dutch when no language was set for the card.

## 1.2.1 — 23-12-2026

### Changed

- The renewed steering was not in v1.2.0 yet. This quickfix adds it, for all batteries. Pro learns how fast your battery reacts and adjusts at the pace that suits it.

## 1.2.0 — 23-12-2026

### New

- With a dark theme in Home Assistant, Pro has its own dark blue: all cards, windows, charts and the report, and the background of its own dashboard. The theme of Home Assistant and other dashboards do not change. If you prefer the colours of your theme, switch on "Follow the colours of Home Assistant" in Settings > System, under More. Nothing changes with a light theme.
- A button "Settings" per battery in the window Batteries, on the right of the line with the cell temperature. It opens Settings > Batteries at that battery (or its group) and lights it up for a moment; Back returns to the window Batteries.
- Report something now adds the details that make a problem quick to find. At a bug you fill in what went wrong and when (now, or a date and time). Pro makes a block "Details for the developer": versions, kind of contract, batteries, sources, Check my installation, the rules, the settings that differ from the standard, the plan, and the actions and measurements around that moment. You can read all of it beforehand and switch it off. It is made from a list of what is allowed, so names, entity ids, serial numbers, addresses and texts from the log are never in it. When it does not fit in the link, Pro puts it on the clipboard and says honestly whether that worked; you can also save it as a file. Without a GitHub account you copy a short summary for Discord, in plain words. When something is still empty, a tap on a button brings you to that field and says what to fill in. Pro never sends anything itself.
- Every line in "Check my installation" that is not in order has a button "Report this".
- The tile Experiments in Settings, with "Car from home battery" (switch and night window) and "Alternate batteries" (switch, per day or per week), each in its own block with a blue edge and its own Back to standard. The tile says how many are on. What cannot work in your home yet says in one line what it needs. The lines moved from EV and large consumers and from Batteries; no value, entity or standard changes, and searching finds them (NL/EN/DE).
- A normal switch, choice, plus or minus still goes in at once. For about 10 seconds the bottom of the window shows what changed, with the button Undo. Quick taps on plus or minus count as one change.
- A second, quiet line under many settings shows what Pro knows for certain: the make and measured pace of the meter, the source, the solar forecast, the batteries, the charger, until when the prices are known, the last message with its time. What Pro does not know is left out, never estimated. Serial numbers and the names you gave to devices are never shown.
- The DSMR version of the smart meter, when its integration gives it. If the integration keeps that sensor off, an administrator can switch it on with one button; Pro never does this by itself.
- The first start asks for the peak power (kWp) of your solar panels; you may skip it. It is in Meter and solar for every country. Outside Germany it is only shown and does not change the calculation.
- Zonneplan 2027 to 2029: the feed-in price is at least half of the market price plus the purchase fee, per quarter, except when the market price is negative.
- Supplier profiles from 1 January 2027 (state 22-12-2026), with Vattenfall as a new profile. Where a supplier does not publish the amount or sources differ, the profile says so. NextEnergy: no solar bonus with a home battery. Budget Thuis: no bonus for power from the battery. Who already uses a profile that changes gets a proposal once; nothing is changed silently.
- Energy tax for Belgium, Germany and Austria (2026 and 2027) for new installations. An existing installation keeps the amount it calculated with and gets a proposal once.
- The shared energy contract (`sensor.batterijplan_pro_ems_prijs_contract`) now also holds the factor on the market price, the time-dependent network tariff (on or off, high and low in ct/kWh excluding VAT, from and to) and whether an own price sensor is chosen and in use for purchase and for feed-in. Only yes or no is shared, never the name of the sensor. The existing fields did not change, and the number of the contract (`energiecontract_versie`) does not go up because of this update or when an own price sensor fails for a while.
- The shared energy contract describes the feed-in per period (`teruglevering_regels`) and whether there is still room this year for net metering and the bonus (`teruglevering_nu`). For Zonneplan the mark-up and its VAT label change on 1 January 2027.
- The field "Car charges: on/off sensor" also accepts a switch, next to a binary_sensor and an input_boolean. Pro only reads the switch and never operates it; unavailable or unknown does not count as charging. Pro does not propose a switch by itself. On must mean that the car is really charging: if a switch always stays on, the battery does not discharge, then choose the power sensor of the charger instead (NL/EN/DE).
- While "Connect to the EMS" is on, Pro shares your energy contract with other apps as `sensor.batterijplan_pro_ems_prijs_contract` (with its health sensor): the kind of contract, supplier, VAT, energy tax, mark-up, fixed or day and night price, off-peak hours and feed-in. Amounts are in ct/kWh and every field says whether it is including or excluding VAT; what is not filled in is empty, never 0. It is only for reading and changes nothing in how Pro calculates prices.
- The report shows per battery the integration that reads it.
- A source you do not have (solar panels, a car) shows grey as "not set up (your choice)" in the report and in "Check my installation".
- The report shows per battery the recognised model and the cell temperature (or "no sensor" with the reason).
- Settings > Batteries shows per battery when entities Pro needs are switched off in the integration, with the button "Switch on" (administrators only; only what the integration had off).
- The tile "Check my installation" shows per part green, orange or red and where to fix it (looks only).
- The window Batteries shows per battery "Now 84 %", a bar from 0 to 100 % filled up to the charge level, and the lowest and highest charge below it. The bar has compartments: the lowest level of the battery (10 % when it gives none), the reserve ("Reserve for peaks and more" with the peak rule, otherwise "Reserve"), the safety margin and what is free to use; a compartment of 0 is not drawn. One legend and one (i) for all batteries together. The values come from the plan data, the card only draws them (NL/EN/DE).
- Without a car (no charger found and no EV-Control Pro), the button "Car from home battery" is not in the menu, the release for the car is not calculated and not shared (the shared value "free for the car" is gone, the agreement stays as it is), and the report has no part for it. Pro is sure only after 5 minutes of good measurements without a car, and remembers that over a restart; when a charger or EV-Control Pro appears, everything returns by itself. No new setting.
- The report remembers, per browser, the part you opened last and opens there next time (only in your own browser, never sent anywhere; a link with # wins).
- The car from the home battery has a night window of its own: two settings "Night window from" and "until" in Settings > EV and large consumers, under More (standard 23:00 to 07:00), separate from your off-peak hours. A night that has begun keeps its hours when you change the setting. Equal hours mean no night: the reason is then "no night window set" (was "no off-peak hours set").
- The shared value "free for the car" now carries `stand_reden` (experiment_uit or schaduw) when Pro only watches.
- When Steer is on but Pro steers no battery, the switch in the button row turns orange and says "no battery steered" (or "steers 1 of 2" when only part of them is steered). A tap on that text opens Settings at the tile Batteries; the tooltip names the reason per battery. With all batteries steered, or in Shadow, nothing changes.
- The report shows "Pro steers no battery" (or "steers X of Y batteries") at the top of the summary and in the status overview, with the reason per battery in plain words (control entities switched off in the integration, missing, not confirmed yet, steer switch off, read only, steered by your supplier).
- The message "Pro steers no battery" (own switch under Notifications, on by default): Steer is on and for 10 minutes no battery is steered; one message with the reason(s), and a message when it is fine again. Not while Pro starts or waits for a battery that is away for a moment.

### Changed

- Contract and prices is simpler. It starts with your supplier, the kind of contract with three buttons (Dynamic, Variable, Fixed) and the start date. A box then says in plain words what you pay and get back now, the bonus, what changes on 1 January and which values are your own, or what is still missing. The first start uses the same three buttons. When Pro does not know for certain which kind of contract a supplier has, it asks. Without a profile, Pro says which values are still its own start values, and a button "Yes, that is right" confirms one that happens to be correct. When the values of a supplier are still there after you chose No profile, the box says so.
- "More: my contract is different" is now "Is something not right?". It only shows the lines that belong to your country, contract and supplier, with a plain name, the value of the supplier and a button per line to go back to that value. No value and no entity changes.
- Every explanation behind an (i), in every window and card, is written again in plain words: first what it does for you, then an example with a number. A special case (Flanders, EMS, a fixed contract) is only there when it applies to you, and the same subject has the same explanation everywhere. The explanation of the reserve no longer says that Dynamic can go up to 100 %: Pro never keeps more than 80 % of the battery as reserve. When the reserve is 0 kWh, the line says that Dynamic does nothing.
- The Advice window shows the safety margin that is set and, once Pro has measured it, how reliable the forecast is. The proposal for another margin is gone, because a bigger margin does not make up for a wrong forecast: you only keep less battery. The setting, its value and the control do not change. The attribute `marge_advies` of the plan sensor stays for your own automations.
- The (i) of an explanation looks the same everywhere: on the cards, in every window, in Settings and in the report. Everything that is chosen (a tab, a period, 5 or 30 minutes, a kind of contract) has the same dark cyan colour, and so has the button "Download report".
- "Is something not right?" no longer repeats what the box above it says already. What was only in that long text (a bonus only at a price above zero, or only with Slim Terugleveren on; a contract that starts in 2027) is now one short line in the box.
- The names "Own meter and solar as fallback" and "Own charger sensor as fallback" are now "Own meter and solar, for when EMS drops out" and "Own charger sensor, for when EMS drops out". The explanation of single or dual rate starts with what the two are.
- "All numbers" in Settings > Batteries is one table: what applies now, the level where Pro stops discharging, the wear of 30 days, the average real charge and discharge power (with the value in the cold when Pro knows it) and, with Battery Capacity Pro, the cycles, the real capacity and the health.
- A sensor of your own is the normal situation and no longer has the label "own measurement" in Settings. Only "via EMS" and "calculated by Pro" (this was "calculated") are still shown. Behind "Check my installation" and in the report the origin stays at every value.
- "linked · steered" at a battery in Settings, and "current" at a source in "Check my installation", show in green.
- The price source Nord Pool of the Marketplace is called "Nord Pool (Marketplace)".
- In Control and rules, keeping for later, discharging according to the plan, Zero Grid and the desired grid power are visible at once. Only keeping the hour history and the red button that erases what Pro learned for Zero Grid are still under More.
- "Back to standard" is there once per tile, at the bottom, with only the blocks that have something to put back. When nothing is left to put back, it says "Everything is on standard."; there is no grey button any more. The red block, which also erases what Pro learned for Zero Grid, is behind More.
- The reason below a grey button is a full sentence.
- For a Marstek Venus E (every version) that reports its factory lowest level of 12 %, or reports none, Pro counts with 11 % as the lowest charge instead of 12 %. A safety margin or reserve comes on top of that. A higher reported level simply counts, and your own value stays; it may now also be 11 % for a Venus E that reports 12 %, not lower. A Marstek of which Pro does not know the model and that reports no lowest level is counted with 11 % too (was 10 %). Other batteries are unchanged and Pro writes nothing to the battery.
- Pro uses a Venus E down to its lowest level plus your safety margin and reserve. The rule that a battery within 1 % of its lowest level counts as empty no longer applies to it; for other batteries it stays.
- A Venus E that stays at 12 % (or 12.9 %) while Pro asks it to discharge counts as empty after half a minute, until it has been charged again. Pro does not keep asking, sends no message about it, the plan does not count on it, and the other battery takes over.
- When discharging, the battery with the lowest maximum power goes first and a bigger one joins at a higher demand. The turns per day or per week go only between batteries of the same power. Charging keeps its turns. With batteries of equal power nothing changes.
- The settings are grouped by subject in nine tiles (Batteries, Contract and prices, Meter and solar, Control and rules, EV and large consumers, Notifications, Grid connection, System, Experiments) instead of the tabs Basic, Standard and Expert. Each tile shows what almost everyone needs; the rest is under "More" and "Pro does this itself". A search field finds every line. The new layout changes no value and no entity, only the place (NL/EN/DE).
- Switching off "Show everything" in Contract and prices closes the parts it opened again. What you opened yourself stays open.
- The heat pump sensor has its own heading in Settings > EV and large consumers. You see what it uses and it counts in the house use; Pro does not control anything with it (yet).
- Choosing a sensor shows at most ten likely ones, with a proposal on top only when Pro is sure enough. "Is the right one not listed? Search in all sensors" opens the full list with a search field. For "Car charges: on/off sensor" the list only has sensors that say that the car is charging, no longer every on/off sensor of the car or the charger. The first start works the same way.
- No button in Settings changes several things without asking any more. A tap first shows what really changes, from old to new, with Cancel as the standard answer. This counts for every "Back to standard", applying a supplier profile (again), a proposal of Pro, restoring a back-up, the tuning, the first start, and adding or removing a battery. Such a button has an orange edge, or red when it cannot be undone, and is grey when nothing would change. Every "Back to standard" now says exactly what goes back.
- Switching Steer off (to Shadow, or for one battery) asks first and says that Pro then no longer steers, in the first start as well.
- Before restoring a back-up, and before the tuning goes back to standard, Pro first stores a copy of your settings.
- The explanation behind a line is always the same blue "(i)", and the titles of the tiles have the cyan of Batterijplan Pro. Colours no longer disappear in the dark theme.
- "More" in Settings has a purple edge (you set it yourself); "Pro does this itself" stays grey.
- A green tick in Settings (the line "Check my installation" and the tiles) means that it is really in order, in the same green as the status card. System shows one when the EMS connection works. Otherwise there is no tick, or the warning.
- A line that cannot apply to your country, contract or installation is not there, in all nine tiles and in the search field. For example: the tariff per kW, the own import limit and the monthly peak sensor only in Flanders, the four rules of the plan only with a dynamic contract, alternating batteries only with two or more batteries, and the phase per battery not with a single-phase connection. In Contract and prices "Show everything", at the very bottom, shows them until you close the window; the switch entity "Show everything" stays and only works for dashboards with the tiles of before. "Back to standard" works per block.
- Everything is set in the app; the options screen in Home Assistant only points to it.
- Settings > Batteries shows the measured power and what Pro lets the battery do on separate lines; in Shadow it says what Pro would do.
- A peak power proposed from the solar forecast is stored only after you confirm it, also in Meter and solar.
- The price difference to discharge and "Pro learns it" are no longer settings, because they had no effect any more. A read-only line shows what counts: the loss of the battery plus 2 ct per kWh, plus wear if you include it. The two entities stay, without effect.
- Zonneplan from 1 January 2027: the feed-in price is the bare market price without VAT and energy tax; between sunrise and sunset, up to 7,500 kWh a year, (market price + 1.65 ct) x 1.10. Calculated per quarter in local time, also in a plan across New Year. Nothing changes up to and including 31 December 2026.
- VAT per country now comes from one table. A new installation in Belgium starts with 6 % (was 21 %). An existing installation keeps its value; the screen shows what Pro would fill in.
- The texts about net metering say that it stops on 1 January 2027 and that the supplier pays at least 50 % of the bare supply tariff until 2030.
- The window Capacity is easier to read. The chart runs on to both edges and has round numbers on the scale, the numbers of the newest period are in the legend, and a tile shows on one line whether the battery fits and what it earned. The line about the days on which part of the battery stayed unused now says on how many days the best plan used less than 85 % of it, and that a day can also have needed a lot when both are true. The figures and the CSV export are the same.
- The window Batteries shows the missing part of a battery below its own lowest level in a dimmed grey-blue (it was nearly black), and a battery at rest gets one line under the bar: "1 % below the lowest level: the battery also uses a little power itself" (NL/EN/DE). Not while it charges or discharges, and not when the lowest level is unknown. Display only.
- A back-up also keeps whether the energy tax was fixed and from which date the supplier profile is.
- The release build now refuses any picture that carries metadata (EXIF, GPS, maker, software, text fields, XMP, content credentials). The four pictures that still held content credentials were cleaned; the pixels are unchanged.
- "Alternate batteries" is an experiment, so it is off as standard like every experiment. It is in Settings > Experiments. An existing installation is switched off once, with a short message when it was on and there are two batteries. It has the blue border of an experiment. Relieving a battery that is too warm is not affected.
- "Check my installation" is now one line above the tiles of Settings.
- The status card, the Briefing and the chart of the main card follow the resolution of the price source instead of saying "Price now": "Price this quarter" / "Quarter 20:00" with quarter prices, "Price this hour" / "Hour 20:00" with hourly prices (NL/EN/DE).
- The experiment "Car from home battery" is off by default. For an existing installation, Pro switches it off once with a short message ("Car from home battery has been switched off. Switch it on again if you want it."); the night window starts as the off-peak hours that applied until now. After that nothing is changed again.
- A day difference with Zero Grid between -0.01 and -0.04 euro (after the stored charge is counted) is shown as "€ 0.00, no difference" in grey, like exactly 0: in the Earnings calendar (day, week and month tiles), the days table, the daily update on your phone ("the same as Zero Grid") and the Today block. Display only: stored values, calculations and the totals (the real sum) do not change. Plus amounts always stay visible.
- The report follows the same rule: in "Benefit today" (summary) and in the table "Per day" a day difference between -0.01 and -0.04 euro shows as "€ 0.00 no difference" (grid, storage and total of that day). Totals, the month table and the calculation stay exact.
- The message "Saving under Zero Grid" comes at 0.10 euro dearer over two days (was 0.25).

### Fixed

- The list of a new device is now also copied on an http address and in the app of Home Assistant, where the clipboard of the browser is not available.
- The fixed costs per month and your own price sensors are there with every supplier. The start of the year count shows in every country as soon as your contract has a limit per year, and the percentage on the market price also shows next to a bonus, because it counts outside the bonus hours. A network tariff per hour only shows with a dynamic contract, the only place where it counts. The calculation does not change.
- The lowest charge of a battery is only the value of that battery itself. With a minimum reserve, the window of a battery showed the reserve in that value, and plus or minus then stored a value that was too high. The bar now shows what you set (lowest and highest charge). The reserve still counts once, on top; a line below the bar says how much reserve and safety margin Pro keeps now. The level where Pro stops exactly is under "All numbers". The limits sensor (its text), the status card and the report show the own value too. If you changed this value while you had a reserve, check it once.
- A number that cannot be right is no longer sent. The field stays open with what you typed, with a red edge and what you can fill in, for example "Enter a number from 0 to 100 kWp.". When a number looks like another unit (7700 at kWp, 0.25 at ct/kWh, 2.5 at W), Pro asks "Do you mean 7.7 kWp (7,700 Wp)?" and never converts it by itself. The unit stands behind the field, also while you type. This is so for every number field: the tiles, the first start, the window of one battery and adding a battery.
- When Home Assistant refuses a change, or the connection is gone, Pro now says so, for numbers, switches, choices, texts, dates and sensors. Undo only appears when the change really went through.
- A value you typed is no longer lost when the screen refreshes, or when you tap Back, the cross or next to the window right away on a phone.
- On an iPhone the top of every window, with Back and the cross, stays below the clock and in view while you scroll, and the buttons are large enough to tap.
- A battery whose make and model have the same name, such as Sessy, shows that name once.
- An iPhone no longer zooms in when you type in a field. On a touch screen the fields in Settings, in the questions, in the first start and in Report something have letters of 16 px.
- With several batteries they no longer all keep discharging at a low demand. The power limit Pro measures when a battery gives less than asked could be too low and never went away. It is now measured only after the learned reaction time of that battery, it is the highest power the battery gave during the shortage, and it lapses after 4 minutes; then Pro tries again, one battery at a time. When a battery really gives less (cold, nearly empty, nearly full), the next one still joins at once.
- "Back to standard" for the values Pro fills in itself (Contract and prices) set the energy tax to 0 and the VAT to 21 % in every country. The energy tax is now empty again, so Pro follows its own table per country and year, and the VAT is that of your country. The add-on, the bonus percentage and the switch of the bonus go back to the start values of your country too. If you used that button in an earlier version, use it once more.
- A chosen sensor is never cleared before you really chose another one. In the first start, Change keeps the sensor of now until you pick a new one, with a Cancel button. For "How Pro sees that the car charges" a tap on Power no longer clears your on/off sensor: Pro looks at the power and keeps the sensor, so On/off brings it back (new switch "Car charges: use the on/off sensor", on by default).
- In the light theme links and green texts are darker, and the reason at a line that is not available now is easy to read in both themes.
- Contract and prices no longer moves sideways on a phone with a wider font.
- "Back to standard" no longer switches on steering for battery 3 and higher.
- The check of the feed-in price against the sensor of the supplier no longer reports a false difference of about 4 ct while net metering applies: VAT is now left out of the comparison too. The price Pro plans with is unchanged.
- The report shows the kind of contract in the language of the report. In English and German it was the Dutch word.
- The report no longer shows the name of an own price sensor under Actions; it only says that it was changed.
- No more holes in the big chart after a restart. A restored quarter in which the stored energy hardly changes now shows as rest (grey) instead of nothing, and the charge level of a battery at rest holds until the history itself says unavailable or unknown (it was dropped after 6 hours). A drop-out of up to 5 minutes, such as a restart, makes no hole; a longer one stays empty. Solar and power are unchanged, the expected charge stays empty where there was no plan, and nothing of this counts in the settlement or the saving.
- The report no longer shows the name of your energy supplier. It appeared under Actions for 24 hours after you changed it; now it only says that it was changed.
- When what Pro wants to write does not fit the number of a battery's set point (the number has no range for the sign Pro needs, for example a negative value for a number that starts at 0), Pro writes nothing and says so: "Charging is not possible through this set point" (or discharging), in the overview, the report and the action log (NL/EN/DE). A value beyond a limit of the right sign (above the maximum, below a negative minimum) is still cut to it, as before.
- The texts no longer promise an automatic extra margin (up to 1 kWh) on a variable forecast of the house use: Pro has no such margin. The plan counts only with the safety margin you set; the Advice window shows the margin that is set and how reliable the forecast is.
- When one of several batteries drops out (no state of charge), Pro now plans with the batteries that are usable (capacity, power, lowest level, reserve and margin of what is there) instead of having no plan at all. It uses the same rules and waiting time as the control (10 seconds). The overview and the report say which battery is gone (after two minutes, not for a short blink), the message for a battery that is away (after ten minutes) says that Pro plans on with the others, and a new plan is calculated as soon as the battery is back. With no usable battery at all nothing changes: no plan.
- Settings > Batteries shows the real state of every battery, found or added by hand: "linked · steered", "linked · not steered", "linked · read only", "offline" or "not found". The question whether Pro may steer it shows only when it is really not confirmed yet. In Shadow one line says that Pro steers nothing.
- The report now warns when a chosen source is not current.
- The report line "the last days Pro earned less than Zero Grid" showed HTML code and a plus before a shortfall.
- With an all-in price source (for example Tibber), tax and mark-up of zero no longer count as "price not complete" (car from the home battery, shared prices).
- A Marstek of unknown model now also looks for its cell temperature.
- The window Earnings showed "Configuration error" instead of the days, weeks, months, quarters and year.
- German texts say "sie" for the battery in "Pro lässt sie jetzt tun" (it said "ihn"), also in the names of these sensors.

### Manual

- The troubleshooting page has a question "Pro says Steer is on, but Settings > Batteries only says counted along": how to switch on and show the four control entities of a Marstek Venus over Modbus (hidden and disabled by default). Also: Max. and Min. Cell Temperature are disabled by default there too; switch them on so Pro sees the cell temperature.
- The troubleshooting page has a section "Pro does not steer any battery" with the reasons, and how to switch on the four control entities of a Marstek Venus over Modbus that are switched off by default.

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
- Fix: only the firmware version number counts as firmware. A new build time of the same version (every time the firmware of the battery's ESP32 board is compiled again) no longer makes Pro measure the reaction time again, and two batteries that swap their versions at the same moment are no news.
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
- New: a Marstek is steered over Modbus TCP/IP (from V3, without extra hardware), next to an ESP32 board (RS485) and MQTT.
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

- New: a Marstek battery that Home Assistant knows through an ESP32 board or MQTT is found by itself, whatever the device is called. If Pro finds no control entities, it only reads the battery and says so. If the battery has one combined power sensor, you can turn the sign round (charging or discharging) in Settings, Standard, Battery profiles.
- New: with a fixed contract you can choose "Feed-in follows the market", with a factor and an add-on in cents per kWh (it may be negative). Pro then works out the feed-in price every quarter from the market price. The price you pay for electricity from the grid stays fixed. At a negative feed-in price the battery does not feed back and the solar surplus goes into the battery.
- New: "Maintenance charge" (off, or every 1, 2, 3 or 4 weeks). If the battery was not at 100 % in that time, Pro plans one full charge: with solar panels on the day with the least sun, without panels on the cheapest quarters with a dynamic contract and at night with a fixed contract. The briefing says when.
- New: the solar forecast is also read from the standard solar forecast of Home Assistant (the energy dashboard), after the sensor you chose and a solar forecast Pro recognises by its sensors. So the usual solar forecasts are found by themselves.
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
