"""Capacity advice of Batterijplan Pro (no Home Assistant imports): what would more (or less) usable battery have been worth?

Per complete day, once: the day is planned again with Pro's own planner, with perfect knowledge of that day (the measured house use, the measured
solar, the real prices of the quarters), for a battery of 3 .. 20 kWh usable that starts the day empty. The charge power and the discharge power
grow with the capacity (the same battery system with more storage). The cost of a day at a capacity = what the plan pays the grid minus what is
left in the battery at 24:00 valued at the lowest purchase price (so emptying the battery is not rewarded). The prices are the prices Pro uses
(energy tax, mark-up, feed-in price with a percentage on the market price): a contract that pays the market price plus a percentage lets a larger
battery earn from feeding in, and that value is part of the figures here.

* one record per day, kept for 5 years (about 1.8 thousand small records, own storage, never in the recorder);
* ``advise``: the last 28 days (from 7 days on there is an advice): need, over- and under-capacity, the value per capacity, the value of one extra kWh, and
  the figures per week, month, quarter and year (only real days added up, nothing extrapolated);
* neutral: no verdict and nothing here controls anything.

Days measured by an earlier version (the previous version) are taken over once into their own list (``imported_records``), apart from the records above. Since 19-11-2026
 they count along in ``advise``: the ideal capacity, one kWh extra / less, five kWh extra, the over- and under-capacity, the status, the chart and the
ideal capacity and the battery of every period all use the taken-over days together with Pro's own days (an own day wins when both have the same date). They were calculated
the old way (other prices): good enough to read, not exact. Since 25-11-2026 Pro's own days have the same need as the taken-over days (``need_kwh``: house use minus solar in the expensive quarters), so the line of the card is one measure. Only what needs the cost without battery stays on Pro's own days, because that
cost is not known for a taken-over day and is never estimated: the saving now (``waarde_nu_jaar``, with the days it is about) and the euros of the periods (opgebracht,
mogelijk, gemist). The self-sufficiency per period (``self_sufficiency``) is kept as a calculation; no screen shows it (2.x has no such block).
"""
from __future__ import annotations

import calendar
import math
from dataclasses import replace
from datetime import date, datetime, timedelta
from typing import Any

try:
    from .planner import BatterySpec, PlanParams, Quarter, baseline_none, plan
except ImportError:  # pragma: no cover - flat import in the offline tests
    from planner import BatterySpec, PlanParams, Quarter, baseline_none, plan  # type: ignore[no-redef]

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import tijd
except ImportError:  # pragma: no cover
    import tijd  # type: ignore[no-redef]

CAPS = tuple(range(3, 21))  # kWh usable: the points of the curve
MIN_DAYS = 7  # below this there is no advice
GOOD_DAYS = 28  # from here the advice is called solid
KEEP_DAYS = 5 * 366  # records older than about 5 years are dropped
MIN_QUARTERS = 86  # (stilgezet 25-11-2026) was: a day with at least this many of its 96 quarters is "compleet"; now MIN_SHARE of the real length of the day
MIN_SHARE = 0.8  # a day counts when at least 80 % of the quarters of that local day is there (77 of 96, 74 of 92, 80 of 100); below it the day is "onvolledig" (shown grey/dashed, not counted in the advice)
MIN_QUARTERS_SHOW = 48  # below this a day is not shown at all (less than half the day)
OVER_SHARE = 0.15  # unused share of the usable capacity that counts as over-capacity
STEP = 0.25  # kWh grid step of the planner during the replay (the live plan uses 0.05)
PER_PASS = 3  # days calculated per pass (a pass runs in the background thread)
REC_VERSION = 4  # 4: "nodig" = house use minus solar in the expensive quarters (the measure of 2.x), quarters of the day ("qd") and fixed-contract quarters ("vast"); the old measure is kept as "geleverd"; 3: quarter count stored ("q"), incomplete days shown/excluded; 2: grid use per capacity; records of version 1 and 2 are recalculated
TREND_PP = 1.0  # self-sufficiency: a period that differs less than this many percentage points from the period before counts as equal
ZELF_ROWS = {"7d": 8, "maand": 12, "kwartaal": 8, "jaar": 5}  # periods per kind of the self-sufficiency, newest first
PERIOD_ROWS = {"dag": 35, "week": 12, "maand": 12, "kwartaal": 12, "jaar": 3}  # newest first, how many periods per kind (the same choice as the window Opbrengst, days included; the last 12 months, not only the running calendar year)


