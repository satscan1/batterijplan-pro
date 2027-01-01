# 06 · Frequently asked questions

*[Back to the README](../README.md) · Nederlands: [06-faq.nl.md](06-faq.nl.md) · Deutsch: [06-faq.de.md](06-faq.de.md)*

Is something going wrong, for example a battery that does nothing or a red message? Then look in [05 · Troubleshooting](05-troubleshooting.md).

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

In these examples 20 percent is lost in charging and discharging together. Pro calculates with the efficiency of your own battery. On top of that, a kWh from the battery has to give a minimum gain of 2 cents.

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

## Why does my battery only respond after 10 seconds?

If your battery shows a response time of about 10 seconds, your P1 meter is usually not the cause. The number says how long it takes before Pro sees that the battery carries out a new command. Pro waits for that before it adjusts again, otherwise the control starts to swing.

Often it comes from the integration of your battery: it only reads the power once every so many seconds. With Marstek Venus Modbus that is once every 10 seconds by default, so as not to load your network too much. For steering it may be faster:

1. In Home Assistant go to **Settings > Devices & services > Marstek Venus Modbus** and choose **Configure**.
2. Choose **Polling intervals**.
3. Change **High priority interval** from 10 to 5 seconds.

Lower than 5 makes little sense, because Pro does not adjust this battery any faster. You do not have to change anything in Pro: Pro measures the response time again by itself. The number only drops after a number of new measurements, so not right away. If you then get messages that the connection drops, set it back to 10.

## Why does the battery not discharge?

That is often on purpose. The most common reasons:

- Pro is in **Shadow**: it controls nothing.
- The plan **holds the charge** for a more expensive moment.
- The **price difference is too small**: part is lost in charging and discharging (the conversion loss), and on top of that a minimum gain of 2 cents per kWh has to remain, plus the amount for wear if you let that count. Pro works this out itself; to see it, open Settings, choose the **Control and rules** tile, open **Pro does this itself** there and look at **Price difference to discharge**.
- There is a **solar surplus**: Pro plans no discharging then.
- The **car is charging**: the battery does not discharge into the car. If you chose an on/off sensor or switch in Settings, under the **EV and large consumers** tile, check that it is only on while the car is really charging. If it always stays on, the battery does not discharge: choose Power there, with the power sensor of your charger.
- The battery is at its **lowest level**, or what is left is your **reserve** (in Settings, under the **Batteries** tile).
- **Feed in from the battery** is off (in Settings, under the **Control and rules** tile), or **Discharge according to the plan** is off (open **More** there). On a new installation feeding in is off.
- Feeding in would cost money (negative feed-in price).
- A measurement is missing: without a grid measurement or state of charge Pro does nothing with the battery.

The briefing on the main screen and the report show what Pro does.

## Why does Pro not charge from the grid?

Charging from the grid only pays when storing and using later is cheaper than buying at that later moment. It matters mainly with a dynamic contract. Also check that **Charge from the grid** is on (in Settings, under the **Control and rules** tile).

## Do I have to remove my other control?

No. Switch it off so it writes nothing to the battery any more, wait 10 minutes and start in **Shadow**.

## What do I do with the Marstek app when Pro steers?

Do not set the Marstek app to manual: that setting overrules everything, Pro included, and the battery then does nothing any more.

You do not have to change anything else in the app. When you set Pro to **Steer**, Pro takes over the battery and no mode is ticked in the app any more: that is normal. When you switch Steer off again, Pro puts your old setting back.

## How does Pro find my batteries?

Pro looks inside Home Assistant itself. It goes through the devices and entities that your integrations have already made, and it recognises a battery by the integration it comes from. For every integration it knows, Pro knows which entity is the charge level, which is the power and which one steers the battery. Brand and model come from the device registry of Home Assistant.

At the first start you see the batteries Pro found and you confirm them. Is yours not in the list? Then add it yourself: Pro looks at the entities of that device and makes a proposal, and you confirm it. With **New device** (Report, Report something) the device becomes part of the standard list in a next version.

## What does Pro do in a power cut?

If the grid meter drops out and your battery says it runs separately from the grid, Pro sends nothing, so the battery handles its own emergency power. You then get the message that the batteries run on emergency power. Not every battery passes this on to Pro. In that case you get the message that the grid meter is missing.

## Tibber has separate sensors for consumption and feed-in. Which one do I choose?

Neither: Pro needs one sensor that shows both, with plus for power from the grid and minus for feed-in. If you only choose the sensor for consumption, Pro sees 0 W while you feed in. The solar surplus then does not go into the battery.

Make a helper in Home Assistant that combines the two sensors:

1. Go to **Settings > Devices & services > Helpers** and choose **Create helper**.
2. Choose **Template** and then **Sensor**.
3. Give the sensor a name, for example "Grid power".
4. At **State**, fill in this line with the names of your own two sensors:

   ```
   {{ states('sensor.consumption') | float - states('sensor.feed_in') | float }}
   ```

5. Choose **W** as the unit of measurement and **Power** as the device class, and save.
6. In Pro open **Settings**, choose the **Meter and solar** tile and choose the new sensor at **Smart meter**. Is it not listed? Tap **Search in all sensors** and type the name.

Example: you take 0 W and feed in 520 W. The new sensor then gives −520 W. Check this at a moment with a solar surplus: the number has to be below zero. If your two sensors give kW, choose **kW** as the unit.

This also works for other meters with a separate sensor for consumption and feed-in.

## Why is my daily result sometimes negative?

That can happen. On a day Pro mainly charges for later, the extra charge in the battery counts, but at the lowest purchase price of the plan. Charging costs more and some energy is lost while charging. The benefit comes on the day that charge covers the expensive quarters.

The message “Saving under Zero Grid” counts the value of the charge you stored: a day on which Pro kept charge in the battery does not look dearer than Zero Grid. It is sent when the past two days together are more than 0.10 euro dearer.

Version 1.0.0 also had a calculation error: Pro started each day again from the real charge of the battery. A difference between the end of one day and the start of the next was therefore not counted anywhere. This is fixed in 1.0.1: the calculation runs on from day to day, and after the update all days are recalculated once.

## Why does Pro ask for my battery profile?

If Pro does not know your battery yet, or this type has not been tried enough in practice, Pro asks once whether you want to share its profile. Sharing is voluntary. You see the whole message first; then Pro opens the form on GitHub and you press send yourself. Pro never sends anything on its own. Without a GitHub account you can copy the message and paste it on the SatScan Discord. With Later, Pro asks again after a week; with Do not ask again, never again for this type. The button Share my battery profile stays with your battery under All numbers.
