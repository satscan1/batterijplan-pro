"""Maintenance charge .

A battery is best off when it now and then goes to 100 %: the reading of its charge level then stays right. With the setting "Onderhoudslading" at 1, 2, 3 or 4 weeks, Pro plans ONE full
charge when the battery was not at 100 % during that period. When it was last full comes from Pro's own charge level, or from the sensor "last full charge" of Marstek Capacity Monitor
when that is there (the most recent of the two counts).

Where the charge is planned (within the window of the plan):
  - with solar panels (a solar forecast is there): on the day with the least sun in the forecast;
  - without solar panels and a dynamic contract: in the cheapest quarters;
  - without solar panels and a fixed contract: the moment does not matter, so at night.
The planner gets only a window (``van`` .. ``tot``, quarter indexes) in which grid charging is allowed and the quarter at whose end the battery has to be full.
"""
from __future__ import annotations

import math
from datetime import datetime
from typing import Any

WEEK_S = 7 * 86400
FULL_DAY_QUARTERS = 56  # a day counts as a candidate when the plan holds at least this many of its quarters (14 hours)
MIN_SOLAR_KWH = 0.5  # less than this in the whole window = no solar panels (no forecast)
NIGHT_END_HOUR = 6  # a fixed contract without panels: full at the end of the night, at 06:00


def weeks(value: Any) -> int:
    """The setting as a number of weeks: 0 = off (anything that is not 1 to 4)."""
    try:
        w = int(str(value).strip())
    except (TypeError, ValueError):
        return 0
    return w if 1 <= w <= 4 else 0


def parse_time(text: Any) -> float | None:
    """The moment of a text such as ``2026-11-20T14:03:00+01:00`` or ``2026-11-20 14:03:00`` (a number is taken as seconds since 1970); None when it cannot be read."""
    if text is None:
        return None
    if isinstance(text, (int, float)) and not isinstance(text, bool):
        return float(text) if text > 1e9 else None
    s = str(text).strip()
    if not s or s.lower() in ("unknown", "unavailable", "none", "nan"):
        return None
    try:
        d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None
    return d.timestamp() if d.tzinfo is not None else d.astimezone().timestamp()


def last_full(own: float | None, monitor: Any = None) -> float | None:
    """When the battery was last full: the most recent of Pro's own moment and that of Marstek Capacity Monitor (a text; several units: pass the most recent)."""
    cands = [x for x in (own, parse_time(monitor)) if x is not None]
    return max(cands) if cands else None


def due(n_weeks: int, last_full_ts: float | None, since_ts: float | None, now: float) -> bool:
    """Is a maintenance charge due? Off = never. Without a known moment of a full battery the start of Pro's own counting (``since_ts``) is the reference: a new installation waits one period."""
    if n_weeks <= 0:
        return False
    ref = last_full_ts if last_full_ts is not None else since_ts
    return ref is not None and now - ref >= n_weeks * WEEK_S


def _day(t: int, tz: Any) -> str:
    return datetime.fromtimestamp(t, tz).date().isoformat()


def window(quarters: list[tuple[int, float, float]], tz: Any, fixed_contract: bool, need_quarters: int) -> dict[str, Any] | None:
    """Where to plan the maintenance charge. ``quarters``: (start, purchase price EUR/kWh, expected solar kWh) in plan order; ``need_quarters``: how many quarters of full charging power the charge
    needs at least. Returns ``{"van": first quarter index where grid charging is allowed, "tot": the quarter index at whose END the battery has to be full, "waar": "zon"|"goedkoop"|"nacht"}``
    or None when there is nothing to choose yet (with panels: no day of at least 14 hours in the plan: later)."""
    n = len(quarters)
    if n == 0:
        return None
    first = max(need_quarters - 1, 0)  # the earliest quarter that can end full
    if first >= n:
        return None
    sun = sum(q[2] for q in quarters)
    if sun > MIN_SOLAR_KWH:
        days: dict[str, list[int]] = {}
        for i, q in enumerate(quarters):
            days.setdefault(_day(q[0], tz), []).append(i)
        cands = [(sum(quarters[i][2] for i in idx), idx) for idx in days.values() if len(idx) >= FULL_DAY_QUARTERS and idx[-1] >= first]
        if not cands:
            return None
        _s, idx = min(cands, key=lambda c: (c[0], c[1][0]))  # the least sun; on a tie the earlier day
        return {"van": idx[0], "tot": max(idx[-1], first), "waar": "zon"}
    if fixed_contract:
        tf = next((i for i in range(first, n) if datetime.fromtimestamp(quarters[i][0] + 900, tz).hour == NIGHT_END_HOUR and datetime.fromtimestamp(quarters[i][0] + 900, tz).minute == 0), None)
        if tf is None:
            return None  # no night end in the plan yet: later
        return {"van": max(tf - 31, 0), "tot": tf, "waar": "nacht"}
    best, tf = math.inf, None
    for i in range(max(first, 3), n):  # the cheapest hour: the mean of four quarters, the battery is full at the end of its last quarter
        m = sum(quarters[j][1] for j in range(i - 3, i + 1)) / 4
        if m < best - 1e-9:
            best, tf = m, i
    if tf is None:
        tf = n - 1
    return {"van": max(tf - 31, 0), "tot": tf, "waar": "goedkoop"}
