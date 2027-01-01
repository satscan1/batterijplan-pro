# 02 · The screen

*[Back to the README](../README.md) · Nederlands: [02-screen.nl.md](02-screen.nl.md) · Deutsch: [02-screen.de.md](02-screen.de.md)*

The amounts and values in the pictures are sample figures.

## Main screen

<p align="center"><img src="screenshots/en/01-overzicht-uitleg.webp" width="95%" alt="Main screen with the numbers 1 to 12"></p>

1. **Steer**: the switch between Shadow and Steer. In Shadow Pro calculates along and controls nothing. Orange with "waiting for batteries" means Steer is on but a battery gives no values for a moment. Pro waits for that battery and keeps steering any others.
2. **Connect to EMS**: the coupling with other SatScan apps, on or off. The dot shows its state; tap it for an explanation.
3. **Buttons**: Meters, Batteries, Earnings, Report, Advice, Settings and Capacity. Each opens a window. Next to them are **Report something** (administrators only) and **Discord**. Discord opens the SatScan Discord in a new tab. When you switch on the experiment Car from home battery, its button is added on the right, with a blue edge.
4. **Status card**: does Pro get more out of the battery than Zero Grid? With what it is learning, what it does the next quarter, whether the car is charging and whether you are away. The (i) behind a line explains it.
5. **Briefing and plan**: what is in the battery, what Pro does this quarter, what that brings compared with Zero Grid and why.
6. **Rules**: charge from the grid, hold, discharge, feed in, the car and Away.
7. **Where Pro steers**: the blocks in which the plan does something else than Zero Grid, with a colour per action and the price.
8. **Price this quarter** (with hourly prices **Price this hour**; the Briefing says "Quarter 20:00" or "Hour 20:00" likewise): what you pay per kWh now, the energy price with the tax and mark-up of your contract. Fixed costs, such as grid fees and the fixed monthly amount, are not counted; you pay those anyway. Below it the electricity cost until the end of the plan window, and the sun: what there was so far and what is expected.
9. **Still to save** compared with Zero Grid, until the end of the window.
10. **In the battery now**: the charge, the charge level and what the plan expected for this moment.
11. **Chart**: left of the Now line the past 24 hours (measured charge solid, expected charge dotted, the measured sun in orange, the expected sun in purple), right of it the plan. Point or tap for details.
12. **Bar per quarter**: coloured where Pro does something other than Zero Grid in that quarter.

The colours of the actions: blue = charge from the grid, purple = charging with solar, green = own use, orange = hold for later, pink = feed in, grey = no charge and no discharge. The chart only colours the moments when Pro does something other than Zero Grid. Green then means extra discharging for your house. No colour means that Pro follows Zero Grid.

## The status card

<p align="center"><img src="screenshots/en/15-kaart.webp" width="48%" alt="The status card"></p>

## Meters

<p align="center"><img src="screenshots/en/14-meters.webp" width="95%" alt="Meters"></p>

**You see:** the live power of house, car, solar and grid, how long the battery can go on, the energy flow and the last 5 or 30 minutes. In Shadow it also says what Pro would do.

**You do:** check that the values match your house. If a measurement is wrong, choose the right sensor in Settings, under the **Meter and solar** tile (for the charger: under the **EV and large consumers** tile). Plus at the grid is import, minus is feed-in.

## Batteries

<p align="center"><img src="screenshots/en/16-batterijen.webp" width="95%" alt="Batteries"></p>

