<!-- Release title: v1.0.6 — The Next Day -->

## 🏠🧭 One layout. Every project. Welcome to SatScan's home.

**Batterijplan Pro · v1.0.6 · release**

> ### 🔋 Your battery gets its own mode back
> A Marstek that Pro steers over its local interface was always left on "Auto". Pro now puts back the mode you had.

| 🔋 **Your own mode back** | AI, Manual or Auto: as it was before Pro's first command. |
|---|---|
| 🌙 **Your own off-peak hours** | Day and night contract: the standard of your country, or for example off-peak from 21:00. |
| 💬 **SatScan Discord** | A button next to the report button: [join](https://discord.gg/eASY4eu7rF). |

### ⚠️ Good to know
- **Manual:** the local interface has one way to choose this mode, and it sets the first time slot of your manual schedule to the whole week at 0 W. Check that slot after Pro hands the battery back.
- **No mode kept:** Pro chooses none; its command ends by itself within 5 minutes.
- **After updating:** a mode that an earlier version already set to "Auto" stays "Auto". Switch Pro to Shadow, choose your mode, wait until Home Assistant shows it (up to 5 minutes), then switch to Steer again.

### 🔧 Fixes
- Handing back a battery steered with a time-limited power command always chose "Auto".

### ✨ Small things that make a difference
- The off-peak hours are under Settings, Contract.
- All changes are in the [CHANGELOG](../CHANGELOG.md).

### ⬆ Updating
1. Update Batterijplan Pro in the Marketplace.
2. Restart Home Assistant.

*Facts, only facts matter.* 🔋
