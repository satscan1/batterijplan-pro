"""A battery that stops just above its lowest level (every brand).

Pro discharges every battery down to its own lowest level plus the safety margin (a Marstek Venus E that reports its factory value of 12 %, or nothing: 11 %). A battery that does not do that and stays just
above it is fine too: it counts as empty until it has been charged again. Pro then does not ask it any more, tells nothing about it, and the other batteries take over.

``update`` looks at every step of the control: asked to discharge, just above the lowest level, and (almost) nothing comes out for ``NIETS_S`` seconds, or ``wear.Edges`` already measured that nothing comes
out. In memory only: after a restart Pro asks once more. Nothing is written to the battery and nothing is steered from here."""
from __future__ import annotations

from typing import Any

BOVEN_PCT = 2.0  # only up to this much above the level where Pro stops this battery (lowest level plus safety margin): a battery at 11 % stops being asked below 13 %
NIETS_S = 30.0  # this long asked without a break and (almost) nothing given; starting up takes less
VRAAG_MIN_W = 50.0  # a smaller ask says nothing
GEEFT_W = 30.0  # less than this (and less than half of the ask) is nothing: the own use of a battery at rest
WEER_PCT = 1.0  # charged again: this many % above the level where it stopped


class Hangt:
    def __init__(self) -> None:
        self.vast: dict[str, float] = {}  # unit -> the charge level where it stopped: it counts as empty
        self._sinds: dict[str, float] = {}

    def update(self, now: float, rows: list[dict[str, Any]], steering: bool) -> None:
        """``rows`` per unit: key, grens (% where Pro stops this battery), soc, asked_w (+ charge, - discharge, 0 = nothing), measured_w (+ charging, as measured), cap_w (what ``wear.Edges`` measured it can still give; None = nothing measured)."""
        for r in rows:
            k, soc = str(r["key"]), r.get("soc")
            if soc is None:
                self._sinds.pop(k, None)
                continue
            if k in self.vast:
                if float(soc) >= self.vast[k] + WEER_PCT:
                    del self.vast[k]
                self._sinds.pop(k, None)
                continue
            asked, meas = -float(r.get("asked_w") or 0.0), r.get("measured_w")
            niets = steering and r.get("grens") is not None and float(soc) < float(r["grens"]) + BOVEN_PCT and asked >= VRAAG_MIN_W and meas is not None and -float(meas) < min(GEEFT_W, asked / 2)
            if not niets:
                self._sinds.pop(k, None)
                continue
            t0 = self._sinds.setdefault(k, now)
            cap = r.get("cap_w")
            if now - t0 >= NIETS_S or (cap is not None and float(cap) < GEEFT_W):
                self.vast[k] = float(soc)
                self._sinds.pop(k, None)
