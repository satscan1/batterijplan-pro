# 04 · Maintenance and updating

*[Back to the README](../README.md) · Nederlands: [04-maintenance.nl.md](04-maintenance.nl.md) · Deutsch: [04-maintenance.de.md](04-maintenance.de.md)*

## What you do now and then

- Look now and then in the **Report**, at the card that shows whether Pro does its core work.
- Check under **Meters** whether the measurements still fit your house.

## Maintenance charge

Going completely empty and then completely full now and then is good for your battery: the cells stay balanced and it knows better how full it is. Open Settings, choose the **Batteries** tile and open **More** there. At **Maintenance charge** you choose: off (standard) or every 1, 2, 3 or 4 weeks. If that did not happen by itself in that time, Pro does one round. First the battery runs down to its lowest level, usually within 12 hours. The power goes to your house first and the rest to the grid, at the moment that pays the most. If Pro may not feed in, the power only goes to your house and it takes 24 hours at most. Then Pro charges it to 100 % at the cheapest moment: with the sun, from the grid, or both. The minimum reserve and the highest level do not apply during the round. With peak shaving there is always enough reserve for your peaks. If other batteries cannot hold that reserve, Pro only charges the battery full. If completely empty does not work, for example because of a lot of sun, it goes as low as it can. If you have more batteries, they do the round one at a time; the others keep working as usual. If a lower upper limit is set in the battery itself, Pro does not change it. The briefing says when the round is planned and which step is running.

## Updating

Update Pro via the Marketplace and then restart Home Assistant.

## When do I need to restart?

- After **installing or updating** Pro: restart Home Assistant.
- When you see **"New version — tap to refresh"**: tap it; the page loads again.
- After changing **settings** no restart is needed. With another source or battery Pro reloads itself.

After a restart Pro remembers Shadow or Steer. In Steer it waits until Home Assistant has started and the checks are fine. When Pro had stopped steering and was waiting for the switch, it starts in Shadow. The chart of the last minutes starts again.

## Back-up

In Settings, under the **System** tile, you save the settings of Pro and put them back. You also see there when the last back-up was made. Before restoring, Pro shows what changes and first stores a copy of your settings of that moment. A back-up never changes what Pro may steer.

## Adding or removing a battery

Restart Home Assistant. Then open Settings, choose the **Batteries** tile, check the values and confirm whether Pro may steer the battery. You take a battery away or add one yourself there too: open **More** and choose **Add or take away batteries**.

Did you add a battery yourself and does Pro recognise it too? Then that battery has the button **Let Pro recognise it**. Your lowest and highest charge stay. After that Pro asks whether it may steer the battery.

## Removing Pro

Switch Pro to **Shadow** first. Then delete the integration under Settings, Devices & services, and remove Pro in the Marketplace. Restart Home Assistant.

Next: [05 · Troubleshooting](05-troubleshooting.md)
