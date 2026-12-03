# 01 · Installation

*[Back to the README](../README.md) · Nederlands: [01-installation.nl.md](01-installation.nl.md) · Deutsch: [01-installation.de.md](01-installation.de.md)*

## What you need

- Home Assistant 2026.10.1 or newer.
- Home batteries that Pro can find in Home Assistant. Pro recognises the common brands and shows what it knows of your model; what is missing, it asks you. Pro steers a battery only after you confirmed it.
- A sensor with the power of your grid meter (plus = import, minus = feed-in).
- Your contract: dynamic (with a price sensor) or fixed. A solar forecast may be added.
- Not required, but possible: Marstek Capacity Monitor and HESC, see [07](07-ems.md).

## Install

1. Home Assistant 2026.11 or newer: **Settings → Marketplace → Add from link** → `satscan1/batterijplan-pro` (connect your GitHub account if asked). Choose **Download**.
2. Still on 2026.10? Use HACS: the three dots top right, **Custom repositories**, address `https://github.com/satscan1/batterijplan-pro`, category **Integration**. Then download.
3. Restart Home Assistant.
4. Settings, Devices & services, **Add integration**, **Batterijplan Pro**. The tab *Batterijplan Pro* appears in the sidebar (administrators only). The first start asks the few questions there.

## How it starts

- Pro starts in **Shadow**: it calculates along and controls nothing. You switch it to **Steer** yourself.
- A new installation starts carefully: at most 800 W per battery and no feeding in. Raise the power under Settings, Batteries, and switch feeding in on when you want it.
- Pro looks for the batteries when it starts. If you added a battery, restart Home Assistant: it then shows on the screen.
- After three days Pro knows your use roughly and you can switch to Steer. After seven days it knows it well, and after that it simply keeps learning. Watch along in Shadow until then.

Next: [02 · The screen](02-screen.md)
