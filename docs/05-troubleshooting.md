# 05 · Troubleshooting

*[Back to the README](../README.md) · Nederlands: [05-troubleshooting.nl.md](05-troubleshooting.nl.md) · Deutsch: [05-troubleshooting.de.md](05-troubleshooting.de.md)*

## Steer is on but the battery does nothing

- Pro found the battery itself and you have not pressed **Yes** at “May Pro steer it?” yet (Settings, Batteries).
- Something else is steering the battery. Pro only starts after 10 minutes without a command from something else (after a take-over while steering: 30 minutes).
- The plan has nothing to do at this moment. The briefing says why.

## Pro does not steer any battery

When Steer is on but Pro steers no battery, the switch in the button row turns orange and says “no battery steered” (or “steers 1 of 2” when only part of them is steered). Tap that text and Settings opens at the tile Batteries. The Report shows the same at the top of the summary, with the reason per battery, and after 10 minutes Pro sends a message to your phone (own switch under Settings, Notifications, More). The reasons:

- **The control entities are switched off in the integration.** For a Marstek Venus over Modbus the integration switches four control entities off by default: RS485 Control Mode, Force Mode, Set Charge Power and Set Discharge Power. Switch them on: Settings, Devices & services, Entities, pick the entity, and turn on **Enabled**. Do this for all four, then reload Pro (Settings, Devices & services, Batterijplan Pro, three dots, Reload).
- **The control entities are missing.** Pro does not find all the entities it needs to steer this battery. Check the integration of the battery.
- **You have not confirmed yet that Pro may steer it.** A battery Pro found itself stays on Shadow until you confirm it for this battery (Settings, Batteries).
- **The steer switch of this battery is off.** Each battery has its own switch; switch it on under Settings, Batteries.
- **Read only, or steered by your supplier.** Pro can only read this battery, or your supplier steers it; Pro does not steer it.

## Pro says Steer is on, but Settings > Batteries only says counted along

Is the switch on Steer, but does Settings > Batteries only show for a battery that Pro counts it along, and not that it is steered? Then Pro does not find the control entities of that battery. For a Marstek Venus over Modbus the four control entities (RS485 Control Mode, Force Mode, Set Charge Power and Set Discharge Power) do exist, but they are disabled by default and Home Assistant hides them. To switch them on:

In Settings > Batteries, Pro then shows “Required entities are switched off in the integration” at that battery. An administrator presses **Switch on** (also at Check my installation, above the tiles of Settings). Pro switches on only what it needs and the integration had off (the control entities and the cell temperatures), Home Assistant loads the integration again and then Pro (about 45 seconds). After that press **Yes** at “May Pro steer it?”.

The cell temperature (“no sensor”) is solved by the same button: for a Marstek Venus over Modbus **Max. Cell Temperature** and **Min. Cell Temperature** are disabled by default.

Did you switch an entity off yourself? Pro leaves it off. Switch it on under Settings > Devices & services > the integration > your battery (gear of the entity > **Enabled** > **Update**) and reload Pro.

## Do I have to remove my other control?

No. Switch it off so it writes nothing to the battery any more, wait 10 minutes and start in **Shadow**.

## What do I do with the Marstek app when Pro steers?

Do not set the Marstek app to manual: that setting overrules everything, Pro included, and the battery then does nothing any more.

You do not have to change anything else in the app. When you set Pro to **Steer**, Pro takes over the battery and no mode is ticked in the app any more: that is normal. When you switch Steer off again, Pro puts your old setting back.

## There is no plan

Without prices Pro makes no plan for a dynamic contract. The briefing and the report say why and what you can do. Check the price source under Settings, Contract and prices, Pro does this itself, **Price source**.

## The solar sensor gives no value at night

No problem: between sunset and sunrise that counts as 0 W, without a message.

## Message that the solar measurement is not right

If you feed in more than the sun and the batteries together can explain, an inverter is probably missing from the measurement. After 10 minutes Pro stops learning the house use, after 30 minutes you get a message. Check the solar sensor.

## Why does the battery not discharge?

That is often on purpose. The most common reasons:

- Pro is in **Shadow**: it controls nothing.
- The plan **holds the charge** for a more expensive moment.
- The **price difference is too small**: part is lost in charging and discharging, and on top of that at least 2 cents per kWh has to remain, plus the amount for wear if you let that count. Pro works this out itself; you see it under Settings, Control and rules, Pro does this itself, **Price difference to discharge**.
- There is a **solar surplus**: Pro plans no discharging then.
- The **car is charging**: the battery does not discharge into the car. If you chose an on/off sensor or switch under Settings, EV and large consumers, check that it is only on while the car is really charging. If it always stays on, the battery does not discharge: choose Power there, with the power sensor of your charger.
- The battery is at its **lowest level**, or what is left is your **reserve** (Settings, Batteries).
- **Feed in from the battery** is off (Settings, Control and rules), or **Discharge according to the plan** is off (there under More). On a new installation feeding in is off.
- Feeding in would cost money (negative feed-in price).
- A measurement is missing: without a grid measurement or state of charge Pro does nothing with the battery.

The briefing on the main screen and the report show what Pro does.

