"""Recognises that the car is charging (no Home Assistant imports): from the power of the charger sensor, with a delay both ways.

On when the power stays above ``on_w`` for ``on_s`` seconds; off when it stays below ``off_w`` for ``off_s`` seconds. Between the two limits nothing changes,
so a car that pauses for a moment (balancing, solar charging, a cloud) does not switch the rule off and on again. A sensor without a value
(missing, unknown, unavailable) is held for the off-delay when the car was charging (a short glitch must not send the battery into the car), and then the rule
does nothing: the state is "onbekend". Only arithmetic on the numbers it is given: Pro never controls the charger.
"""
from __future__ import annotations

MAX_GAP_S = 120.0  # a longer gap between two calls (Home Assistant was down) starts the timers again


class EvDetector:
    def __init__(self) -> None:
        self.active = False
        self.toestand = "geen_sensor"  # aan | uit | onbekend | geen_sensor | schakelaar_uit
        self._above: float | None = None  # since when the power is above the on limit (not charging yet)
        self._below: float | None = None  # since when the power is below the off limit, or unknown (charging)
        self._last: float | None = None

    def reset(self) -> None:
        self.active, self._above, self._below, self._last = False, None, None, None

    def update(self, now: float, power_w: float | None, has_sensor: bool, rule_on: bool, on_w: float = 1000.0, on_s: float = 60.0,
               off_w: float = 500.0, off_s: float = 180.0) -> bool:
        """Feed one measurement; returns whether the car counts as charging now."""
        if self._last is not None and now - self._last > MAX_GAP_S:
            self.reset()
        self._last = now
        if not rule_on:
            self.reset()
            self.toestand = "schakelaar_uit"
            return False
        if not has_sensor:
            self.reset()
            self.toestand = "geen_sensor"
            return False
        if not self.active:
            self._below = None
            if power_w is not None and power_w > on_w:
                self._above = now if self._above is None else self._above
                if now - self._above >= on_s:
                    self.active, self._above = True, None
            else:
                self._above = None
            self.toestand = "aan" if self.active else ("uit" if power_w is not None else "onbekend")
            return self.active
        self._above = None
        if power_w is None or power_w < off_w:
            self._below = now if self._below is None else self._below
            if now - self._below >= off_s:
                self.active, self._below = False, None
                self.toestand = "uit" if power_w is not None else "onbekend"
                return False
        else:
            self._below = None
        self.toestand = "aan"
        return True
