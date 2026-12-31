"""The dynamic reserve (no Home Assistant imports).

Setting "Reserve: vast / dynamisch". Fixed (the standard): the number "Minimale reserve" is the reserve, every day, as before. Dynamic: every evening at the start of the off-peak hours Pro sets the
reserve for that night and the next day from the sun expected after the night: the sun fills the battery completely = 0,3 x the number; almost no sun = 1,2 x the number; in between linear.
The sun is counted like the release for the car does (``vrijgave``): per quarter what the panels give above the house use, the most the battery takes in per quarter, with the efficiency of charging,
against the room between the lowest and the highest level without the margin. Never above what the battery can hold, never below zero (the lowest level of the battery itself is under it).
"""
from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any, Callable

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import tijd
except ImportError:  # pragma: no cover
    import tijd  # type: ignore[no-redef]

QUARTER = 900
FACTOR_VOL = 0.3  # the sun of tomorrow fills the battery completely
FACTOR_LEEG = 1.2  # almost no sun
RETRY_S = 900.0  # no forecast yet: look again after this long


def periode(now: float, tz: str, nacht: tuple[int, int]) -> str:
    """The day (ISO) on which the night that runs now (or the last one) began: from the start hour of the off-peak hours on, until the next start."""
    van, tot = nacht if nacht[0] != nacht[1] else (23, 7)
    loc = datetime.fromtimestamp(now, tijd.zone(tz))
    return (loc.date() if loc.hour >= van else loc.date() - timedelta(days=1)).isoformat()


def zondag(per: str, nacht: tuple[int, int]) -> date:
    """The day of the sun that follows the night that began on ``per``: the next day for a night over midnight (23-07), the same day for a night inside one day (01-06)."""
    van, tot = nacht if nacht[0] != nacht[1] else (23, 7)
    d = date.fromisoformat(per)
    return d + timedelta(days=1) if van > tot else d


def factor(vulling: float) -> float:
    """0 = almost no sun -> 1,2; 1 or more = the sun fills the battery completely -> 0,3; linear in between."""
    v = min(max(float(vulling), 0.0), 1.0)
    return round(FACTOR_LEEG - (FACTOR_LEEG - FACTOR_VOL) * v, 4)


def zon_opname(pv_kw: dict[int, float], dag: date, tz: str, huis_w: Callable[[int], float], eta_laden: float, max_laden_kw: float) -> tuple[float, float]:
    """(what the sun can put into the battery on ``dag`` in kWh stored, the total solar energy expected that day in kWh). ``pv_kw``: the raw forecast per half hour (kW), ``huis_w``: the expected house use
    in W at an hour of the day (the learned profile)."""
    zone = tijd.zone(tz)
    d0 = int(datetime(dag.year, dag.month, dag.day, tzinfo=zone).timestamp())
    d1 = int((datetime(dag.year, dag.month, dag.day, tzinfo=zone) + timedelta(days=1)).timestamp())
    cap_q = max(max_laden_kw, 0.0) * QUARTER / 3600.0 * max(eta_laden, 0.0)
    opname = totaal = 0.0
    t = d0
    while t < d1:
        loc = datetime.fromtimestamp(t, zone)
        zon_kwh = float(pv_kw.get(t // 1800 * 1800, 0.0) or 0.0) * QUARTER / 3600.0
        totaal += zon_kwh
        over = max(zon_kwh - max(huis_w(loc.hour), 0.0) * QUARTER / 3600.0 / 1000.0, 0.0)
        opname += min(over * eta_laden, cap_q)
        t += QUARTER
    return opname, totaal


def bereken(basis_kwh: float, opname_kwh: float, ruimte_kwh: float, bruikbaar_kwh: float) -> dict[str, Any]:
    """The reserve of the coming night and day. ``ruimte_kwh``: the room the sun has to fill (highest level - lowest level - margin); ``bruikbaar_kwh``: what the battery can hold above its lowest level
    (the reserve never goes above it)."""
    vul = opname_kwh / ruimte_kwh if ruimte_kwh > 1e-6 else 0.0
    f = factor(vul)
    kwh = min(max(basis_kwh * f, 0.0), max(bruikbaar_kwh, 0.0))
    return {"factor": f, "vulling": round(min(max(vul, 0.0), 1.0), 3), "kwh": round(kwh, 3), "basis_kwh": round(basis_kwh, 3)}
