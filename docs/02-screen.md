# 02 · The screen

*[Back to the README](../README.md) · Nederlands: [02-screen.nl.md](02-screen.nl.md) · Deutsch: [02-screen.de.md](02-screen.de.md)*

The amounts and values in the pictures are sample figures.

## Main screen

<p align="center"><img src="screenshots/en/01-overzicht-uitleg.webp" width="95%" alt="Main screen with the numbers 1 to 12"></p>

1. **Steer**: the switch between Shadow and Steer. In Shadow Pro calculates along and controls nothing. Orange with "waiting for batteries" means Steer is on but a battery gives no values for a moment. Pro waits for that battery and keeps steering any others.
2. **Connect to EMS**: the coupling with other SatScan apps, on or off. The dot shows its state; tap it for an explanation.
3. **Buttons**: Meters, Batteries, Earnings, Report, Advice, Settings and Capacity. Each opens a window. On the right is the trial button Car from home battery (with a blue edge).
4. **Status card**: does Pro get more out of the battery than Zero Grid? With what it is learning, what it does the next quarter, whether the car is charging and whether you are away. The (i) behind a line explains it.
5. **Briefing and plan**: what is in the battery, what Pro does this quarter, what that brings compared with Zero Grid and why.
6. **Rules**: charge from the grid, hold, discharge, feed in, the car and Away.
7. **Where Pro steers**: the blocks in which the plan does something else than Zero Grid, with a colour per action and the price.
8. **Price now**: what you pay per kWh now, the energy price with the tax and mark-up of your contract. Fixed costs, such as grid fees and the fixed monthly amount, are not counted; you pay those anyway. Below it the electricity cost until the end of the plan window.
9. **Still to save** compared with Zero Grid, until the end of the window.
10. **In the battery now**: the charge, the charge level and what the plan expected for this moment.
11. **Chart**: left of the Now line the past 24 hours (measured charge solid, expected charge dotted, the measured sun in orange, the expected sun in purple), right of it the plan. Point or tap for details.
12. **Bar per quarter**: what Pro does in that quarter.

The colours of the actions: blue = charge from the grid, purple = charging with solar, green = discharge, orange = hold for later, pink = feed in, grey = no charge and no discharge.

## The status card

<p align="center"><img src="screenshots/en/15-kaart.webp" width="48%" alt="The status card"></p>

## Meters

<p align="center"><img src="screenshots/en/14-meters.webp" width="95%" alt="Meters"></p>

**You see:** the live power of house, car, solar and grid, how long the battery can go on, the energy flow and the last 5 or 30 minutes. In Shadow it also says what Pro would do.

**You do:** check that the values match your house. If a measurement is wrong, choose the right sensor in Settings, Sensors. Plus at the grid is import, minus is feed-in.

## Batteries

<p align="center"><img src="screenshots/en/16-batterijen.webp" width="95%" alt="Batteries"></p>

