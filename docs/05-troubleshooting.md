# 05 · Troubleshooting

*[Back to the README](../README.md) · Nederlands: [05-troubleshooting.nl.md](05-troubleshooting.nl.md) · Deutsch: [05-troubleshooting.de.md](05-troubleshooting.de.md)*

## Steer is on but the battery does nothing

- You have not confirmed with the battery yet: **Pro may steer this battery**.
- Something else is steering the battery. Pro only starts after 10 minutes without a command from something else (after a take-over while steering: 30 minutes).
- The plan has nothing to do at this moment. The briefing says why.

## Do I have to remove my other control?

No. Switch it off so it writes nothing to the battery any more, wait 10 minutes and start in **Shadow**.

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

Your browser or app has not loaded Pro’s cards yet. That happens when the page was already open while you added or updated Pro. Restart Home Assistant if you have not done so, reload the page (F5), or close the app completely and open it again. From 1.0.2 the dashboard always opens: the top says what Pro still misses, also without the cards.

## Pro does not find my battery, grid meter or solar panels

Pro looks for the batteries when it starts. Restart Home Assistant first.

- **Grid meter and solar:** Settings, Standard, Sensors. Pro shows a list there with the most likely sensors on top. Is yours not in it? Type part of the name and Pro searches all your sensors.
- **Battery:** Pro recognises a Marstek automatically along three routes: over Modbus TCP/IP (from V3, without extra hardware), through an ESP32 board (ESPHome, RS485) or through MQTT, also if you renamed the sensors. With Modbus TCP/IP the control entities in the integration must be on; Pro names the ones that are still off. When nothing else is found, Pro takes any battery that reports a charge level and a battery power, read only. With another connection you add it yourself under Settings, Standard, Battery profiles, **Add a device of an unknown model**.
- **Report:** then report it via Report, Report something, **New device**. Your report ends up on GitHub, with your connection and the names of your sensors. That way it works by itself in a next version.

## My daily result is negative on a day Pro charged a lot

That can happen. On a day Pro mainly charges for later, the extra charge in the battery counts, but at the lowest purchase price of the plan. Charging costs more and some energy is lost while charging. The benefit comes on the day that charge covers the expensive quarters.

Version 1.0.0 also had a calculation error: Pro started each day again from the real charge of the battery. A difference between the end of one day and the start of the next was therefore not counted anywhere. This is fixed in 1.0.1: the calculation runs on from day to day, and after the update all days are recalculated once.

## Questions and answers

### Do I need a smart charger or an inverter with Modbus?

No. For the car, a kWh meter on the charger is enough. Choose it in Settings, Standard, Sensors as the charger sensor. Pro then sees by itself that the car is charging once the power goes above the threshold. Pro does not need to know whether the car is plugged in. Pro does not control the charger, but makes sure your home battery does not drain into the car (Expert, **Car charges**). For solar, a kWh meter behind the inverter is enough.

### Does Pro work on its own, or do I need another control?

Pro works fully on its own. It has its own planner and its own control. No other control is needed, and none may steer at the same time (see *Do I have to remove my other control?*).

### Do I have to switch on RS485 control on a Marstek myself?

No. In **Shadow**, Pro writes nothing to your battery. When you set Pro to **Steer**, Pro switches on RS485 control by itself. Before its first command, Pro remembers how your battery was set. When you stop steering, Pro puts that back. After that you use the manufacturer's app as before.

### How do I charge the battery by hand for once?

Set Pro to **Shadow**. Pro then stops steering and puts the battery back as it was. Then charge with your battery's own controls in Home Assistant, or with the manufacturer's app. When the battery is full enough, set Pro back to **Steer**. Do not leave Pro on Steer while you charge yourself: the two will work against each other.

### Can Pro learn before my battery is there?

Not yet. Pro calculates your use from the grid meter, solar and the battery. Without a battery Pro learns nothing yet, and the screen says *No battery found*. As soon as your battery is in Home Assistant, Pro finds it by itself and starts learning.

## Reporting

Still stuck? [Report it](https://github.com/satscan1/batterijplan-pro/issues), or use the button **Report** in Pro. The report holds sensor names: read it before you share it.

Questions or want to talk? Join the [SatScan Discord](https://discord.gg/eASY4eu7rF).

Next: [06 · Contracts](06-contracts.md)
