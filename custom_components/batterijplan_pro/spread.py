"""Learned advice for the price difference (no Home Assistant imports): from which price difference on should Pro discharge and feed in?

The setting "Ontladen en terugleveren bij een prijsverschil van minstens" (ct per discharged kWh, counted after the losses of the battery) is the cost per
discharged kWh in the planner. Pro learns the best value for the own situation the same way it learns its other settings: from what really happened in the last days.

Per complete day, once: the day is planned with Pro's own planner at every candidate (2, 4 ... 20 ct), with the house use as Pro FORECASTS it (the learned profile per hour)
and the prices of that day, and the plan is then carried out on what was MEASURED (house use and solar of that quarter). So a plan that was too bold for a day on which the
house used more than the forecast pays for it, like in real life. The result of a candidate on a day = the grid cost + a wear post per discharged kWh - what is
left in the battery at midnight valued at the lowest purchase price. The wear post is weighed by cycles against the warranty (warranty.py; the fixed WEAR_CT of 2 ct as long as
something is unknown). A candidate below the wear post is never advised: a cycle must at least pay for its own wear.

* one record per day, kept for 120 days (small, own storage);
* ``advise``: the last 28 days (from 7 days on there is an advice): the candidate with the lowest total; of candidates that are practically as good the highest one wins
  (fewer cycles); the value now is placed on the same curve (between two candidates it is interpolated);
* only an advice: nothing here changes a setting or controls anything. The solar forecast error is not in it (only the house use forecast).
"""
from __future__ import annotations

from dataclasses import replace
from datetime import datetime
from typing import Any

try:
    from .planner import BatterySpec, PlanParams, Quarter, apply_decision, auto_end_value, grid_cost, plan
except ImportError:  # pragma: no cover - flat import in the offline tests
    from planner import BatterySpec, PlanParams, Quarter, apply_decision, auto_end_value, grid_cost, plan  # type: ignore[no-redef]

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import tijd
except ImportError:  # pragma: no cover
    import tijd  # type: ignore[no-redef]

CANDIDATES = tuple(range(2, 21, 2))  # ct per discharged kWh
WEAR_CT = 2.0  # ct per discharged kWh: the fixed wear post, used as long as the warranty weighing (warranty.py) has no data
MIN_DAYS = 7  # below this there is no advice
GOOD_DAYS = 28  # from here the advice is called solid
KEEP_DAYS = 120
MIN_QUARTERS = 86  # a day counts when at least this many of its 96 quarters were settled
DOT_CT = 2.0  # an orange dot when the advice differs this much (or more) from the setting
TIE_EUR_PER_DAY = 0.005  # candidates within this much (per day) of the best count as equally good: the highest wins
STEP = 0.25  # kWh grid step of the planner during the replay (the live plan uses 0.05)
PER_PASS = 3  # days calculated per pass (a pass runs in the background thread)
REC_VERSION = 2  # 2: 20-11-2026 the plan also makes the exact moves of Nul op de Meter (planner.py): records of version 1 were made with the old planner and are made again, so the advice never mixes two planners


def quarters_of(rows: list[dict[str, Any]]) -> list[Quarter]:
    """The quarters of a day from the settled shadow rows (measured use and solar, the prices of that quarter)."""
    return [Quarter(int(r["t"]), float(r["buy"]), float(r["sell"]), max(float(r["use"]), 0.0), max(float(r["sol"]), 0.0)) for r in sorted(rows, key=lambda x: x["t"])]


def forecast_of(qs: list[Quarter], profile_w: list[float | None], tz: str) -> list[Quarter]:
    """The same quarters with the house use as Pro forecasts it: the learned profile per hour of the day (W). An hour without a learned value keeps the measured use."""
    out = []
    zone = tijd.zone(tz)
    for q in qs:
        w = profile_w[datetime.fromtimestamp(q.t, zone).hour] if len(profile_w) == 24 else None
        use = q.use if not isinstance(w, (int, float)) else max(float(w), 0.0) * 0.25 / 1000.0
        out.append(Quarter(q.t, q.buy, q.sell, use, q.solar, q.limit, q.offpeak, q.sell_sol))
    return out