## Why does Pro not charge from the grid?

Charging from the grid only pays when storing and using later is cheaper than buying at that later moment. It matters mainly with a dynamic contract. Also check that **Charge from the grid** is on (Settings, Control and rules).

## My battery never gets full in winter

Switch on the **Maintenance charge** under Settings, Batteries, More. You choose every 1, 2, 3 or 4 weeks; it is off by default. If the battery was not completely full during that time, Pro plans one full charge. Pro picks the cheapest moment for this: with the sun, from the grid, or both. It takes into account what your house needs itself.

Set the **highest charge** of your battery to 100 %, otherwise it does not really get full.

Does Battery Capacity Pro say the SOC meter is off? Let the battery run down to the lowest charge once first, and then let it get completely full.

## I see a red message

- **Steer** in red: not an error. Pro controls the batteries.
- **"Without a grid measurement the batteries stay on standby"**: the sensor of your grid meter gives no value. Repair that sensor or choose another one in Settings, Meter and solar.
- A source marked **missing**: search again or choose another sensor.
- **EMS coupling** in red: the coupling is on, but nothing is shared because of errors. Check the other app or switch the coupling off.
- A red Home Assistant card saying an element does not exist, right after installing or updating: restart Home Assistant and refresh the browser (on a phone: close the app and open it again).

Orange **Steering blocked** means something else is steering the battery or Pro is still starting. Switch the other control off. If Pro stopped steering because of it, it starts again by itself after 30 quiet minutes, at most once a day; after that you set the switch to Steer yourself.

## I see ‘Configuration error’ instead of the cards

Since 1.0.9 the cards start by themselves after a restart or an update; only if the message stays, do the following. Your browser or app has not loaded Pro’s cards yet. That happens when the page was already open while you added or updated Pro. Restart Home Assistant if you have not done so, reload the page (F5), or close the app completely and open it again. From 1.0.2 the dashboard always opens: the top says what Pro still misses, also without the cards.

## How does Pro find my batteries?

Pro looks inside Home Assistant itself. It goes through the devices and entities that your integrations have already made, and it recognises a battery by the integration it comes from. For every integration it knows, Pro knows which entity is the charge level, which is the power and which one steers the battery. Brand and model come from the device registry of Home Assistant.

At the first start you see the batteries Pro found and you confirm them. Is yours not in the list? Then add it yourself: Pro looks at the entities of that device and makes a proposal, and you confirm it. With **New device** (Report, Report something) the device becomes part of the standard list in a next version.

## Pro does not find my battery, grid meter or solar panels

Pro looks for the batteries when it starts. Restart Home Assistant first.

- **Grid meter and solar:** Settings, Meter and solar. Pro shows at most ten sensors that fit well, with a proposal on top when Pro is sure enough. Is the right one not listed? Tap **Search in all sensors** and type part of the name. Pro then also searches sensors without a word like solar in the name. The first start works the same way.
- **Battery:** Pro recognises a Marstek automatically along three routes: over Modbus TCP/IP (from V3, without extra hardware), through an ESP32 board (RS485) or through MQTT, also if you renamed the sensors. With Modbus TCP/IP the control entities in the integration must be on; Pro names the ones that are still off. When nothing else is found, Pro takes any battery that reports a charge level and a battery power, read only. With another connection you add it yourself under Settings, Batteries, More, **Add or take away batteries**: there you can also add a device of an unknown model.
- **Report:** then report it via Report, Report something, **New device**. Your report ends up on GitHub with all entities of the device, anonymous: no names and no ids. That way it works by itself in a next version.

## The message “Battery does not follow Pro”

Pro sends it when a battery that Pro steers charges or discharges more than 150 W differently from what Pro asks, also when Pro asks it to rest, and this lasts 5 minutes. A battery that delivers less than asked in the right direction does not count (it is full, empty or at a limit). Usually something else is steering the battery: a CT of the battery itself, the app of the maker (do not set it to manual) or another regulation. Switch that off, and Pro tells you when the battery follows again. The report shows the moment under Actions. You can switch this message off under Settings, Notifications, More.

## My daily result is negative on a day Pro charged a lot

That can happen. On a day Pro mainly charges for later, the extra charge in the battery counts, but at the lowest purchase price of the plan. Charging costs more and some energy is lost while charging. The benefit comes on the day that charge covers the expensive quarters.

The message “Saving under Zero Grid” counts the value of the charge you stored: a day on which Pro kept charge in the battery does not look dearer than Zero Grid. It is sent when the past two days together are more than 0.10 euro dearer.

Version 1.0.0 also had a calculation error: Pro started each day again from the real charge of the battery. A difference between the end of one day and the start of the next was therefore not counted anywhere. This is fixed in 1.0.1: the calculation runs on from day to day, and after the update all days are recalculated once.

## Why does my battery only respond after 10 seconds?

If your battery shows a response time of about 10 seconds, your P1 meter is usually not the cause. The number says how long it takes before Pro sees that the battery carries out a new command. Pro waits for that before it adjusts again, otherwise the control starts to swing.

