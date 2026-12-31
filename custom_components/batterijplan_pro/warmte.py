"""Switching on temperature . No Home Assistant imports: only arithmetic on the numbers it is given.

The base stays the normal alternating of the batteries per day, week or half hour (``wear.lead``, ``wear.soc_order``). On top of it: a battery with a temperature sensor that gets warmer than the limit (``te warm vanaf``, 30 to 45 degrees C,
default 35) is relieved: the other steered batteries take its work. It comes back only below the return limit (the limit minus 5 degrees), and there are at least 30 minutes between two changes.

* Every steered battery may take over, also one without a sensor (the battery management guards its own safety). A battery WITH a sensor only when it is below the return limit.
* A battery without a sensor is never relieved because of temperature: it only joins the normal alternating.
* All batteries with a sensor too warm: first a battery without a sensor if there is one, else the coolest.
* Never less power: a relieved battery still joins when the demand is more than the others can give (the working units are chosen in ``wear.Stager``, where a relieved unit counts as "at its edge").
* Needs at least two steered batteries, of which at least one has a temperature.
"""
from __future__ import annotations

from typing import Any, Mapping

GRENS_MIN, GRENS_MAX, GRENS_STD = 30.0, 45.0, 35.0
TERUG_VERSCHIL = 5.0  # the return limit is always 5 degrees below the limit (no second setting)
MIN_WISSEL_S = 1800.0  # at least 30 minutes between two changes of who is relieved


def grens(waarde: Any) -> float:
    """The limit as a number between 30 and 45 (whole degrees); anything else gives the default 35."""
    try:
        g = float(waarde)
    except (TypeError, ValueError):
        return GRENS_STD
    return float(round(min(max(g, GRENS_MIN), GRENS_MAX))) if g == g else GRENS_STD


def terug(g: float) -> float:
    """The return limit: the limit minus 5 degrees (35 -> 30)."""
    return g - TERUG_VERSCHIL


def zichtbaar(gestuurd: int, met_temperatuur: int) -> bool:
    """The setting is only shown with at least two batteries Pro may steer, of which at least one has a temperature."""
    return gestuurd >= 2 and met_temperatuur >= 1


class Warmte:
    """Which units are relieved now. ``temps``: per unit that HAS a temperature sensor its highest cell temperature (None = no value now); a unit without a sensor is not in it.
    Kept by the engine, in memory only: after a restart it starts from the temperatures."""

    def __init__(self) -> None:
        self.warm: set[str] = set()  # past the limit and not yet below the return limit (the hysteresis)
        self.ontlast: set[str] = set()  # relieved now (follows ``warm``, at most once per 30 minutes)
        self.sinds: float | None = None  # when ``ontlast`` last changed
        self.rang: dict[str, float] = {}  # the temperatures at the moment ``ontlast`` last changed: the coolest relieved unit goes first when all units are relieved (a fixed order: no swapping)

    def update(self, now: float, temps: Mapping[str, float | None], gestuurd: set[str], g: float) -> None:
        t_terug = terug(g)
        for k in list(self.warm):
            if k not in gestuurd or k not in temps:
                self.warm.discard(k)
        for k, t in temps.items():
            if k not in gestuurd or t is None:
                continue  # a value that is not there now changes nothing (a unit that was warm stays warm)
            if t > g:
                self.warm.add(k)
            elif t < t_terug:
                self.warm.discard(k)
        if len(gestuurd) < 2 or not any(k in gestuurd for k in temps):  # nobody to take over, or no temperature at all: nothing is relieved
            self.ontlast, self.warm, self.sinds, self.rang = set(), set(), None, {}
            return
        if self.warm != self.ontlast and (self.sinds is None or now - self.sinds >= MIN_WISSEL_S):
            self.ontlast = set(self.warm)
            self.sinds = now
            self.rang = {k: float(temps[k]) for k in self.ontlast if temps.get(k) is not None}

    def vlaggen(self, key: str, temps: Mapping[str, float | None], g: float) -> tuple[bool, float, bool]:
        """(relieved, rank, may not take over) of one unit for the executor. ``rank`` orders the relieved units (the coolest first); a unit with a sensor that is not below the return limit
        (or has no value) may not take over while another unit is relieved."""
        ontlast = key in self.ontlast
        rang = self.rang.get(key, 0.0) if ontlast else 0.0
        t = temps.get(key)
        mag_niet = bool(self.ontlast) and not ontlast and key in temps and (t is None or t >= terug(g))
        return ontlast, rang, mag_niet

    def reset(self) -> None:
        self.warm, self.ontlast, self.sinds, self.rang = set(), set(), None, {}
