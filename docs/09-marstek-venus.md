# 09 · Connecting a Marstek Venus v3 or newer

*[Back to the README](../README.md) · Nederlands: [09-marstek-venus.nl.md](09-marstek-venus.nl.md) · Deutsch: [09-marstek-venus.de.md](09-marstek-venus.de.md)*

This is how you connect a Marstek Venus v3 or newer to Home Assistant and let Batterijplan Pro steer it. All you need is a network cable. You do not need an extra adapter or an ESP board, and everything runs over your own network.

Do you have a v1 or v2? It has no network connection of its own for Modbus. You need an adapter that converts RS485 to your network, or an ESP32 board. With such an adapter the steps from step 3 are the same.

## What you need

- A Marstek Venus v3 or newer, with a network port.
- The latest firmware. Update the battery in the Marstek app first.
- A network cable from the battery to your router or switch. This connection does not work over wifi.
- Home Assistant 2026.11 or newer.
- Batterijplan Pro.

## Step 1. Connect the battery to your network

1. Plug the network cable into the battery and into your router or switch.
2. Look up the IP address of the battery in your router, for example 192.168.1.50. Is the battery listed twice, over wifi and over the cable? Then take the address of the cable. Unplug the cable for a moment and you see which address disappears.
3. Give the battery a fixed address in your router (DHCP reservation). Otherwise the address can change later and the connection drops.

## Step 2. Set the Marstek app right

Set the battery to **Anti-Feed** (zero on the meter) in the Marstek app. Pro takes over the battery as soon as you switch to Steer.

- Do not choose **manual**: that setting overrules Pro.
- Do not choose the **AI mode** either: the Marstek app then makes a plan of its own, and that is not in step with the plan of Pro.

Also check which maximum power is set in the app, for example 800 or 2500 W. Pro works within that limit. Only choose a higher power if your connection is suitable for it.

## Step 3. Install the Modbus integration

1. In Home Assistant go to **Settings > Marketplace**.
2. Search for **Marstek Venus Modbus**.
3. Choose **Download**.
4. Restart Home Assistant.

## Step 4. Add the battery

Go to **Settings > Devices & services > Add integration** and choose **Marstek Venus Modbus**. Fill in:

| Field | What you fill in |
|---|---|
| IP address | the address from step 1 |
| Port | 502 |
| Unit ID | 1 |
| Device version | your type, see below |

At **Device version** choose the type you have. The list in the integration shows which types are supported at this moment, for example E v3 or E Max. That list can change when Marstek releases new types.

Is your type not in the list? Then update the integration in the Marketplace first and look again. Do not choose another type: the values and the power can then be wrong.

Then give the device a name with the type in it, for example "Marstek Venus E v3". That is how Pro recognises the model.

Do you have two batteries, each with its own network cable? Then add the integration twice, each with its own IP address. Give each battery its own name, so you can tell them apart.

## Step 5. Let the integration read faster

By default the integration reads the power once every 10 seconds. For steering, 5 seconds is better:

1. Go to **Settings > Devices & services > Marstek Venus Modbus** and choose **Configure**.
2. Choose **Polling intervals**.
3. Change **High priority interval** from 10 to 5 seconds.

If you then get messages that the connection drops, set it back to 10.

## Step 6. Switch it on in Batterijplan Pro

1. Restart Home Assistant. Pro looks for your batteries when it starts.
2. Open Batterijplan Pro, go to **Settings** and choose the **Batteries** tile. Your Marstek is listed there.
3. Does it say "Required entities are switched off in the integration"? Press **Switch on**. Pro then switches on the four controls: RS485 Control Mode, Force Mode, Set Charge Power and Set Discharge Power. Wait about 45 seconds.
4. Press **Yes** at "May Pro steer it?".
5. Check that the charge matches the Marstek app, and set the lowest and highest charge.
6. If Pro is new, watch along in **Shadow** for a few days: Pro then calculates along and steers nothing. After three days Pro knows your consumption roughly. Then set the switch at the top to **Steer**.

As soon as Pro steers, no mode is ticked in the Marstek app any more. That is normal. When you switch Steer off again, Pro puts your old setting back.

## Not working?

| What you see | What you do |
|---|---|
| The integration cannot connect | Check the IP address. Use the address of the cable, not the one of wifi. Also check that the latest firmware is installed. |
| The connection keeps dropping | Set the interval back to 10 seconds and give the battery a fixed address. |
| Pro does not find the battery | Restart Home Assistant and look again at the **Batteries** tile. |
| Pro only counts the battery along | Press **Switch on** and then confirm that Pro may steer it. |
| The battery does not listen to Pro | Check that the Marstek app is set to Anti-Feed and that nothing else steers the battery. |
| The battery is listed twice | You also have a connection through the Marstek API. Answer **Yes** when Pro asks whether it is the same battery, and switch off the old connection. |
