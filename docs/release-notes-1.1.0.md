<!-- Release title: v1.1.0 — Elevation -->

## 🏠🧭 One layout. Every project. Welcome to SatScan's home.

**Batterijplan Pro · v1.1.0 · release**

> ### 🔋 Every battery in view, and the car from the home battery
> A window per battery, a car that can take energy from the home battery at night (experiment), and a solar forecast that learns from the day.

| 🔋 **Window Batteries** | Per battery the charge level, the power now, the maximum power and a strip with what it did. |
|---|---|
| 🚗 **Car from home battery** | An experiment: Pro releases what the car may take from the home battery at night. The house always goes first. |
| ☀️ **A forecast that learns** | When the sun stays behind or ahead of the forecast, Pro scales the rest of the day along. |
| 🛡️ **Dynamic reserve** | The minimum reserve follows the sun of tomorrow: more when it is dull, less when it is bright. |
| 📋 **An easier report** | A status on top, coloured buttons and one plain sentence per part. |

### 🔋 The window Batteries
- It sits next to Meters and shows each battery on its own: the charge level, the power now (plus is charging, minus is discharging), the maximum charge and discharge power, and whether Pro steers the battery or only watches.
- Under each battery is a thin strip over 5 or 30 minutes with what Pro asked and what the battery delivered: charging, discharging, rest or stop.
- Clear colours, a thin strip and a grid of up to three columns for many batteries. "Steered" has the green of the Steer switch, "Shadow" is grey and "Offline" is red.
- With a dynamic reserve the window also says "Reserve tonight x % (tomorrow y kWh of sun expected)".

### 🚗 Car from the home battery (experiment)
- Pro works out how much the car may take from the home battery during the off-peak hours of the night: after the house and before selling, and only what the sun brings back the next day and what earns more than it costs.
- With the experiment on and Pro on Steer, the home battery really discharges for the house and the car in the quarters in which EV-Control Pro plans the car from it. The house goes first and Pro stops when the released kWh are used up.
- The window shows what is free for the car, the highest power, from which price it pays off, the content above the lowest level, the house until the sun and what the sun fills up tomorrow. When nothing is released it says why.
- The night follows your own off-peak hours, for every contract, instead of a fixed 23:00-07:00.

### ☀️ Solar forecast and prices
- The solar forecast is scaled along with the measurement of the day, within limits. The big chart shows the sun of today (orange) next to the forecast (purple), the adjusted forecast as a dotted line and the solar so far and expected under the costs.
- Pro compares the feed-in price of your supplier with its own calculation and tells you in the report when the difference stays. It knows saldering: the energy tax back that your supplier does not show is not a difference.
- After a restart or an update the gap in the charts is filled from the history of Home Assistant, as far as it is there.

### 🛡️ Reserve, being away and batteries
- **Minimum reserve: fixed or dynamic.** Fixed (the standard) keeps your number. Dynamic sets the reserve every evening at the start of the off-peak hours: plenty of sun tomorrow gives 0.3 times your number, almost no sun 1.2 times. With the peak rule (Flanders) peak shaving always goes first and may use the reserve.
- **Away can be given afterwards.** Days that are over stay out of what Pro learns and the house profile is built again without them.
- As few batteries as possible work together, always; the switch "Alternate batteries" only decides which one leads. A battery with a low maximum power works nearly to that maximum before the next one joins.
- Two new profiles: the HomeWizard Plug-In Battery and the Hoymiles MS-A2 (read only).

### 📋 The report
- It starts with a status: "Everything works", or one line per problem with a button that jumps to that part.
- The buttons at the top turn orange (have a look) or red (a fault); one plain sentence per part, and the technical parts are folded under "For support".
- The table per day starts with the last 7 days, and the report shows the same solar numbers as the main card.

### ✨ Small things that make a difference
- "Steer" has the green of the switch everywhere.
- The window Capacity is a plain button now, no longer an experiment.
- In the window Car from the home battery the labels are "Pays off from" and "Why".
- The line "EMS connection" ignores a fault of an experiment that only watches.
- Only a real new firmware version of a battery makes Pro measure its reaction time again, no longer a recompilation of the same version.
- The manual tells what to do with the Marstek app when Pro steers: do not set it to manual, change nothing else.
- The settings of the solar forecast say that Pro uses the forecast per half hour of that sensor.
- The message about Pro being more expensive than Zero Grid speaks of the past two days.
- All changes are in the [CHANGELOG](../CHANGELOG.md).

### 🔧 Fixes
- Filling the gap after a restart waits until the recorder is ready and tries again, and it also fills the bars with what Pro did.
- The check of the feed-in price no longer reports the energy tax back as a difference.
- The report section about the solar forecast takes a fresh look instead of the last plan.

**Is everything working fine for you? Then there is no need to update right away.** Read the release notes and decide whether a release is worth it for your setup.

### ⬆ Updating
1. Update Batterijplan Pro in the Marketplace.
2. Restart Home Assistant.

*Facts, only facts matter.* 🔋
