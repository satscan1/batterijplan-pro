<p align="center"><img src="docs/logo.webp" width="320" alt="Batterijplan Pro"></p>

# Batterijplan Pro

<p align="center"><a href="https://github.com/satscan1/batterijplan-pro/releases"><img src="https://img.shields.io/github/v/release/satscan1/batterijplan-pro?include_prereleases" alt="Release"></a> <a href="https://github.com/satscan1/batterijplan-pro"><img src="https://img.shields.io/github/stars/satscan1/batterijplan-pro?style=flat&logo=github" alt="Stars"></a> <a href="https://ko-fi.com/satscan"><img src="https://img.shields.io/badge/Ko--fi-satscan-FF5E5B?logo=kofi&logoColor=white" alt="Support me on Ko-fi"></a></p>

*Nederlands: [README.nl.md](README.nl.md) · Deutsch: [README.de.md](README.de.md)*

*Version 1.0.8*

Batterijplan Pro steers your home battery. Pro makes a plan as far ahead as the energy prices are known, takes your house use and the solar forecast into account, and adjusts the plan per quarter of an hour when needed. Besides that it keeps learning your house use and the Zero Grid control on the P1 meter.

<p align="center"><img src="docs/screenshots/en/01-overzicht-uitleg.webp" width="95%" alt="Batterijplan Pro: the main screen with numbers"></p>

The amounts in the picture are sample figures.

1. **Steer**: Shadow or Steer (orange = waiting for batteries).
2. **Connect to EMS**: the coupling with other SatScan apps.
3. **Buttons**: Meters, Earnings, Report, Advice, Settings and Capacity.
4. **Status card**: does Pro get more out of the battery than Zero Grid?
5. **Briefing and plan**: what Pro does, what it brings and why.
6. **Rules**: what Pro may and may not do.
7. **Where Pro steers**: where the plan differs from Zero Grid.
8. **Price now** (per kWh, without fixed costs) and the electricity cost.
9. **Still to save** compared with Zero Grid.
10. **In the battery now**.
11. **Chart**: 24 hours back and the plan ahead.
12. **Bar per quarter**: what Pro does.

Each screen is explained in [02 · The screen](docs/02-screen.md).

<p align="center"><img src="docs/infographic-en.webp" width="100%" alt="Batterijplan Pro in ten points"></p>

## What it does

- **Zero Grid.** Keeps the meter as close to zero as possible: store solar and feed your house from the battery.
- **Smart charging and discharging.** Makes a plan as far ahead as the energy prices are known, adjusts it per quarter of an hour when needed, and leaves Zero Grid when that brings more, after the loss of the battery.
- **Learns your use.** Per hour of the day, and then keeps learning.
- **Include wear.** With the measured values of Marstek Capacity Monitor, or with an amount per kWh you fill in yourself.
- **Car and peak.** The battery does not discharge into your car while it charges; in Flanders Pro keeps your monthly peak low (peak shaving) for the capacity tariff.
- **Shows what it earns.** Per day, week, month, quarter and year, on top of Zero Grid.
- **Report and notifications.** A report page and messages on your phone when something is wrong.
- **Guards your fuse.** Per phase, and relieves a phase that threatens to get too full.
- **Several brands side by side.**
- **Starts safely.** Shadow first; Pro steers only after your choice, and per battery after your confirmation.
- **Together with other SatScan apps.** Via the EMS with EV-Control Pro and Marstek Capacity Monitor. Without those apps Pro works entirely on its own.

**Other screens**

<p align="center"><img src="docs/screenshots/en/14-meters.webp" width="48%" alt="Meters"> <img src="docs/screenshots/en/11-opbrengst.webp" width="48%" alt="Earnings"> <img src="docs/screenshots/en/12-advies.webp" width="48%" alt="Advice"> <img src="docs/screenshots/en/03-standaard.webp" width="48%" alt="Settings"> <img src="docs/screenshots/en/07-batterijprofielen.webp" width="48%" alt="Battery profiles"> <img src="docs/screenshots/en/13-capaciteit.webp" width="48%" alt="Capacity (experiment)"></p>

## New in 1.0.8

- New: more batteries are recognised and steered: EcoFlow STREAM, MyGrid ModuleTwo, Homevolt and GoodWe (limited: charging and discharging at a fixed speed, power cannot be set).
- Change: the table of the sources shows the real price source; the app that publishes the charging session is called EV-Control Pro; the switch in the window Charger / car has a plain name; the safety margin has an (i).
- New: the window Capacity has a choice of days, weeks, months, quarters or a year, tiles per period and an export of every stored day (CSV). Pro also learns before the battery is there.
- Fix: the line "EMS available" stays inside the window Sensors; after you chose the version of a Venus E the question is gone.

All changes are in the [CHANGELOG](CHANGELOG.md) and the [release notes](docs/release-notes-1.0.8.md).

## Installation

1. Home Assistant 2026.11 or newer: **Settings → Marketplace → Add from link** → `satscan1/batterijplan-pro` (connect your GitHub account if asked). Choose **Download**.
2. Restart Home Assistant, then go to Settings, Devices & services, **Add integration**, **Batterijplan Pro**.

Details and what you need: [01 · Installation](docs/01-installation.md).

## Documentation

| | |
|---|---|
| [01 · Installation](docs/01-installation.md) | What you need, installing, the first days |
| [02 · The screen](docs/02-screen.md) | What every screen shows and what you do |
| [03 · How it works](docs/03-how-it-works.md) | The plan, wear, several batteries, learning, safety |
| [04 · Maintenance and updating](docs/04-maintenance.md) | Updating, restarting, back-up, removing |
| [05 · Troubleshooting](docs/05-troubleshooting.md) | Why Pro does not do something, red messages, reporting |
| [06 · Contracts](docs/06-contracts.md) | Dynamic, fixed, countries and Flanders |
| [07 · Working with other SatScan apps via the EMS](docs/07-ems.md) | The EMS switch, EV-Control Pro and Marstek Capacity Monitor |
| [Roadmap](ROADMAP.md) | What is planned |

## Status

Run Pro in Shadow first, watch along for a few days and report what you notice via [Issues](https://github.com/satscan1/batterijplan-pro/issues).

Questions or want to talk? Join the [SatScan Discord](https://discord.gg/eASY4eu7rF).

Everything runs inside your own Home Assistant. The report page is for signed-in administrators only.

Pro is software. It does not replace the protection of your installation. You remain responsible for the right settings and a safe installation.

## License

Code: GPL-3.0 (`LICENSE`). Logo and icons: see `LICENSE-ICONS.md`.
