<!-- Release title: v1.2.3 — Changes · pause a battery and keep your data -->

## 🏠🧭 One layout. Every project. Welcome to SatScan's home.

**Batterijplan Pro · v1.2.3 · release**

> ### ⏸️ Pause a battery and keep your data
> Maintenance, or a battery you do not need this winter? Pause it. Your settings, figures and history are kept. Pro leaves it alone, plans without it and sends no messages about it.

| ⏸️ **Pause a battery** | One button, and all data of the battery is kept. |
|---|---|
| 💶 **Clearer prices** | Own use and feeding in each have their own sum, with the price that really counts. |
| 🔋 **Indevolt and EcoFlow PowerOcean** | Pro can now charge, discharge and hold them. |
| 🔌 **Separate sensor for feed-in** | Pro finds it at your smart meter, or you choose it yourself. |
| 🤝 **Share your battery profile** | Help others with the same battery. You read everything first and send it yourself. |

### ⏸️ Pause a battery
- Open Settings, choose the **Batteries** tile and press **Pause** at the battery.
- The battery then follows its own mode. Is it unplugged? Then Pro stays quiet too.
- With **Resume** it takes part again. Pro never does that by itself.

### 💶 Clearer prices
- **Price difference** now shows two sums. For own use, what counts is the price you would otherwise pay. For feeding in, what counts is what your supplier pays you.
- Where Pro feeds in, you now see the feed-in price.
- You see the conversion loss, the minimum gain of 2 cents and any wear separately.
- Green in the chart is now called **own use** instead of "discharge".

### 🔋 Batteries
- **Indevolt:** Pro recognises it through the official integration of Home Assistant and steers it after you confirm.
- **EcoFlow PowerOcean:** Pro steers it when it is your only battery. Next to another battery Pro only reads it. Set the control mode to Modbus in the EcoFlow app first.
- We do not have an Indevolt or a PowerOcean ourselves. Keep an eye on it the first days and tell us what you see.
- **A make that is new to Pro** is checked first: charge briefly, discharge briefly, stop. If something is wrong, you read what it is.
- **Set power:** if your battery does not pass on its set power, Pro measures it and uses it as the limit.
- **Marstek over Modbus:** you see how good the connection is: good, poor or lost.
- **Marstek model:** Pro now also reads the model from your choice in the integration. The model shown can change, and with it the capacity and the lowest charge. Take a look in Settings, under the **Batteries** tile.
- **Marstek Venus A and D:** solar panels connected to the battery now count as solar.

### 🔌 Smart meter and Zonneplan
- Does your meter have a separate sensor for feed-in, for example with Tibber? Pro finds it, or you choose it.
- Pro tells you when feed-in is probably missing.
- **Zonneplan:** the quarter-hour in which the sun rises now gets the daytime bonus. What you fed in this year before Pro is filled in from Zonneplan's own sensor.

### 🤝 Share your battery profile
- For a battery that Pro does not know yet, or that needs more experience from practice, Pro asks whether you want to share its profile.
- Pro sends nothing by itself. You open the form on GitHub or copy the text for Discord.
- Only administrators see the question. **Do not ask again** stops it for that type.

### 🔧 Fixes
- **After a restart:** quarter-hours that fall in a restart are no longer lost. Pro fills them in from the history of Home Assistant, and they count in the comparison.
- The report mentions quarter-hours that do not count calmly, and names the right day for Zero Grid.
- **Dark theme:** the board no longer stays dark grey when Home Assistant reports the theme late.

All changes are in the [CHANGELOG](https://github.com/satscan1/batterijplan-pro/blob/main/CHANGELOG.md).

**Is everything working fine for you? Then there is no need to update right away.** Read the release notes and decide whether a release is worth it for your setup.

### ⬆ Updating
1. Update Batterijplan Pro in the Marketplace.
2. Restart Home Assistant.

*Facts, only facts matter.* 🔋
