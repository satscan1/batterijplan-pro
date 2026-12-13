"""(12-12-2026, punt 18) What the content of each battery cost: per unit the charged kWh with their price, from the grid and from the sun (no Home Assistant imports).

Solar counts at the feed-in price that is missed; a negative feed-in price counts with its minus, so the average then goes down. The average is per CHARGED kWh (no losses of converting). A discharge
takes from all of it alike: the average stays. What was already in the battery before Pro kept count, or was charged while no price was known, has no price: it is never invented.
"""
from __future__ import annotations

from typing import Any

SHOW_SHARE = 0.8  # the average is only shown when the price of at least this part of the content is known
_ZERO = {"bekend": 0.0, "eerder": 0.0, "net_kwh": 0.0, "net_eur": 0.0, "zon_kwh": 0.0, "zon_eur": 0.0}


def _scale(b: dict[str, float], f: float) -> None:
    for k in b:
        b[k] *= f


class Boek:
    """``eenheden``: per unit ``bekend`` / ``eerder`` (kWh in the battery with and without a price) and the charged kWh and euros from the grid and from the sun."""

    def __init__(self, eenheden: dict[str, dict[str, float]] | None = None, sinds: float | None = None) -> None:
        self.eenheden = eenheden or {}
        self.sinds = sinds  # since when the count runs (timestamp); the screen says it while the average is not known yet

    def book(self, key: str, start: float, end: float, net_kwh: float = 0.0, net_prijs: float = 0.0, zon_kwh: float = 0.0, zon_prijs: float = 0.0) -> None:
        """One settled quarter of one unit: the content (stored kWh) at its start and end, and the kWh charged in it (at the meter side) from the grid and from the sun with their price per kWh."""
        b = self.eenheden.setdefault(key, dict(_ZERO))
        start, end = max(float(start), 0.0), max(float(end), 0.0)
        total = b["bekend"] + b["eerder"]
        if start < total:  # less than was counted (used while Pro did not run)
            _scale(b, start / total)
        else:
            b["eerder"] += start - total  # more than was counted: the price of that part is not known
        if net_kwh > 0 or zon_kwh > 0:
            b["net_kwh"] += max(net_kwh, 0.0)
            b["net_eur"] += max(net_kwh, 0.0) * float(net_prijs)
            b["zon_kwh"] += max(zon_kwh, 0.0)
            b["zon_eur"] += max(zon_kwh, 0.0) * float(zon_prijs)
        if end < start:
            _scale(b, end / start)
        elif net_kwh > 0 or zon_kwh > 0 or end - start < 0.1:  # (a small rise without a charge is the rounding of the charge level)
            b["bekend"] += end - start
        else:
            b["eerder"] += end - start

    def keep(self, keys: set[str]) -> None:
        """A battery that is no longer there does not count any more (nothing to drop when no battery is known at all)."""
        if keys:
            self.eenheden = {k: v for k, v in self.eenheden.items() if k in keys}

    def view(self) -> dict[str, Any] | None:
        """All units together: the average in ct per charged kWh, and per source kWh and ct. None while too little of the content has a known price."""
        s = {k: sum(b[k] for b in self.eenheden.values()) for k in _ZERO}
        kwh, content = s["net_kwh"] + s["zon_kwh"], s["bekend"] + s["eerder"]
        if content < 0.2 or kwh < 0.05 or s["bekend"] < SHOW_SHARE * content:
            return None
        part = lambda n: None if s[n + "_kwh"] < 0.05 else {"kwh": round(s[n + "_kwh"], 1), "ct": round(100 * s[n + "_eur"] / s[n + "_kwh"], 1)}  # noqa: E731
        return {"ct": round(100 * (s["net_eur"] + s["zon_eur"]) / kwh, 1), "net": part("net"), "zon": part("zon")}

    def to_dict(self) -> dict[str, Any]:
        return {"sinds": self.sinds, "eenheden": {k: {n: round(v, 4) for n, v in b.items()} for k, b in self.eenheden.items()}}

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "Boek":
        units = (data or {}).get("eenheden")
        out: dict[str, dict[str, float]] = {}
        for k, b in (units if isinstance(units, dict) else {}).items():
            if isinstance(b, dict) and all(isinstance(b.get(n, 0.0), (int, float)) for n in _ZERO):
                out[str(k)] = {n: float(b.get(n, 0.0)) for n in _ZERO}
        sinds = (data or {}).get("sinds")
        return cls(out, float(sinds) if isinstance(sinds, (int, float)) else None)


def moment(points: list[dict[str, Any]], nu: float, quarter: int = 900) -> dict[str, Any] | None:
    """When the content earns most: of the planned quarters that discharge (O, worth the purchase price) or feed in (V, the sell price) before the next charge from the grid, the dearest one with
    its neighbours of the same action. None when nothing of that is planned."""
    pts = []
    for p in points:
        if p["t"] + quarter <= nu:
            continue
        if p.get("action") == "L":
            break
        pts.append(p)
    worth = lambda p: p.get("sell") if p.get("action") == "V" else p.get("buy")  # noqa: E731
    use = [i for i, p in enumerate(pts) if p.get("action") in ("O", "V") and worth(p) is not None]
    if not use:
        return None
    best = max(use, key=lambda i: float(worth(pts[i])))
    a = b = best
    while a - 1 in use and pts[a - 1]["action"] == pts[best]["action"]:
        a -= 1
    while b + 1 in use and pts[b + 1]["action"] == pts[best]["action"]:
        b += 1
    vals = [float(worth(p)) for p in pts[a:b + 1]]
    return {"soort": pts[best]["action"], "van": pts[a]["t"], "tot": pts[b]["t"] + quarter, "ct": round(100 * sum(vals) / len(vals), 1)}
