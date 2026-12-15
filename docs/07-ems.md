# 07 · Working with other SatScan apps via the EMS

*[Back to the README](../README.md) · Nederlands: [07-ems.nl.md](07-ems.nl.md) · Deutsch: [07-ems.de.md](07-ems.de.md)*

## Working with other apps: the EMS switch

You find it in Settings, **Connect to the EMS**. It is off by default. When Pro finds an app it can work with, it asks whether it may connect.

The same switch, **Connect to EMS**, is in the button row at the top, beside Shadow / Steer.

## EMS off

Pro stands on its own. It uses its own measurements and settings and the sensors you choose yourself. It reads nothing from other apps and creates no extra sensors for sharing. It only looks whether another app is there, so that it can ask whether it may connect.

## EMS on

Pro reloads itself and then works like this:

**Pro shares** (as sensors starting with `sensor.batterijplan_pro_ems_`): the plan, the benefit of today and in total, the room left in the batteries, what storing is worth now and the current price.

**Pro reads:**

- from **Marstek Capacity Monitor**: the measured capacity per battery (the plan calculates with it) and the number of cycles (for wear and warranty);
- from **EV-Control Pro**: whether the car is charging. An on/off sensor of the car that you chose yourself goes first.

**Contract with EV-Control Pro:** when the EMS switch is on in both apps, you enter the contract in one place, in Pro. EV-Control Pro takes it over. When you change the contract in EV-Control Pro, the change goes to Pro; Pro's report then names EV-Control Pro under Actions.

When a shared value is missing or out of date, Pro uses its own value.

## Marstek Capacity Monitor and your batteries

For every battery Pro looks for the matching battery of Marstek Capacity Monitor: by a sensor or device they share, else by the same name (mt1 for the first). Check in the (i) of the line EMS coupling that the values belong to the right battery. For Include wear Pro also reads the age of the battery from that app: fill in the purchase date there.

## The line EMS coupling

The status card has the line **EMS coupling**:

- **Grey:** the coupling is off.
- **Green:** the coupling is on, the shared data is fine and there is at least one other SatScan app (EV-Control Pro or Marstek Capacity Monitor).
- **Orange:** the coupling is on, but a shared datum is blocked or missing, a value gives an error, or no other SatScan app is found.
- **Red:** the coupling is on, but nothing is shared due to errors.

Tap the (i) for the details.