**You see:** per battery the charge level, the power now (plus is charging, minus is discharging), the maximum charge and discharge power and whether Pro steers the battery or only watches. Under each battery is a thin strip with what the battery did: charging, discharging, rest or stop. The cell temperature of each battery is shown too (or "no sensor" when the battery has none), with "relieved: too warm" when Pro lets the other batteries take over its work (see [03](03-how-it-works.md#several-batteries)). When the reserve is on Dynamic, the reserve of tonight is shown at the top.

Per battery you see “Now 58 %”, a bar from 0 to 100 % filled up to the charge level, and below it the lowest and the highest charge. The bar has compartments: the lowest level of the battery itself (10 % when the battery does not give one, 11 % for a Marstek Venus E or a Marstek of which Pro does not know the model), the reserve (named “Reserve for peaks and more” with the peak rule, otherwise “Reserve”), the safety margin and what is free to use. A compartment that is 0 is not drawn. When a battery at rest is below its own lowest level, the missing part is a dimmed grey-blue and one line under the bar says how much: “1 % below the lowest level: the battery also uses a little power itself”. Below the batteries is what Pro keeps on top of the lowest charge now, for example “On top of that, Pro keeps 0.5 kWh reserve and 0.1 kWh safety margin for all batteries together.” One legend and one (i) explain it for all batteries together. It only shows.

**You do:** check that every battery gives the values you expect. If one is off, or you want to change something, tap **Settings** at that battery: it opens the tile Batteries at the right battery (or at the group it belongs to), and Back brings you here again. This window itself is only for looking.

## Earnings

<p align="center"><img src="screenshots/en/11-opbrengst.webp" width="95%" alt="Earnings"></p>

**You see:** per day, week, month, quarter or year what Pro brought on top of Zero Grid. ▲ is more than the period before, ▼ less.

**You do:** compare periods, or save the days as a spreadsheet (CSV). There is nothing to set.

## Report

<p align="center"><img src="screenshots/en/10-rapport.webp" width="70%" alt="Report"></p>

The part about the batteries shows per battery the recognised model and the cell temperature, or "no sensor" with the reason. It also names the integration that reads each battery. A source you do not have (solar panels, a car) shows grey as "not set up (your choice)", not as a fault.

**You see:** the button to open the report, the button to report something and a button to the SatScan Discord. The report starts with a status: "Everything works", or one line per problem with a link to that part. The buttons at the top turn orange (have a look) or red (a fault) with a short reason when you point at them; no colour means in order. Below that every part has one plain sentence. The technical parts (the log of the regulation, what Pro reads, the actions) are folded under "For support". The report also shows whether Pro does its core job, the plan and the batteries. The report remembers, per browser, the part where you were last and opens there next time (only in your own browser, nothing is sent to Home Assistant).

**You do:** open the report when something is wrong. It holds sensor names: read it before you share it.

## Advice

<p align="center"><img src="screenshots/en/12-advies.webp" width="60%" alt="Advice"></p>

**You see:** what Pro learned about your use, how it chose its plan and how your house uses power over the day. At **Safety margin** you see how many kWh is set now and how reliable the forecast of your use is.

**You do:** only read. Pro adjusts its own choices.

## Settings

You set everything in the app, with the button **Settings**. The screen of Batterijplan Pro in Home Assistant itself (Devices & services) now only points to the app.

There are nine tiles, one per subject. Tap a tile and change the value; Pro applies it at once. The tile itself says in short how things stand.

<p align="center"><img src="screenshots/en/02-basis.webp" width="95%" alt="Settings"></p>

| Tile | What you find there |
|---|---|
| [Batteries](#batteries-settings) | Steering, how low and how high, reserve, wear |
| [Contract and prices](#contract-and-prices) | Supplier, rates, feed-in, price source |
| [Meter and solar](#meter-and-solar) | Smart meter, solar panels, solar forecast |
| [Control and rules](#control-and-rules) | Charging from the grid, feeding in, away, Zero Grid |
| [EV and large consumers](#ev-and-large-consumers) | Charger, what the battery does while the car charges, heat pump |
| [Notifications](#notifications) | Phones, types of notifications, daily update |
| [Grid connection](#grid-connection) | Phases, fuse, peak shaving in Flanders |
| [System](#system) | EMS, back-up, first start |
| [Experiments](#experiments) | New features to try: car from home battery, alternate batteries |

Used to the previous layout with three tabs? All your settings are still there. The new layout changes no value, only the place. If you do not know where something is, type its name in the search field. One thing you no longer set: Pro works out the price difference to discharge itself (see [Control and rules](#control-and-rules)).

### How it works

- **Search.** At the top is a search field. Type for example "reserve", "VAT" or "fuse" and you are at the right line at once, also when it is under More.
- **Check my installation** is above the tiles, as one line: everything in order, or what is missing. A green tick, there and on the tiles, means that it is really in order. See [below](#check-my-installation).
- **Three layers.** Every tile starts with what almost everyone needs: that is **visible right away**. Under **More** is what you only need when your situation is different; at Contract and prices that layer is called **Is something not right?**. Under **Pro does this itself** is what Pro fills in, with the value. You can almost always change it, and put it back on automatic with one tap. A tile without such lines does not have that layer. More has a purple edge: you set that yourself. Pro does this itself is grey: Pro takes care of it.
- **Only what applies to you.** You do not see lines that do not belong to your country, contract or installation, not in the search field either. In Contract and prices, **Show everything** at the very bottom shows them until you close the window.
- **Back to standard** works per block, for example only the reserve. It is at the bottom of each tile, with only the blocks that have something to put back, and every block says exactly what goes back. When nothing is left to put back, it only says "Everything is on standard.". The block that also erases what Pro learned (Zero Grid) is red and is behind More. With your contract, the prices you filled in yourself are then gone. Your sensors, your supplier, the start date and the peak power of your panels stay, and so does which batteries Pro may steer.
- **A question first.** A button that changes something in one go has an orange edge. After a tap Pro first shows what changes, from old to new, for example "Single or dual rate: Dual becomes Single". It only happens after Yes; Cancel changes nothing. A red edge means that it cannot be undone.
- **Undo.** A normal switch, choice, plus or minus goes in at once. For about 10 seconds the bottom of the window says what changed, with the button **Undo**. When you tap plus or minus quickly one after the other, you go back in one go to the value of before the first tap. The button only comes when the change really went through. When Home Assistant refuses a change or the connection is gone, the bottom of the screen says "Not changed" with the reason.
- **Typing a number.** Tap the number. The unit stands behind the field. A number that cannot be right is not sent: the field stays open with a red edge and the sentence that says what you can fill in, for example "Enter a number from 0 to 100 kWp.". When it looks like another unit, Pro asks, for example "Do you mean 7.7 kWp (7,700 Wp)?". Pro never converts it by itself. When you close the window right away, Pro first processes what you typed.
- **Switching Steer off** asks first, in the button bar, in Control and rules and per battery. Pro then no longer steers and hands the battery back to its own control.
- **Experiments** have a blue edge and are off by default. They are together in the tile [Experiments](#experiments).
- **The (i)** behind a line explains it.

<p align="center"><img src="screenshots/en/04-expert.webp" width="95%" alt="Settings, a tile with more lines"></p>

**The second line under the name.** Many settings have a quiet second line with what Pro knows for certain. It comes from a sensor, from the integration or from a measurement of Pro itself. When Pro does not know it for certain, nothing is shown: Pro does not guess. Serial numbers and meter numbers are never shown. You can see for example:

- at the smart meter: make and model, how often a new value comes in, and the DSMR version;
- at the solar panels: the peak power, and where that number comes from;
- at the solar forecast: the name of the source, what it expects today and tomorrow, and when it was updated;
- at a battery: make and model, capacity, firmware, the integration that reads it, the phase and the measured reaction time;
- at the car: make and model of the charger, whether the car is charging now and with how much power;
- at the prices: the source, and until when the prices are known;
- at the grid connection: how many phases your meter measures;
- at the notifications: the last notification, with the time;
- at the system: the version, the last back-up and the connected apps.

### Batteries (settings)

<p align="center"><img src="screenshots/en/20-batterijen-tegel.webp" width="40%" alt="Settings, Batteries"></p>

**Visible right away.** Per battery you see how much is usable, what it does now, what Pro lets it do and the cell temperature. Under **All numbers** is one table: what applies now (lowest and highest level, charge and discharge power), the level where Pro stops discharging, the wear of 30 days and the average real charge and discharge power. With Battery Capacity Pro it also shows the cycles, the real capacity and the health. You can set equal batteries together or one by one.

- **Steering on or off.** Pro only steers a battery after you confirm it. When its control is switched off in the integration, the button **Switch on** is here. When Pro does not know a device yet, it makes a proposal here that you can accept or report.
- **Lowest and highest charge.** One bar per battery, with the lowest level, the reserve, the margin and what is free to use. Move the lowest and the highest charge and you see at once what that does. The lowest charge is only the value of the battery itself. What you set is what you see. A reserve and a safety margin come on top of it once. If you have one of them or both, a line below the bar says how much that is now, for example “On top of that, Pro keeps 0.5 kWh reserve and 0.1 kWh safety margin for all batteries together.” With a dynamic reserve it is the reserve of this moment. The level where Pro stops discharging exactly is under All numbers. A Marstek Venus E reports 12 % as its lowest charge from the factory. Pro counts with 11 % as its lowest charge instead of 12 %, also when it reports nothing. A safety margin or reserve comes on top of that. When the battery reports more than 12 %, that counts. If you fill in a value yourself, it stays; for a Venus E that reports 12 % it may also be 11 %, not lower. If the battery stays at 12 % after all, that is fine: Pro counts it as empty until it has been charged again, and another battery takes over. Pro changes nothing in the battery itself.
- **Reserve for all batteries together.** Fixed or dynamic, see below.

**Pausing a battery.** If you do not use a battery for a while, or want to unplug it, pause it at the bottom of its card with **Pause**. Pro then no longer steers it, leaves it out of the plan and sends no messages about it, not even when it cannot be reached. Your settings and figures are kept. The battery then follows its own mode; if you want it switched off completely, switch it off yourself once it says "paused". Unplugging is usually not needed: as long as a battery stays connected it can often keep itself in condition. See the manual of your battery for what applies. With **Resume** it takes part again, without asking for your permission again. When all batteries are paused Pro makes no plan; learning your use goes on.

<p align="center"><img src="screenshots/en/17-reserve.webp" width="60%" alt="Reserve for all batteries together"></p>

**The reserve: fixed or dynamic.** Fixed (the standard) keeps the number you fill in, every day. Dynamic: every evening at the start of the off-peak hours Pro sets the reserve for that night and the next day from the sun expected tomorrow. Enough sun to fill the battery completely: 0.3 times your number. Almost no sun: 1.2 times your number. In between it follows. Never above 80 % of the battery and never below its own lowest level. When your reserve is 0 kWh, Dynamic does nothing. The window Batteries and the report say "Reserve tonight x % (tomorrow y kWh of sun expected)". Without the peak rule Pro does not go under the reserve. With the peak rule (Flanders) peak shaving always goes first and may use the reserve: the reserve is then there for the peak and for nothing else (not for the house, Zero Grid, feeding in or the car).

**More.**

- **Limit charge and discharge power**, per battery.
- **Safety margin**: energy that Pro always leaves in the battery, on top of the lowest charge and the reserve. Set it to 0 if you want to use everything. The number counts for all batteries together. With the peak rule (Flanders) only peak shaving may still use it.
- **Too warm from**, see below.
- **Maintenance charge**: completely empty and then completely full now and then, see [04](04-maintenance.md#maintenance-charge).
- **Include wear**, with the amount per kWh, see [03](03-how-it-works.md#include-wear).
- **Add or take away batteries**: also a device of a model Pro does not know.

**Too warm from.** This also works when alternating is off. You see the line when there are two or more batteries and at least one reports a temperature; it works when Pro steers at least two of them. Choose 30 to 45 °C (standard 35). A battery that gets warmer than that is relieved: the other steered batteries take over its work, also a battery without a sensor. It comes back below the limit minus 5 degrees (standard 30 °C), and there are at least 30 minutes between two changes. Pro never delivers less because of this: when the demand is too large, the batteries keep working together.

**Pro does this itself.** Per battery the model and version, the capacity, the warranty, the standby use and the measured efficiency, plus the power for a battery that does not report it.

<p align="center"><img src="screenshots/en/06-batterij.webp" width="50%" alt="What Pro knows per battery"></p>

<p align="center"><img src="screenshots/en/07-batterijprofielen.webp" width="50%" alt="Model and version per battery"></p>

What is not known shows as "unknown, fill in"; such a line moves to the top of the tile by itself. When Pro cannot read the version of a battery, you choose it at **Model and version** (for example v1, v2 or v3 for a Venus E). There you also say, when needed, whether plus means charging or discharging.

### Contract and prices

<p align="center"><img src="screenshots/en/03-standaard.webp" width="95%" alt="Settings, Contract and prices"></p>

Pro only asks what it cannot know. Everything about contracts is in [08](08-contracts.md).

- **Three questions.** Your supplier (choose from the list or type a name yourself), the kind of contract with three buttons (**Dynamic**, **Variable** or **Fixed**) and the start date. When Pro does not know for certain which kind you have, it asks and fills in nothing.
- **What Pro knows.** Below that is a box with what you pay and get back per kWh now, and what it consists of. When you have a bonus or something changes on 1 January, that is there too. A green tick means that everything is filled in. When something is missing, it says what. When you changed values of your supplier, the box names them.
- **What Pro still asks.** With a fixed or variable contract: single or dual rate, your price and your feed-in price. With a dynamic contract only what the profile does not know, usually the **purchase fee**. Without a profile also what your feed-in is paid on.
- **Is something not right?** Here are only the lines that belong to your country, contract and supplier, with the value of your supplier already filled in. When you changed one, a button at that line puts it back to the value of the supplier. **Apply again** puts back the whole profile.
- **Pro does this itself:** the price source, what the price contains, VAT, energy tax and country.

### Meter and solar

<p align="center"><img src="screenshots/en/05-sensoren.webp" width="80%" alt="Settings, Meter and solar"></p>

**Visible right away:** the smart meter, the solar panels and the solar forecast for today and tomorrow. Every line says what it reports now, where that comes from and whether it is up to date. If a sensor is wrong, choose another one or let Pro search again. The list shows at most ten sensors that fit well; **Search in all sensors** shows the rest. The sensor of now stays until you really choose another one, also in the first start.

- **The DSMR version of your smart meter.** That is the version of the P1 port, for example DSMR 5.0 or DSMR 4.2. Pro shows it when the integration of your meter gives it. That is so with most P1 readers, also those of HomeWizard and Zonneplan. Home Assistant's own DSMR integration only gives it for Belgian meters. When the integration has that sensor switched off, it says "DSMR version: off in the integration" with the button **Switch on**. Pro never switches it on by itself. If you switched the sensor off yourself, or if it does not exist, nothing is shown.
- **The peak power of your solar panels**, in kWp. 1,000 Wp is 1 kWp: 12 panels of 430 Wp are 5.16 kWp. You find it on the quote or invoice of your panels. When the solar forecast already knows it, Pro proposes that number and you confirm it. Otherwise there is a quiet "fill in". You may leave it empty. Outside Germany it is only shown: it changes nothing in what Pro calculates. In Germany Pro does use it, for the feed-in limit and to recognise an impossible solar measurement.

**More:** an own meter and solar sensor, for when EMS drops out (you see them when the EMS is on or when you chose one).

### Control and rules

<p align="center"><img src="screenshots/en/09-regels.webp" width="50%" alt="Settings, Control and rules"></p>

**Visible right away.** Steer or Shadow (also in the button bar), charge from the grid, hold for later, discharge according to the plan, feed in from the battery, Zero Grid, the wanted grid power (standard 0 W; you can only change it while Zero Grid is on) and Away.

**Away**: choose 1 to 21 days. In those days Pro does not learn your ordinary use, those days do not count for the advice, and afterwards the switch goes off by itself. Forgot to switch it on? Under the switch, "Add days that are over" takes a first and last day (at most 35 days back): those days stay out of everything Pro learns and Pro builds the house profile again without them.

**More.** Keeping the hourly history, for the table in the Report. And at the bottom the red button **Back to standard** for Zero Grid: it puts the settings back and erases what Pro learned; Pro then starts learning again. Pro always asks first.

**Pro does this itself.**

- **Price difference to discharge**: how much price difference is needed before charging or discharging on price pays. That is the measured conversion loss of your battery plus a minimum gain of 2 cents per kWh, plus the amount for wear when you let that count. Pro works this out itself; you can only read it. See [03](03-how-it-works.md#the-price-difference-to-discharge).
- **Fine tuning of Zero Grid**: the seven values of the regulation, with what Pro has learned. Pro tunes them itself.

### EV and large consumers

**Visible right away.** Under **Car**:

- **Take the car into account**: on or off.
- **How Pro sees that the car charges**: with the power sensor of your charger, or with an on/off sensor, a switch or a toggle helper (binary_sensor, switch or input_boolean). On must mean that the car is really charging; if a switch always stays on, the battery does not discharge and the power sensor is the better choice. Pro only reads the switch and never operates it. Choosing Power keeps your on/off sensor: On/off brings it back. Below it you see how Pro sees it now. With the charger sensor Pro also takes the use of the car out of the house use.
- **While the car charges**: **Do not discharge** (standard) or **House from the battery**. With the second choice the car charges from the grid and the battery only delivers what the house uses without the car.

Under **Heat pump**: the **heat pump sensor**. Choose the power sensor of your heat pump and you see what it uses, also separately in the window Meters. It counts in the house use. Pro does not control anything with it (yet).

**More:** when it counts as charging (from and below how many watts, and for how long; only when Pro looks at the power), and an own charger sensor, for when EMS drops out.

### Notifications

<p align="center"><img src="screenshots/en/19-meldingen.webp" width="80%" alt="Settings, Notifications"></p>

**Visible right away:** the phones that get a message, with a test message, and the daily update with its time. **More:** a switch per type of notification.

Pro tells a problem once, after a waiting time, and tells you again when it is over. After a restart of Home Assistant Pro stays quiet for a quarter of an hour, because everything is still starting up. If something else starts to steer your battery, you do hear that at once. Four types you may want to know:

- **Steering stopped**: something else changed a battery, and Pro stops steering, so that two controllers do not steer at the same time. The message says what changed. When it then stays quiet for 10 minutes, Pro asks whether it may steer again, with the buttons **Yes, take over** and **No, leave it**. The overview shows the same question.
- **Pro steers no battery**: Steer is on but for 10 minutes no battery is steered. The message names the reason per battery, see [Troubleshooting](05-troubleshooting.md#pro-does-not-steer-any-battery). If the control of one of your batteries drops out, Pro tells you that too. Not if you switched off that battery yourself.
- **Battery does not follow Pro**: for 5 minutes a steered battery does something other than Pro asks, or stands still while it can work. Pro first tries three times. If a battery is full, empty or too cold, you do not get this message. Check whether a CT, the app of the maker or another controller is switched on.
- **Saving under Zero Grid**: the past two days together were more than 0.10 euro dearer than Zero Grid. The value of the charge you stored is counted, so a day on which Pro kept charge in the battery does not look dearer. A day with a maintenance charge does not count, because that costs a little extra on purpose.

### Grid connection

<p align="center"><img src="screenshots/en/08-aansluiting.webp" width="50%" alt="Settings, Grid connection"></p>

- **Main fuse** (per phase): choose a value or fill in 6 to 250 A yourself. As long as you choose nothing, Pro counts with 25 A. A higher value only counts after you confirm that you are responsible for a safe installation; a lower one counts at once.
- **Flanders: capacity tariff and peak shaving**: two switches together, with the highest peak of this month and the limit now. You see them in Belgium; elsewhere the search field finds them.
- **More**: which **phase** each battery is on: 1, 2, 3 or **Don't know** (see [03](03-how-it-works.md#phase-guard)). For Flanders also the tariff per kW, your own import limit and a sensor for the monthly peak.
- **Pro does this itself**: the **number of phases**. Don't know (Pro looks at the meter itself), 1 or 3. The **phase guard** is here too: what Pro uses and whether it is holding back now.

### System

**Visible right away:** Connect to EMS (also in the button bar, see [07](07-ems.md)) and making or restoring a back-up (see [04](04-maintenance.md#back-up)).

**More:** run the first start again, and tuning back to standard. When you run the first start again, Pro searches for what it can find itself and only asks the rest; what you set stays until you change it yourself.

**The colours.** With a dark theme in Home Assistant, Pro is dark blue: its cards, windows, charts and the report, and the background of its own dashboard. Your theme itself does not change, and other dashboards keep their own background. Do you prefer the colours of your theme? Switch on **Follow the colours of Home Assistant**, under More. With a light theme it makes no difference.

### Experiments

<p align="center"><img src="screenshots/en/18-experimenten.webp" width="50%" alt="Settings, Experiments"></p>

New features to try. They work, but can still change. If you do not like one, just switch it off again. The tile says how many are on. Every experiment has its own block with a blue edge, with everything that belongs to it, and is off by default.

**Car from home battery.** The car charges from the home battery at night if the sun fills it up again the next day. The switch is off by default and also decides whether the button is in the menu. Here you also set the night window (from and until, standard 23:00 to 07:00; separate from your off-peak hours). When Pro is on Steer, Pro really lets the home battery discharge for the house and the car in that night window. The window shows how many kWh are free for the car, in which hours, the highest power and what happens in each quarter hour. When the experiment is off or Pro is in Shadow, Pro only calculates. If you have no car (no charger and no EV-Control Pro), the button is not there, Pro calculates nothing for it and shares nothing. When a charger or EV-Control Pro comes later, everything returns by itself. See [07](07-ems.md#experiment-car-from-the-home-battery).

<p align="center"><img src="screenshots/en/21-auto-uit-thuisbatterij.webp" width="95%" alt="Car from home battery (experiment)"></p>

**Alternate batteries.** This is an experiment, so it is off by default. As few batteries as possible work at the same time; this switch only decides which battery goes first. With **Per half hour** Pro looks at the charge every half hour: when discharging, the fullest goes first; when charging, the emptiest. Choose this if you have many small batteries that do not run empty equally fast. With **Per day** and **Per week** they take turns. When discharging, the turns go only between batteries of the same power; the lowest power goes first.

Something cannot work in your home yet? Then one line says what it needs: Car from home battery works when Pro knows when the car charges (with a charger sensor or with EV-Control Pro), Alternate batteries with two or more batteries.

### Check my installation

This line is above the tiles. Tap it and you see per part green, orange or red with a short explanation and where to fix it: P1 meter, price source and contract, solar forecast, per battery reading and steering, phase (with three phase sensors), messages and the EMS connection. Below that are all sources, with where every measurement comes from and whether it is up to date. It only looks; the button **Switch on** is for entities that are off.

## Peak (Flanders)

**You see:** the quarter-hour power, the monthly peak and the limit Pro tries to stay under. The button is only there when Flanders is on.

**You do:** open Settings, choose the **Grid connection** tile and switch the capacity tariff on. Open **More** there for your own limit and the tariff per kW.

## Capacity

<p align="center"><img src="screenshots/en/13-capaciteit.webp" width="60%" alt="Capacity"></p>

A day counts when at least 80 % of its quarters are there. On screen you look back at most 3 years; about 5 years are kept and exported.

**You see:** how much storage was available and how much was needed, and per period how well your battery fits. Below the chart are the numbers of the newest period. A tile shows what was needed, what your battery could deliver and what it earned; if another size had earned more, that amount follows. The lines below also say on how many days less was available than needed, and on how many days the best plan used less than 85 % of the battery. The best plan is the day calculated again afterwards, with the real use, the real sun and the real prices. Both can be true on the same day: a lot was needed, but using the whole battery was not possible or did not pay.

**You do:** use it to help decide whether more or less storage makes sense. The figures get better the more days Pro knows.

Next: [03 · How it works](03-how-it-works.md)
