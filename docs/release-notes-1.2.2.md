<!-- Release title: v1.2.2 — Changes · maintenance that really empties and fills -->

## 🏠🧭 One layout. Every project. Welcome to SatScan's home.

**Batterijplan Pro · v1.2.2 · release**

> ### 🔋 A real maintenance round: first empty, then full
> Pro runs your battery down to its lowest level and then charges it to 100 %, at the moment that costs you the least.

| 🔋 **Maintenance charge** | First empty, then full. Your cells stay balanced and the battery knows better how full it is. |
|---|---|
| 🔁 **One at a time** | With more batteries they take turns. The others keep working for your house. |
| 🔎 **Let Pro recognise it** | One button for a battery you added yourself and that Pro can steer. |
| ⚡ **Victron and EcoFlow STREAM** | Victron keeps following Pro, and STREAM has a profile of its own. |
| 🙋 **Pro asks first** | Something else changed your battery? Pro stops, tells you what happened and asks whether it may steer again. |

### 🔋 Maintenance charge
- Emptying goes to your house first and the rest to the grid, at the moment that pays the most. It is usually done within 12 hours.
- Then Pro charges to 100 % at the cheapest moment: with the sun, from the grid, or both.
- Your minimum reserve and highest level do not apply during the round. After that they do again.
- Did it happen by itself in the period you chose? Then Pro does nothing.
- If Pro may not feed in, the power only goes to your house.
- With peak shaving in Flanders your reserve for peaks stays available. If other batteries cannot hold it, Pro only charges the battery full.
- It is off by default. To switch it on, open Settings, choose the **Batteries** tile and open **More** there.

### 🙋 When something else steers
- Moved a power by accident, or did an automation change your battery? Pro stops steering and says what changed, on your phone and on the overview.
- After 10 quiet minutes Pro asks: may I steer again? Yes, and Pro takes over at once. No, and Pro stays away until you switch Steer off and on again.
- You can switch the message off in Settings, under the **Notifications** tile. The question on the overview stays.

### 🔔 Messages you can trust
- After a restart Pro stays quiet for 15 minutes, so a sensor that is still starting up no longer wakes you.
- **Fewer false messages:** you sometimes got a message while everything was fine. Pro now tries a command three times first. If it still does not work, you get a message with the reason.
- Steer is on and nothing is steered? You always hear the reason. Also when the control of one of your batteries drops out.
- **Power cut:** if the power fails and your house runs on the battery, Pro sends you a message. This works if your battery passes it on.

### 🔎 Batteries
- Did you add a battery yourself, while Pro recognises it and can steer it? Then you see the button "Let Pro recognise it". Your lowest and highest charge stay, and Pro asks first whether it may steer.
- **Victron:** a Victron forgets a command that is not repeated. Pro now repeats it every 5 seconds, so the battery keeps doing what Pro asks.
- **New installation:** Pro used to start with at most 800 W per battery, even if yours can do more. Now it uses the power that the current setting of your battery allows right away.
- EcoFlow: STREAM and PowerOcean each have their own profile.
- **GoodWe:** Pro now steers in watts if your integration can set the power. If it can only charge and discharge at a fixed speed, Pro does that. If it can do neither, Pro only reads the battery.
- **Sessy:** Pro chooses the right strategy when it takes over and puts yours back afterwards.
- **Sessy and your supplier:** When your energy supplier takes over the battery for a while, Pro waits and goes on by itself afterwards. Your other batteries keep working.
- **Zendure:** several batteries on one controller count as one battery for Pro. If the direction is set the wrong way round, Pro does not steer and you correct it with one tap.
- **Is the power sensor of your battery switched off?** Then Pro says so, and you switch it on with one tap. With Homevolt this sensor is off at first.
- **EcoFlow PowerOcean:** Pro reads this battery and calculates with it, but does not steer it.
- **Marstek through the Marstek API:** Pro now advises against steering it this way, because a charging command can drop. Steering stays possible.
- **Marstek without a model in its name:** you can now choose the model and version. Pro recognises a Venus E by its capacity or model code.
- **Lowest charge:** Pro now uses every battery down to the lowest charge you set, and your reserve still counts. The extra 1 % is gone.
- **Several batteries:** each one now charges to its own highest level.
- **Adding a battery yourself:** you can choose one number for charging and another for discharging.
- Many small batteries? "Alternate batteries" can now change per half hour: the fullest discharges first and the emptiest charges first, so they stay about equally full. It is an experiment and off by default.
- Two batteries? The window Batteries shows them next to each other when there is room, and the times are easy to read on your phone.

### ✨ Small things that make a difference
- On your phone the buttons at the top of the overview now stand next to each other.
- **EMS:** connected to EMS? Your other SatScan apps now see what your batteries did in the last 24 hours, how full they are, who feeds whom, and how long the battery still lasts or takes to fill.

### 🔧 Fixes
- If you have solar panels and a fixed contract, the maintenance charge was sometimes put off by a day again and again. Now it goes ahead.
- The briefing shows the maintenance charge and the lines about your own price sensors.
- Set a power yourself and Pro never started again? That is solved: answer Pro's question, or switch Steer off and on again.
- **Feeding in:** when one battery finished feeding in, another one sometimes started charging for a moment. That no longer happens.
- **Anker:** Pro sometimes stopped steering and showed "steering blocked", although nothing was wrong. Solved.
- **Fox ESS:** Pro now charges, discharges and holds your battery. When Pro stops, your inverter takes over again.
- **Sungrow:** Pro now really charges and discharges your battery. You no longer have to choose the direction.
- **Homevolt:** Pro now charges, discharges and holds your battery, and hands it back properly.
- "Latest message" now also shows when a problem is solved.
- **House use:** the loss in your inverter counted as use of your house. Pro now leaves it out when it knows that loss, so the plan fits your real use better.
- **Battery remaining:** while charging, the tile now shows how much still fits.
- **Chart:** the yellow line of Zero Grid now starts at the right charge at Now. The amounts were already right.
- **Zonneplan:** Pro now reads the quarter-hourly prices when the integration offers them.
- When you or another app changes a control of the battery, Pro responds right away.
- The window Today now follows your language.
- **EMS:** the shared benefit of today no longer counts as a fault just after midnight.

### 🏠 Using two or more SatScan apps?

Then meet **EMS Command Pro**: all your SatScan apps together on one screen. See at a glance what your solar, home battery and car are doing, and what is planned.

Batterijplan Pro, EV-Control Pro and Battery Capacity Pro still work on their own. EMS Command Pro brings them together.

👉 [Take a look at EMS Command Pro](https://github.com/satscan1/ems-command-pro)

All changes are in the [CHANGELOG](https://github.com/satscan1/batterijplan-pro/blob/main/CHANGELOG.md).

**Is everything working fine for you? Then there is no need to update right away.** Read the release notes and decide whether a release is worth it for your setup.

### ⬆ Updating
1. Update Batterijplan Pro in the Marketplace.
2. Restart Home Assistant.

🎆 **Happy New Year! We wish you a sunny 2027.** ☀️

*Facts, only facts matter.* 🔋
