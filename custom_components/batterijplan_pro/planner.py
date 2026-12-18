"""The Batterijplan Pro planner: an optimal battery plan over the whole price window (no Home Assistant imports).

Pure Python dynamic programming, built on the ideas of the the previous version calculation core but free of the
restrictions of another controller modes: every quarter the planner may charge or discharge any amount the battery allows.

Model
-----
* State    : stored energy in kWh between the lowest and the highest allowed level (grid of ``step`` kWh).
* Decision : change of the stored energy in one quarter, ``k`` grid steps (positive = charge, negative = discharge).
* Losses   : charging ``s`` kWh of storage takes ``s / eta_charge`` kWh from the house; discharging ``s`` kWh of
             storage delivers ``s * eta_discharge``.
* Limits   : charge and discharge power (AC side), lowest and highest state of charge.
* Grid     : net = expected use - expected solar + energy into the battery - energy out of the battery (kWh per quarter).
             Import (net > 0) is paid at the buy price, export (net < 0) earns the sell price.
* Threshold: a cost per discharged kWh (wear / minimal margin the plan must earn), not part of the grid cost.
* End value: leftover stored energy at the end of the window is worth ``end_value`` EUR per stored kWh (default:
             what it saves compared with the cheapest purchase in the window). Without it the plan would empty the
             battery just before the window ends.
* Flanders : optional limit per quarter; import above it costs ``cap_rate`` EUR/kW/month (steers the plan, not part of the cost).

Because the grid flow depends only on the decision and not on the current level, the cost of every decision is
computed once per quarter; the backward pass then is a minimum over a shifted slice, done with ``map`` in C speed.

Action letters of a point: L charge from the grid, Z charge from solar surplus, O discharge for own use,
V feed in from the battery, H hold.

Hold means: do NOT discharge. It never means: let solar surplus go to the grid while the battery could take it in . In a quarter with a
solar surplus that the battery can store (at least one step, room left, power left) the plan therefore never "does nothing": it stores the surplus (Z). It never discharges in a quarter with a solar
surplus, also not to sell . Hold with a surplus only exists when the battery is full or cannot charge.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from operator import add
from typing import Any

QUARTER = 900
HOURS = 0.25
EPS = 1e-9
EPS_SURPLUS = 0.001  # kWh: from this much solar surplus in a quarter on, the battery is not discharged (see ``ranges``)
CAP_RATE_DEFAULT = 4.45  # EUR/kW/month (Flanders capacity tariff, same figure as the previous version)
MAX_QUARTERS = 192  # two days


@dataclass
class Quarter:
    """One quarter of the plan window."""

    t: int  # start, UTC seconds
    buy: float  # EUR/kWh paid for import
    sell: float  # EUR/kWh received for export
    use: float  # expected house use in kWh in this quarter
    solar: float = 0.0  # expected solar production in kWh in this quarter
    limit: float | None = None  # Flanders: import limit in kWh per quarter (None = none)
    offpeak: bool = False  # fixed contract with dual rate: this quarter is off-peak (night, weekend, holiday)
    sell_sol: float | None = None  # EUR/kWh for the solar SURPLUS when that differs from ``sell`` (the bonus does not count for battery power); None = one price for all export
    terug_ok: bool = False  # (hidden option zon_terug_ochtend, zonterug.py) the surplus of this quarter MAY be sold instead of stored: the plan chooses; False = the basic rule, a surplus is stored

    @property
    def need(self) -> float:
        return self.use - self.solar

    @property
    def sol(self) -> tuple[float, float] | None:
        """(price of the solar surplus, the surplus in kWh) for ``grid_cost``; None when export has one price."""
        return None if self.sell_sol is None else (self.sell_sol, max(self.solar - self.use, 0.0))


@dataclass
class BatterySpec:
    capacity_kwh: float  # total (nominal) capacity
    soc_min: float = 10.0  # % lowest allowed state of charge
    soc_max: float = 100.0  # % highest allowed state of charge
    max_charge_kw: float = 2.5  # AC side
    max_discharge_kw: float = 2.5
    round_trip: float = 0.85  # fraction; split evenly over charge and discharge
    # Expected REAL power per stored level (learned, see powerlearn.py): ``((f_up_to, W), ...)`` with f the fraction (0..1) of the usable range, W the power of the whole battery on that piece. None = the
    # maximum everywhere (the plan is then exactly the plan without this). Never above ``max_charge_kw`` / ``max_discharge_kw``; the executor does not use it (it still asks what the plan says).
    charge_curve: tuple[tuple[float, float], ...] | None = None
    discharge_curve: tuple[tuple[float, float], ...] | None = None

    def charge_kw_at(self, level: float) -> float:
        """Charge power (kW, AC side) the battery is expected to take when it holds ``level`` kWh (absolute)."""
        return self._kw_at(self.charge_curve, level, self.max_charge_kw)

    def discharge_kw_at(self, level: float) -> float:
        """Discharge power (kW, AC side) the battery is expected to give when it holds ``level`` kWh (absolute)."""
        return self._kw_at(self.discharge_curve, level, self.max_discharge_kw)

    def _kw_at(self, curve: "tuple[tuple[float, float], ...] | None", level: float, top_kw: float) -> float:
        if not curve:
            return top_kw
        f = (level - self.low) / self.usable if self.usable > 0 else 0.0
        for up_to, w in curve:
            if f < up_to - 1e-9:
                return min(w / 1000, top_kw)
        return min(curve[-1][1] / 1000, top_kw)

    @property
    def eta_charge(self) -> float:
        return max(min(self.round_trip, 1.0), 0.05) ** 0.5

    @property
    def eta_discharge(self) -> float:
        return self.eta_charge

    @property
    def low(self) -> float:
        return self.capacity_kwh * self.soc_min / 100

    @property
    def high(self) -> float:
        return self.capacity_kwh * self.soc_max / 100

    @property
    def usable(self) -> float:
        return max(self.high - self.low, 0.0)


@dataclass
class PlanParams:
    # rules (switches on the dashboard); an action a rule forbids is not offered to the planner
    allow_charge: bool = True  # charge from the grid (solar surplus may always be stored)
    allow_discharge: bool = True  # discharge at all
    allow_hold: bool = True  # False: the battery always covers the house shortage when it can (no keeping charge for later)
    allow_feed_in: bool = True  # feed in from the battery (more than the house itself uses)
    threshold: float = 0.03  # EUR per discharged kWh (AC side)
    end_value: float | None = None  # EUR per stored kWh at the end; None = automatic
    step: float = 0.05  # kWh grid step
    cap_rate: float = CAP_RATE_DEFAULT
    trade_extra: float = 0.0  # EUR per delivered kWh on top, only for TRADING (charging from the grid, feeding in from the battery), never for covering the house; 0 = the plain plan
    vol_van: int | None = None  # maintenance charge (1.0.1): from this quarter index grid charging is allowed ...
    vol_tot: int | None = None  # ... and the battery has to be full at the END of this quarter (a missing step costs ``FULL_PENALTY``, so the plan gets as full as it can)
    cycle_room_kwh: float | None = None  # kWh (stored side) the battery may still discharge in this window within the cycle budget; None = no budget (see ``plan_within``)


@dataclass
class PlanResult:
    ok: bool
    reason: str = ""
    points: list[dict[str, Any]] = field(default_factory=list)
    cost_plan: float = 0.0  # grid cost of the plan (EUR), without threshold
    cost_none: float = 0.0  # grid cost without any battery action
    cost_self: float = 0.0  # grid cost of plain self-consumption (solar surplus in, shortage out)
    wear: float = 0.0  # threshold cost the plan accepted
    end_value: float = 0.0
    end_level: float = 0.0  # stored kWh (absolute) at the end of the window
    step: float = 0.0
    budget: dict[str, Any] = field(default_factory=dict)  # with a cycle budget: {gebruikt, mag, bereikt} (set by the engine)
    variants: dict[str, dict[str, Any]] = field(default_factory=dict)  # per rule: what the plan would be with that rule flipped (set by the engine)
    vergelijking: dict[str, Any] = field(default_factory=dict)  # Pro against the own references (ordinary zero on the meter, without battery), set by the engine
    referentie: list[dict[str, Any]] = field(default_factory=list)  # the points of the ordinary zero on the meter over the same quarters (set by the engine)


FULL_PENALTY = 1.0  # EUR per grid step the battery is short of full at the end of the quarter ``vol_tot``: far above any price effect, but finite so a plan always exists


def grid_cost(net: float, buy: float, sell: float, sol: tuple[float, float] | None = None) -> float:
    """EUR for ``net`` kWh at the grid: import paid at ``buy``, export earns ``sell``. ``sol`` = (price of the solar surplus, the surplus in kWh): the part of the export that is solar surplus
    earns that price, the rest (battery power) earns ``sell``; without it all export earns ``sell`` (the contract model, docs 11: the bonus for battery power can be off)."""
    if net > 0:
        return net * buy
    if sol is None or net == 0:
        return net * sell
    part = min(-net, sol[1])
    return -(part * sol[0] + (-net - part) * sell)


def auto_end_value(quarters: list[Quarter], spec: BatterySpec) -> float:
    """What a stored kWh left at the end is worth: the discharge of it replaces a purchase, at least at the cheapest
    purchase price of the window (never negative)."""
    if not quarters:
        return 0.0
    return max(min(q.buy for q in quarters), 0.0) * spec.eta_discharge


def decision_flows(dk: float, spec: BatterySpec) -> tuple[float, float]:
    """(energy into the battery from the house side, energy out of the battery to the house side) in kWh for a
    change of stored energy ``dk`` (kWh, positive = charge)."""
    if dk > 0:
        return dk / spec.eta_charge, 0.0
    return 0.0, -dk * spec.eta_discharge


def apply_decision(level: float, dk: float, spec: BatterySpec) -> tuple[float, float, float]:
    """Apply a wanted change of stored energy to a battery at ``level`` (absolute stored kWh), clipped to what the
    battery allows (limits of level and power). Returns (new level, ac_in, ac_out) in kWh of the quarter."""
    if dk > 0:
        room = max(spec.high - level, 0.0)
        by_power = spec.charge_kw_at(level) * HOURS * spec.eta_charge
        s = max(min(dk, room, by_power), 0.0)
    elif dk < 0:
        avail = max(level - spec.low, 0.0)
        by_power = spec.discharge_kw_at(level) * HOURS / spec.eta_discharge
        s = -max(min(-dk, avail, by_power), 0.0)
    else:
        s = 0.0
    ac_in, ac_out = decision_flows(s, spec)
    return level + s, ac_in, ac_out


def classify(need: float, ac_in: float, ac_out: float, net: float, tol: float = EPS) -> str:
    """Action letter of one quarter. ``tol`` (kWh) absorbs the rounding of the level grid: a charge that draws at most
    ``tol`` from the grid still counts as solar charging, a discharge that exports at most ``tol`` as own use."""
    if ac_in > EPS:
        return "Z" if net <= tol else "L"
    if ac_out > EPS:
        return "V" if (net < -tol and ac_out > max(need, 0.0) + tol) else "O"
    return "H"


def baseline_none(quarters: list[Quarter]) -> float:
    return sum(grid_cost(q.need, q.buy, q.sell, q.sol) for q in quarters)


def baseline_self(quarters: list[Quarter], spec: BatterySpec, level0: float) -> float:
    """Plain self-consumption: store the solar surplus, cover a shortage from the battery."""
    level = min(max(level0, spec.low), spec.high)
    total = 0.0
    for q in quarters:
        need = q.need
        dk = 0.0
        if need < 0:
            dk = -need * spec.eta_charge  # storage gained from the surplus
        elif need > 0:
            dk = -need / spec.eta_discharge  # storage needed to cover the shortage
        level, ac_in, ac_out = apply_decision(level, dk, spec)
        total += grid_cost(need + ac_in - ac_out, q.buy, q.sell, q.sol)
    return total


def self_trajectory(quarters: list[Quarter], spec: BatterySpec, level0: float) -> tuple[list[dict[str, Any]], float, float]:
    """The reference "ordinary zero on the meter" over the quarters: a battery that only stores the solar surplus and covers a shortage (the same
    limits and losses as Pro's battery). Returns (points {t, action, level, cost}, total grid cost EUR, end level kWh); ``level`` is the absolute stored kWh at the
    END of the quarter, like the points of the plan."""
    level = min(max(level0, spec.low), spec.high)
    pts: list[dict[str, Any]] = []
    total = 0.0
    for q in quarters:
        need = q.need
        dk = -need * spec.eta_charge if need < 0 else (-need / spec.eta_discharge if need > 0 else 0.0)
        level, ac_in, ac_out = apply_decision(level, dk, spec)
        net = need + ac_in - ac_out
        cost = grid_cost(net, q.buy, q.sell, q.sol)
        total += cost
        pts.append({"t": q.t, "action": classify(need, ac_in, ac_out, net, 0.05), "level": level, "cost": cost})
    return pts, total, level


def follow_nom(quarters: list[Quarter], spec: BatterySpec, level0: float, prm: PlanParams, end_value: float) -> PlanResult:
    """A plan that is exactly Nul op de Meter from Pro's own level: store the solar surplus, cover a shortage, nothing else (points like those of ``plan``). Used when
    the real plan cannot win anything over Nul op de Meter: Pro then follows it and the saving is 0, never negative."""
    qs = quarters[:MAX_QUARTERS]
    lvl0 = min(max(level0, spec.low), spec.high)
    level = lvl0
    points: list[dict[str, Any]] = []
    total = wear = 0.0
    for q in qs:
        need = q.need
        dk = -need * spec.eta_charge if need < 0 else (-need / spec.eta_discharge if need > 0 else 0.0)
        new, ac_in, ac_out = apply_decision(level, dk, spec)
        net = need + ac_in - ac_out
        c = grid_cost(net, q.buy, q.sell, q.sol)
        total += c
        wear += prm.threshold * ac_out
        level = new
        points.append({"t": q.t, "buy": round(q.buy, 5), "sell": round(q.sell, 5), "use": round(q.use, 4), "solar": round(q.solar, 4), "dk": round(dk if (ac_in or ac_out) else 0.0, 4),
                       "ac_in": round(ac_in, 4), "ac_out": round(ac_out, 4), "net": round(net, 4), "cost": round(c, 5), "level": round(level, 3),
                       "soc": round(100 * (level - spec.low) / spec.usable, 1) if spec.usable > 0 else 0.0, "action": classify(need, ac_in, ac_out, net, 0.05),
                       "power_w": round((ac_in - ac_out) / HOURS * 1000)})
    return PlanResult(True, "", points, round(total, 4), round(baseline_none(qs), 4), round(baseline_self(qs, spec, lvl0), 4), round(wear, 4), end_value, level, 0.0)


def replay(quarters: list[Quarter], spec: BatterySpec, level0: float, deltas: dict[int, float]) -> tuple[float, float, int, int]:
    """Another plan, given as the change of stored energy per quarter start (kWh), priced with the same quarters and the same battery
    limits as Pro's own plan. Only the quarters named in ``deltas`` count. Returns (grid cost EUR, end level kWh, quarters, last start)."""
    level = min(max(level0, spec.low), spec.high)
    cost = 0.0
    n = last = 0
    for q in quarters:
        if q.t not in deltas:
            continue
        level, ac_in, ac_out = apply_decision(level, deltas[q.t], spec)
        cost += grid_cost(q.need + ac_in - ac_out, q.buy, q.sell, q.sol)
        n += 1
        last = q.t
    return cost, level, n, last


def trade_cost(net: float, ac_in: float, ac_out: float, rt: float, extra: float) -> float:
    """The extra cost of trading in one quarter: on what is charged from the grid (counted as the energy it will deliver) and on what the battery feeds in."""
    return extra * (max(min(ac_in, net), 0.0) * rt + max(min(ac_out, -net), 0.0))


def discharged_kwh(result: PlanResult, spec: BatterySpec) -> float:
    """What the plan takes out of the stored energy (kWh), the measure of the cycles."""
    return sum(p["ac_out"] for p in result.points) / spec.eta_discharge


def plan_within(quarters: list[Quarter], spec: BatterySpec, level0: float, params: PlanParams) -> tuple[PlanResult, PlanParams, bool]:
    """The plan within the cycle budget ``params.cycle_room_kwh``: when the plain plan would discharge more, trading gets the smallest extra cost per kWh with which the discharge fits, so the trades with
    the smallest gain drop first. Covering the house (Nul op de Meter) is never limited: when that alone is above the budget only the trading stops. Returns (plan, the parameters used, whether
    something was left out)."""
    first = plan(quarters, spec, level0, params)
    room = params.cycle_room_kwh
    if room is None or not first.ok or discharged_kwh(first, spec) <= room + 0.01:
        return first, params, False
    lo, hi = 0.0, 1.0  # EUR per kWh; 1 EUR stops every trade
    best_prm = replace(params, trade_extra=hi)
    best = plan(quarters, spec, level0, best_prm)
    fits = discharged_kwh(best, spec) <= room + 0.01
    if fits:
        for _ in range(7):  # to about 1 ct
            mid = (lo + hi) / 2
            prm = replace(params, trade_extra=mid)
            r = plan(quarters, spec, level0, prm)
            if discharged_kwh(r, spec) <= room + 0.01:
                hi, best, best_prm = mid, r, prm
            else:
                lo = mid
    changed = [(p["action"], p["dk"]) for p in best.points] != [(p["action"], p["dk"]) for p in first.points]
    return (best, best_prm, True) if changed else (first, params, False)


def plan(quarters: list[Quarter], spec: BatterySpec, level0: float, params: PlanParams | None = None) -> PlanResult:
    """Optimal plan for ``quarters`` starting with ``level0`` kWh stored (absolute, same scale as the spec)."""
    prm = params or PlanParams()
    n = len(quarters)
    if n == 0:
        return PlanResult(False, "no prices")
    if spec.capacity_kwh <= 0.1 or spec.usable <= 0.01:
        return PlanResult(False, "no battery capacity")
    n = min(n, MAX_QUARTERS)
    qs = quarters[:n]
    g = max(prm.step, spec.usable / 400, 0.005)
    ns = max(int(round(spec.usable / g)), 1)
    g = spec.usable / ns  # exact: the top level equals the highest allowed level
    eta_c, eta_d = spec.eta_charge, spec.eta_discharge
    kc = int(spec.max_charge_kw * HOURS * eta_c / g + EPS)
    kd = int(spec.max_discharge_kw * HOURS / (eta_d * g) + EPS)
    ks = list(range(-kd, kc + 1))
    # the power the battery really delivers can depend on the level (learned): per start level the steps it can still take; without a curve these are kc and kd everywhere (the same plan as before)
    kc_i = [kc] * (ns + 1)
    kd_i = [kd] * (ns + 1)
    if spec.charge_curve:
        kc_i = [min(kc, int(spec.charge_kw_at(spec.low + i * g) * HOURS * eta_c / g + EPS)) for i in range(ns + 1)]
    if spec.discharge_curve:
        kd_i = [min(kd, int(spec.discharge_kw_at(spec.low + i * g) * HOURS / (eta_d * g) + EPS)) for i in range(ns + 1)]
    end_val = prm.end_value if prm.end_value is not None else auto_end_value(qs, spec)

    lvl0 = min(max(level0, spec.low), spec.high)
    i0 = min(max(int(round((lvl0 - spec.low) / g)), 0), ns)

    # cost of every decision of every quarter (independent of the level)
    def decision_costs(q: Quarter) -> list[float]:
        need = q.need
        row = []
        for k in ks:
            ac_in, ac_out = decision_flows(k * g, spec)
            net = need + ac_in - ac_out
            c = grid_cost(net, q.buy, q.sell, q.sol) + prm.threshold * ac_out
            if prm.trade_extra:
                c += trade_cost(net, ac_in, ac_out, spec.round_trip, prm.trade_extra)
            if q.limit is not None and net > q.limit:
                c += (net - q.limit) * 4 * prm.cap_rate
            row.append(c)
        return row

    costs = [decision_costs(q) for q in qs]
    # Per quarter the rules bound the decision k from above and below (every rule is a bound, so slices stay contiguous).
    kmin = [-kd] * n
    kmax = [kc] * n
    kneed = [0] * n  # hold forbidden: steps of discharge needed to cover the shortage of this quarter
    for t, q in enumerate(qs):
        need = q.need
        if not prm.allow_discharge:
            kmin[t] = 0
        elif not prm.allow_feed_in:
            kmin[t] = max(kmin[t], -int(max(need, 0.0) / (eta_d * g) + EPS))  # no more than the house uses
        if not prm.allow_charge:
            kmax[t] = min(kmax[t], int(max(-need, 0.0) * eta_c / g + EPS))  # only what the solar surplus can fill
        if not prm.allow_hold and need > 0:
            kneed[t] = min(kd, int(-(-need // (eta_d * g))))  # ceil
        if prm.vol_van is not None and prm.vol_tot is not None and prm.vol_van <= t <= prm.vol_tot:
            kmax[t] = kc  # maintenance charge: in this window the battery may charge from the grid whatever the rule says

    kabs = [int(max(-q.need, 0.0) * eta_c / g + EPS) for q in qs]  # steps of storage the solar surplus of this quarter could fill

    def absorb(t: int, i: int) -> int:
        """Steps the battery must at least take in: the surplus of this quarter, as far as room and power allow (0 = nothing to take in, so a rest is a real hold)."""
        return min(kabs[t], kc_i[i], ns - i) if kabs[t] >= 1 else 0

    # In a quarter with a solar surplus the battery is never discharged. A discharge there only served to get round "never rest while surplus could be stored": every smallest
    # size the rules left open was chosen for that (0,05 kWh showed as O and the executor then charged the sun after all; a larger smallest size only moved the same trick one size up).
    surplus = [-q.need > EPS_SURPLUS for q in qs]

    def ranges(t: int, i: int) -> list[tuple[int, int]]:
        """The decisions allowed at level index ``i``: everything within the bounds, except a rest (or a charge smaller than the surplus) while surplus could be stored, and except any discharge while
        there is a solar surplus."""
        klo, khi = bounds(t, i)
        kab = absorb(t, i)
        must = kab >= 1 and khi >= kab and not qs[t].terug_ok  # the surplus has to go in (except in a quarter where selling it was allowed: zonterug.py)
        if surplus[t]:
            low = kab if must else 0
            return [(low, max(khi, low))]
        if not must:
            return [(klo, khi)]
        out = [(klo, min(-1, khi))] if klo <= -1 else []
        out.append((max(kab, klo), khi))
        return out

    def bounds(t: int, i: int) -> tuple[int, int]:
        klo = max(kmin[t], -i, -kd_i[i])
        khi = min(kmax[t], ns - i, kc_i[i])
        if kneed[t]:
            khi = min(khi, -min(kneed[t], i))
        return klo, max(khi, klo)

    V: list[list[float]] = [[0.0] * (ns + 1) for _ in range(n + 1)]
    V[n] = [-end_val * (i * g) for i in range(ns + 1)]
    vol_end = prm.vol_tot + 1 if (prm.vol_tot is not None and prm.vol_van is not None and 0 <= prm.vol_tot < n) else None  # maintenance charge: the level at the end of quarter ``vol_tot``
    for t in range(n - 1, -1, -1):
        if vol_end is not None and t + 1 == vol_end:
            V[vol_end] = [v + FULL_PENALTY * (ns - i) for i, v in enumerate(V[vol_end])]  # being full is worth most: every step short of full costs
        cs, v1, vt = costs[t], V[t + 1], V[t]
        for i in range(ns + 1):
            best = float("inf")
            for klo, khi in ranges(t, i):
                a = klo + kd
                best = min(best, min(map(add, cs[a:khi + kd + 1], v1[i + klo:i + khi + 1])))
            vt[i] = best

    # forward pass; among equal options the smallest move wins (no pointless churn).
    # The level is now a real number of grid steps ``x`` (not always a whole step): next to the moves of whole steps the plan may also make the exact move of Nul op de Meter
    # (store the whole solar surplus, cover the whole house shortage), whatever its size. In the real executor modes O and Z steer the meter to zero, so these moves
    # exist in reality; the grid of 0.05 kWh would round them off (a surplus of 0.207 kWh stored as 0.200 and the rest sold cheap: over a day 0.35 kWh less stored,
    # a negative saving of 3 cent). The value after such a move is read between two grid levels of the backward pass (linear).
    order = sorted(ks, key=lambda k: (abs(k), k))

    def v_at(t1: int, x: float) -> float:
        j = int(x + EPS)
        if j >= ns:
            return V[t1][ns]
        f = x - j
        return V[t1][j] if f < EPS else V[t1][j] * (1 - f) + V[t1][j + 1] * f

    def move_cost(q: Quarter, ac_in: float, ac_out: float) -> float:
        net = q.need + ac_in - ac_out
        c = grid_cost(net, q.buy, q.sell, q.sol) + prm.threshold * ac_out
        if prm.trade_extra:
            c += trade_cost(net, ac_in, ac_out, spec.round_trip, prm.trade_extra)
        if q.limit is not None and net > q.limit:
            c += (net - q.limit) * 4 * prm.cap_rate
        return c

    x = float(i0)
    points: list[dict[str, Any]] = []
    total = wear = 0.0
    for t, q in enumerate(qs):
        ix = min(max(int(round(x)), 0), ns)
        rg = ranges(t, ix)
        best_dk, best_v, best_kind = 0.0, float("inf"), "k"
        for k in order:
            j = x + k
            if j < -EPS or j > ns + EPS or not any(lo <= k <= hi for lo, hi in rg):
                continue
            v = costs[t][k + kd] + v_at(t + 1, min(max(j, 0.0), float(ns)))
            if v < best_v - 1e-9:
                best_v, best_dk, best_kind = v, k * g, "k"
        # the exact moves of Nul op de Meter (only where the rules allow the action at all)
        level_now = spec.low + x * g
        need = q.need
        exact = []
        if need < -EPS:
            exact.append(-need * spec.eta_charge)  # store the whole solar surplus
        elif need > EPS and prm.allow_discharge:
            exact.append(-need / spec.eta_discharge)  # cover the whole house shortage
        for want in exact:
            new_level, e_in, e_out = apply_decision(level_now, want, spec)
            dk = new_level - level_now
            if abs(dk) < EPS:
                continue
            nx = (new_level - spec.low) / g
            if nx < -EPS or nx > ns + EPS:
                continue
            if dk < 0 and kneed[t] and -dk / g < min(kneed[t], ix) - EPS:
                continue  # hold forbidden: the shortage must be covered as far as the battery allows
            v = move_cost(q, e_in, e_out) + v_at(t + 1, min(max(nx, 0.0), float(ns)))
            if v < best_v - 1e-9:
                best_v, best_dk, best_kind = v, dk, "x"
        ac_in, ac_out = decision_flows(best_dk, spec)
        net = q.need + ac_in - ac_out
        c = grid_cost(net, q.buy, q.sell, q.sol)
        total += c
        wear += prm.threshold * ac_out
        act = classify(q.need, ac_in, ac_out, net, g)
        extra: dict[str, float] = {}
        if best_dk > 0 and kc_i[ix] < kc and best_dk >= kc_i[ix] * g - EPS:  # charging at the limit of the REAL power: what an unlimited battery would be asked (the executor keeps asking that, the battery gives what it can)
            full = kc * g / eta_c
            extra["vraag_in"] = round(max(min(full, max(-q.need, 0.0)), ac_in) if act == "Z" else full, 4)
        elif best_dk < 0 and -best_dk >= kd_i[ix] * g - EPS and kd_i[ix] < kd:
            full = kd * g * eta_d
            extra["vraag_uit"] = round(max(min(full, max(q.need, 0.0)), ac_out) if act == "O" else full, 4)
        x += best_dk / g
        level = spec.low + x * g
        if q.terug_ok and -q.need > EPS_SURPLUS and act == "H":
            extra["terug"] = True  # the plan sells the solar surplus of this quarter instead of storing it; the executor lets it go (and stores again at once when the sun disappoints)
        points.append({**extra,
            "t": q.t, "buy": round(q.buy, 5), "sell": round(q.sell, 5), "use": round(q.use, 4), "solar": round(q.solar, 4),
            "dk": round(best_dk, 4), "ac_in": round(ac_in, 4), "ac_out": round(ac_out, 4), "net": round(net, 4),
            "cost": round(c, 5), "level": round(level, 3), "soc": round(100 * (level - spec.low) / spec.usable, 1) if spec.usable > 0 else 0.0,  # % of the USABLE capacity (between the lowest and highest level)
            "action": act,
            "power_w": round((ac_in - ac_out) / HOURS * 1000),
        })
    i = x  # the end level in steps (may be between two steps)
    return PlanResult(True, "", points, round(total, 4), round(baseline_none(qs), 4), round(baseline_self(qs, spec, lvl0), 4),
                      round(wear, 4), end_val, spec.low + i * g, g)