# The measure of the line "what the expensive quarters needed": the same measure as the days taken over from 2.x, so every day
# of the tile is measured alike. These are the rules of the previous version: with them the taken-over days keep their stored need. The prices are
# Pro's own purchase prices of the quarter (the 2.x prices plus a fixed amount per kWh on the same days, so the differences are the same). Nothing of 2.x is needed to run.
NEED_DELTA_CT = 6  # whole cents: a pair of a cheap and an expensive quarter is marked while the expensive one costs at least this much more
NEED_CHEAP_H = 8.0  # at most this many hours a day marked cheap
NEED_EXPENSIVE_H = 7.0  # at most this many hours a day marked expensive


def _jsround(x: float) -> int:
    return int(math.floor(x + 0.5))


def expensive_marks(prices_ct: list[float], delta_ct: int = NEED_DELTA_CT, cheap_h: float = NEED_CHEAP_H, expensive_h: float = NEED_EXPENSIVE_H) -> list[bool]:
    """Per quarter of ONE day (same order as ``prices_ct``): is it an expensive quarter. The quarters are sorted by price (equal prices keep their time order); from the cheapest and
    the most expensive quarter inward a pair is marked (one cheap, one expensive) as long as the expensive one costs at least ``delta_ct`` more, until both maximums are reached
    (a maximum that is reached stops only its own side)."""
    n = len(prices_ct)
    max_lo = _jsround(cheap_h * 4) if cheap_h > 0 else math.inf
    max_hi = _jsround(expensive_h * 4) if expensive_h > 0 else math.inf
    order = sorted(range(n), key=lambda i: prices_ct[i])
    out = [False] * n
    lo, hi, n_lo, n_hi = 0, n - 1, 0, 0
    while lo < hi:
        a, b = order[lo], order[hi]
        if prices_ct[b] - prices_ct[a] < delta_ct - 1e-9:
            break
        mark_lo, mark_hi = n_lo < max_lo, n_hi < max_hi
        if not mark_lo and not mark_hi:
            break
        n_lo += 1 if mark_lo else 0
        if mark_hi:
            out[b] = True
            n_hi += 1
        lo += 1
        hi -= 1
    return out


def need_kwh(qs: list[Quarter]) -> float:
    """House use minus solar (never below 0) in the expensive quarters of the day, kWh: what the expensive quarters needed (the measure of 2.x)."""
    marks = expensive_marks([round(q.buy * 100, 4) for q in qs])
    return round(sum(max(q.use - q.solar, 0.0) for q, m in zip(qs, marks) if m), 2)


def day_length(day: str, tz: str) -> int:
    """The number of quarters in a local day (96; 92 or 100 on the days the clock changes)."""
    z = tijd.zone(tz)
    d = date.fromisoformat(day)
    a = datetime(d.year, d.month, d.day, tzinfo=z)
    b = datetime.combine(d + timedelta(days=1), datetime.min.time(), tzinfo=z)
    return int(round((b.timestamp() - a.timestamp()) / 900))


def quarters_of(rows: list[dict[str, Any]]) -> list[Quarter]:
    """The quarters of a day from the settled shadow rows (measured use and solar, the prices of that quarter)."""
    return [Quarter(int(r["t"]), float(r["buy"]), float(r["sell"]), max(float(r["use"]), 0.0), max(float(r["sol"]), 0.0)) for r in sorted(rows, key=lambda x: x["t"])]


