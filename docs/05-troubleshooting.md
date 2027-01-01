# 05 · Troubleshooting

*[Back to the README](../README.md) · Nederlands: [05-troubleshooting.nl.md](05-troubleshooting.nl.md) · Deutsch: [05-troubleshooting.de.md](05-troubleshooting.de.md)*

General questions about how Pro works are in [06 · Frequently asked questions](06-faq.md).

## Steer is on but the battery does nothing

- Pro found the battery itself and you have not pressed **Yes** at “May Pro steer it?” yet (in Settings, under the **Batteries** tile).
- Something else is steering the battery. Pro only starts after 10 minutes without a command from something else (after a take-over while steering: 30 minutes).
- The plan has nothing to do at this moment. The briefing says why.

## I set a power myself and now Pro no longer steers. What can I do?

Pro stopped steering and leaves what you set. After 10 minutes without another command, Pro asks on your phone and on the overview whether it may steer again.

- **Yes, take over**: Pro steers again at once, also when the battery is still set to forced charging or discharging.
- **No, leave it**: Pro stays away until you switch **Steer** off and on again yourself.
- No answer: the question stays. If the battery is at rest, Pro starts again by itself after 30 minutes, at most once a day.

The buttons on the overview are for an administrator of Home Assistant. Switching Steer off and on again does the same as Yes.

## Pro does not steer any battery

When Steer is on but Pro steers no battery, the switch in the button row turns orange and says “no battery steered” (or “steers 1 of 2” when only part of them is steered). Tap that text and Settings opens at the tile Batteries. The Report shows the same at the top of the summary, with the reason per battery, and after 10 minutes Pro sends a message to your phone (own switch: open Settings, choose the **Notifications** tile and open **More** there). The reasons:

- **The control entities are switched off in the integration.** For a Marstek Venus over Modbus the integration switches four control entities off by default: RS485 Control Mode, Force Mode, Set Charge Power and Set Discharge Power. Switch them on: Settings, Devices & services, Entities, pick the entity, and turn on **Enabled**. Do this for all four, then reload Pro (Settings, Devices & services, Batterijplan Pro, three dots, Reload).
- **The control entities are missing.** Pro does not find all the entities it needs to steer this battery. Check the integration of the battery.
- **You have not confirmed yet that Pro may steer it.** A battery Pro found itself stays on Shadow until you confirm it for this battery (in Settings, under the **Batteries** tile).
- **The steer switch of this battery is off.** Each battery has its own switch; switch it on in Settings, under the **Batteries** tile.
- **The direction is wrong or not certain.** Pro does not steer a battery if plus and minus may be swapped. Open Settings and choose the **Batteries** tile: there you correct it.
- **Another battery uses the same control.** Pro then steers one of them. If they work together on one controller, add them as one battery.
- **Read only, or steered by your supplier.** Pro can only read this battery, or your supplier steers it; Pro does not steer it.
- **Something else controls the battery.** The overview shows what you can do.
- **Pro found no battery or grid meter.** Look in Settings, under the **Batteries** and **Meter and solar** tiles.

## Pro says Steer is on, but the Batteries tile only says counted along

Is the switch on Steer, but does the **Batteries** tile in Settings only show for a battery that Pro counts it along, and not that it is steered? Then Pro does not find the control entities of that battery. For a Marstek Venus over Modbus the four control entities (RS485 Control Mode, Force Mode, Set Charge Power and Set Discharge Power) do exist, but they are disabled by default and Home Assistant hides them. To switch them on:

In Settings, under the **Batteries** tile, Pro then shows “Required entities are switched off in the integration” at that battery. An administrator presses **Switch on** (also at Check my installation, above the tiles of Settings). Pro switches on only what it needs and the integration had off (the control entities and the cell temperatures), Home Assistant loads the integration again and then Pro (about 45 seconds). After that press **Yes** at “May Pro steer it?”.

The cell temperature (“no sensor”) is solved by the same button: for a Marstek Venus over Modbus **Max. Cell Temperature** and **Min. Cell Temperature** are disabled by default.

Did you switch an entity off yourself? Pro leaves it off. Switch it on under Settings > Devices & services > the integration > your battery (gear of the entity > **Enabled** > **Update**) and reload Pro.

## There is no plan

Without prices Pro makes no plan for a dynamic contract. The briefing and the report say why and what you can do. Check the price source: open Settings, choose the **Contract and prices** tile and open **Pro does this itself** there. Look at **Price source**.

## The solar sensor gives no value at night

No problem: between sunset and sunrise that counts as 0 W, without a message.

## Message that the solar measurement is not right

If you feed in more than the sun and the batteries together can explain, an inverter is probably missing from the measurement. After 10 minutes Pro stops learning the house use, after 30 minutes you get a message. Check the solar sensor.

## My battery never gets full in winter

Open Settings, choose the **Batteries** tile, open **More** there and switch on the **Maintenance charge**. You choose every 1, 2, 3 or 4 weeks; it is off by default. If the battery was not completely empty and then completely full by itself during that time, Pro does one round: first empty (for your house, and the rest to the grid), then on to 100 %. This also happens when your highest level is set lower. Pro picks the cheapest moment for this: with the sun, from the grid, or both.

