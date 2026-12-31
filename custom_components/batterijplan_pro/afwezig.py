"""Away from home, from-to (no Home Assistant imports).

Both dates count as whole days away. While away the normal house profile learns nothing; a profile of its own for absence learns instead. The plan counts with that profile for the quarters inside
the period and with the normal one after it, so it looks ahead to coming home. As long as an hour of the absence profile is not learned: the base load (the lowest learned night hour of the normal profile).
"""
from __future__ import annotations

from datetime import date, datetime
from typing import Any

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import tijd
except ImportError:  # pragma: no cover
    import tijd  # type: ignore[no-redef]

NACHT_UREN = range(0, 6)
MIN_KWARTIEREN = 4  # an hour of the absence profile counts only after this many measured quarters
TESTDAG = "2026-12-12"  # the test of the switch while at home: what was learned then is thrown away once


def periode(pro: dict[str, Any]) -> tuple[date, date] | None:
    """(first day, last day) away, both included; no last day = until it is cleared (as a vacation in the calendar); None when there is no first day or the dates make no sense."""
    try:
        van, tot = date.fromisoformat(str(pro.get("afwezig_van") or "")), date.fromisoformat(str(pro.get("afwezig_tot") or "")) if pro.get("afwezig_tot") else date.max
    except ValueError:
        return None
    return (van, tot) if van <= tot else None


def weg(pro: dict[str, Any], when: datetime) -> bool:
    """``when``: local time."""
    p = periode(pro)
    return p is not None and p[0] <= when.date() <= p[1]


BEWAAR_DAGEN = 1900  # the days away that are remembered: as long as the capacity days (5 years)


def dag_weg(pro: dict[str, Any], gemerkt: set[str], iso: str) -> bool:
    """Was this day (ISO) a day away? Remembered from the time itself (``gemerkt``), or inside the period that is filled in now."""
    if iso in gemerkt:
        return True
    p = periode(pro)
    try:
        return p is not None and p[0] <= date.fromisoformat(iso) <= p[1]
    except ValueError:
        return False


def thuis(pro: dict[str, Any], gemerkt: set[str], dagen: dict[str, Any], houd: str | None = None) -> dict[str, Any]:
    """``dagen`` (per ISO day) without the days away: for every figure that learns from the past. ``houd``: a day that stays anyway (today, for what is only shown)."""
    return {d: v for d, v in dagen.items() if d == houd or not dag_weg(pro, gemerkt, d)}


def onthoud(gemerkt: set[str], when: datetime) -> None:
    gemerkt.add(when.date().isoformat())
    for d in sorted(gemerkt)[:-BEWAAR_DAGEN]:
        gemerkt.discard(d)


def basislast(profiel: list[float | None]) -> float | None:
    nacht = [profiel[h] for h in NACHT_UREN if len(profiel) == 24 and isinstance(profiel[h], (int, float))]
    nacht = nacht or [w for w in profiel if isinstance(w, (int, float))]  # no night hour learned yet: the lowest learned hour
    return float(min(nacht)) if nacht else None  # type: ignore[type-var,arg-type]


def gemeten(uur: list[float | None], n: list[int]) -> list[float | None]:
    """The hours of the absence profile that have enough measured quarters."""
    return [w if c >= MIN_KWARTIEREN else None for w, c in zip(uur, n)]


def wis_testdag(data: dict[str, Any], gemerkt: set[str]) -> bool:
    """Once, on stored data without the mark ``weg_gewist``: forget the test day. True = the absence profile must start empty too (it only held that test)."""
    if data.get("weg_gewist") or TESTDAG not in gemerkt:
        return False
    gemerkt.discard(TESTDAG)
    return True


def verbruik(pro: dict[str, Any], tijden: list[int], weg_uur: list[float | None], profiel: list[float | None], tz: str) -> dict[int, float]:
    """Expected house use in W for the quarters (start times) that fall in the absence; the others are left to the normal profile."""
    if periode(pro) is None:
        return {}
    zone, basis, out = tijd.zone(tz), basislast(profiel), {}
    for t in tijden:
        when = datetime.fromtimestamp(t, zone)
        if weg(pro, when):
            w = weg_uur[when.hour] if len(weg_uur) == 24 and isinstance(weg_uur[when.hour], (int, float)) else basis
            if w is not None:
                out[t] = float(w)
    return out
