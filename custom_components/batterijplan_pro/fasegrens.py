"""A quiet guard per phase of the grid connection (no Home Assistant imports): on no phase do the batteries Pro steers ask more than the main fuse leaves free.

Per control step: room on a phase = fuse (A) x 230 V minus what runs on that phase without the batteries (charging), or plus it (discharging). The units on that phase share that room; their upper
limits are lowered beforehand, so the regulator and the spread work with the lower limits and nothing counts on against them. A unit whose phase is not known counts as being on the busiest phase.
The phase power has a sign (+ import, - feed-in). Without a usable measurement of a phase nothing is limited there. This is a software guard that reacts after some seconds; it replaces no fuse.
The values are read from Pro's own storage (never written by Pro, shown nowhere).
"""
from __future__ import annotations

import math
from typing import Any, Callable

VOLT = 230.0
ZEKERING_A = 25.0
VAST_S = 10.0  # the heaviest load seen in the last seconds counts: the meter and the battery are not measured at the same moment


class Fasegrens:
    def __init__(self, zekering_a: float = ZEKERING_A, fase: dict[str, int] | None = None, sensoren: dict[int, str] | None = None) -> None:
        self.zekering_a = zekering_a
        self.fase = dict(fase or {})
        self.sensoren = dict(sensoren or {})
        self._last: dict[tuple[str, int], list[tuple[float, float]]] = {}

    @classmethod
    def from_dict(cls, d: dict[str, Any] | None, gevonden: dict[int, str] | None = None) -> "Fasegrens":
        """``d``: the stored values (all optional): ``zekering_a``, ``fase`` ({unit: 1..3}), ``sensoren`` ({"1": entity, ...}). ``gevonden``: the phase sensors found beside the grid meter."""
        d = d if isinstance(d, dict) else {}
        try:
            a = float(d.get("zekering_a") or ZEKERING_A)
        except (TypeError, ValueError):
            a = ZEKERING_A
        fase = {str(k): int(v) for k, v in (d.get("fase") or {}).items() if str(v) in ("1", "2", "3")}
        sens = {int(k): str(v) for k, v in (d.get("sensoren") or {}).items() if str(k) in ("1", "2", "3") and v}
        return cls(a if math.isfinite(a) and a > 0 else ZEKERING_A, fase, sens or gevonden)

    def _rand(self, now: float, naam: str, p: int, last_w: float) -> tuple[float, float]:
        """(highest, lowest) load seen on phase ``p`` in the last ``VAST_S`` seconds."""
        rij = [x for x in self._last.get((naam, p), []) if 0 <= now - x[0] <= VAST_S] + [(now, last_w)]
        self._last[(naam, p)] = rij
        return max(w for _, w in rij), min(w for _, w in rij)

    def grenzen(self, now: float, state: Callable[[str], str | None], units: list[tuple[str, float, float, float | None]]) -> dict[str, tuple[float, float]]:
        """``units``: (key, highest charge W, highest discharge W, measured W: + charging) of the units Pro steers. Returns per limited unit its (charge, discharge) limit in W."""
        net: dict[int, float] = {}
        for p, eid in self.sensoren.items():
            try:
                v = float(state(eid))  # type: ignore[arg-type]
            except (TypeError, ValueError):
                continue
            if math.isfinite(v):
                net[p] = v
        if not net or not units:
            return {}
        grens = self.zekering_a * VOLT
        bekend: dict[int, list[tuple[str, float, float, float | None]]] = {}
        onbekend: list[tuple[str, float, float, float | None]] = []
        for u in units:
            p = self.fase.get(u[0])
            if p is None:
                onbekend.append(u)
            else:
                bekend.setdefault(p, []).append(u)
        out: dict[str, tuple[float, float]] = {}

        def verdeel(groep: list[tuple[str, float, float, float | None]], laden: float, ontladen: float) -> None:
            tc, td = sum(u[1] for u in groep), sum(u[2] for u in groep)
            for key, mc, md, _w in groep:
                out[key] = (min(mc, max(laden, 0.0) * mc / tc) if tc > 0 else 0.0, min(md, max(ontladen, 0.0) * md / td) if td > 0 else 0.0)

        eigen = {p: sum(float(u[3] or 0.0) for u in groep) for p, groep in bekend.items()}
        for p, groep in bekend.items():
            if p in net:
                hoog, laag = self._rand(now, "b", p, net[p] - eigen[p])
                verdeel(groep, grens - hoog, grens + laag)
        if onbekend:
            som = sum(float(u[3] or 0.0) for u in onbekend)
            randen = [self._rand(now, "o", p, w - eigen.get(p, 0.0) - som) for p, w in net.items()]
            verdeel(onbekend, min(grens - h for h, _ in randen), min(grens + l for _, l in randen))
        return out
