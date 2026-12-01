# 05 · Troubleshooting

*[Back to the README](../README.md) · Nederlands: [05-troubleshooting.nl.md](05-troubleshooting.nl.md) · Deutsch: [05-troubleshooting.de.md](05-troubleshooting.de.md)*

## Why does the battery not discharge?

That is often on purpose. The most common reasons:

- Pro is in **Shadow**: it controls nothing.
- The plan **holds the charge** for a more expensive moment.
- The **price difference is too small**: part is lost in charging and discharging, and on top of that at least 2 cents per kWh has to remain.
- There is a **solar surplus**: Pro plans no discharging then.
- The **car is charging**: the battery does not discharge into the car.
- The battery is at its **lowest level**, or what is left is your **minimum reserve**.
- The rule **Discharge** or **Feed in** is off. On a new installation feeding in is off.
- Feeding in would cost money (negative feed-in price).
- A measurement is missing: without a grid measurement or state of charge Pro does nothing with the battery.

The briefing on the main screen and the report show what Pro does.

## Why does Pro not charge from the grid?

Charging from the grid only pays when storing and using later is cheaper than buying at that later moment. It matters mainly with a dynamic contract. Also check that the rule **Charge** is on.

## I see a red message

- **Steer** in red: not an error. Pro controls the batteries.
- **"Without a grid measurement the batteries stay on standby"**: the sensor of your grid meter gives no value. Repair that sensor or choose another one in Settings, Sensors.
- A source marked **missing**: search again or choose another sensor.
- **EMS coupling** in red: the coupling is on, but nothing is shared because of errors. Check the other app or switch the coupling off.
- A red Home Assistant card saying an element does not exist, right after installing or updating: restart Home Assistant and refresh the browser (on a phone: close the app and open it again).

Orange **Steering blocked** means something else is steering the battery or Pro is still starting. Switch the other control off. When Pro stepped out while steering, it starts again by itself after 30 quiet minutes, at most once a day; after that you set the switch to Steer yourself.

## A battery is not on the screen

Pro looks for the batteries when it starts, up to nine. Restart Home Assistant. If it is still missing, look under Settings, Standard, Battery profiles.

## Reporting

Still stuck? [Report it](https://github.com/satscan1/batterijplan-pro/issues), or use the button **Report** in Pro. The report holds sensor names: read it before you share it.

Next: [06 · Contracts](06-contracts.md)
