<!-- Release title: v1.0.2 — The Next Day -->

## 🏠🧭 One layout. Every project. Welcome to SatScan's home.

**Batterijplan Pro · v1.0.2 · release**

> ### 🔋 The Next Day: your home battery plans ahead
> Pro makes a plan as far ahead as the energy prices are known, takes your house use and the solar forecast into account, and adjusts the plan per quarter of an hour when needed. Besides that it keeps learning your house use and the Zero Grid control on the P1 meter.

| ⚡ **Phase guard** | Guards your main fuse per phase and actively relieves a phase that threatens to get too full. |
|---|---|
| 📈 **Looks back** | The chart shows the past 24 hours next to the plan. |
| 🔋 **More batteries found** | More ways of recognising a battery, and several brands side by side. |
| 🧳 **Away** | Away for 1 to 21 days: Pro does not learn from those days and plans for an empty house. |
| 🚗 **Car and prices** | The house can run on the battery while the car charges from the grid, and more price sources are read. |

### ⚠️ Good to know
- **Anker SOLIX:** use the **official Anker SOLIX integration**. Over Modbus Pro only reads the battery; steering over Modbus follows after a field test.
- **Pro may steer:** a battery Pro found by itself is only steered after your confirmation.
- **Home Assistant:** 2026.11 or newer is needed.

### ⚡ Phase guard
- A phase per battery: 1, 2, 3 or "Don't know", and then Pro finds it with a short test step.
- Choose the main fuse and the number of phases.
- Above 95 % of the main fuse the batteries on that phase stop charging and discharge as much as needed; with too much feed-in the other way round. This goes before the plan.
- It only works for batteries whose phase is known. Your installation stays the first protection: put batteries on their own circuit or set the allowed power in the app of the manufacturer.

### 🚗 Car and prices
- Car charges: the new choice **House from the battery**.
- A factor on the market price, separately for import and feed-in.
- More price sources, including Zonneplan.

### ✨ Small things that make a difference
- The charge level in % in the chart and under "In the battery now".
- The top of the dashboard says what Pro still misses.
- Minus and plus buttons beside the sliders on a phone.
- The Sensors window has two columns on a wide screen.
- All changes are in the [CHANGELOG](../CHANGELOG.md).

### 🔧 Fixes
- The window of equal batteries wrote a choice on the second tab to the first battery.
- The Yes/No buttons "Pro may steer this battery" show again.
- A missing price source or solar sensor no longer leaves you without a plan unnoticed.
- Handing a battery back restores the settings it had before Pro.

### ⬆ Updating
1. Update Batterijplan Pro in the Marketplace and restart Home Assistant.
2. Check under Settings, Standard, Grid connection your number of phases and main fuse.
3. Under Battery profiles, choose the version of a battery when it says "version unknown".

*Facts, only facts matter.* 🔋
