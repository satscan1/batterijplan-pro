<p align="center"><img src="docs/logo.webp" width="320" alt="Batterijplan Pro"></p>

# Batterijplan Pro

<p align="center"><a href="https://github.com/satscan1/batterijplan-pro/releases"><img src="https://img.shields.io/github/v/release/satscan1/batterijplan-pro?include_prereleases" alt="Release"></a> <a href="https://github.com/satscan1/batterijplan-pro"><img src="https://img.shields.io/github/stars/satscan1/batterijplan-pro?style=flat&logo=github" alt="Stars"></a> <a href="https://ko-fi.com/satscan"><img src="https://img.shields.io/badge/Ko--fi-satscan-FF5E5B?logo=kofi&logoColor=white" alt="Support me on Ko-fi"></a></p>

*Nederlands: [README.nl.md](README.nl.md) · Deutsch: [README.de.md](README.de.md)*

*Version 1.2.2*

Batterijplan Pro steers your home battery. Pro makes a plan as far ahead as the energy prices are known, takes your house use and the solar forecast into account, and adjusts the plan per quarter of an hour when needed. Besides that it keeps learning your house use and the Zero Grid control on the P1 meter.

✨ **[What makes Pro so special?](docs/why-pro.md)** Read the six features →

<p align="center"><img src="docs/infographic-en.webp" width="100%" alt="Batterijplan Pro in ten points"></p>

<p align="center"><img src="docs/screenshots/en/01-overzicht-uitleg.webp" width="95%" alt="Batterijplan Pro: the main screen with numbers"></p>

The amounts in the picture are sample figures.

1. **Steer**: Shadow or Steer (orange = waiting for batteries).
2. **Connect to EMS**: the coupling with other SatScan apps.
3. **Buttons**: Meters, Batteries, Earnings, Report, Advice, Settings and Capacity.
4. **Status card**: does Pro get more out of the battery than Zero Grid?
5. **Briefing and plan**: what Pro does, what it brings and why.
6. **Rules**: what Pro may and may not do.
7. **Where Pro steers**: where the plan differs from Zero Grid.
8. **Price this quarter** (or **this hour**, when your price source gives hourly prices; per kWh, without fixed costs) and the electricity cost.
9. **Still to save** compared with Zero Grid.
10. **In the battery now**.
11. **Chart**: 24 hours back and the plan ahead.
12. **Bar per quarter**: what Pro does.

Each screen is explained in [02 · The screen](docs/02-screen.md).

## What it does

- **Zero Grid.** Keeps the meter as close to zero as possible: store solar and feed your house from the battery.
- **Smart charging and discharging.** Makes a plan as far ahead as the energy prices are known, adjusts it per quarter of an hour when needed, and leaves Zero Grid when that brings more, after the loss of the battery.
- **Learns your use.** Per hour of the day, and then keeps learning.
- **Include wear.** With the measured values of Battery Capacity Pro, or with an amount per kWh you fill in yourself.
- **Car and peak.** The battery does not discharge into your car while it charges; in Flanders Pro keeps your monthly peak low (peak shaving) for the capacity tariff.
- **Shows what it earns.** Per day, week, month, quarter and year, on top of Zero Grid.
- **Report and notifications.** A report page and messages on your phone when something is wrong.
- **Guards your fuse.** Per phase, and relieves a phase that threatens to get too full.
- **Several brands side by side.**
- **Starts safely.** Shadow first; Pro steers only after your choice, and per battery after your confirmation.
- **Together with other SatScan apps.** Via the EMS with EV-Control Pro and Battery Capacity Pro. Without those apps Pro works entirely on its own.

**Other screens**

**Settings.** Nine tiles, a search field and only the lines that apply to you. Every tile shows at a glance how things stand, and the line at the top says whether your installation is in order.

<p align="center"><img src="docs/screenshots/en/02-basis.webp" width="95%" alt="Settings in nine tiles"></p>

