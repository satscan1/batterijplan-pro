<!-- Release title: v1.2.0 — Changes ❄️ -->

## ❄️🎄 One layout. Every project. Welcome to SatScan's home. 🎄❄️

**Batterijplan Pro · v1.2.0 · the Christmas release, ready for 2027 🎁**

> ### 📅 Ready for the rules of 2027
> Net metering in the Netherlands stops on 1-1-2027, suppliers change what they pay for feed-in, and the energy tax changes. Pro calculates every quarter with the rules of its own day, and it never changes your contract by itself.

| 📅 **The change of year** | A plan made on 31 December already counts the quarters of 1 January with the rules of 2027. |
|---|---|
| ⚙️ **Settings per subject** | Nine tiles, a search field and only the lines that apply to you. Your settings stay; only the place changes. |
| 🏷️ **Supplier profiles from 2027** | New values for the Dutch suppliers and a new profile for Vattenfall. You decide whether you take them over. |
| 🧾 **Belgium, Germany and Austria** | Pro knows the energy tax of 2026 and 2027, and a new installation in Belgium starts with 6 % VAT. |
| ✅ **Check my installation** | Per part green, orange or red, and where to fix it. |
| 🔋 **The window Batteries** | A bar per battery shows the lowest and highest charge, the reserve, the safety margin and what is free to use. |
| 🧪 **Experiments** | A tile of its own for everything new that you can try. Off by default. |

### 📅 Net metering stops on 1-1-2027 (the Netherlands)
- Up to and including 31-12-2026 nothing changes: feed-in still gets the energy tax back up to your own consumption.
- From 1-1-2027 that ends. Your supplier then pays at least 50 % of the bare supply tariff until 2030.
- The profile Zonneplan follows its new rule by itself: feed-in is the bare market price without VAT. Between sunrise and sunset and up to 7,500 kWh a year, it is the market price plus 1.65 cents, plus 10 % when that total is positive. From 2027 up to and including 2029 it is at least half of the market price plus 1.65 cents, except in a quarter with a negative market price. The count of the 7,500 kWh starts again on 1 January.

### ⚙️ Settings: one tile per subject
- **Your settings stay as they are.** The new layout changes no value, only the place. Automations that use Pro's entities keep working.
- The three tabs Basic, Standard and Expert are gone. There are now nine tiles: Batteries, Contract and prices, Meter and solar, Control and rules, EV and large consumers, Notifications, Grid connection, System and Experiments.
- The tile Experiments shows everything new that you can try, each in its own block with a blue edge. The tile itself says how many are on.
- Each tile starts with what almost everyone needs. Under "More" is what you only need when your situation is different. Under "Pro does this itself" is what Pro fills in, with the value. More has a purple edge (you set it yourself), Pro does this itself is grey. Lines that do not belong to your country, contract or installation are hidden. In Contract and prices, "Show everything" at the very bottom shows them until you close the window.
- **Contract and prices asks only what Pro cannot know.** Your supplier, the kind of contract (Dynamic, Variable or Fixed) and the start date. Below that you read what you pay and get back now, what changes on 1 January, and what is still missing. Is a value of your supplier not right? Change it under "Is something not right?", and go back to the value of the supplier with one button per line. Is your supplier not in the list, then Pro says which values are still its own start values; "Yes, that is right" confirms one that happens to be correct.
- **Dark blue.** With a dark theme, Pro now has its own dark blue. Your theme itself does not change. Prefer your own colours? Switch on "Follow the colours of Home Assistant" in System, under More.
- The window Batteries has a button "Settings" per battery. It brings you to the right battery at once, and Back brings you back.
- The (i) of an explanation looks the same everywhere, and everything you have chosen has the same dark cyan colour.
- All explanations behind the (i) are written again in plain words, with an example. You only read what applies to you.
- You only see lines that can apply to your country, contract and installation, in all nine tiles.
- The label "own measurement" is gone from Settings. Only "via EMS" and "calculated by Pro" are still shown.
- The Advice window shows the safety margin that is set and how reliable the forecast is. It no longer proposes another margin.
- A green tick on a tile means that it is really in order.
- "Car charges: on/off sensor" also accepts a switch. Pro only reads it and never operates it. On must mean that the car is really charging; if a switch always stays on, choose the power sensor of your charger.
- A heat pump has its own heading in EV and large consumers. You see what it uses and it counts in the house use. Pro does not control anything with it (yet).
- Search at the top: type "reserve", "VAT" or "fuse" and you are at the right line at once.
- Choosing a sensor shows at most ten likely ones. "Search in all sensors" shows the rest. A sensor you chose stays until you really choose another one, also in the first start and when you switch between Power and On/off for the car.
- "Back to standard" now works per block, for example only the reserve. It is at the bottom of each tile and only shows what can be put back; the red block, which also erases what Pro learned for Zero Grid, is behind More. The sensors you chose, your supplier, the start date of your contract and the peak power of your panels stay.
- A button that changes several things in one go, such as "Back to standard", first shows what really changes, from old to new. Nothing happens before you tap Yes.
- A normal switch or plus and minus goes in at once, with Undo at the bottom of the window for about 10 seconds. Switching Steer off asks first.
- "All numbers" at a battery is one table: what applies now, the level where Pro stops discharging, the wear, the average real power and, with Battery Capacity Pro, the cycles, the real capacity and the health.
- A number that cannot be right is no longer sent: the field stays open and says what you can fill in. When it looks like another unit, Pro asks, for example "Do you mean 7.7 kWp (7,700 Wp)?". It never converts by itself.
- When Home Assistant refuses a change or the connection is gone, Pro says so. A value you typed is not lost when you close the window right away.
- On an iPhone, Back and the cross of every window stay below the clock and in view while you scroll.
- An iPhone no longer zooms in when you type in a field, and links and green texts are easier to read in the light theme.
- Everything is set in the app. The screen of Batterijplan Pro in Home Assistant itself only points to the app.
- A second line under many settings shows what Pro knows for certain, such as the make and model, how often your meter gives a new value, or until when the prices are known. When Pro does not know something for certain, it shows nothing.
- The DSMR version of your smart meter is shown when the integration of your meter gives it. If that sensor is switched off in the integration, there is a button "Switch on". Pro never switches it on by itself.
- New question in the first start when you have solar panels: how many kWp they have together. You may skip it. If you already use Pro, you do not get the first start again; you can fill it in at Settings, Meter and solar. Outside Germany it is only shown and changes nothing in what Pro calculates.
- The price difference to discharge is no longer a setting. Pro works it out itself: the measured loss of your battery plus 2 cents per kWh, plus wear if you let that count. You see it at Control and rules, under "Pro does this itself". The two old entities stay for your own automations, but have no effect. That was already so in the previous version.