Often it comes from the integration of your battery: it only reads the power once every so many seconds. With Marstek Venus Modbus that is once every 10 seconds by default, so as not to load your network too much. For steering it may be faster:

1. In Home Assistant go to **Settings > Devices & services > Marstek Venus Modbus** and choose **Configure**.
2. Choose **Polling intervals**.
3. Change **High priority interval** from 10 to 5 seconds.

Lower than 5 makes little sense, because Pro does not adjust this battery any faster. You do not have to change anything in Pro: Pro measures the response time again by itself. The number only drops after a number of new measurements, so not right away. If you then get messages that the connection drops, set it back to 10.

## Net metering has ended in the Netherlands. What do I still get back, and what does Pro do with that?

Up to and including 31 December 2026, net metering gave you about as much for the power you fed in as you paid, up to your own consumption. From 1 January 2027 you no longer get the energy tax back. Using your power yourself therefore almost always earns more than feeding it in.

**Example: Zonneplan, dynamic contract.** You get the bare market price, without VAT and energy tax. Between sunrise and sunset 1.65 cents is added, plus 10 percent over the total. That also applies when it is cloudy.

| You pay per kWh | You get in the daytime | You get in the dark |
|---|---|---|
| 16.7 ct | 5.5 ct | 3.3 ct |
| 25.0 ct | 13.0 ct | 10.2 ct |
| 28.7 ct | 16.4 ct | 13.3 ct |
| 57.7 ct | 42.8 ct | 37.2 ct |

The extra payment in the daytime applies up to 7,500 kWh a year, and only when the market price plus 1.65 cents is above zero. With another supplier the amounts are different. Pro calculates with the contract you filled in.

### What does Pro do?

In these examples 20 percent is lost in charging and discharging together. Pro calculates with the efficiency of your own battery. On top of that, a kWh from the battery has to give a benefit of at least 2 cents.

**1. The sun shines and you have power left over: Pro stores it.**
Feeding in gives 5.5 cents per kWh. If you store that kWh, 0.8 kWh is left for the evening after the loss. At an evening price of 28.7 cents that saves 23 cents. Only when the battery is full does the rest go to the grid.

**2. An ordinary evening: Pro uses the battery for your house.**
Using it yourself saves 28.7 cents per kWh and feeding in gives 13.3 cents. So Pro does not feed in from the battery and keeps what is left for later. With net metering, selling could still pay off on such an evening.

**3. A night with no sun expected: Pro charges cheaply for your own consumption.**
You charge at 16.7 cents. With the loss, a kWh from the battery costs 20.9 cents, and with the 2 cents added 22.9 cents. If power costs 28.7 cents during the day or in the evening, it pays off. If the night price is 25 cents, the loss alone already brings you to 31.3 cents and Pro does not charge.

**4. An exceptionally expensive evening: Pro sometimes does feed in.**
Power costs 57.7 cents and feeding in gives 37.2 cents in the dark. Your house gets power from the battery first. If there is more than your house needs in those expensive hours, Pro compares: selling gives 37.2 cents, keeping it for after the peak saves 32.7 cents. Selling is then better.

### Do I have to set anything?

Not with Zonneplan: if you chose Zonneplan as your supplier, Pro calculates with the new rules by itself from 1 January. With another supplier, check under **Settings > Contract and prices** whether the feed-in price matches your contract. If you got a message that your supplier profile changes, tap **Apply again** there, under **Is something not right?**. Note: that also puts back the values you changed yourself.

## Reporting

Still stuck? Report it from Pro itself: **Report**, **Report something**. Pro then adds the details that make a problem quick to find.

<p align="center"><img src="screenshots/en/22-iets-melden.webp" width="50%" alt="Report something"></p>

1. Choose **Bug** and fill in what went wrong.
2. Choose when: **Now**, or **Date and time**. Pro keeps the measurements for half an hour and its actions for a day, so report it as soon as you can.
3. Leave **Add the details for the developer** ticked. Under **Read everything that goes along** you see beforehand exactly what that is.
4. Tap **Open on GitHub**. If the list does not fit in the link, Pro puts it on your clipboard and you paste it into the empty place. If copying does not work, Pro says so. Then tap **Save as a file** and add the file to your message.
5. Press send on GitHub yourself. Pro never sends anything.

- **Public:** everyone can read a message on GitHub, and you need a free account for it. No account? Tap **Copy for Discord** and paste the short summary in the [SatScan Discord](https://discord.gg/eASY4eu7rF).
- **What goes along?** Versions, your kind of contract, your batteries, the sources, the settings that differ from the standard, the plan, and the actions and measurements around that moment.
- **What never goes along?** Names, sensor names, serial numbers, addresses and passwords. A supplier you typed yourself is called "eigen invoer" (own input) in the details.
- **From a warning:** in Settings, Check my installation, every line that is not in order has the button **Report this**.

Only an administrator of Home Assistant can add the details. The report itself (**Open report**) does hold sensor names: read it before you share it. All messages are on [GitHub](https://github.com/satscan1/batterijplan-pro/issues).

Questions or want to talk? Join the [SatScan Discord](https://discord.gg/eASY4eu7rF).

Next: [06 · Contracts](06-contracts.md)
