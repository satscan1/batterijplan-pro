# 04 · Maintenance and updating

*[Back to the README](../README.md) · Nederlands: [04-maintenance.nl.md](04-maintenance.nl.md) · Deutsch: [04-maintenance.de.md](04-maintenance.de.md)*

## What you do now and then

- Look now and then in the **Report**, at the card that shows whether Pro does its core work.
- Check under **Meters** whether the measurements still fit your house.

## Updating

Update Pro via the Marketplace (or HACS on 2026.10) and then restart Home Assistant.

## When do I need to restart?

- After **installing or updating** Pro: restart Home Assistant.
- When you see **"New version — tap to refresh"**: tap it; the page loads again.
- After changing **settings** no restart is needed. With another source or battery Pro reloads itself.

After a restart Pro remembers Shadow or Steer. In Steer it waits until Home Assistant has started and the checks are fine. When Pro had stepped out and was waiting for the switch, it starts in Shadow. The chart of the last minutes starts again.

## Back-up

The tile **Back-up** (Settings, Standard) saves the settings of Pro and puts them back. A back-up never changes what Pro may steer.

## Adding or removing a battery

Restart Home Assistant. Then check the values under Settings, Batteries and confirm whether Pro may steer the battery.

## Removing Pro

Switch Pro to **Shadow** first. Then delete the integration under Settings, Devices & services, and remove Pro in the Marketplace (or HACS). Restart Home Assistant.

Next: [05 · Troubleshooting](05-troubleshooting.md)
