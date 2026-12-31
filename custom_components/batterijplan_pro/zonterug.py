"""Selling the solar surplus of the morning instead of storing it (no Home Assistant imports; hidden option ``zon_terug_ochtend``).

Basic rule of Pro stays: a solar surplus is stored, and the battery never discharges while there is a surplus. This is the one exception, and only when ALL THREE hold:

(a) the sun that is still forecast for the rest of the day, with a margin (``MARGE``), fills the battery anyway before the expensive hours, even when the surplus of this quarter is not stored;
(b) selling now earns more per kWh than the same kWh would earn later from the battery, after the losses of the round trip and the margin the plan needs (the threshold, 2 ct plus wear);
(c) the adjusted forecast (zonbijstelling.py) is right: the measurement of today follows the forecast, so the rest of the day can be trusted.

``markeer`` only gives the planner the CHOICE for such a quarter (``Quarter.terug_ok``): the plan still picks the cheapest. While the plan follows it, ``geldig`` is asked every round: when
the sun turns out to be less than expected, the answer is no at once and the battery stores again.
"""
from __future__ import annotations

from typing import Any

MARGE = 0.75  # only this share of the forecast surplus of the rest of the day is counted on
BUFFER_KWH = 0.2  # the battery must be filled up to this close to full by the rest of the sun
MIN_VERHOUDING, MAX_VERHOUDING = 0.8, 1.25  # (c) the measured sun over the forecast of the half hours that are over: inside this the forecast is right
MIN_RECENT = 0.8  # (c) and the last two half hours were not far behind
MIN_VOORSPELD_KWH = 0.5  # (c) there must be at least this much forecast energy behind the ratio
NU_MIN = 0.6  # (c, every round) the measured power now against the forecast for this half hour: below this share the sun is disappointing


def betrouwbaar(st: dict[str, Any] | None) -> bool:
    """(c) The adjusted forecast is right: the ratio of measured over forecast is known and inside the limits, and the last two half hours were not far behind."""
    if not st or st.get("verhouding") is None or float(st.get("voorspeld_kwh") or 0.0) < MIN_VOORSPELD_KWH:
        return False
    if not (MIN_VERHOUDING <= float(st["verhouding"]) <= MAX_VERHOUDING):
        return False
    recent = st.get("recent")
    return recent is None or float(recent) >= MIN_RECENT


def markeer(qs: list[Any], spec: Any, level0: float, threshold: float, st: dict[str, Any] | None, dag_tot: int) -> int:
    """Set ``terug_ok`` on the quarters of the morning where all three conditions hold. ``qs``: the quarters of the plan (``Quarter``), ``spec``: the battery, ``level0``: stored kWh now,
    ``threshold``: EUR per kWh the plan needs on top, ``st``: ``ZonBijstelling.status``, ``dag_tot``: the end of the sunny part (first second after the last quarter of today the sun counts).
    Returns how many quarters were marked. The quarters are looked at in time order, and what is sold is not counted as stored for the quarters after it."""
    for q in qs:
        q.terug_ok = False
    if not qs or spec is None or not betrouwbaar(st):
        return 0
    eta_c, rt = spec.eta_charge, max(min(spec.round_trip, 1.0), 0.05)
    today = [q for q in qs if q.t < dag_tot and q.solar > 0]
    if not today:
        return 0
    half, acc, peak_t = sum(q.solar for q in today) / 2.0, 0.0, today[-1].t  # solar noon: the moment half of today's sun is over; the morning is before it
    for q in today:
        acc += q.solar
        if acc >= half:
            peak_t = q.t
            break
    cap_q = spec.max_charge_kw * 0.25 * eta_c  # most that can be stored in one quarter
    level, n = min(max(level0, spec.low), spec.high), 0
    for i, q in enumerate(qs):
        if q.t >= dag_tot:
            break
        need = q.need
        if need >= 0:
            level = max(level - need / max(spec.eta_discharge, 0.05), spec.low)  # a shortage is covered from the battery: the level can only be lower than it looks (the careful side)
            continue
        sur = -need
        if q.t >= peak_t or sur < 0.02:
            level = min(level + min(sur * eta_c, cap_q), spec.high)
            continue
        rest = sum(min(max(-x.need, 0.0) * eta_c, cap_q) for x in qs[i + 1:] if x.t < dag_tot)  # what the rest of today could still store (stored side)
        sell_now = q.sell_sol if q.sell_sol is not None else q.sell
        later = [x.sell for x in qs[i + 1:] if x.t < dag_tot + 86400]  # the price of the same kWh sold later from the battery
        best_later = max(later) if later else 0.0
        a = level + MARGE * rest >= spec.high - BUFFER_KWH  # (a) the sun still fills the battery
        b = sell_now > best_later * rt + threshold  # (b) selling now earns more than later, after the losses and the margin
        if a and b:
            q.terug_ok = True
            n += 1
        else:
            level = min(level + min(sur * eta_c, cap_q), spec.high)
    return n


def geldig(point: dict[str, Any] | None, st: dict[str, Any] | None, zon_w: float | None, kw_nu: float) -> bool:
    """Asked every round while the plan sells the surplus of this quarter: may it go on? No when the adjusted forecast is no longer right, or when the sun now is far below what is forecast
    for this half hour (``kw_nu``, kW): then the battery stores again at once."""
    if not point or not point.get("terug"):
        return True
    if not betrouwbaar(st):
        return False
    if zon_w is not None and kw_nu >= 0.5 and zon_w < NU_MIN * kw_nu * 1000.0:
        return False
    return True
