<p align="center"><img src="docs/logo.webp" width="320" alt="Batterijplan Pro"></p>

# Batterijplan Pro

<p align="center"><a href="https://github.com/satscan1/batterijplan-pro/releases"><img src="https://img.shields.io/github/v/release/satscan1/batterijplan-pro?include_prereleases" alt="Release"></a> <a href="https://hacs.xyz"><img src="https://img.shields.io/badge/HACS-Custom-orange" alt="HACS"></a> <a href="https://github.com/satscan1/batterijplan-pro"><img src="https://img.shields.io/github/stars/satscan1/batterijplan-pro?style=flat&logo=github" alt="Stars"></a> <a href="https://ko-fi.com/satscan"><img src="https://img.shields.io/badge/Ko--fi-satscan-FF5E5B?logo=kofi&logoColor=white" alt="Support me on Ko-fi"></a></p>

*Nederlands: [README.nl.md](README.nl.md) · Deutsch: [README.de.md](README.de.md)*

*Version 1.0.1*

Batterijplan Pro makes a plan for your home battery 24 to 48 hours ahead and adjusts it every quarter of an hour when needed. It keeps the meter near zero, and charges or discharges when that earns more.

<p align="center"><img src="docs/screenshots/en/01-main.webp" width="95%" alt="Batterijplan Pro: the main screen"></p>

The amounts in the picture are sample figures.

1. **Shadow / Steer**: in Shadow Pro calculates along and controls nothing. You switch it to Steer yourself.
2. **Connect to EMS**: the connection with other SatScan apps, on or off. The dot shows the state (grey, green, orange or red); tap it for the explanation.
3. **Buttons**: Meters, Earnings, Report, Advice, Settings and, on the right, Capacity. Each button opens a window.
4. **Status card**: EMS coupling, learning use, Zero Grid, next quarter and the car. The (i) behind a line explains it.
5. **Briefing and plan**: what is in the battery, what Pro does this quarter, what that earns compared with Zero Grid and why.
6. **Rules**: charging from the grid, holding, discharging, feeding in and the car.
7. **Where Pro steers**: the blocks in which the plan does something else than Zero Grid, with a colour per action and the price.
8. **Figures above the chart**: the price now and the electricity cost, what can still be saved and what is in the battery now.
9. **Chart**: price, solar forecast, the charge of Pro next to that of Zero Grid and the action per quarter. Point or tap for details.

<p align="center"><img src="docs/infographic-en.webp" width="100%" alt="Batterijplan Pro in ten points"></p>

## What it does

- **Zero Grid.** Keeps the meter as close to zero as possible: store solar and feed your house from the battery.
- **Smart charging and discharging.** Makes a plan 24 to 48 hours ahead, adjusts it every quarter of an hour when needed, and deviates from Zero Grid when that earns more, after the loss of the battery.
- **Learns your use.** Per hour of the day, and then keeps learning.
- **Include wear.** With the measured values of Marstek Capacity Monitor, or with an amount per kWh you fill in yourself.
- **Car and peak.** The battery does not discharge into your car while it charges; in Flanders Pro keeps your monthly peak low (peak shaving) for the capacity tariff.
- **Shows what it earns.** Per day, week, month, quarter and year, on top of Zero Grid.
- **Report and notifications.** A report page and messages on your phone when something is wrong.
- **Starts safely.** Shadow first; Pro steers only after your choice, and per battery after your confirmation.
- **Together with other SatScan apps.** Via the EMS with HESC and Marstek Capacity Monitor. Without those apps Pro works entirely on its own.

**Other screens**

<p align="center"><img src="docs/screenshots/en/02-meters.webp" width="48%" alt="Meters"> <img src="docs/screenshots/en/03-earnings.webp" width="48%" alt="Earnings"> <img src="docs/screenshots/en/04-advice.webp" width="48%" alt="Advice"> <img src="docs/screenshots/en/05-settings.webp" width="48%" alt="Settings"> <img src="docs/screenshots/en/06-capacity.webp" width="48%" alt="Capacity (experiment)"></p>

## New in 1.0.1

Marstek batteries are found through ESPHome and MQTT too, a fixed contract can have a feed-in price that follows the market, an optional maintenance charge keeps the battery in shape, the solar forecast is also read from Home Assistant, you can choose your own price sensors, and the earnings per day are corrected. See the [CHANGELOG](CHANGELOG.md) for all changes, and the [release notes](docs/release-notes-1.0.0.md) of the first release.

## Installation

1. Home Assistant 2026.11 or newer: **Settings → Marketplace → Add from link** → `satscan1/batterijplan-pro` (connect your GitHub account if asked). Choose **Download**.
2. Still on 2026.10? Use HACS: the three dots top right, **Custom repositories**, address `https://github.com/satscan1/batterijplan-pro`, category **Integration**. Then download.
3. Restart Home Assistant, then go to Settings, Devices & services, **Add integration**, **Batterijplan Pro**.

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
| [07 · Working with other SatScan apps via the EMS](docs/07-ems.md) | The EMS switch, HESC and Marstek Capacity Monitor |

## Status

Run Pro in Shadow first, watch along for a few days and report what you notice via [Issues](https://github.com/satscan1/batterijplan-pro/issues).

Everything runs inside your own Home Assistant. The report page is for signed-in administrators only.

Pro is software. It does not replace the protection of your installation. You remain responsible for the right settings and a safe installation.

## License

Code: GPL-3.0 (`LICENSE`). Logo and icons: see `LICENSE-ICONS.md`.