<p align="center"><img src="docs/screenshots/en/14-meters.webp" width="48%" alt="Meters"> <img src="docs/screenshots/en/11-opbrengst.webp" width="48%" alt="Earnings"> <img src="docs/screenshots/en/12-advies.webp" width="48%" alt="Advice"> <img src="docs/screenshots/en/03-standaard.webp" width="48%" alt="Contract and prices"> <img src="docs/screenshots/en/07-batterijprofielen.webp" width="48%" alt="Settings, model and version per battery"> <img src="docs/screenshots/en/13-capaciteit.webp" width="48%" alt="Capacity"></p>

## New in 1.2.2

### New

- Does something else change your battery, for example a power you move by accident? Then Pro stops steering, says what happened and asks after 10 quiet minutes whether it may steer again. You answer on your phone or on the overview.
- **Alternate batteries** can now also change per half hour. Then the fullest battery goes first when discharging and the emptiest when charging. Useful if you have many small batteries.
- Did you add a battery yourself that Pro recognises too? Then it has the button **Let Pro recognise it**. Your lowest and highest charge stay, and Pro asks first whether it may steer.
- EcoFlow STREAM has a profile of its own, next to PowerOcean.

### Changed

- With two batteries, the window Batteries shows them next to each other when there is room. On your phone the times at the strip are now easy to read.
- The maintenance charge is a full round: first empty to the lowest level, then full to 100 %, at the moment that costs you the least. With more batteries they take turns, and the others keep working as usual.
- When Pro does not steer for a while, the overview shows why. For example: "Battery 1 is still set to forced charging." It also says what you can do or when Pro starts again.
- Fewer messages, and the ones you get are right: after a restart Pro stays quiet for a quarter of an hour, and when a command does not work, Pro first tries three times. If it really does not work, Pro tells you why.
- On your phone the buttons at the top of the overview now stand next to each other.
- In a power cut Pro says that the batteries run on emergency power, if your battery passes that on.
- Victron: Pro repeats its command every 5 seconds, so the battery keeps following it.
- Pro now uses every battery down to the lowest charge you set. The extra 1 % is gone.
- Is your Marstek connected through the Marstek API? Then Pro advises against steering it this way, because a charging command can drop. Steering stays possible.

### Fixed

- You sometimes got the message **Battery does not follow Pro** while everything was fine.
- If you have solar panels and a fixed contract, the maintenance charge was sometimes put off by a day again and again. Now it goes ahead.
- When you set a power yourself, the battery could stay that way and Pro never started again. That is solved.
- The loss in your inverter counted as use of your house. Pro now leaves it out when it knows that loss.
- With Zonneplan, Pro now reads the quarter-hourly prices when the integration offers them.
- A Marstek whose name does not say the model: you can now choose the model and version.

## New in 1.2.1

### Changed

- The renewed steering was not in v1.2.0 yet. This quickfix adds it, for all batteries. Pro learns how fast your battery reacts and adjusts at the pace that suits it.

## New in 1.2.0

### New

