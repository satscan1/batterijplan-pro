# Roadmap

This list shows what is planned. When a release is out, finished items move to the [CHANGELOG](CHANGELOG.md).

## Later

- After 1.0.8: the window Capacity (experiment) gets the build of the window Yield (suite rule for the overview of costs and yield). At the top period buttons Days/Weeks/Months/Quarters/Year. Below them the totals of the chosen period (needed, available, earned, possible, used, optimum). Then a calendar with compact tiles per day/week/month (arrow, a small bar of needed against available, "fits easily"/"too small"). At the bottom "Export to spreadsheet (CSV)" over all kept days (KEEP_DAYS, about 5 years). The chart available/needed/ideal stays at the top and follows the chosen period.
- A third choice for **While the car charges** (Settings, EV and large consumers): **Car from battery**. It also works with a plain charger (Pro never steers the charger), as long as Pro can see that the car charges (a charger sensor or an on/off sensor). Rule: Pro keeps in the battery what the house needs until the next sun or the next cheap moment (from the learned use). Only what is above that may go to the car, and only when that is cheaper than charging from the grid (the night price against the value of the stored solar power plus the efficiency loss). When the car takes more, the rest comes from the grid. Later, maybe: learn how much the car takes per night. Reason: a user with a 30 kWh battery who wants summer sun in the car at night.
- Steering through integrations that only offer one manual switch for the whole system.

## Maybe later

- The highest solar power measured so far, with its date, in the second line at Solar panels (Settings, Meter and solar). Pro does not keep this value yet.
- The highest current per phase of today, at Main fuse (Settings, Grid connection). Pro does not keep this value yet.
- How well the solar forecast matches what was really measured, at Solar forecast (Settings, Meter and solar). Pro does not keep this value yet.
- The legal minimum of 50 % for the feed-in price from 2027 for Dutch suppliers other than Zonneplan. It is not filled in, because it is not clear whether it applies per quarter hour or as an average over a longer time.
