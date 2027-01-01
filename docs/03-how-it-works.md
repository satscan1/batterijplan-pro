# 03 · How it works

*[Back to the README](../README.md) · Nederlands: [03-how-it-works.nl.md](03-how-it-works.nl.md) · Deutsch: [03-how-it-works.de.md](03-how-it-works.de.md)*

## The plan

Pro makes a plan as far ahead as the energy prices are known, takes your house use and the solar forecast into account, and adjusts the plan per quarter of an hour when needed. Besides that it keeps learning your house use and the Zero Grid control on the P1 meter.

<p align="center"><img src="screenshots/en/01-overzicht.webp" width="95%" alt="The main screen with the plan"></p>

## How Pro decides

Pro looks as far ahead as the prices are known, with your expected house use and the solar forecast per quarter, and adjusts per quarter. For every kWh it asks four questions:

1. **How much sun is coming?** What the sun has left goes into the battery and covers your house later. That is Zero Grid, the starting point. In a quarter with a solar surplus Pro never discharges.
2. **Does cheap extra charging for your own use pay?** Only when the price difference is larger than the conversion loss (from the measured efficiency of your own batteries) plus a minimum gain of 2 cents per kWh. If you use the power yourself, what counts is the price you would otherwise pay for power from the grid. If you let wear count, that is added as well. What the sun will still add later, Pro does not charge from the grid.
3. **Does feeding in pay?** Your house comes first. Pro only sells the kWh that bring more than keeping them, after the conversion loss, the minimum gain of 2 cents and the wear if you let that count. If you feed in, what counts is what your supplier pays you for it.
4. **Does the plan bring more than Zero Grid alone?** If not, Pro does Zero Grid. The difference in euros is in the briefing.

In the chart every action has a colour: blue = charge from the grid, purple = charging with solar, green = own use, orange = hold for later, pink = feed in, grey = no charge and no discharge. The chart only colours the moments when Pro does something other than Zero Grid. Green then means extra discharging for your house. No colour means that Pro follows Zero Grid. If you do not want something, switch it off in Settings, under the **Control and rules** tile.

## Why does Pro sometimes sell almost the whole battery?

That may seem odd. After all, you have a home battery to use as much of your own power as possible. But sometimes it pays more to sell the battery for a while and buy cheaper power from the grid later.

Pro makes that choice for every kWh in your battery. It compares two options:

- **Use it yourself:** you save the price you would otherwise pay your energy supplier, including energy tax, mark-up and VAT.
- **Feed it in:** you receive what your energy supplier pays for the power you feed in.

Pro calculates as far ahead as the prices are known and makes this choice per quarter of an hour. It also takes the efficiency of the battery into account: charging and discharging always loses some energy.

**An example.** Is the feed-in price exceptionally high at some moment, while you can buy power much cheaper later? Then it can pay to discharge the battery during that price peak and charge it cheaply again later. Are the price differences smaller? Then it is often wiser to keep the energy in the battery for your own use during the more expensive hours.

**And what about Zero Grid?** Pro keeps comparing its calculated strategy with using the battery only to cover your own use as much as possible (Zero Grid). If the smart strategy earns less than this basic strategy, Pro chooses Zero Grid. So your battery is not simply sold empty. Pro only does that when the calculated gain is higher than the value of the energy you would keep for your own use.

## The price difference to discharge

Charging or discharging on price only pays when something is left. Pro works out itself how much price difference that takes; there is nothing for you to set. It adds up three things:

