<p align="center"><img src="docs/images/logo.png" width="200" alt="Batterijplan Pro"></p>

<p align="center"><a href="https://github.com/satscan1/batterijplan-pro/releases"><img src="https://img.shields.io/github/v/release/satscan1/batterijplan-pro?include_prereleases" alt="Release"></a> <a href="https://github.com/satscan1/batterijplan-pro"><img src="https://img.shields.io/github/stars/satscan1/batterijplan-pro?style=flat&logo=github" alt="Stars"></a> <a href="https://ko-fi.com/satscan"><img src="https://img.shields.io/badge/Ko--fi-satscan-FF5E5B?logo=kofi&logoColor=white" alt="Support me on Ko-fi"></a></p>

# Batterijplan Pro

*Nederlands: [README.nl.md](README.nl.md) · Deutsch: [README.de.md](README.de.md)*

*Version 1.2.3*

Batterijplan Pro steers your home battery. Pro makes a plan as far ahead as the energy prices are known, takes your house use and the solar forecast into account, and adjusts the plan per quarter of an hour when needed. Besides that it keeps learning your house use and the Zero Grid control on the P1 meter.

✨ **[What makes Pro so special?](docs/why-pro.md)** Read the six features →

<p align="center"><img src="docs/images/infographic-en.webp" width="100%" alt="Batterijplan Pro in ten points"></p>

## What Batterijplan Pro does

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

## What you see

<p align="center"><img src="docs/images/overview-numbered-en.webp" width="95%" alt="Batterijplan Pro: the main screen with numbers"></p>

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

**Other screens**

**Settings.** Nine tiles, a search field and only the lines that apply to you. Every tile shows at a glance how things stand, and the line at the top says whether your installation is in order.

<p align="center"><img src="docs/screenshots/en/02-basis.webp" width="95%" alt="Settings in nine tiles"></p>

<p align="center"><img src="docs/screenshots/en/14-meters.webp" width="48%" alt="Meters"> <img src="docs/screenshots/en/11-opbrengst.webp" width="48%" alt="Earnings"> <img src="docs/screenshots/en/12-advies.webp" width="48%" alt="Advice"> <img src="docs/screenshots/en/03-standaard.webp" width="48%" alt="Contract and prices"> <img src="docs/screenshots/en/07-batterijprofielen.webp" width="48%" alt="Settings, model and version per battery"> <img src="docs/screenshots/en/13-capaciteit.webp" width="48%" alt="Capacity"></p>

## New in 1.2.3

### New

- You can **pause** a battery and keep your data. Pro then does not steer it, does not count on it and sends no messages about it, not even when it is unplugged. With **Resume** it takes part again.
- **Indevolt** and **EcoFlow PowerOcean**: Pro can charge, discharge and hold them. The PowerOcean only when it is your only battery.
- Does your smart meter have a separate sensor for feed-in? Pro finds it, or you choose it yourself.
- **Share your battery profile**: if Pro does not know your battery well yet, Pro asks whether you want to share its profile. You read everything first and send it yourself.
- Marstek over Modbus: you see how good the connection is. With the Venus A and D, solar panels on the battery count as solar.

### Changed

- **Price difference** shows own use and feeding in separately, each with the price that really counts.
- Green in the chart is now called **own use**.

### Fixed

- Quarter-hours around a restart are no longer lost.
- With Zonneplan, the quarter-hour in which the sun rises now gets the daytime bonus.

All changes are in the [CHANGELOG](CHANGELOG.md) and the [release notes of 1.2.3](docs/release-notes-1.2.3.md).

## What you need

- Home Assistant 2026.11 or newer.
- A home battery that Pro can find in Home Assistant. Pro recognises the common brands and asks you for what is missing.
- A sensor with the power of your grid meter (plus = import, minus = feed-in).
- Your contract: dynamic (with a price sensor) or fixed. A solar forecast is optional.

Battery Capacity Pro and EV-Control Pro are not needed, but they work together with Pro: see [07](docs/07-ems.md).

## Installation

1. Home Assistant 2026.11 or newer: **Settings → Marketplace → Add from link** → `satscan1/batterijplan-pro` (connect your GitHub account if asked). Choose **Download**.
2. Restart Home Assistant, then go to Settings, Devices & services, **Add integration**, **Batterijplan Pro**.
3. Run Pro in **Shadow** first and watch along for a few days. Then you set it to **Steer** yourself.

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
| [06 · Frequently asked questions](docs/06-faq.md) | Net metering, charging and discharging, batteries and meters |
| [07 · Working with other SatScan apps via the EMS](docs/07-ems.md) | The EMS switch, EV-Control Pro and Battery Capacity Pro |
| [08 · Contracts](docs/08-contracts.md) | Dynamic, fixed, countries and Flanders |
| [09 · Connecting a Marstek Venus v3 or newer](docs/09-marstek-venus.md) | From the network cable to steering with Pro, step by step |
| [Roadmap](ROADMAP.md) | What is planned |

## Questions and problems

Report it on [GitHub Issues](https://github.com/satscan1/batterijplan-pro/issues), or ask on [Discord](https://discord.gg/eASY4eu7rF).

Everything runs inside your own Home Assistant. The report page is for signed-in administrators only.

Pro is software. It does not replace the protection of your installation. You remain responsible for the right settings and a safe installation.

## Support this project

Do you like Batterijplan Pro? Give it a ⭐ on GitHub, so others can find it too. Want to do more? Support me on [Ko-fi](https://ko-fi.com/satscan).

## License

Code: [GPL-3.0](LICENSE). Logo and pictures: see [LICENSE-ICONS.md](LICENSE-ICONS.md).