def scaled(spec: BatterySpec, cap: float) -> BatterySpec:
    """The battery system of ``spec`` with ``cap`` kWh usable (from 0 to 100 %); the powers grow with the capacity."""
    f = cap / spec.usable if spec.usable > 0 else 1.0
    return BatterySpec(capacity_kwh=float(cap), soc_min=0.0, soc_max=100.0, max_charge_kw=spec.max_charge_kw * f, max_discharge_kw=spec.max_discharge_kw * f, round_trip=spec.round_trip)


def run(qs: list[Quarter], spec: BatterySpec, cap: float, prm: PlanParams) -> tuple[float, float, float] | None:
    """One replay of a day at one capacity: (net cost in EUR, energy the battery delivered in kWh, the part of the house use that came from the grid in kWh). None when no plan."""
    s = scaled(spec, cap)
    r = plan(qs, s, 0.0, replace(prm, step=STEP, end_value=None))
    if not r.ok:
        return None
    net = r.cost_plan - r.end_level * r.end_value  # starts empty: what is left counts at the lowest purchase price
    out = sum(p["ac_out"] for p in r.points)
    grid_house = sum(min(max(p["net"], 0.0), p["use"]) for p in r.points)  # the same definition as the day overview of the Meters
    return round(net, 3), round(out, 2), round(grid_house, 3)


def day_record(day: str, qs: list[Quarter], spec: BatterySpec, prm: PlanParams, qd: int = 96, vast: int = 0) -> dict[str, Any] | None:
    """The record of one day: cost without battery, net cost per capacity, at the capacity of now, what the expensive quarters needed (``nodig``, the measure of 2.x), the energy the
    largest battery delivered (``geleverd``, the measure before 25-11-2026, kept), the house use with the part of it that came from the grid (per capacity and at the capacity of now),
    the quarters of that day (``qd``) and the quarters priced on a fixed contract (``vast``)."""
    if not qs or spec.usable <= 0.1:
        return None
    curve = {c: run(qs, spec, c, prm) for c in CAPS}
    now = run(qs, spec, spec.usable, prm)
    if now is None or any(v is None for v in curve.values()):
        return None
    return {"d": day, "avail": round(spec.usable, 2), "nodig": need_kwh(qs), "geleverd": curve[CAPS[-1]][1], "z": round(baseline_none(qs), 3),
            "n": {str(c): v[0] for c, v in curve.items()}, "nu": now[0], "nu_uit": now[1],
            "huis": round(sum(q.use for q in qs), 3), "gh": {str(c): v[2] for c, v in curve.items()}, "ghn": now[2], "v": REC_VERSION,
            "q": len(qs), "qd": int(qd), "vast": int(vast)}


def prune(days: dict[str, dict[str, Any]], today: date) -> int:
    old = [k for k in days if (today - date.fromisoformat(k)).days > KEEP_DAYS]
    for k in old:
        del days[k]
    return len(old)


def _opt(needs: list[float]) -> int:
    """The ideal capacity: the average need of the days, rounded up to whole kWh (the same idea as the green line of the card), within the curve."""
    return min(max(max(math.ceil(sum(needs) / len(needs) - 1e-9), 1), CAPS[0]), CAPS[-1])


def _period_key(d: date, kind: str) -> str:
    if kind == "dag":
        return d.isoformat()
    if kind == "week":
        y, w, _ = d.isocalendar()
        return f"{y}-W{w:02d}"
    if kind == "maand":
        return f"{d.year}-{d.month:02d}"
    if kind == "kwartaal":
        return f"{d.year}-Q{(d.month - 1) // 3 + 1}"
    return str(d.year)


def _period_days(d: date, kind: str) -> int:
    if kind == "dag":
        return 1
    if kind == "week":
        return 7
    if kind == "jaar":
        return 366 if calendar.isleap(d.year) else 365
    if kind == "maand":
        return calendar.monthrange(d.year, d.month)[1]
    q0 = (d.month - 1) // 3 * 3 + 1
    return sum(calendar.monthrange(d.year, m)[1] for m in range(q0, q0 + 3))


