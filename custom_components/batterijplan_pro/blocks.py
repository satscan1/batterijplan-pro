"""The expensive blocks of the day and the house use per block (no Home Assistant imports): the rows of "Zo verbruikt je huis" in the Advice window.

Per day Pro finds two expensive blocks of two whole hours: the most expensive stretch in the morning (from 05:00 to 12:00) and the most expensive stretch in the evening
(from 15:00 to 24:00). The rows are then: Night (up to the morning block), Morning expensive, Day (between), Evening expensive, Late (after the evening block).

Where the blocks come from, per day, in this order (after the price analysis of the same day):

* ``tarief``: a fixed contract with off-peak and peak hours: the blocks lie in the peak hours (the dearest rate), as close as possible to the usual place of the block;
* ``prijzen``: a dynamic contract and the prices of THAT day are known for all hours of both windows: the dearest two hours of the day itself;
* ``geleerd``: the prices of that day are not known: the pattern of the last 28 days, per kind of day (working day or weekend and public holiday);
* ``standaard``: nothing to learn from yet (or a fixed single price, which has no shape): the usual place of the season (winter 08 and 17, spring and autumn 07 and 18, summer 06 and 20 h).

Only arithmetic on numbers it is given: it controls nothing.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, tzinfo
from typing import Any, Callable

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import tijd
except ImportError:  # pragma: no cover
    import tijd  # type: ignore[no-redef]

LENGTH = 2  # hours per expensive block
MORNING = (5, 12)  # the morning block lies inside these hours
EVENING = (15, 24)  # the evening block lies inside these hours
LEARN_DAYS = 28  # the pattern is learned from this many days before the day
MIN_LEARN = 3  # at least this many days of the same kind of day are needed to learn from
MIN_SHAPE = 0.0001  # EUR/kWh: a day whose dearest and cheapest hour differ less has no price shape
TREND_PCT = 10.0  # a block that differs less than this from the earlier blocks counts as equal (trend)
# the usual place of the blocks (start hours: morning, evening) per season, from the prices of 2023 to 2026
SEASON_START = {"winter": (8, 17), "tussen": (7, 18), "zomer": (6, 20)}
ROWS = (("nacht", False), ("ochtend", True), ("dag", False), ("avond", True), ("laat", False))


def season(month: int) -> str:
    return "winter" if month in (11, 12, 1, 2) else "zomer" if month in (5, 6, 7, 8) else "tussen"


def default_start(d: date) -> tuple[int, int]:
    """The usual start hours (morning, evening) of the season of day ``d``."""
    return SEASON_START[season(d.month)]


def hour_means(prices: dict[int, float], d: date, zone: tzinfo) -> dict[int, float]:
    """Mean price per local hour of day ``d`` from quarter prices (``{quarter start: price}``); an hour without a quarter is not in the result."""
    acc: dict[int, list[float]] = {}
    for t, p in prices.items():
        local = datetime.fromtimestamp(int(t), zone)
        if local.date() == d:
            acc.setdefault(local.hour, []).append(float(p))
    return {h: sum(v) / len(v) for h, v in acc.items()}


def _window_ok(hp: dict[int, float], lo: int, hi: int) -> bool:
    return all(h in hp for h in range(lo, hi))


def complete(hp: dict[int, float]) -> bool:
    """All hours of both windows are known."""
    return _window_ok(hp, *MORNING) and _window_ok(hp, *EVENING)


def has_shape(hp: dict[int, float]) -> bool:
    return bool(hp) and max(hp.values()) - min(hp.values()) > MIN_SHAPE


def best_start(hp: dict[int, float], window: tuple[int, int], length: int = LENGTH) -> int | None:
    """Start hour of the dearest ``length`` hours in a row inside the window (the earliest when equal); None when an hour is missing."""
    lo, hi = window
    if not _window_ok(hp, lo, hi):
        return None
    return max(range(lo, hi - length + 1), key=lambda s: (round(sum(hp[s + i] for i in range(length)) / length, 6), -s))


def from_prices(hp: dict[int, float]) -> tuple[int, int] | None:
    """(morning start, evening start) from the prices of one day; None without a price shape or without all hours of both windows."""
    if not complete(hp) or not has_shape(hp):
        return None
    m, e = best_start(hp, MORNING), best_start(hp, EVENING)
    return None if m is None or e is None else (m, e)


def learned(profiles: list[dict[int, float]]) -> tuple[int, int] | None:
    """(morning start, evening start) from the mean price pattern of several days; None when there are fewer than ``MIN_LEARN`` days."""
    usable = [p for p in profiles if complete(p) and has_shape(p)]
    if len(usable) < MIN_LEARN:
        return None
    mean = {h: sum(p[h] for p in usable) / len(usable) for h in range(24) if all(h in p for p in usable)}
    return from_prices(mean)


def from_tariff(d: date, zone: tzinfo, is_dal: Callable[[datetime], bool]) -> tuple[int, int] | None:
    """(morning start, evening start) for a fixed contract with off-peak hours: the usual place of the season, moved to the peak hours when it lies (partly) in off-peak hours.
    None when the day has no peak hours inside a window (a weekend that is off-peak all day)."""
    peak = {h: not is_dal(datetime(d.year, d.month, d.day, h, 30, tzinfo=zone)) for h in range(24)}
    out = []
    for window, usual in zip((MORNING, EVENING), default_start(d)):
        lo, hi = window
        cands = range(lo, hi - LENGTH + 1)
        score = {s: sum(1 for i in range(LENGTH) if peak[s + i]) for s in cands}
        top = max(score.values())
        if top < LENGTH:
            return None  # no two peak hours in a row in this window: no expensive block by tariff
        out.append(min((s for s in cands if score[s] == top), key=lambda s: (abs(s - usual), s)))
    return out[0], out[1]


def day_blocks(d: date, zone: tzinfo, contract: str, hp_of: Callable[[date], dict[int, float]], weekend_of: Callable[[date], bool],
               is_dal: Callable[[datetime], bool] | None, dates_known: list[date]) -> tuple[int, int, str]:
    """(morning start, evening start, source) of day ``d``. ``hp_of(date)``: mean price per hour of that day (may be partial); ``dates_known``: days with stored prices."""
    if contract == "dag_nacht" and is_dal is not None:
        b = from_tariff(d, zone, is_dal)
        if b is not None:
            return b[0], b[1], "tarief"
    elif contract == "dynamisch":
        b = from_prices(hp_of(d))
        if b is not None:
            return b[0], b[1], "prijzen"
        prev = [p for p in dates_known if p < d and (d - p).days <= LEARN_DAYS and weekend_of(p) == weekend_of(d)]
        b = learned([hp_of(p) for p in prev])
        if b is not None:
            return b[0], b[1], "geleerd"
    m, e = default_start(d)
    return m, e, "standaard"


def house_blocks(days: dict[str, list[dict[str, Any]]], today: str, now: float, tz: str, contract: str = "dynamisch", extra_prices: dict[int, float] | None = None,
                 is_dal: Callable[[datetime], bool] | None = None, weekend_of: Callable[[date], bool] | None = None, n_days: int = 7) -> dict[str, Any]:
    """The house use (kWh, without the EV charger) per block of the day, for today and the days before (newest first), with the blocks of every day.

    ``days``: settled quarters per local date (rows with ``t``, ``use`` in kWh and ``buy``, the price of the quarter). ``extra_prices``: more known quarter prices (the
    rest of today, tomorrow). Per cell: ``kwh``, ``status`` (``klaar``: all quarters settled; ``loopt``: going on; ``deels``: quarters missing; None: not started or no data)
    and ``van`` / ``tot`` (the hours of the block on that day). The trend per row compares the newest ``klaar`` value with the mean of the other ``klaar`` values."""
    zone = tijd.zone(tz)
    wk = weekend_of or (lambda x: x.weekday() >= 5)
    t0 = date.fromisoformat(today)
    dates = [t0 - timedelta(days=i) for i in range(n_days)]
    now_local = datetime.fromtimestamp(now, zone)
    # the quarter prices per date: the settled quarters and the other known prices
    per_date: dict[date, dict[int, float]] = {}
    for iso, rows in days.items():
        try:
            d = date.fromisoformat(iso)
        except ValueError:
            continue
        for r in rows:
            if r.get("buy") is not None:
                per_date.setdefault(d, {})[int(r["t"])] = float(r["buy"])
    for t, p in (extra_prices or {}).items():
        d = datetime.fromtimestamp(int(t), zone).date()
        per_date.setdefault(d, {}).setdefault(int(t), float(p))
    cache: dict[date, dict[int, float]] = {}

    def hp_of(d: date) -> dict[int, float]:
        if d not in cache:
            cache[d] = hour_means(per_date.get(d, {}), d, zone)
        return cache[d]

    known = sorted(per_date)
    plan: list[tuple[int, int, int, int, str]] = []  # per day: morning from, morning to, evening from, evening to, source
    for d in dates:
        m, e, src = day_blocks(d, zone, contract, hp_of, wk, is_dal, known)
        plan.append((m, m + LENGTH, e, e + LENGTH, src))
    rows_out = []
    for rid, duur in ROWS:
        cells = []
        for d, (m0, m1, e0, e1, _src) in zip(dates, plan):
            h0, h1 = {"nacht": (0, m0), "ochtend": (m0, m1), "dag": (m1, e0), "avond": (e0, e1), "laat": (e1, 24)}[rid]
            iso = d.isoformat()
            qs = [r for r in days.get(iso, []) if h0 <= datetime.fromtimestamp(int(r["t"]), zone).hour < h1]
            started = d < t0 or (d == t0 and now_local.hour >= h0)
            running = d == t0 and h0 <= now_local.hour < h1
            if h1 <= h0:
                cells.append({"kwh": None, "status": None, "van": h0, "tot": h1})
            elif not qs or not started:
                cells.append({"kwh": None, "status": "loopt" if running else None, "van": h0, "tot": h1})
            else:
                kwh = round(sum(float(r.get("use") or 0.0) for r in qs), 2)
                cells.append({"kwh": kwh, "status": "loopt" if running else "klaar" if len(qs) >= (h1 - h0) * 4 else "deels", "van": h0, "tot": h1})
        done = [c["kwh"] for c in cells if c["status"] == "klaar"]
        trend = None
        if len(done) >= 2:
            mean = sum(done[1:]) / len(done[1:])
            pct = 0.0 if mean <= 0 else 100 * (done[0] - mean) / mean
            trend = {"richting": "op" if pct > TREND_PCT else "neer" if pct < -TREND_PCT else "gelijk", "pct": round(pct)}
        rows_out.append({"id": rid, "duur": duur, "cellen": cells, "trend": trend})
    return {"dagen": [d.isoformat() for d in dates], "bronnen": [p[4] for p in plan], "rijen": rows_out,
            "n_klaar": max((sum(1 for c in r["cellen"] if c["status"] == "klaar") for r in rows_out), default=0)}
