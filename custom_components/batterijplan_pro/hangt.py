"""A Venus E that stops just above its lowest level .

Pro counts with 11 % as the lowest level of a Marstek Venus E that reports its factory value of 12 % (or reports nothing): the versions v1 and v2 really go on to 1 % below their setting. A battery that does
not do that and stays at 12 % (or 12.9 %) is fine too: it counts as empty until it has been charged again. Pro then does not ask it any more, tells nothing about it, and the other battery takes over.

``update`` looks at every step of the control: asked to discharge, just above the lowest level, and (almost) nothing comes out for ``NIETS_S`` seconds, or ``wear.Edges`` already measured that nothing comes
out. In memory only: after a restart Pro asks once more. Nothing is written to the battery and nothing is steered from here."""
from __future__ import annotations

from typing import Any

LAAG_PCT = 13.0  # only below this charge level: 12 % and 12.9 % are the level where the battery stops, 13 % is not
NIETS_S = 30.0  # this long asked without a break and (almost) nothing given; starting up takes less
VRAAG_MIN_W = 50.0  # a smaller ask says nothing
GEEFT_W = 30.0  # less than this (and less than half of the ask) is nothing: the own use of a battery at rest
WEER_PCT = 1.0  # charged again: this many % above the level where it stopped


class Hangt:
    def __init__(self) -> None:
        self.vast: dict[str, float] = {}  # unit -> the charge level where it stopped: it counts as empty
        self._sinds: dict[str, float] = {}

    def update(self, now: float, rows: list[dict[str, Any]], steering: bool) -> None:
        """``rows`` per unit: key, kan (a Venus E), soc, asked_w (+ charge, - discharge, 0 = nothing), measured_w (+ charging, as measured), cap_w (what ``wear.Edges`` measured it can still give; None = nothing measured)."""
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
            niets = steering and bool(r.get("kan")) and float(soc) < LAAG_PCT and asked >= VRAAG_MIN_W and meas is not None and -float(meas) < min(GEEFT_W, asked / 2)
            if not niets:
                self._sinds.pop(k, None)
                continue
            t0 = self._sinds.setdefault(k, now)
            cap = r.get("cap_w")
            if now - t0 >= NIETS_S or (cap is not None and float(cap) < GEEFT_W):
                self.vast[k] = float(soc)
                self._sinds.pop(k, None)