- The rules of 2027. Net metering in the Netherlands stops on 1-1-2027 (your supplier then pays at least 50 % of the bare supply tariff until 2030), and Pro calculates every quarter with the rules of its own day, also in a plan over New Year.
- The supplier profiles from 1-1-2027 (as of 22-12-2026), with Vattenfall. Pro changes nothing by itself: who already uses a profile gets one proposal and takes it over with **Apply again**.
- Pro knows the energy tax of Belgium, Germany and Austria, and a new installation in Belgium starts with 6 % VAT. An existing installation keeps its own amounts.
- "Check my installation", a bar with the usable range per battery, and a message when Steer is on but no battery is steered.
- The settings are now grouped by subject, in nine tiles, with a search field and only the lines that apply to you. Your settings stay; only the place changes. See [02 · The screen](docs/02-screen.md#settings).
- A button that changes more than one thing first shows what changes, from old to new. After a normal change you can tap **Undo** for about 10 seconds. A sensor you chose stays until you really choose another one.
- Under many settings you see what Pro knows for certain, such as the DSMR version of your smart meter. The first start also asks how many kWp your solar panels have together.
- **Contract and prices** is simpler: your supplier, the kind of contract (Dynamic, Variable or Fixed) and the start date. Below that you read in plain words what you pay and get back now, what changes on 1 January and what is still missing.
- With a dark theme, Pro is dark blue. Your theme itself does not change. If you prefer the colours of your theme, switch on **Follow the colours of Home Assistant** in System.
- **Report something** adds anonymous details that make a problem quick to find. You read them beforehand, you can leave them out, and you send the report yourself. See [05 · Troubleshooting](docs/05-troubleshooting.md#reporting).
- In the window Batteries every battery has a button **Settings** that brings you to the right battery at once.

### Changed

- Every explanation behind an (i) is written again in plain words, with an example. You only read what applies to you.
- For a Marstek Venus E that reports 12 % as its lowest charge, Pro counts with 11 % as the lowest charge instead of 12 %. A safety margin or reserve comes on top of that.
- The experiments "Car from home battery" and "Alternate batteries" are off by default. They are together in the new tile Experiments.

### Fixed

- At a low demand the batteries no longer all keep discharging, and the battery with the lowest power goes first.
- **Back to standard** at the taxes follows the table of your country again. Before, the energy tax became 0 and the VAT 21 %. If you used that button, use it once more.
- An iPhone no longer zooms in when you type in a field, and Back and the cross stay in view, below the clock.

All changes are in the [CHANGELOG](CHANGELOG.md) and the release notes of [1.2.2](docs/release-notes-1.2.2.md), [1.2.1](docs/release-notes-1.2.1.md) and [1.2.0](docs/release-notes-1.2.0.md).

## Installation

1. Home Assistant 2026.11 or newer: **Settings → Marketplace → Add from link** → `satscan1/batterijplan-pro` (connect your GitHub account if asked). Choose **Download**.
2. Restart Home Assistant, then go to Settings, Devices & services, **Add integration**, **Batterijplan Pro**.

Details and what you need: [01 · Installation](docs/01-installation.md).

## Documentation

| | |
|---|---|
| [What makes Pro so special?](docs/why-pro.md) | The six features of Pro |
| [01 · Installation](docs/01-installation.md) | What you need, installing, the first days |
| [02 · The screen](docs/02-screen.md) | What every screen shows and what you do |
| [03 · How it works](docs/03-how-it-works.md) | The plan, wear, several batteries, learning, safety |
| [04 · Maintenance and updating](docs/04-maintenance.md) | Updating, restarting, back-up, removing |
| [05 · Troubleshooting](docs/05-troubleshooting.md) | When something goes wrong, red messages, reporting |
| [06 · Contracts](docs/06-contracts.md) | Dynamic, fixed, countries and Flanders |
| [07 · Working with other SatScan apps via the EMS](docs/07-ems.md) | The EMS switch, EV-Control Pro and Battery Capacity Pro |
| [08 · Frequently asked questions](docs/08-faq.md) | Net metering, charging and discharging, batteries and meters |
| [09 · Connecting a Marstek Venus v3 or newer](docs/09-marstek-venus.md) | From the network cable to steering with Pro, step by step |
| [Roadmap](ROADMAP.md) | What is planned |

## Status

Run Pro in Shadow first, watch along for a few days and report what you notice via [Issues](https://github.com/satscan1/batterijplan-pro/issues).

Questions or want to talk? Join the [SatScan Discord](https://discord.gg/eASY4eu7rF).

Everything runs inside your own Home Assistant. The report page is for signed-in administrators only.

Pro is software. It does not replace the protection of your installation. You remain responsible for the right settings and a safe installation.

## License

Code: GPL-3.0 (`LICENSE`). Logo and icons: see `LICENSE-ICONS.md`.
