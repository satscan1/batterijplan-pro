<!-- Release title: v1.0.5 — The Next Day -->

## 🏠🧭 One layout. Every project. Welcome to SatScan's home.

**Batterijplan Pro · v1.0.5 · release**

> ### 💶 The right feed-in price
> With the price basis "All-in" the feed-in price was far too high, so Pro could feed in and charge again at the same price. That is fixed.

| 💶 **Feed-in price fixed** | With "All-in", Pro works the bare market price out first (issue #18). |
|---|---|
| 🔌 **Phase sensors found** | Pro looks at your grid meter in the energy settings of Home Assistant. |
| 📈 **Price of the past 24 hours** | The chart shows it, from the prices Pro keeps itself. |
| 💬 **SatScan Discord** | One server for all apps: [join](https://discord.gg/eASY4eu7rF). |

### ⚠️ Good to know
- **All-in:** fill in mark-up and energy tax. Pro tells you when both are 0.
- **Feed-in less often:** with "All-in" the plan can now feed in less than before. That is correct.

### 🔧 Fixes
- The feed-in price with the price basis "All-in" counted VAT and energy tax twice (issue #18).
- The guard per phase finds the phase sensors through the energy settings of Home Assistant, also when entities were renamed.

### ✨ Small things that make a difference
- Point at the past in the chart to see the price of that quarter.
- All changes are in the [CHANGELOG](../CHANGELOG.md).

### ⬆ Updating
1. Update Batterijplan Pro in the Marketplace.
2. Restart Home Assistant.

*Facts, only facts matter.* 🔋
