<p align="center"><img src="custom_components/batterijplan_pro/brand/icon.png" width="140" alt="Batterijplan Pro"></p>

# Batterijplan Pro

*Nederlands: [README.nl.md](README.nl.md) · Deutsch: [README.de.md](README.de.md)*

Batterijplan Pro makes a plan for your home battery per quarter of an hour: keep the meter near zero, and charge or discharge when that earns more. It is made for homes in the Netherlands, Germany and Belgium (Flanders).

<p align="center"><img src="docs/infographic-en.png" width="100%" alt="Batterijplan Pro in ten points"></p>

## Installation

1. Open **HACS** and **search for "Batterijplan Pro"**. Choose **Download**.
2. Not found in the search? Add this repository by hand: HACS, the three dots at the top right, **Custom repositories**, address `https://github.com/satscan1/batterijplan-pro`, category **Integration**. Then download it.
3. Restart Home Assistant.
4. Settings, Devices & services, **Add integration**, **Batterijplan Pro**. A tab *Batterijplan Pro* appears in the sidebar (administrators only). The first start asks the few questions there.

## What you need

- Home Assistant 2026.10.1 or newer.
- A home battery that Pro can find in Home Assistant. Marstek Venus batteries are recognised; for other brands Pro shows what it knows about the model and asks what is missing. Pro steers a battery only after you have confirmed it.
- A sensor for the power of your grid meter (plus = taking from the grid, minus = feeding in).
- Your contract: dynamic (with a price sensor) or fixed. A solar forecast is optional.

## How it starts

- Pro starts in **Shadow**: it calculates along and controls nothing. You switch to **Steer** yourself.
- A new installation is careful: at most 800 W per battery and no feeding in. Raise the power in Settings, Batteries, and switch feeding in on when you want it.

## Screens

Status, briefing and plan, and the buttons **Meters**, **Earnings**, **Report**, **Advice**, **Settings**, **Peak** (Flanders) and **Capacity**. Every line with an (i) explains itself. Languages: English, Dutch, German.

## Safety

- Pro does not steer while something else is steering the battery, and steps back when something else takes over. It starts again by itself after 30 quiet minutes, at most once a day.
- A battery with a missing or impossible value for more than 10 seconds is asked to stop; the others go on.
- Stopping Home Assistant, reloading or switching back to Shadow hands the batteries back.
- Pro is software. It replaces no protection of your installation. You remain responsible for the right settings and a safe installation.

## Privacy

Everything runs inside your Home Assistant. The report page is only for administrators who are logged in.

## Questions and problems

[Open an issue](https://github.com/satscan1/batterijplan-pro/issues), or use the button **Report** inside Pro.

## Licence

Code: GPL-3.0 (`LICENSE`). Logo and icons: see `LICENSE-ICONS.md`.