Does Battery Capacity Pro say the SOC meter is off? Let the battery run down to the lowest charge once first, and then let it get completely full.

## I see a red message

- **Steer** in red: not an error. Pro controls the batteries.
- **"Without a grid measurement the batteries stay on standby"**: the sensor of your grid meter gives no value. Repair that sensor or choose another one in Settings, under the **Meter and solar** tile.
- A source marked **missing**: search again or choose another sensor.
- **EMS coupling** in red: the coupling is on, but nothing is shared because of errors. Check the other app or switch the coupling off.
- A red Home Assistant card saying an element does not exist, right after installing or updating: restart Home Assistant and refresh the browser (on a phone: close the app and open it again).

Orange **Steering blocked** means something else is steering the battery or Pro is still starting. Switch the other control off. If Pro stopped steering because of it, it starts again by itself after 30 quiet minutes, at most once a day; after that you set the switch to Steer yourself.

**Sessy and your supplier.** When your energy supplier takes over your Sessy for a while, Pro waits with that battery. One minute after the supplier is done, Pro goes on by itself. Your other batteries keep working. There is nothing to set. Does your Sessy not pass this on, for example because of older firmware? Then Pro stops and goes on after 30 quiet minutes, at most once a day.

## I see ‘Configuration error’ instead of the cards

Since 1.0.9 the cards start by themselves after a restart or an update; only if the message stays, do the following. Your browser or app has not loaded Pro’s cards yet. That happens when the page was already open while you added or updated Pro. Restart Home Assistant if you have not done so, reload the page (F5), or close the app completely and open it again. From 1.0.2 the dashboard always opens: the top says what Pro still misses, also without the cards.

## My Marstek is connected through the Marstek API

That connection is not stable: the battery can drop a charging command after a short time. That is why we advise against steering through the API. Pro does steer it if you confirm that. This is how you move to Modbus TCP:

1. Connect the battery to your network. A v3 gets a network cable. A v1 or v2 gets a small box that converts RS485 to your network.
2. Add the Modbus integration for your battery in Home Assistant.
3. Switch on the four control entities: RS485 Control Mode, Force Mode, Set Charge Power and Set Discharge Power (Settings, Devices & services, Entities, **Enabled**).
4. Restart Home Assistant and confirm in Pro that it may steer the battery.
5. Take the old battery out of Pro. If Pro asks whether it is the same battery, answer **Yes**. If the question does not appear, open Settings, choose the **Batteries** tile, open **More** and choose **Add or take away batteries**.
6. Switch off the old API integration.

## Pro does not find my battery, grid meter or solar panels

Pro looks for the batteries when it starts. Restart Home Assistant first.

- **Grid meter and solar:** open Settings and choose the **Meter and solar** tile. Pro shows at most ten sensors that fit well, with a proposal on top when Pro is sure enough. Is the right one not listed? Tap **Search in all sensors** and type part of the name. Pro then also searches sensors without a word like solar in the name. The first start works the same way.
- **Battery:** Pro recognises a Marstek automatically along three routes: over Modbus TCP/IP (from V3, without extra hardware), through an ESP32 board (RS485) or through MQTT, also if you renamed the sensors. With Modbus TCP/IP the control entities in the integration must be on; Pro names the ones that are still off. When nothing else is found, Pro takes any battery that reports a charge level and a battery power, read only. With another connection you add it yourself: open Settings, choose the **Batteries** tile, open **More** there and choose **Add or take away batteries**. There you can also add a device of an unknown model.
- **Report:** then report it via Report, Report something, **New device**. Your report ends up on GitHub with all entities of the device, anonymous: no names and no ids. That way it works by itself in a next version.

## The message “Battery does not follow Pro”

Pro sends it when a battery does something other than Pro asks for 5 minutes: the wrong direction, power while Pro asks it to rest, much more than asked, or standing still while it can work. By then Pro has tried again three times. If a battery is full, empty or too cold, you do not get this message. Usually something else is steering the battery: a CT of the battery itself, the app of the maker (do not set it to manual) or another controller. Switch that off, and Pro tells you when the battery follows again. The report shows the moment under Actions. To switch this message off, open Settings, choose the **Notifications** tile and open **More** there.

## What happens if Home Assistant suddenly fails?

If you shut down or restart Home Assistant in the normal way, Pro first stops your battery and puts the old mode back. If Home Assistant suddenly fails, for example because of a fault, Pro can no longer do that. An Indevolt then carries on with the last command. If it was charging, it keeps charging up to your highest level; that can be with power from the grid. If it was discharging, it keeps discharging down to your lowest level; what your house does not use then goes to the grid. It does not go beyond your lowest and highest level. When Home Assistant starts again, Pro takes over. If it takes long, set the battery back to its own mode in the maker's app.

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
- **From a warning:** open Settings and tap **Check my installation**. There, every line that is not in order has the button **Report this**.

Only an administrator of Home Assistant can add the details. The report itself (**Open report**) does hold sensor names: read it before you share it. All messages are on [GitHub](https://github.com/satscan1/batterijplan-pro/issues).

Questions or want to talk? Join the [SatScan Discord](https://discord.gg/eASY4eu7rF).

Next: [06 · Frequently asked questions](06-faq.md)