def evaluate(measured: list[Quarter], decisions: dict[int, float], spec: BatterySpec, end_value: float) -> tuple[float, float]:
    """The plan (change of the stored energy per quarter) carried out on the MEASURED quarters, from an empty battery: (net result in EUR before the wear post, kWh discharged)."""
    level = spec.low
    cost = out = 0.0
    for q in measured:
        level, ac_in, ac_out = apply_decision(level, decisions.get(q.t, 0.0), spec)
        cost += grid_cost(q.need + ac_in - ac_out, q.buy, q.sell, q.sol)
        out += ac_out
    return cost - (level - spec.low) * end_value, out


def day_record(day: str, measured: list[Quarter], profile_w: list[float | None], tz: str, spec: BatterySpec, prm: PlanParams, wear_ct: float = WEAR_CT) -> dict[str, Any] | None:
    """The record of one day: per candidate the net result in EUR (grid cost + wear post - value of what is left) and the kWh discharged. None when no plan is possible."""
    if not measured or spec.usable <= 0.1:
        return None
    forecast = forecast_of(measured, profile_w, tz)
    ev = auto_end_value(measured, spec)
    k: dict[str, float] = {}
    o: dict[str, float] = {}
    for c in CANDIDATES:
        r = plan(forecast, spec, spec.low, replace(prm, threshold=c / 100.0, step=STEP, end_value=ev))
        if not r.ok:
            return None
        net, out = evaluate(measured, {p["t"]: p["dk"] for p in r.points}, spec, ev)
        k[str(c)] = round(net + wear_ct / 100.0 * out, 4)
        o[str(c)] = round(out, 2)
    return {"d": day, "k": k, "o": o, "w": round(wear_ct, 2), "v": REC_VERSION}


def prune(days: dict[str, dict[str, Any]], today: Any) -> int:
    old = [k for k in days if (today - datetime.fromisoformat(k).date()).days > KEEP_DAYS]
    for k in old:
        del days[k]
    return len(old)


def _at(curve: list[tuple[float, float]], ct: float) -> float:
    """The total at any price difference, between the points of the curve (outside it the nearest end)."""
    if ct <= curve[0][0]:
        return curve[0][1]
    for (x0, y0), (x1, y1) in zip(curve, curve[1:]):
        if x0 <= ct <= x1:
            return y0 + (y1 - y0) * (ct - x0) / (x1 - x0)
    return curve[-1][1]


def advise(days: dict[str, dict[str, Any]], current_ct: float) -> dict[str, Any]:
    """The advice from the last 28 days. ``current_ct``: the setting now."""
    keys = sorted(days)[-GOOD_DAYS:]
    n = len(keys)
    wear = float(days[keys[-1]].get("w", WEAR_CT)) if keys else WEAR_CT  # the wear post of the newest day: below it nothing is advised
    res: dict[str, Any] = {"status": "te_weinig_dagen", "dagen": n, "min_dagen": MIN_DAYS, "nu": round(current_ct, 1), "advies": None, "afwijking": False,
                           "slijtage_ct": round(wear, 2), "scheelt_eur": None, "kandidaten": list(CANDIDATES)}
    if n < MIN_DAYS:
        return res
    totals = {c: sum(float(days[k]["k"][str(c)]) for k in keys) for c in CANDIDATES}
    best = min(totals.values())
    tol = TIE_EUR_PER_DAY * n
    ok = [c for c, v in totals.items() if v <= best + tol and c >= wear] or [c for c in CANDIDATES if c >= wear] or [CANDIDATES[-1]]
    advice = max(ok)  # never below the wear post; of practically equal candidates the highest
    curve = [(float(c), totals[c]) for c in CANDIDATES]
    now_total = _at(curve, current_ct)
    res.update({"status": "degelijk" if n >= GOOD_DAYS else "experiment", "advies": advice, "afwijking": abs(advice - current_ct) >= DOT_CT - 1e-9,
                "scheelt_eur": round(now_total - totals[advice], 2), "curve": [[c, round(v, 2)] for c, v in totals.items()],
                "uit_kwh_advies": round(sum(float(days[k]["o"][str(advice)]) for k in keys), 1)})
    return res


def todo(shadow_days: dict[str, list[dict[str, Any]]], done: dict[str, dict[str, Any]], tz: str, now: float) -> list[str]:
    """The complete days (settled quarters; not today) that have no record yet, oldest first."""
    today = datetime.fromtimestamp(now, tijd.zone(tz)).date().isoformat()
    return [d for d in sorted(shadow_days) if d < today and len(shadow_days[d]) >= MIN_QUARTERS and (d not in done or done[d].get("v") != REC_VERSION)]
