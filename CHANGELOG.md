# Changelog

## 1.0.1

- New: a Marstek battery that Home Assistant knows through ESPHome or MQTT is found by itself, whatever the device is called. If Pro finds no control entities, it only reads the battery and says so. If the battery has one combined power sensor, you can turn the sign round (charging or discharging) in Settings, Standard, Battery profiles.
- New: with a fixed contract you can choose "Feed-in follows the market", with a factor and an add-on in cents per kWh (it may be negative). Pro then works out the feed-in price every quarter from the market price. The price you pay for electricity from the grid stays fixed. At a negative feed-in price the battery does not feed back and the solar surplus goes into the battery.
- New: "Maintenance charge" (off, or every 1, 2, 3 or 4 weeks). If the battery was not at 100 % in that time, Pro plans one full charge: with solar panels on the day with the least sun, without panels on the cheapest quarters with a dynamic contract and at night with a fixed contract. The briefing says when.
- New: the solar forecast is also read from the standard solar forecast of Home Assistant (the energy dashboard), after the sensor you chose and Solcast. So Forecast.Solar and similar integrations are found by themselves.
- Fix: the earnings per day (Earnings, Days). Pro started each day again from the measured battery level, so a difference between the end of one day and the start of the next was not counted anywhere. The battery level of Pro's side of the comparison now carries over from day to day, like the Zero Grid reference, and the days are calculated again once from the stored quarters. This also changes the weeks, months, quarters, years, the contract year and the best day.
- New: own price sensors. In Contract you can choose "Own sensor purchase price" and "Own sensor feed-in price" (standard empty), for a contract Pro does not know yet. Pro takes the price as the sensor gives it (everything included) and adds no tax, mark-up or VAT. The sensor must list the prices ahead (per hour or per quarter, like Nord Pool and ENTSO-e). If it does not, Pro does not use it, says so in the briefing and calculates as usual. It works with a dynamic and a fixed contract.
- Fix: the message "Saving below Zero Grid" no longer judges yesterday alone. Pro sometimes spends on one day (charging, holding) to earn on the next, which gave a false message. Yesterday and the day before are now judged together, and the message only comes when those two days together were more than 5 cents dearer than Zero Grid. On the first day after the installation only yesterday counts.
- New: when Pro finds no home battery, the status card says "No battery found" and points to Settings, Standard, Battery profiles, instead of showing empty lines. Pro no longer falls back on a battery that is not there.

## 1.0.0

First public release.

- A plan 24 to 48 hours ahead, adjusted every quarter of an hour when needed, with Zero Grid as its base; dynamic and fixed contracts.
- Include wear: the measured values of Marstek Capacity Monitor, or your own amount per kWh.
- The switch Connect to EMS in the button row: optional, with HESC and Marstek Capacity Monitor.
- English, Dutch and German.
- A new issue gets its label by the title the report button makes.