**Where did it go?**
- Sensors: grid meter, solar and forecast are in Meter and solar, the charger and the heat pump are in EV and large consumers, the price source is in Contract and prices.
- Contract model: Contract and prices, Is something not right?
- Battery, Battery profiles and Battery and plan: Batteries.
- Rules, Away and Zero Grid: Control and rules.
- Fuse, phases and Flanders: Grid connection. Back-up and the EMS: System.
- "Car from home battery" with its night window, and "Alternate batteries": Experiments. "Too warm from" is not an experiment and is in Batteries, under More.

### 🏷️ Supplier profiles (as of 22-12-2026)
- New values from 1-1-2027 for Frank Energie (with Slim Terugleveren), Innova, Tibber, Vandebron, Eneco, Pure Energie, Energiek, Mega and Powerpeers. NextEnergy has no feed-in bonus any more for a home with a battery, and the bonus of Budget Thuis does not count for power from the battery. Vattenfall is new.
- Nothing changes silently. If you already use one of these profiles, Pro keeps your values and shows one message with what changes. You take it over with "Apply again", under "Is something not right?" in Contract and prices: until 31-12-2026 the old values still count, after that the new ones. A value you changed yourself afterwards always wins.
- With an amount that is not certain, the profile says so: the supplier does not publish it or sources differ about it. Compare it with your own contract.

### 🧾 VAT and energy tax per country
- A new installation in Belgium starts with the VAT of a household, 6 % (it was 21 %).
- Pro knows the energy tax per kWh of Belgium, Germany and Austria for 2026 and 2027. A new installation follows it every year by itself.
- "Back to standard" at the values Pro fills in itself makes the energy tax empty again, so Pro follows its own table, and sets the VAT of your country. Before, it set the tax to 0 and the VAT to 21 % everywhere. If you used that button in an earlier version, use it once more.
- An existing installation keeps the VAT and the energy tax it calculated with, and gets one message with the proposal. If the tax is already in your mark-up, leave it as it is.

### 🔋 Batteries
- Several batteries no longer all keep discharging at a low demand: Pro goes back to as few batteries as needed. A battery that gives less than asked (cold, nearly empty or nearly full) still gets help at once; Pro tries it again after a few minutes.
- When discharging, the battery with the lowest maximum power goes first. With batteries of equal power nothing changes.
- For a Marstek Venus E that reports 12 % as its lowest charge, or none, Pro counts with 11 % as the lowest charge instead of 12 %. A safety margin or reserve comes on top of that. When it stays at 12 %, that is fine: Pro counts it as empty until it is charged again and another battery takes over. A higher reported level counts, and your own value stays. Pro changes nothing in the battery itself.
- The lowest charge you set is exactly the lowest charge of that battery. The reserve and the safety margin come on top once. A line below the bar says how much that is now, for example "On top of that, Pro keeps 0.5 kWh reserve and 0.1 kWh safety margin." In earlier versions the window of a battery showed the reserve in that value, and plus or minus then stored it: if you changed the lowest charge while you had a reserve, check it once.

### ✅ Also new since 1.1.1
- "Check my installation" (above the tiles in Settings) looks at every part and says where to fix it.
- **Reporting a problem** is now much more useful. Under Report, Report something, Pro adds anonymous details that make a problem quick to find: no names, no sensor names, no addresses. You read them beforehand, you can leave them out, and you press send on GitHub yourself. No GitHub account? Copy the short summary for Discord. When you forget to fill in something, Pro brings you to that field.
- **Capacity** is easier to read: round numbers on the scale, the numbers of the newest period below the chart, and per period on one line whether your battery fits and what it earned. The figures are the same.
- No more holes in the big chart after a restart.
- When Steer is on but Pro steers no battery, the switch turns orange, and a message follows after 10 minutes with the reason.
- The experiments "Car from home battery" and "Alternate batteries" are off by default. An existing installation is switched off once, with a short message.
- All changes are in the [CHANGELOG](../CHANGELOG.md).

**Is everything working fine for you? Then there is no need to update right away.** Read the release notes and decide whether a release is worth it for your setup.

### ⬆ Updating
1. Update Batterijplan Pro in the Marketplace.
2. Restart Home Assistant.

🎄 **Merry Christmas and a sunny 2027!** ☀️ Thank you for all reports and ideas this year.

*Facts, only facts matter.* 🔋