def periods(alle: dict[str, dict[str, Any]], geteld: dict[str, list[int]] | None = None) -> dict[str, list[list[Any]]]:
    """Per week, month, quarter and year (newest first), over all days (Pro's own and the taken-over days of 2.x, see ``merged``). A row:
    [period, own days counted in the euros, days in the period, ideal kWh, opgebracht EUR, mogelijk EUR, gemist EUR, [lowest, highest usable kWh in the period, in whole kWh as the card shows them], mean need kWh per day, mean usable kWh per day].
    The ideal capacity and the battery come from every day of the period. The euros are added up over Pro's own days only: the cost without battery is not known for a
    taken-over day and is never estimated (opgebracht = what the battery saved against no battery, mogelijk = the same at the ideal capacity of the period).
    A period without an own day has no euros (None). Only real day amounts are added up, nothing is extrapolated."""
    out: dict[str, list[list[Any]]] = {}
    keys = sorted(alle)
    for kind, rows in PERIOD_ROWS.items():
        groups: dict[str, list[dict[str, Any]]] = {}
        first: dict[str, date] = {}
        for k in keys:
            d = date.fromisoformat(k)
            pk = _period_key(d, kind)
            groups.setdefault(pk, []).append(alle[k])
            first.setdefault(pk, d)
        keep = sorted(groups)
        res: list[list[Any]] = []
        aantal: list[int] = []  # per row: the days that count
        for pk in keep[-rows:][::-1]:
            recs = [r for r in groups[pk] if not r.get("onvolledig")]
            if not recs:
                continue
            opt = _opt([r["need"] for r in recs])
            own = [r for r in recs if r["z"] is not None]
            now = sum(r["z"] - r["nu"] for r in own) if own else None
            best = sum(r["z"] - r["n"][str(opt)] for r in own) if own else None
            av = [r["avail"] for r in recs]
            res.append([pk, len(own), _period_days(first[pk], kind), opt, None if now is None else round(now, 2), None if best is None else round(best, 2),
                        None if now is None else round(best - now, 2) + 0.0, [float(round(min(av))), float(round(max(av)))],
                        round(sum(r["need"] for r in recs) / len(recs), 2), round(sum(av) / len(av), 2)])  # 1.0.8: the mean need and the mean usable kWh per day of the period (the chart of the window follows the period)
            aantal.append(len(recs))
        out[kind] = res
        if geteld is not None:
            geteld[kind] = aantal
    return out


def totalen(rows: list[list[Any]]) -> dict[str, Any]:
    """The totals of the periods shown (the block under the chart of the window Capaciteit; worked out here, so the window and the shared values
    read the same figures): the mean need per day over the rows, what the battery earned and could have earned (rows with both only), and the used share in whole %."""
    if not rows:
        return {}
    met = [r for r in rows if r[4] is not None and r[5] is not None]
    op = sum(r[4] for r in met) if met else None
    mog = sum(max(r[5], r[4]) for r in met) if met else None
    return {"aantal": len(rows), "nodig_gem": round(sum(r[3] if r[8] is None else r[8] for r in rows) / len(rows), 4),
            "opgebracht": None if op is None else round(op, 4), "mogelijk": None if mog is None else round(mog, 4),
            "benut_pct": min(100, _jsround(op / mog * 100)) if met and mog > 0 else None}


FULL_DAY = 96  # a day has 96 quarters; fewer means quarters are missing

def _is_incomplete(r: dict[str, Any]) -> bool:
    """Does the day not count (shown grey/dashed with the same mark): fewer than 80 % of the quarters of that day, a quarter priced on a fixed contract (a
    test on a fixed contract must not colour the advice), or a record of an older version (its need was the other measure)."""
    if int(r.get("v", REC_VERSION)) < REC_VERSION:
        return True
    if int(r.get("vast") or 0) > 0:
        return True
    return int(r.get("q", FULL_DAY)) < _jsround(MIN_SHARE * int(r.get("qd") or FULL_DAY))


