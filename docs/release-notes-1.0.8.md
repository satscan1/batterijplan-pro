<!-- Release title: v1.0.8 — The Next Day -->

## 🏠🧭 One layout. Every project. Welcome to SatScan's home.

**Batterijplan Pro · v1.0.8 · release**

> ### 🔋 More batteries, step by step
> EcoFlow STREAM, MyGrid ModuleTwo, Homevolt and GoodWe (limited) are recognised and steered now.

| 🔋 **EcoFlow STREAM** | The set point and the control mode: Pro hands control over and gives it back. |
|---|---|
| 🔋 **MyGrid ModuleTwo** | Over MQTT: a set point in W (plus is charging). Choose "Home Assistant control" in the MyGrid app first. A hand-back always writes 0. |
| 🔋 **Homevolt** | Local mode, battery mode and power. Pro puts local mode back the way you had it. |
| 🔋 **GoodWe** | Limited: charging and discharging at a fixed speed through the operation mode (eco charge, eco discharge, general); the power cannot be set. |

### ⚠️ Good to know
- **EcoFlow:** the sign of the set point is not given: Pro asks you to choose it before it steers.
- **Nothing is steered without you:** every battery needs your confirmation first.

### 📊 Capacity, and learning without a battery
- The window **Capacity** has the build of the window Earnings: choose days, weeks, months, quarters or a year; the chart and the totals follow your choice; one tile per period, trend first, newest first.
- Under the tiles you export every stored day (about 5 years) to a spreadsheet (CSV) to look back at how it went.
- **Learning without a battery:** Pro learns your house use before the battery is there (the battery counts as 0 W), and the window Capacity already shows something.

### 🔧 Fixes
- The line "EMS available" in the window Sensors stays inside the window.
- After you chose the version of a Venus E the question is gone: it shows "Version: v2 (chosen by you)" with a button to change it.

### ✨ Small things that make a difference
- The table of the sources shows the real price source (the EMS, Nord Pool or the sensor itself).
- The app that publishes the charging session is called EV-Control Pro in every text.
- The switch in the window Charger / car has a plain name, and the safety margin has an (i).
- All changes are in the [CHANGELOG](../CHANGELOG.md).

### 🔋 What is next

The coming releases are all about supporting more home batteries, step by step: each release adds new brands and integrations.

**Is everything working fine for you? Then there is no need to update right away.** Read the release notes and decide whether a release is worth it for your setup.

### ⬆ Updating
1. Update Batterijplan Pro in the Marketplace.
2. Restart Home Assistant.

*Facts, only facts matter.* 🔋
