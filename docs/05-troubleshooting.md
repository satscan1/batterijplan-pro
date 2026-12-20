# 05 · Troubleshooting

*[Back to the README](../README.md) · Nederlands: [05-troubleshooting.nl.md](05-troubleshooting.nl.md) · Deutsch: [05-troubleshooting.de.md](05-troubleshooting.de.md)*

## Steer is on but the battery does nothing

- You have not confirmed with the battery yet: **Pro may steer this battery**.
- Something else is steering the battery. Pro only starts after 10 minutes without a command from something else (after a take-over while steering: 30 minutes).
- The plan has nothing to do at this moment. The briefing says why.

## Do I have to remove my other control?

No. Switch it off so it writes nothing to the battery any more, wait 10 minutes and start in **Shadow**.

## What do I do with the Marstek app when Pro steers?

Do not set the Marstek app to manual: that setting overrules everything, Pro included, and the battery then does nothing any more.

You do not have to change anything else in the app. When you set Pro to **Steer**, Pro takes over the battery and no mode is ticked in the app any more: that is normal. When you switch Steer off again, Pro puts your old setting back.

## There is no plan

Without prices Pro makes no plan for a dynamic contract. The briefing and the report say why and what you can do. Check the price sensor under Settings, Sensors.

## The solar sensor gives no value at night

No problem: between sunset and sunrise that counts as 0 W, without a message.

## Message that the solar measurement is not right

If you feed in more than the sun and the batteries together can explain, an inverter is probably missing from the measurement. After 10 minutes Pro stops learning the house use, after 30 minutes you get a message. Check the solar sensor.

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

## I see ‘Configuration error’ instead of the cards

Since 1.0.9 the cards start by themselves after a restart or an update; only if the message stays, do the following. Your browser or app has not loaded Pro’s cards yet. That happens when the page was already open while you added or updated Pro. Restart Home Assistant if you have not done so, reload the page (F5), or close the app completely and open it again. From 1.0.2 the dashboard always opens: the top says what Pro still misses, also without the cards.

## How does Pro find my batteries?

Pro looks inside Home Assistant itself. It goes through the devices and entities that your integrations have already made, and it recognises a battery by the integration it comes from. For every integration it knows, Pro knows which entity is the charge level, which is the power and which one steers the battery. Brand and model come from the device registry of Home Assistant.

At the first start you see the batteries Pro found and you confirm them. Is yours not in the list? Then add it yourself: Pro looks at the entities of that device and makes a proposal, and you confirm it. With **New device** (Report, Report something) the device becomes part of the standard list in a next version.

## Pro does not find my battery, grid meter or solar panels

Pro looks for the batteries when it starts. Restart Home Assistant first.

- **Grid meter and solar:** Settings, Standard, Sensors. Pro shows a list there with the most likely sensors on top. Is yours not in it? Type part of the name and Pro searches all your sensors. The first start has a search field under every list too: it searches all power sensors (W/kW), also one without a word like solar in its name, with no limit on the number.
- **Battery:** Pro recognises a Marstek automatically along three routes: over Modbus TCP/IP (from V3, without extra hardware), through an ESP32 board (ESPHome, RS485) or through MQTT, also if you renamed the sensors. With Modbus TCP/IP the control entities in the integration must be on; Pro names the ones that are still off. When nothing else is found, Pro takes any battery that reports a charge level and a battery power, read only. With another connection you add it yourself under Settings, Standard, Battery profiles, **Add a device of an unknown model**.
- **Report:** then report it via Report, Report something, **New device**. Your report ends up on GitHub with all entities of the device, anonymous: no names and no ids. That way it works by itself in a next version.

## The message “Battery does not follow Pro”

Pro sends it when a battery that Pro steers charges or discharges more than 150 W differently from what Pro asks, also when Pro asks it to rest, and this lasts 5 minutes. A battery that delivers less than asked in the right direction does not count (it is full, empty or at a limit). Usually something else is steering the battery: a CT of the battery itself, the app of the maker (do not set it to manual) or another regulation. Switch that off, and Pro tells you when the battery follows again. The report shows the moment under Actions. You can switch this message off under Settings, Basic, Notifications.

## My daily result is negative on a day Pro charged a lot

That can happen. On a day Pro mainly charges for later, the extra charge in the battery counts, but at the lowest purchase price of the plan. Charging costs more and some energy is lost while charging. The benefit comes on the day that charge covers the expensive quarters.

The message “Saving under Zero Grid” counts the value of the charge you stored: a day on which Pro kept charge in the battery does not look dearer than Zero Grid. It is sent when the past two days together are more than 0.25 euro dearer.

Version 1.0.0 also had a calculation error: Pro started each day again from the real charge of the battery. A difference between the end of one day and the start of the next was therefore not counted anywhere. This is fixed in 1.0.1: the calculation runs on from day to day, and after the update all days are recalculated once.

## Reporting

Still stuck? [Report it](https://github.com/satscan1/batterijplan-pro/issues), or use the button **Report** in Pro. The report holds sensor names: read it before you share it.

Questions or want to talk? Join the [SatScan Discord](https://discord.gg/eASY4eu7rF).

Next: [06 · Contracts](06-contracts.md)