def merged(own: dict[str, dict[str, Any]], imp: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    """Pro's own days and the taken-over days of 2.x as one list of days with the same fields (an own day wins when both have the same date):
    ``need`` (own: ``nodig``, house use minus solar in the expensive quarters since record version 4; taken over: ``vraag``, the same measure), ``avail``, ``n`` (net cost per capacity), ``nu`` (net cost at the capacity of that day),
    ``nu_uit`` and ``z`` (the cost without battery; both None for a taken-over day), ``bron`` (``pro`` or ``2.x``) and ``onvolledig`` (True when the day does not count, see ``_is_incomplete``)."""
    out: dict[str, dict[str, Any]] = {}
    for k, r in ((imp or {}).get("dagen") or {}).items():
        out[k] = {"d": k, "need": r["vraag"], "avail": r["avail"], "n": r["n"], "nu": r["nu"], "nu_uit": None, "z": None, "bron": "2.x", "onvolledig": False}
    for k, r in own.items():
        out[k] = {"d": k, "need": r["nodig"], "avail": r["avail"], "n": r["n"], "nu": r["nu"], "nu_uit": r.get("nu_uit"), "z": r["z"], "bron": "pro", "onvolledig": _is_incomplete(r)}
    return out


def _unused(r: dict[str, Any]) -> bool:
    """More than OVER_SHARE of the battery stayed unused that day (a taken-over day: what the battery had left over from the need)."""
    left = r["avail"] - r["nu_uit"] if r.get("nu_uit") is not None else max(r["avail"] - r["need"], 0.0)
    return left > OVER_SHARE * r["avail"]


def advise(days: dict[str, dict[str, Any]], markup_pct: float = 0.0, imp: dict[str, Any] | None = None) -> dict[str, Any]:
    """The advice from the last 28 days, Pro's own days and the taken-over days of 2.x together (see the top of this file). ``markup_pct``: the percentage on the feed-in price of the
    contract (shown as a note: the value of extra storage includes feeding in)."""
    alle = merged(days, imp)
    keys = sorted(alle)
    recs_all = [alle[k] for k in keys[-GOOD_DAYS:]]
    recs = [r for r in recs_all if not r.get("onvolledig")]  # only complete days count in the advice
    n = len(recs)
    own_recs = [r for r in recs if r["bron"] == "pro"]
    opt = _opt([r["need"] for r in recs]) if recs else None
    n_onvolledig = sum(1 for r in recs_all if r.get("onvolledig"))
    res: dict[str, Any] = {"status": "te_weinig_dagen", "dagen": n, "min_dagen": MIN_DAYS, "goed_dagen": GOOD_DAYS, "opslag_pct": round(markup_pct, 1),
                           "totaal_dagen": len(days), "dagen_eigen": len(own_recs), "dagen_overgenomen": n - len(own_recs), "dagen_onvolledig": n_onvolledig, "perioden": periods(alle, geteld := {}) if alle else {},
                           "eigen_vanaf": min(days) if days else None, "overgenomen_op": (imp or {}).get("op") if (imp or {}).get("dagen") else None}
    res["totalen"] = {k: totalen(v) for k, v in res["perioden"].items()}  # see ``totalen``
    res["geteld"] = geteld if alle else {}
    res["dagboek"] = dagboek(alle)
    if not recs_all:
        res["reeks"] = []
        return res
    res["van"], res["tot"] = recs_all[0]["d"], recs_all[-1]["d"]
    res["reeks"] = [[r["d"], r["need"], r["avail"], r["nu"], r["n"].get(str(opt), r["nu"]), r["bron"], r.get("onvolledig", False)] for r in recs_all]  # the chart: all days (incomplete days shown grey/dashed)
    if n < MIN_DAYS:
        return res
    needs = sorted(r["need"] for r in recs)
    avail = recs[-1]["avail"]
    scale = 365.0 / n  # EUR per year from the days that were measured
    sums = [(float(c), sum(r["n"][str(c)] for r in recs)) for c in CAPS]
    now_sum = sum(r["nu"] for r in recs)

    def diff(cap: float) -> float:  # EUR per year that a battery of ``cap`` kWh would have saved extra compared with the battery of now (a difference of net cost: needs no cost without battery)
        return (now_sum - _cost_at(sums, cap)) * scale

    own_scale = 365.0 / len(own_recs) if own_recs else None  # the saving against no battery is known for Pro's own days only
    now_year = sum(r["z"] - r["nu"] for r in own_recs) * own_scale if own_recs else None
    base = now_year if now_year is not None else 0.0  # the curve is anchored on the saving now; without own days it shows the difference with now
    res.update({
        "status": "degelijk" if n >= GOOD_DAYS else "experiment", "optimaal": opt, "beschikbaar": avail,
        "dagen_te_weinig": sum(1 for r in recs if r["need"] > r["avail"] + 1e-9), "dagen_over": sum(1 for r in recs if _unused(r)),
        "nodig_gem": round(sum(needs) / n, 2), "nodig_max": needs[-1],
        "besparing_dagen": len(own_recs), "besparing_van": own_recs[0]["d"] if own_recs else None, "besparing_tot": own_recs[-1]["d"] if own_recs else None,
        "waarde_nu_jaar": None if now_year is None else round(now_year, 2), "curve_basis": "besparing" if now_year is not None else "verschil",
        "curve": [[c, round(base + diff(c), 2)] for c in CAPS], "extra_kwh_jaar": round(diff(avail + 1), 2), "extra_5kwh_jaar": round(diff(avail + 5), 2),
        "minder_kwh_jaar": round(-diff(max(avail - 1, 0.0)), 2), "verschil_ideaal": round(sum(r["nu"] - r["n"][str(opt)] for r in recs), 2),
    })
    return res


def dagboek(alle: dict[str, dict[str, Any]]) -> list[list[Any]]:
    """Every stored day, oldest first (the CSV export of the window Capaciteit, 1.0.8): [day, need kWh, usable kWh of that day, what the battery saved that day in EUR (None for a
    taken-over day: its cost without battery is not known and never estimated), 1 = Pro's own day / 0 = taken over from 2.x, 1 = the day does not count]. Compact: about 1.8 thousand rows after 5 years."""
    return [[k, round(float(r["need"]), 2), round(float(r["avail"]), 1), None if r["z"] is None else round(r["z"] - r["nu"], 2), 1 if r["bron"] == "pro" else 0, 1 if r.get("onvolledig") else 0]
            for k, r in sorted(alle.items())]


def imported_records(raw: Any) -> dict[str, dict[str, Any]]:
    """The day records of the earlier version (read once from its file), cleaned: only a complete day (date, usable capacity, the need and the net cost at every capacity of
    the curve and at the capacity of that day) is kept; everything else is left out. Kept per day: ``vraag`` (the need as that version defined it), ``avail``, ``n`` (net cost
    per capacity, EUR) and ``nu`` (net cost at the capacity of that day). The earnings against another controller and the settings of that version are not kept."""
    out: dict[str, dict[str, Any]] = {}
    if not isinstance(raw, dict):
        return out
    for key, r in raw.items():
        try:
            day = date.fromisoformat(str(r.get("day") or key))
            n = {str(c): round(float(r["net"][str(c)]), 3) for c in CAPS}
            nu, avail, need = round(float(r["net_now"]), 3), float(r["avail"]), float(r["need"])
        except (AttributeError, KeyError, TypeError, ValueError):
            continue
        if not all(math.isfinite(v) for v in (*n.values(), nu, avail, need)) or avail <= 0 or need < 0:
            continue
        out[day.isoformat()] = {"d": day.isoformat(), "avail": round(avail, 2), "vraag": round(need, 2), "n": n, "nu": nu}
    return out


def _cost_at(sums: list[tuple[float, float]], cap: float) -> float:
    """The net cost of a set of days at any capacity, between the points of the curve (outside the curve: its end)."""
    if cap <= sums[0][0]:
        return sums[0][1]
    for (x0, y0), (x1, y1) in zip(sums, sums[1:]):
        if x0 <= cap <= x1:
            return y0 + (y1 - y0) * (cap - x0) / (x1 - x0)
    return sums[-1][1]


def import_info(imp: dict[str, Any] | None, own_first: str | None = None) -> dict[str, Any] | None:
    """What the card needs to know about the taken-over days: from when to when, how many, when they were taken over and from when Pro calculates itself. None when nothing was taken over."""
    days = (imp or {}).get("dagen") or {}
    if not days:
        return None
    keys = sorted(days)
    return {"bron": str((imp or {}).get("bron") or ""), "op": (imp or {}).get("op"), "van": keys[0], "tot": keys[-1], "dagen": len(keys), "eigen_vanaf": own_first}


def _zelf_pct(huis: float, grid: float) -> float:
    return round(100.0 * (1.0 - grid / huis), 1) if huis > 1e-9 else 0.0


def self_sufficiency(own: dict[str, dict[str, Any]], ideal: int) -> dict[str, list[list[Any]]]:
    """Self-sufficiency per period (newest first), from Pro's own days that carry the grid use per capacity (records of version 2). A row:
    [period, days measured, days in the period, house use kWh, % at the capacity of now, % at the ideal capacity, trend]. Self-sufficiency = the part of the house use that
    did not come from the grid. ``trend`` compares the percentage of now with the period before it: ``op``, ``neer`` or ``gelijk`` (within TREND_PP points; None for the
    oldest period). ``7d`` = blocks of seven days counted back from the newest day."""
    recs = {k: r for k, r in own.items() if r.get("gh") and r.get("huis") is not None and r.get("ghn") is not None}
    out: dict[str, list[list[Any]]] = {kind: [] for kind in ZELF_ROWS}
    if not recs:
        return out
    newest = date.fromisoformat(max(recs))
    for kind, rows in ZELF_ROWS.items():
        groups: dict[str, list[dict[str, Any]]] = {}
        first: dict[str, date] = {}
        for k in sorted(recs):
            d = date.fromisoformat(k)
            pk = f"{newest - timedelta(days=(newest - d).days // 7 * 7 + 6)}" if kind == "7d" else _period_key(d, kind)  # 7d: the first day of the block
            groups.setdefault(pk, []).append(recs[k])
            first.setdefault(pk, d)
        keep = sorted(groups)[-rows:][::-1]
        res: list[list[Any]] = []
        for pk in keep:
            rs = groups[pk]
            huis = sum(r["huis"] for r in rs)
            now = _zelf_pct(huis, sum(r["ghn"] for r in rs))
            best = _zelf_pct(huis, sum(r["gh"].get(str(ideal), r["ghn"]) for r in rs))
            res.append([pk, len(rs), 7 if kind == "7d" else _period_days(first[pk], kind), round(huis, 1), now, best, None])
        for i, row in enumerate(res[:-1]):
            diff = row[4] - res[i + 1][4]
            row[6] = "op" if diff > TREND_PP else "neer" if diff < -TREND_PP else "gelijk"
        out[kind] = res
    return out


def todo(shadow_days: dict[str, list[dict[str, Any]]], done: dict[str, dict[str, Any]], tz: str, now: float) -> list[str]:
    """Days (not today) that have no record yet and at least MIN_QUARTERS_SHOW quarters, oldest first. Days below MIN_QUARTERS are marked onvolledig in the record."""
    today = datetime.fromtimestamp(now, tijd.zone(tz)).date().isoformat()
    return [d for d in sorted(shadow_days) if d < today and len(shadow_days[d]) >= MIN_QUARTERS_SHOW and (d not in done or done[d].get("v") != REC_VERSION)]
