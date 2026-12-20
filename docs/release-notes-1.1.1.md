<!-- Release title: v1.1.1 — Elevation -->

## 🏠🧭 One layout. Every project. Welcome to SatScan's home.

**Batterijplan Pro · v1.1.1 · release**

> ### 🌡️ Batteries that share the work when it gets warm, and a message when one stops listening
> Batteries alternate on temperature, Pro shares what it knows about each battery with the other apps of the suite, and a battery that does not follow Pro tells you.

| 🌡️ **Alternate on temperature** | A battery that gets too warm is relieved: the others take over its work. |
|---|---|
| 🔗 **Connect to EMS** | Per battery Pro shares its profile and its cell temperature, and reads capacity and cycles of Battery Capacity Pro through the device. |
| 🔔 **A battery that does not follow Pro** | A new message, with its own switch, when a steered battery does something other than Pro asks. |
| 🎛️ **Control mode stays on** | A steered battery keeps its control mode on at rest too. |
| 💶 **A fairer message** | The message "more expensive than Zero Grid" counts the value of the charge you stored. |

### 🌡️ Alternate on temperature
- In the tile "Alternate batteries" (Expert) you set "Too warm from": 30 to 45 °C, standard 35. It shows with at least two batteries that Pro may steer, one of them with a temperature sensor.
- A battery that gets warmer than that limit is relieved: the other steered batteries take over its work, also a battery without a sensor. It comes back below the limit minus 5 degrees and there are at least 30 minutes between two changes.
- A battery without a sensor is never sent away because of temperature. When all batteries with a sensor are too warm, a battery without a sensor leads first, else the coolest.
- Pro never delivers less because of it: when the demand is too large, the batteries keep working together.
- The window Batteries shows the cell temperature per battery (or "no sensor") and "relieved: too warm". The tile "Balance the wear" is called "Alternate batteries" now.

### 🔗 Connect to EMS
- Per battery Pro shares its profile (what it is, which entities it uses, what can be measured, capacity, warranty, whether Pro steers it and how) and its cell temperature with the other apps of the suite.
- Pro reads the capacity and the cycles of Battery Capacity Pro through the device instead of through the short name.
- The text of the tile says what Pro shares and reads, and the list "Found" shows the names of the apps of the suite.

### 🎛️ Control mode and a new message
- A battery that Pro steers keeps its control mode on while it rests or holds (the RS485 control of a Marstek, the manual switch, the work mode of other brands). Before, the mode was only set while charging or discharging, so a battery with its control mode off followed its own mode or its CT while Pro showed "steered, rest". Handing a battery back is unchanged.
- New message "Battery does not follow Pro", with its own switch under Notifications: a steered battery that charges or discharges more than 150 W differently from what Pro asks, also at rest, for 5 minutes. The text asks whether a CT, the app of the maker or another regulation is switched on, and a message follows when it is over. The report shows it in the actions.

### 💶 Zero Grid message
- The message "Pro is more expensive than Zero Grid" counts the value of the charge you stored, so a day on which Pro kept charge in the battery no longer looks more expensive. The threshold is 0.25 euro for the past two days together.
- All changes are in the [CHANGELOG](../CHANGELOG.md).

**Is everything working fine for you? Then there is no need to update right away.** Read the release notes and decide whether a release is worth it for your setup.

### ⬆ Updating
1. Update Batterijplan Pro in the Marketplace.
2. Restart Home Assistant.

*Facts, only facts matter.* 🔋
