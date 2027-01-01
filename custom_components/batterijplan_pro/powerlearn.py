"""Learning the real charge and discharge power of every battery unit (no Home Assistant imports, never writes anything).

Every quarter Pro compares, per unit, what was ASKED of the battery (the forcible set-point the battery itself holds: the RS485 control is on, the forcible action is charge or
discharge, and the forcible power is the asked power) with what the battery really DID (the measured power). From that it learns the power the unit really delivers, per direction,
per state-of-charge band and per temperature band (a cold battery may deliver 600 W where a warm one delivers 2500 W). Pro's own storage keeps it (the battery power sensors are not
in the recorder).

What counts as an observation (a quarter of one unit, one direction):
* the request was steady for at least ``MIN_STEADY_S`` of the quarter (the first ``RAMP_S`` after every change of the request do not count: the battery needs a moment to follow);
* the request was at least ``MIN_ASK_W``, the unit was not at its own limits (``EDGE_PCT`` from the highest level when charging, from the lowest level when discharging) and the direction
  did not change in the quarter;
* the unit really responded (at least ``MIN_RESPONSE`` of its maximum): a battery that is offline or in a fault says nothing about what it can do;
* the request was (almost) the maximum of the unit (``FULL_SHARE``), OR the battery clearly delivered less than asked (below ``FOLLOW`` of the request). A small request that the battery
  follows says nothing about what it can do at most.

The measured power is on the DC side and the set-point is on the AC side, so a steady gap of a few percent is normal loss, not a limit: ``FOLLOW`` and ``FOLLOW_MAX`` absorb that.

Until a cell (direction x state-of-charge band x temperature band) has ``MIN_N`` observations, the maximum is used. A learned value is never below ``FLOOR_SHARE`` of the maximum and never above the
maximum; a learned value of ``FOLLOW_MAX`` of the maximum or more counts as the maximum itself.

The state-of-charge bands, the temperature bands and every limit below are Pro's own choice (constants here, in one place).
"""
from __future__ import annotations

from typing import Any

QUARTER = 900
MAX_GAP_S = 120.0  # a longer gap between two samples is not counted (Home Assistant was down)
RAMP_S = 30.0  # after a change of the request the battery gets this long to follow
MIN_STEADY_S = 300.0  # steady seconds a quarter needs to count
MIN_ASK_W = 50.0  # below this nothing was asked
CHANGE_REL, CHANGE_W = 0.15, 100.0  # the request changed when it differs by more than the larger of the two
EDGE_PCT = 1.0  # % from the unit's own highest (charging) or lowest (discharging) level: the unit stops there by itself, no limit of the power
FULL_SHARE = 0.9  # a request of this share of the unit's maximum or more is a "full" request
FOLLOW = 0.9  # delivered less than this share of the request = the battery could not follow
FOLLOW_MAX = 0.9  # a learned value of this share of the maximum or more is the maximum (the gap between AC and DC side)
MIN_RESPONSE = 0.1  # delivered less than this share of the maximum = no response (offline, fault): no observation
FLOOR_SHARE = 0.1  # a learned power is never below this share of the maximum
MIN_N = 3  # quarters a cell needs before it counts
MAX_N = 150.0  # a cell with more quarters is halved: recent quarters weigh more than old ones

VOLG_RAMP_S = 8.0  # the ratio real / asked counts when the request has been steady this long (22-11-2026: Pro learns it from the first minutes on, not after quarters of 300 steady seconds)
VOLG_MIN_ASK_W = 100.0
VOLG_MIN_S = 20.0  # steady seconds before the ratio of a unit counts
VOLG_RANGE = (0.3, 1.3)  # a ratio outside this says nothing (offline, a fault, a unit at its own limit)
VOLG_ALPHA_S = 40.0  # the average follows over about this many seconds
VOLG_POWER_BANDS: tuple[tuple[float, float | None], ...] = ((0.0, 300.0), (300.0, 800.0), (800.0, None))  # W boundaries for the follow-factor per power level

def _volg_band(ask_w: float) -> int:
    a = abs(ask_w)
    for i, (lo, hi) in enumerate(VOLG_POWER_BANDS):
        if hi is None or a < hi:
            return i
    return len(VOLG_POWER_BANDS) - 1


