<!-- Release title: v1.0.7 — The Next Day -->

## 🏠🧭 One layout. Every project. Welcome to SatScan's home.

**Batterijplan Pro · v1.0.7 · release**

> ### 🔋 More batteries, and a battery you can read says so honestly
> Batteries of the integration that serves many brands are steered now. A battery Pro cannot steer yet says so, with the reason.

| 🔋 **Many brands, one profile** | Voltdeer, Sunpura, Lunergy, AEG Solarcube, TSUN and more: every device is its own battery. |
|---|---|
| 🕵️ **Pro proposes** | For a battery Pro does not know, Pro looks at all entities of the device and proposes the control entities. You only confirm. |
| ☀️ **Solar of the past 24 hours** | In the chart, next to the energy prices of the past 24 hours. |
| 🔎 **Search in every list** | All power sensors (W/kW), no limit of 12. |

### ⚠️ Good to know
- **Your work mode:** Pro keeps the mode you had (for example the AI mode or Manual) before its first command and puts back exactly that one. Pro never keeps a mode it caused itself.
- **A stack of batteries:** only the master can be steered. The other batteries are read only, and the battery window says so.
- **Nothing is steered without you:** after "Accept the proposal" you still choose the sign of the set point and set the battery to Yes.
- **Reporting a new device:** the list of all entities of the device is anonymous (no names, no ids). If it is too long for the link, it is on your clipboard after opening: paste it into the empty block.

### 🔧 Fixes
- With a single small battery Pro stopped at about 14%. The empty margin scales with the battery now, and the explanation says Pro follows the lower limit of the battery itself.
- A battery that can only be read no longer says "Pro may steer this battery: Yes" or "steers along". The window title names the right brand.

### ✨ Small things that make a difference
- The solar yield of the past 24 hours is drawn dimmed in purple, left of the Now line.
- All changes are in the [CHANGELOG](../CHANGELOG.md).

### 🔋 What is next

The coming releases are all about supporting more home batteries, step by step: each release adds new brands and integrations.

**Is everything working fine for you? Then there is no need to update right away.** Read the release notes and decide whether a release is worth it for your setup.

### ⬆ Updating
1. Update Batterijplan Pro in the Marketplace.
2. Restart Home Assistant.

*Facts, only facts matter.* 🔋
