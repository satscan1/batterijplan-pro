<!-- Release title: v1.0.9 — The Next Day -->

## 🏠🧭 One layout. Every project. Welcome to SatScan's home.

**Batterijplan Pro · v1.0.9 · release**

> ### 🔧 Fixes and improvements
> Clearer prices, better steering of batteries and cards that are easier to read.

### 🔧 Fixes
- The cards start by themselves after a restart or an update; no Ctrl-R needed.
- The own purchase price sensor also counts for the coming quarters.
- A price forecast never counts as a price.
- A price source without a price for the current quarter is not used as a reserve. Without a price for today Pro says so (briefing, (i), report, message) and never shows a later day as now.
- The batteries of the integration that serves many brands (Voltdeer, Sunpura, Lunergy, AEG Solarcube, TSUN) are steered with the signed set point (plus charges, minus discharges), or else with the direction choice and the power slider. A hand-back writes 0 W and puts your work mode back.
- A battery that appears after Pro has started is picked up by itself.
- A sensor that only means "connected" is not proposed for "Car charges"; a warning appears when one is set.

### ✨ Improvements
- The report and the (i) at the price show which price source is read, with its first and last quarter.
- Easier to read on a light theme, past actions stay visible in a muted colour and a clearer "Now" line.
- Window Capacity: as wide as the window Earnings, a day counts from 80 % of its quarters, looking back at most 3 years (about 5 years are kept and exported).
- The manual answers "How does Pro find my batteries?".
- All changes are in the [CHANGELOG](../CHANGELOG.md).

**Is everything working fine for you? Then there is no need to update right away.** Read the release notes and decide whether a release is worth it for your setup.

### ⬆ Updating
1. Update Batterijplan Pro in the Marketplace.
2. Restart Home Assistant.

*Facts, only facts matter.* 🔋
