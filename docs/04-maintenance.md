# 04 · Maintenance and updating

*[Back to the README](../README.md) · Nederlands: [04-maintenance.nl.md](04-maintenance.nl.md) · Deutsch: [04-maintenance.de.md](04-maintenance.de.md)*

## What you do now and then

- Look now and then in the **Report**, at the card that shows whether Pro does its core work.
- Check under **Meters** whether the measurements still fit your house.

## Maintenance charge

A battery is best off when it now and then goes completely full. Under Settings, Batteries, More, **Maintenance charge** you choose: off (standard) or every 1, 2, 3 or 4 weeks. If the battery was not at 100 % during that time, Pro plans one full charge. With solar panels that is on the day with the least sun in the forecast; without solar panels with a dynamic contract in the cheapest quarters, and with a fixed contract at night. When the battery was last full comes from Pro itself, or from Battery Capacity Pro when that is there. The briefing says when the charge is planned.

## Updating

Update Pro via the Marketplace and then restart Home Assistant.

## When do I need to restart?

- After **installing or updating** Pro: restart Home Assistant.
- When you see **"New version — tap to refresh"**: tap it; the page loads again.
- After changing **settings** no restart is needed. With another source or battery Pro reloads itself.

After a restart Pro remembers Shadow or Steer. In Steer it waits until Home Assistant has started and the checks are fine. When Pro had stepped out and was waiting for the switch, it starts in Shadow. The chart of the last minutes starts again.

## Back-up

Under Settings, System you save the settings of Pro and put them back. You also see there when the last back-up was made. Before restoring, Pro shows what changes and first stores a copy of your settings of that moment. A back-up never changes what Pro may steer.

## Adding or removing a battery

Restart Home Assistant. Then check the values under Settings, Batteries and confirm whether Pro may steer the battery. You take a battery away or add one yourself there under More, **Add or take away batteries**.

## Removing Pro

Switch Pro to **Shadow** first. Then delete the integration under Settings, Devices & services, and remove Pro in the Marketplace. Restart Home Assistant.

Next: [05 · Troubleshooting](05-troubleshooting.md)