**You see:** per battery the charge level, the power now (plus is charging, minus is discharging), the maximum charge and discharge power and whether Pro steers the battery or only watches. Under each battery is a thin strip with what the battery did: charging, discharging, rest or stop. The cell temperature of each battery is shown too (or "no sensor" when the battery has none), with "relieved: too warm" when Pro lets the other batteries take over its work (see [03](03-how-it-works.md#several-batteries)). When the minimum reserve is on Dynamic, the reserve of tonight is shown at the top.

**You do:** check that every battery gives the values you expect. If one is off, look under Settings, Battery.

## Earnings

<p align="center"><img src="screenshots/en/11-opbrengst.webp" width="95%" alt="Earnings"></p>

**You see:** per day, week, month, quarter or year what Pro brought on top of Zero Grid. ▲ is more than the period before, ▼ less.

**You do:** compare periods, or save the days as a spreadsheet (CSV). There is nothing to set.

## Report

<p align="center"><img src="screenshots/en/10-rapport.webp" width="70%" alt="Report"></p>

**You see:** the button to open the report, the button to report something and a button to the SatScan Discord. The report starts with a status: "Everything works", or one line per problem with a link to that part. The buttons at the top turn orange (have a look) or red (a fault) with a short reason when you point at them; no colour means in order. Below that every part has one plain sentence. The technical parts (the log of the regulation, what Pro reads, the actions) are folded under "For support". The report also shows whether Pro does its core job, the plan and the batteries.

**You do:** open the report when something is wrong. It holds sensor names: read it before you share it.

## Advice

<p align="center"><img src="screenshots/en/12-advies.webp" width="60%" alt="Advice"></p>

**You see:** what Pro learned about your use, how it chose its plan and how your house uses power over the day.

**You do:** only read. Pro adjusts its own choices.

## Settings

The settings are in three tabs with tiles. Tap a tile and change the value; Pro applies it at once.

### Basic

<p align="center"><img src="screenshots/en/02-basis.webp" width="95%" alt="Settings, Basic"></p>

Contract, charger or car, batteries, connect to EMS and notifications.

- **Contract**: fixed or dynamic, with your prices. With a dynamic contract you can fill in a **factor on the market price**, separately for import and feed-in (standard 1 = no factor). See [06](06-contracts.md).
- **Charger / car**: under Expert, **Car charges**, you choose what the battery does while the car charges: **Do not discharge** (standard) or **House from the battery**. With the second choice the car charges from the grid and the battery only delivers what the house uses without the car.
- **Notifications**: the phones that get a message, one switch per kind of message and a daily update. Pro tells a problem once, after a waiting time, and tells you again when it is over. Two kinds you may want to know: **Battery does not follow Pro** (a steered battery charges or discharges more than 150 W differently from what Pro asks, also at rest, for 5 minutes; a battery that delivers less than asked in the right direction does not count; check whether a CT, the app of the maker or another regulation is switched on) and **Saving under Zero Grid** (the past two days together were more than 0.25 euro dearer than Zero Grid; the value of the charge you stored is counted, so a day on which Pro kept charge in the battery does not look dearer).

<p align="center"><img src="screenshots/en/19-meldingen.webp" width="80%" alt="Settings, Notifications"></p>

### Standard

<p align="center"><img src="screenshots/en/03-standaard.webp" width="95%" alt="Settings, Standard"></p>

Sources, sensors, battery profiles, battery, grid connection, rules and back-up.

#### Sensors

<p align="center"><img src="screenshots/en/05-sensoren.webp" width="80%" alt="Sensors"></p>

On a wide screen the sensors are in two columns, on a phone below each other. A heat pump is not set up separately: it is part of the house use.

#### Battery

<p align="center"><img src="screenshots/en/06-batterij.webp" width="50%" alt="Batteries"></p>

Per battery you see the usable capacity, what Pro has it do now and the wear. Here you also choose whether Pro may steer it and on which **phase** it is: 1, 2, 3 or **Don't know** (see [03](03-how-it-works.md#phase-guard)).

<p align="center"><img src="screenshots/en/20-batterijen-tegel.webp" width="40%" alt="Settings, Batteries: the list per battery"></p>

#### Battery profiles

<p align="center"><img src="screenshots/en/07-batterijprofielen.webp" width="50%" alt="Battery profiles"></p>

Per battery the brand and what Pro knows about the model. What is not known shows as "unknown, fill in". When Pro cannot read the version of a battery, you choose it here (for example v1, v2 or v3 for a Venus E).

#### Grid connection

<p align="center"><img src="screenshots/en/08-aansluiting.webp" width="50%" alt="Grid connection"></p>

- **Number of phases**: Don't know (Pro looks at the meter itself), 1 or 3.
- **Main fuse per phase**: choose a value or fill in 6 to 250 A yourself. As long as you choose nothing, Pro counts with 25 A. A higher value only counts after you confirm that you are responsible for a safe installation; a lower one counts at once.
- **Phase guard**: the line shows what Pro uses and whether it is holding back now.

#### Rules

<p align="center"><img src="screenshots/en/09-regels.webp" width="50%" alt="Rules"></p>

Charge from the grid, hold charge for later, discharge, feed in and (in Flanders) peak shaving. **Away**: choose 1 to 21 days. In those days Pro does not learn your ordinary use, those days do not count for the advice and the price difference, and afterwards the switch goes off by itself. Forgot to switch it on? Under the switch, "Add days that are over" takes a first and last day (at most 35 days back): those days stay out of everything Pro learns and Pro builds the house profile again without them.

### Expert

<p align="center"><img src="screenshots/en/04-expert.webp" width="95%" alt="Settings, Expert"></p>

For advanced users: battery and plan, alternate batteries, minimum reserve, car charges, Zero Grid and experiments. Change these only when you know why.

<p align="center"><img src="screenshots/en/17-reserve.webp" width="60%" alt="Minimum reserve"></p>

**Minimum reserve: fixed or dynamic.** Fixed (the standard) keeps the number you fill in, every day. Dynamic: every evening at the start of the off-peak hours Pro sets the reserve for that night and the next day from the sun expected tomorrow. Enough sun to fill the battery completely: 0.3 times your number. Almost no sun: 1.2 times your number. In between it follows. Never above 100 % and never below the lowest level of the battery itself. Window Batteries and the report say "Reserve tonight x % (tomorrow y kWh of sun expected)". Without the peak rule Pro does not go under the reserve. With the peak rule (Flanders) peak shaving always goes first and may use the reserve: the reserve is then there for the peak and for nothing else (not for the house, Zero Grid, feeding in or the car).

<p align="center"><img src="screenshots/en/18-afwisselen.webp" width="50%" alt="Alternate batteries"></p>

**Alternate batteries.** As few batteries as possible work at the same time; this tile only decides which battery goes first: per day or per week. With at least two batteries that Pro steers, one of them with a temperature sensor, the tile also shows **Too warm from** (30 to 45 °C, standard 35). A battery that gets warmer than that is relieved: the other steered batteries take over its work, also a battery without a sensor. It comes back below the limit minus 5 degrees (standard 30 °C), and there are at least 30 minutes between two changes. Pro never delivers less because of this: when the demand is too large, the batteries keep working together.

**Experiment: Car from home battery.** This is an experiment. Its switch is in Settings, Experiments and also decides whether the button is in the menu. When Pro is on Steer, Pro really lets the home battery discharge for the house and the car during the off-peak hours of the night. The window shows how many kWh are free for the car, in which hours, the highest power and what happens in each quarter hour. When the experiment is off or Pro is in Shadow, Pro only calculates. See [07](07-ems.md#experiment-car-from-the-home-battery).

<p align="center"><img src="screenshots/en/21-auto-uit-thuisbatterij.webp" width="95%" alt="Car from home battery (experiment)"></p>

## Peak (Flanders)

**You see:** the quarter-hour power, the monthly peak and the limit Pro tries to stay under. The button is only there when Flanders is on.

**You do:** set the capacity tariff and your own limit in Settings.

## Capacity

<p align="center"><img src="screenshots/en/13-capaciteit.webp" width="60%" alt="Capacity"></p>

A day counts when at least 80 % of its quarters are there. On screen you look back at most 3 years; about 5 years are kept and exported.

**You see:** how much storage was available and how much was needed, and per period how well your battery fits.

**You do:** use it to help decide whether more or less storage makes sense. The figures get better the more days Pro knows.

Next: [03 · How it works](03-how-it-works.md)