SOC_BANDS: tuple[tuple[float, float], ...] = ((0.0, 20.0), (20.0, 80.0), (80.0, 100.0001))  # % state of charge of the unit: from (included) to (excluded)
SOC_LABELS = ("0-20", "20-80", "80-100")
TEMP_BANDS: tuple[tuple[str, float | None, float | None], ...] = (("koud", None, 5.0), ("fris", 5.0, 15.0), ("normaal", 15.0, None))  # name, from (included), to (excluded) in degrees C of the coldest cell
NO_TEMP = "geen"  # the unit has no temperature sensor (or it has no number now)
CHARGE, DISCHARGE = "laden", "ontladen"


def soc_band(soc: float) -> int:
    for i, (lo, hi) in enumerate(SOC_BANDS):
        if lo <= soc < hi:
            return i
    return 0 if soc < 0 else len(SOC_BANDS) - 1


def temp_band(temp_c: float | None) -> str:
    if temp_c is None:
        return NO_TEMP
    for name, lo, hi in TEMP_BANDS:
        if (lo is None or temp_c >= lo) and (hi is None or temp_c < hi):
            return name
    return NO_TEMP


def cell_key(unit: str, direction: str, band: int, temp: str) -> str:
    return f"{unit}|{direction}|{band}|{temp}"


class _Acc:
    """What one unit gathers in the running quarter."""

    __slots__ = ("t", "want", "got", "soc", "temp", "t_temp", "dirs")

    def __init__(self) -> None:
        self.t = 0.0  # steady seconds
        self.want = 0.0  # sum of asked W x s (absolute)
        self.got = 0.0  # sum of delivered W x s in the direction asked (absolute, never below 0)
        self.soc = 0.0  # sum of % x s
        self.temp = 0.0  # sum of degrees C x s
        self.t_temp = 0.0  # seconds with a temperature
        self.dirs: set[str] = set()  # directions asked while steady (more than one = the quarter is dropped)


