# 01 · Installation

*[Back to the README](../README.md) · Nederlands: [01-installation.nl.md](01-installation.nl.md) · Deutsch: [01-installation.de.md](01-installation.de.md)*

## What you need

- Home Assistant 2026.11 or newer.
- Home batteries that Pro can find in Home Assistant. Pro recognises the common brands and shows what it knows of your model; what is missing, it asks you. Pro steers a battery only after you confirmed it.
- A sensor with the power of your grid meter (plus = import, minus = feed-in).
- Your contract: dynamic (with a price sensor) or fixed. A solar forecast may be added.
- Not required, but possible: Battery Capacity Pro and EV-Control Pro, see [07](07-ems.md).

## Install

1. Home Assistant 2026.11 or newer: **Settings → Marketplace → Add from link** → `satscan1/batterijplan-pro` (connect your GitHub account if asked). Choose **Download**.
2. Restart Home Assistant.
3. Settings, Devices & services, **Add integration**, **Batterijplan Pro**. The tab *Batterijplan Pro* appears in the sidebar (administrators only). The first start asks a few questions there. If you have solar panels, it also asks: how many kWp do your solar panels have together? You find it on the quote or invoice. When the solar forecast already knows it, the number is there and you only confirm it. If you do not know it, skip the question; you can fill it in later in Settings, under the **Meter and solar** tile.

## How it starts

Pro makes a plan as far ahead as the energy prices are known, takes your house use and the solar forecast into account, and adjusts the plan per quarter of an hour when needed. Besides that it keeps learning your house use and the Zero Grid control on the P1 meter.

- You set everything in the app, with the button **Settings** (see [02](02-screen.md#settings)). After that there is nothing left to set in Home Assistant itself.
- Pro starts in **Shadow**: it calculates along and controls nothing. You switch it to **Steer** yourself.
- Pro works within the power you set in the manufacturer's app. You can also let Pro charge and discharge with less power: open Settings, choose the **Batteries** tile and open **More** there. On a new installation, feeding in is off. You switch it on in Settings, under the **Control and rules** tile.
- Pro looks for the batteries when it starts. If you added a battery, restart Home Assistant: it then shows on the screen.
- After three days Pro knows your use roughly and you can switch to Steer. After seven days it knows it well, and after that it simply keeps learning. Watch along in Shadow until then.

Next: [02 · The screen](02-screen.md)
