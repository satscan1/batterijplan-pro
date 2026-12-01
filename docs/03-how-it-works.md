# 03 · How it works

*[Back to the README](../README.md) · Nederlands: [03-how-it-works.nl.md](03-how-it-works.nl.md) · Deutsch: [03-how-it-works.de.md](03-how-it-works.de.md)*

## The plan

Pro makes a plan per quarter hour, as far as the prices are known. The base is **Zero Grid**: keep the meter as close to zero as possible. Only when something else earns more does Pro deviate: charge from the grid, hold for later, discharge or feed in.

Trading on price only pays when the price difference is larger than what is lost in charging and discharging (the measured efficiency of your own batteries) plus 2 cents per kWh.

## Include wear

Off by default: only the efficiency and the 2 cents count. With the switch on (Settings, Expert, Battery and plan) there are two ways:

- **With Marstek Capacity Monitor and Connect to the EMS on**, Pro uses the measured values of that app: the cycles and the age of every battery. Pro then keeps the plan within the cycle budget of the warranty. The smallest gains drop first; power for your house is never limited. Fill in the purchase date of every battery in that app.
- **Without those values** you fill in **Wear per kWh** yourself, in cents. Default 0. Pro adds that amount to the 2 cents.

The sum for that amount: purchase price / warranty cycles / capacity in kWh. Example: € 1500 / 6000 / 5.12 kWh = about 5 cents. Pro does not calculate this itself.

## Several batteries

Pro works with one to nine batteries.

- At low demand one battery works. As the demand grows, more batteries join.
- Which battery goes first changes per day or per week (Settings, Expert, Balance the wear).
- If Pro knows the cycles of all batteries and they can deliver the same power, the battery with the fewest cycles goes first more often.
- Every battery stops at its own lowest and highest charge level; the others go on.
- Per battery you choose whether Pro may steer it.
- On the screen Meters the drawing lists four batteries and counts the rest.

## Why is Pro in Shadow?

Pro always starts in Shadow: it calculates along and shows what it would do, but controls nothing. When you want Pro to control, set the switch to **Steer** yourself and confirm. Make sure nothing else controls the battery at the same time (another controller or the app of the manufacturer). Pro steers a battery only after you have confirmed that battery.

Pro can also be in Shadow after something else took over: set the switch to Steer again.

## What does "Learning" mean?

The status card has two things that learn:

- **Learning use**: Pro learns how much your house uses per hour of the day. The first seven days it says "learning", after that "learning continuously".
- **Zero Grid**: Pro learns how tightly it keeps the grid at zero. First "measuring", then "Learning" with a verdict (fair, good, very good) and later "Tuned". Learning counts only in hours in which Zero Grid was really possible.

You do not have to do anything. Tap the (i) for details.

## Safety

- Pro does not steer while something else controls the battery, and steps back when something else takes over. After 30 quiet minutes it starts again by itself, at most once a day.
- A battery with a missing or impossible value is stopped after 10 seconds; the others keep regulating.
- When Home Assistant stops, on a reload or back to Shadow, Pro hands the batteries back.
- Pro is software. It does not replace the protection of your installation. You remain responsible for the right settings and a safe installation.

Next: [04 · Maintenance and updating](04-maintenance.md)
