# 07 · Working with other SatScan apps via the EMS

*[Back to the README](../README.md) · Nederlands: [07-ems.nl.md](07-ems.nl.md) · Deutsch: [07-ems.de.md](07-ems.de.md)*

## Working with other apps: the EMS switch

You find it in Settings, System, **Connect to the EMS**. It is off by default. When Pro finds an app it can work with, it asks whether it may connect.

The same switch, **Connect to EMS**, is in the button row at the top, beside Shadow / Steer.

## EMS off

Pro stands on its own. It uses its own measurements and settings and the sensors you choose yourself. It reads nothing from other apps and creates no extra sensors for sharing. It only looks whether another app is there, so that it can ask whether it may connect.

## EMS on

Pro reloads itself and then works like this:

**Pro shares** (as sensors starting with `sensor.batterijplan_pro_ems_`): the plan, the benefit of today and in total, the room left in the batteries, what storing is worth now, the current price, your energy contract and, as an experiment, how much the car may take from the home battery at night (see below).

Per battery Pro also shares its profile (what it is, which entities it uses, what can be measured, capacity, warranty, whether Pro steers it and how) and its cell temperature (the highest cell, or the battery temperature when the cells are not given).

**Your energy contract** (`sensor.batterijplan_pro_ems_prijs_contract`) is only for reading: the kind of contract, the supplier, VAT, energy tax, mark-up, the fixed price or the day and night price, the off-peak hours and the feed-in. With a dynamic contract also the factor on the market price and the time-dependent network tariff. For the feed-in the rules are listed per period, so on 31 December also those of 1 January. Of an own price sensor Pro only shares whether you chose one and whether Pro uses it now, never which one. Amounts are in cents per kWh; for every field it says whether it is including or excluding VAT. What you did not fill in is empty. When your contract is not complete, the health sensor that belongs to it says what is missing. The name of your supplier is in this sensor, but not in the report.

**Pro reads:**

- from **Battery Capacity Pro**: the measured capacity per battery (the plan calculates with it) and the number of cycles (for wear and warranty), read through the device of the battery;
- from **EV-Control Pro**: whether the car is charging, and for the experiment its charge plan with the source of each quarter (grid or home battery). An on/off sensor or switch of the car that you chose yourself goes first.

**Contract with EV-Control Pro:** when the EMS switch is on in both apps, you enter the contract in one place, in Pro. EV-Control Pro takes it over. When you change the contract in EV-Control Pro, the change goes to Pro; Pro's report then names EV-Control Pro under Actions.

When a shared value is missing or out of date, Pro uses its own value.

## Experiment: car from the home battery

When the experiment **Car from home battery** is on (Settings, Experiments) and Pro is on **Steer**, Pro really lets the home battery discharge for the car at night. Pro works out how much the car may take in the night window (you set from and until in the same place, standard 23:00 to 07:00; separate from your off-peak hours; the same for every contract, weekends do not count; when from and until are equal there is no night and Pro releases nothing): the house first, then the car, then selling, and only what the sun brings back the next day and what earns more than it costs. EV-Control Pro plans the car in those quarters and tells Pro in its charge plan. In such a quarter the battery discharges for the house and the car, also when "While the car charges" is set to "Do not discharge", up to the released power and the released kWh. The house always goes first, within the phase guard and the other limits, and Pro never feeds in for the car. It stops when the released kWh are used up or at the lower limit of the battery.

When the experiment is off or Pro is in Shadow, Pro only calculates and shares the number; the window and the report say which of the two it is. Without a current, healthy charge plan (not older than 30 minutes) or release, or outside those hours, Pro behaves as before. The Actions in the report show one line per quarter with the kWh the car took. Without a car (no charger and no EV-Control Pro) Pro does not calculate this value and does not share it; when a charger or EV-Control Pro appears, it is there again by itself.

## Battery Capacity Pro and your batteries

For every battery Pro looks for the matching battery of Battery Capacity Pro: by a sensor or device they share, else by the same name (mt1 for the first). Check in the (i) of the line EMS coupling that the values belong to the right battery. For Include wear (Settings, Batteries, More) Pro also reads the age of the battery from that app: fill in the purchase date there.

## The line EMS coupling

The status card has the line **EMS coupling**:

- **Grey:** the coupling is off.
- **Green:** the coupling is on, the shared data is fine and there is at least one other SatScan app (EV-Control Pro or Battery Capacity Pro).
- **Orange:** the coupling is on, but a shared datum is blocked or missing, a value gives an error, or no other SatScan app is found.
- **Red:** the coupling is on, but nothing is shared due to errors.

Tap the (i) for the details.