class PowerBook:
    """Per cell: the number of observations, the sum of the delivered power and the sum of the asked power. Kept in Pro's own storage."""

    def __init__(self) -> None:
        self.cells: dict[str, dict[str, float]] = {}
        self.volg: dict[str, dict[str, float]] = {}  # "unit|laden|band" / "unit|ontladen|band" -> {"r": ratio, "n": steady seconds}; legacy "unit|laden" keys are migrated to band 0
        self.last_ts: float | None = None
        self.quarter: int | None = None
        self._acc: dict[str, _Acc] = {}
        self._ask: dict[str, tuple[float, float]] = {}  # unit -> (asked W with sign, since when it has been asked that)
        self.settled = 0  # observations added since the start (shown nowhere, for the tests)

    # ---- feeding
    def sample(self, now: float, units: list[dict[str, Any]]) -> None:
        """One sample. ``units``: per unit ``key``, ``soc`` %, ``power_w`` (+ charging), ``temp_c``, ``wanted_w`` (+ charge, - discharge, None = nothing asked now), ``max_charge_w``, ``max_discharge_w``,
        ``cutoff`` % (lowest level) and ``soc_max`` % (highest level)."""
        q = int(now // QUARTER)
        if self.quarter is not None and q != self.quarter:
            self._settle(units)
        self.quarter = q
        dt = 0.0 if self.last_ts is None else now - self.last_ts
        self.last_ts = now
        gap = dt <= 0 or dt > MAX_GAP_S
        for u in units:
            key = str(u["key"])
            want = u.get("wanted_w")
            if want is None or abs(float(want)) < MIN_ASK_W:
                self._ask.pop(key, None)
                continue
            want = float(want)
            old = self._ask.get(key)
            if old is None or (old[0] > 0) != (want > 0) or abs(want - old[0]) > max(CHANGE_REL * max(abs(want), abs(old[0])), CHANGE_W):
                self._ask[key] = (want, now)  # a new request: the battery gets RAMP_S to follow
                continue
            if not gap and now - old[1] >= VOLG_RAMP_S and abs(want) >= VOLG_MIN_ASK_W and u.get("soc") is not None and u.get("power_w") is not None:
                d = CHARGE if want > 0 else DISCHARGE
                edge = (d == CHARGE and float(u["soc"]) >= float(u.get("soc_max", 100.0)) - EDGE_PCT) or (d == DISCHARGE and float(u["soc"]) <= float(u.get("cutoff", 0.0)) + EDGE_PCT)
                ratio = (float(u["power_w"]) if want > 0 else -float(u["power_w"])) / abs(want)
                if not edge and VOLG_RANGE[0] <= ratio <= VOLG_RANGE[1]:
                    band = _volg_band(abs(want))
                    v = self.volg.setdefault(f"{key}|{d}|{band}", {"r": ratio, "n": 0.0})
                    v["r"] += min(dt / VOLG_ALPHA_S, 0.2) * (ratio - v["r"])
                    v["n"] += dt
            if gap or now - old[1] < RAMP_S:
                continue
            soc, p = u.get("soc"), u.get("power_w")
            if soc is None or p is None:
                continue
            direction = CHARGE if want > 0 else DISCHARGE
            if direction == CHARGE and float(soc) >= float(u.get("soc_max", 100.0)) - EDGE_PCT:
                continue
            if direction == DISCHARGE and float(soc) <= float(u.get("cutoff", 0.0)) + EDGE_PCT:
                continue
            a = self._acc.setdefault(key, _Acc())
            a.dirs.add(direction)
            a.t += dt
            a.want += abs(want) * dt
            a.got += max(float(p) if want > 0 else -float(p), 0.0) * dt
            a.soc += float(soc) * dt
            t_c = u.get("temp_c")
            if t_c is not None:
                a.temp += float(t_c) * dt
                a.t_temp += dt

    def _settle(self, units: list[dict[str, Any]]) -> None:
        """The quarter is over: every unit with enough steady time becomes at most one observation."""
        by_key = {str(u["key"]): u for u in units}
        acc, self._acc = self._acc, {}
        for key, a in acc.items():
            u = by_key.get(key)
            if u is None or a.t < MIN_STEADY_S or len(a.dirs) != 1:
                continue
            direction = next(iter(a.dirs))
            top = float(u.get("max_charge_w" if direction == CHARGE else "max_discharge_w") or 0.0)
            if top <= 0:
                continue
            want, got, soc = a.want / a.t, a.got / a.t, a.soc / a.t
            if got < MIN_RESPONSE * top:
                continue  # no response: offline or in a fault, says nothing about what the battery can do
            if direction in (u.get("gemeten") or ()) and got >= FOLLOW * top:
                continue  # it gives the power that is set in it: a lasting limit (eigengrens.py), nothing to learn about what it can do
            if not (want >= FULL_SHARE * top or got < FOLLOW * want):
                continue  # a small request that was followed
            temp = temp_band(a.temp / a.t_temp if a.t_temp >= a.t / 2 else None)
            c = self.cells.setdefault(cell_key(key, direction, soc_band(soc), temp), {"n": 0.0, "m": 0.0, "w": 0.0})
            c["n"] += 1
            c["m"] += min(got, top)
            c["w"] += min(want, top)
            if c["n"] > MAX_N:
                for f in ("n", "m", "w"):
                    c[f] /= 2
            self.settled += 1

    def grens_anders(self, unit: str, direction: str, *grenzen: float | None) -> None:
        """The lasting limit of this unit became known or changed: what was learned while it stood against that limit says nothing about the battery."""
        for k in [k for k, c in self.cells.items() if k.startswith(f"{unit}|{direction}|") and c["n"] > 0 and any(g and 0.85 * g <= c["m"] / c["n"] <= 1.1 * g for g in grenzen)]:
            self.cells.pop(k)
        for k in [k for k, v in self.volg.items() if k.startswith(f"{unit}|{direction}|") and v["r"] < 0.85]:
            self.volg.pop(k)

    # ---- asking
    def expected_w(self, unit: str, direction: str, soc: float | None, temp_c: float | None, top_w: float) -> float:
        """The power to expect from this unit now: the maximum, or the learned value of the cell it is in (only with enough observations)."""
        if top_w <= 0 or soc is None:
            return max(top_w, 0.0)
        c = self.cells.get(cell_key(unit, direction, soc_band(float(soc)), temp_band(temp_c)))
        if c is None or c["n"] < MIN_N:
            return top_w
        v = c["m"] / c["n"]
        if v >= FOLLOW_MAX * top_w:
            return top_w
        return min(max(v, FLOOR_SHARE * top_w), top_w)

    def ratio(self, unit: str, direction: str, ask_w: float | None = None) -> float | None:
        """How much of what is asked this unit really gives. With ``ask_w``: the ratio of the power band it falls in. Without: the weighted average over all bands (backward compat for the screen)."""
        if ask_w is not None:
            band = _volg_band(ask_w)
            v = self.volg.get(f"{unit}|{direction}|{band}")
            return None if v is None or v["n"] < VOLG_MIN_S else round(v["r"], 3)
        total_r, total_n = 0.0, 0.0
        for i in range(len(VOLG_POWER_BANDS)):
            v = self.volg.get(f"{unit}|{direction}|{i}")
            if v is not None and v["n"] >= VOLG_MIN_S:
                total_r += v["r"] * v["n"]
                total_n += v["n"]
        return round(total_r / total_n, 3) if total_n > 0 else None

    def summary(self, unit: str, direction: str, top_w: float) -> dict[str, Any]:
        """What the screen shows for one unit and one direction: the average real power over all the observations (None while there are too few) and, per temperature band with enough
        observations, the average real power of that band."""
        n = m = 0.0
        per: dict[str, list[float]] = {}
        for band in range(len(SOC_BANDS)):
            for t in [x[0] for x in TEMP_BANDS] + [NO_TEMP]:
                c = self.cells.get(cell_key(unit, direction, band, t))
                if c:
                    n += c["n"]
                    m += c["m"]
                    p = per.setdefault(t, [0.0, 0.0])
                    p[0] += c["n"]
                    p[1] += c["m"]
        temps = {t: round(v[1] / v[0]) for t, v in per.items() if v[0] >= MIN_N and t != NO_TEMP}
        total_volg_n = sum(v["n"] for i in range(len(VOLG_POWER_BANDS)) for v in [self.volg.get(f"{unit}|{direction}|{i}")] if v is not None)
        return {"n": int(round(n)), "gemiddeld_w": round(m / n) if n >= MIN_N else None, "per_temp": temps, "max_w": round(top_w),
                "volgfactor": self.ratio(unit, direction), "n_volg": int(total_volg_n)}

    # ---- storage
    def to_dict(self) -> dict[str, Any]:
        return {"cellen": {k: {f: round(v[f], 3) for f in ("n", "m", "w")} for k, v in self.cells.items()}, "volg": {k: {"r": round(v["r"], 4), "n": round(min(v["n"], 36000.0), 1)} for k, v in self.volg.items()}}

    @classmethod
    def from_dict(cls, d: dict[str, Any] | None) -> "PowerBook":
        b = cls()
        for k, v in ((d or {}).get("cellen") or {}).items():
            if isinstance(v, dict):
                try:
                    b.cells[str(k)] = {f: float(v.get(f, 0.0) or 0.0) for f in ("n", "m", "w")}
                except (TypeError, ValueError):
                    continue
        for k, v in ((d or {}).get("volg") or {}).items():
            try:
                if isinstance(v, dict) and VOLG_RANGE[0] <= float(v["r"]) <= VOLG_RANGE[1]:
                    sk = str(k)
                    if sk.count("|") == 1:
                        sk = f"{sk}|0"  # migrate old unbanded key to band 0 (low power, where the ratio was learned)
                    b.volg[sk] = {"r": float(v["r"]), "n": float(v.get("n", 0.0))}
            except (TypeError, ValueError, KeyError):
                continue
        return b


def curve(book: PowerBook, units: list[dict[str, Any]], direction: str) -> tuple[tuple[float, float], ...] | None:
    """The expected power of ALL units together as a function of the stored energy of the whole battery, for the planner.

    ``units``: per unit ``key``, ``soc``, ``temp_c``, ``cutoff`` %, ``soc_max`` %, and ``top_w`` (its maximum in this direction). The units are assumed to sit at the same fraction of their own usable
    range (the plan has one battery): at the fraction ``f`` of the total usable range every unit is at ``cutoff + f x (soc_max - cutoff)``. The temperature of now holds for the whole plan.
    Returns ``((f_up_to, W), ...)`` over f in 0..1 (the pieces end where a unit crosses the edge of a band), or None when nothing is below the maximum anywhere (the plan is then exactly the plan
    without this learning)."""
    if not units:
        return None
    edges = {0.0, 1.0}
    for u in units:
        lo, hi = float(u["cutoff"]), float(u["soc_max"])
        if hi <= lo:
            continue
        for _, edge in SOC_BANDS:
            f = (edge - lo) / (hi - lo)
            if 0.0 < f < 1.0:
                edges.add(round(f, 6))
    pts = sorted(edges)
    out: list[tuple[float, float]] = []
    below = False
    for a, b in zip(pts, pts[1:]):
        mid = (a + b) / 2
        total = top = 0.0
        for u in units:
            lo, hi = float(u["cutoff"]), float(u["soc_max"])
            w = book.expected_w(str(u["key"]), direction, lo + mid * (hi - lo), u.get("temp_c"), float(u["top_w"]))
            total += w
            top += float(u["top_w"])
        below = below or total < top - 0.5
        out.append((b, total))
    return tuple(out) if below else None