- the conversion loss in charging and discharging, as Pro measures it with your own batteries;
- a minimum gain of 2 cents per kWh;
- the amount for wear that you fill in yourself, if you let wear count. When Pro uses the measured values of Battery Capacity Pro, the wear counts in another way (see [below](#include-wear)).

Do you want to see the values of now? Open Settings, choose the **Control and rules** tile and open **Pro does this itself** there. They are at **Price difference to discharge**. That line is only for reading.

In older versions you could fill in a price difference yourself, or let Pro learn it. It no longer takes part in the calculation, so it is no longer on the screen. The two entities `number.batterijplan_pro_prijsverschil` and `switch.batterijplan_pro_prijsverschil_auto` stay in Home Assistant, so that your own automations give no error. They have no effect.

## Include wear

Off by default: only the conversion loss and the minimum gain of 2 cents count. With **Include wear** on (open Settings, choose the **Batteries** tile and open **More** there) there are two ways:

- **With Battery Capacity Pro and Connect to EMS on**, Pro uses the measured values of that app: the cycles and the age of every battery. Pro then keeps the plan within the cycle budget of the warranty. The smallest gains drop first; power for your house is never limited. Fill in the purchase date of every battery in that app.
- **Without those values** you fill in the **amount per kWh** yourself, in cents. Default 0. Pro adds that amount to the 2 cents.

The sum for that amount: purchase price / warranty cycles / capacity in kWh. Example: € 1500 / 6000 / 5.12 kWh = about 5 cents. Pro does not calculate this itself.

## Several batteries

- You can use batteries of different brands side by side. Pro knows the power and limits of each battery.
- At low demand one battery works. As the demand grows, more batteries join.
- When discharging, the battery with the lowest maximum power goes first and a bigger one joins when the demand is higher. The turns go only between batteries of the same power. When charging, the turns stay as they are.
- If a battery gives less than Pro asks (cold, nearly empty or nearly full), the next one joins. Pro counts with that lower power for a few minutes only and then tries again, one battery at a time. For a slow battery Pro first waits its learned reaction time.
- Which battery goes first changes per half hour, per day or per week if you switch on **Alternate batteries** (in Settings, under the **Experiments** tile). Per half hour goes by the charge: when discharging, the fullest first; when charging, the emptiest. That keeps them about equally full and you keep enough power for longer. A battery that is already working is only relieved at a difference of at least 5 percentage points, with at least 10 minutes between two changes.
- A battery with a temperature sensor that gets warmer than **Too warm from** (standard 35 °C; open Settings, choose the **Batteries** tile and open **More** there) is relieved: the others take over its work, until it is below that limit minus 5 degrees. At least 30 minutes between two changes. Pro never delivers less because of this.
- While Pro steers a battery, Pro keeps its control mode on, also when the battery rests or holds. Otherwise the battery would follow its own mode or a CT instead of Pro.
- If Pro knows the cycles of all batteries and they can deliver the same power, the battery with the fewest cycles goes first more often.
- Every battery stops at its own lowest and highest charge level; the others go on.
- Per battery you choose whether Pro may steer it (in Settings, under the **Batteries** tile).
- On the screen Meters the drawing lists four batteries and counts the rest.

## Which batteries

Pro steers every battery whose integration has control entities: Marstek, Zendure SolarFlow, Anker SOLIX (official integration), Sessy, EcoFlow STREAM, MyGrid ModuleTwo, Homevolt, Indevolt (official integration), Huawei LUNA2000, Sungrow, Fox ESS if your integration has the choice “Force Charge Mode” (also for the brands that sell the same inverter under their own name), Sigenergy SigenStor and Victron GX. Pro does not recognise a Solis by itself: you add it yourself, and then Pro can steer it. With Homevolt the power sensor is off at first; Pro asks you to switch it on. With GoodWe it depends on your integration. If the integration can set the power, Pro steers in watts. If it can only charge and discharge at a fixed speed, Pro steers in a limited way. If it can do neither, Pro only reads the battery. If there is a lot of sun while the battery is discharging, the inverter may limit your solar panels for a while. Batteries of the integration that serves many brands (for example Voltdeer, Sunpura, Lunergy, AEG Solarcube and TSUN) are recognised too, each device as its own battery. Pro steers each battery only after your confirmation.

An Indevolt passes on its values every 30 seconds. That is why Pro adjusts it more calmly than a battery that reports every second, and checks it first.

**EcoFlow PowerOcean.** Pro can charge, discharge and hold it through the EcoFlow integration on your own network.
- Set the control mode to Modbus in the EcoFlow app.
- Pro only steers it when it is the only battery taking part; next to another battery Pro only reads it.
- Before steering for the first time Pro briefly checks that charging, discharging and holding work. If not, Pro gives it back and does not steer it.
- When your plan asks for nothing special, the battery is in its own mode. To hold, Pro gives a set point of 1 W; when there is surplus solar then, it goes back to its own mode to store it.
- Pro only reads your backup reserve and does not plan below it.
- We do not have a PowerOcean ourselves. Keep an eye on it the first days. The PowerOcean Plus may swing when consumption jumps.

**Pro steers a Marstek along three routes:**

- over **Modbus TCP/IP** (from V3, without extra hardware);
- through an **ESP32 board** (RS485);
- through **MQTT**.

We advise against steering through the **Marstek API**: it is not stable and the battery can drop a charging command after a short time. It is still possible, after your confirmation. Better move to Modbus TCP; the steps are in chapter 05, under **My Marstek is connected through the Marstek API**.

**Read only:** a battery your supplier steers and a battery whose integration cannot set a power. The window Batteries and the **Batteries** tile in Settings then say that steering is not possible yet and why; you cannot switch steering on there. In a stack of batteries only the master can be steered.

**Pro steers the batteries of that many-brands integration** with a power set point (plus is charging, minus is discharging, 0 is rest). Pro keeps your work mode (for example the AI mode or Manual) before its first command and puts back exactly that one when it hands the battery back. Pro never keeps a mode it caused itself: with nothing kept it chooses none.

**A battery Pro does not know:** Pro reads all entities of the same device, anonymously (no names, no ids), and proposes the set point and the work mode. You only confirm; Pro never steers without your confirmation. The list also goes into "Report new device" and into the report.

When control entities are switched off in the integration, Pro names the ones to switch on, with the button **Switch on** in Settings, under the **Batteries** tile. With Sigenergy the integration must not be set to read only.

## A new make: Pro checks first

If a make is still new to Pro, it checks your battery once before it starts steering. That happens after you have confirmed that Pro may steer. Pro lets the battery charge briefly, discharge briefly and stop, and looks whether it really does so. Pro waits for a quiet moment: the house uses little, the battery is between 20 and 80 % full and your car is not charging. Until the result is good, Pro only includes it in its calculations; it steers your other batteries as usual. If the result is not clear, Pro tries again later. If it does not go well, Pro sets the battery back to its own mode and you read what went wrong under the **Batteries** tile. There you also find the buttons **Try again** and **Report this**.

## The power that is set in your battery

Many batteries can do more than you have set in the maker's app, for example 800 W instead of 2,500 W. Not every battery passes that setting on. Pro then measures it itself. With a new battery, Pro briefly asks for the highest power after the check and looks at what comes out. Pro only does this if you allow feeding in. Batteries that Pro was steering already, it gets to know during normal use. Charging is always learned during normal use. If you have set a lower power in Pro yourself, Pro never goes above it, not even to measure. Open Settings, choose the **Batteries** tile and look under **How Pro steers it**: the measured power is shown there. If you change it in the maker's app, Pro notices by itself, usually within a week.

## Why is Pro in Shadow?

Pro always starts in Shadow: it calculates along and shows what it would do, but controls nothing. When you want Pro to control, set the switch to **Steer** yourself and confirm. Make sure nothing else controls the battery at the same time (another controller or the app of the manufacturer). Pro steers a battery only after you have confirmed that battery.

Pro can also be in Shadow after something else took over: set the switch to Steer again.

## How often does Pro adjust a battery?

Pro adjusts at the pace of the slowest of three: your meter, the measured reaction time of your battery, and the fastest pace that is known to be safe for your make. So Pro never writes to a battery more often than is good for it. Several batteries of different makes work together at the pace of the slowest one. Until the reaction time is measured, Pro starts at a calm pace, and with some makes it stays at every 30 seconds or every minute. A battery that only accepts a work mode is adjusted once per quarter of an hour.

If the regulation swings, or if the connection keeps falling away, Pro chooses a calmer pace by itself until it has a good measurement again. A stop always goes at once. When you go over your limit for import, feed-in or a phase, Pro adjusts some brands faster than at the normal pace. Open Settings and choose the **Batteries** tile. **How Pro steers it** shows the pace of your own battery, and whether its reaction time is measured or estimated.

## What does "Learning" mean?

The status card has two things that learn:

- **Learning use**: Pro learns how much your house uses per hour of the day. After three days it knows your use roughly, after seven days well; after that it simply keeps learning. Under three days it says "learning", from three days "roughly learned" (you can then switch to Steer), from seven days "learning continuously".
- **Zero Grid**: Pro learns how tightly it keeps the grid at zero. First "measuring", then "Learning" with a verdict (fair, good, very good) and later "Tuned". Learning counts only in hours in which Zero Grid was really possible.

You do not have to do anything. Tap the (i) for details.

**Reaction time**. Pro measures how fast your battery follows, from normal changes in the power it asks for. Are there too few of those, then Pro does a short test at a quiet moment: three times 30 seconds to a minute with 150 W more charging or less discharging, one battery at a time. If your battery reports no usable power, Pro reads it from your grid meter. Until it is measured, Pro uses an estimate.

## Can Pro already learn before my battery is there?

Yes. Without a battery Pro counts the battery as 0 W: your house use is then the grid plus the solar power. So Pro already learns how much your house uses per hour of the day, and the window Capacity already shows what the expensive quarters needed. When the battery is there, Pro finds it and goes on with what it has learned.

## Safety

- Pro does not steer while something else controls the battery, and stops steering when something else takes over. After 30 quiet minutes it starts again by itself, at most once a day.
- A battery with a missing or impossible value is stopped after 10 seconds; the others keep regulating.
- When Home Assistant stops, on a reload or back to Shadow, Pro hands the batteries back. The same happens when you stop Pro steering a battery. Pro then puts back the work mode and limits that applied before its first command; if it has not kept them, it only stops its own running command. A battery that Pro steers with a power command for a limited time gets back the operating mode from before the first command; if Pro has not kept it, it chooses none and the command ends by itself within 5 minutes. A battery that something else has taken over is left alone.
- Pro is software. It does not replace the protection of your installation. You remain responsible for the right settings and a safe installation.

## Phase guard

Pro guards your main fuse per phase, when your smart meter measures each phase (or when you have 1 phase).

- Per phase the room is: main fuse × 230 V, minus what the house uses on that phase. The highest load of the last 10 seconds counts.
- Batteries on the same phase share that room according to their power. Without a measurement Pro sets no limit.
- A heat pump or charger counts by itself, because it is in the reading of the smart meter.
- You set the main fuse in Settings, under the **Grid connection** tile. If you choose nothing, Pro counts with 25 A.

**On which phase is your battery?** Open Settings, choose the **Grid connection** tile and open **More** there. At **Which phase each battery is on**, choose phase 1, 2 or 3, or leave **Don't know**. Then Pro does a short test step itself: while it steers, the house is quiet and the charge is between 20 and 80 %, that battery charges 600 W more for 30 seconds and then discharges 600 W more for 30 seconds (2 minutes together with the pauses). Pro sees which phase moves along. Without a clear result it tries again after 10 minutes, at most 6 times a day. A broken-off test step does not count. As long as the phase is unknown, Pro counts with the busiest phase and only holds back.

**Active relief.** When a phase goes above 95 % of the main fuse, the batteries on that phase first stop charging and then discharge as much as needed. With too much feed-in it is the other way round. This goes before the plan and before the rule for a charging car, and only works for batteries whose phase is known.

**Your installation is plan A, Pro is plan B.** Connect batteries to their own circuit, or set the allowed power on a shared circuit. You do that in the app of the manufacturer.

**The solar forecast.** Pro looks for it by itself, in this order: the sensor you chose (in Settings, under the **Meter and solar** tile), then a solar forecast Pro recognises by its sensors, then the solar forecast of the energy dashboard of Home Assistant. So Pro finds the usual solar forecasts by itself.

Next: [04 · Maintenance and updating](04-maintenance.md)
