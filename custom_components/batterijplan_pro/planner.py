"""The Batterijplan Pro planner: an optimal battery plan over the whole price window (no Home Assistant imports).

Pure Python dynamic programming, built on the ideas of the the previous version calculation core but free of the
restrictions of another controller modes: every quarter the planner may charge or discharge any amount the battery allows.

Model
-----
* State: stored energy in kWh between the lowest and the highest allowed level (grid of ``step`` kWh).
* Decision: change of the stored energy in one quarter, ``k`` grid steps (positive = charge, negative = discharge).
* Losses: charging ``s`` kWh of storage takes ``s / eta_charge`` kWh from the house; discharging ``s`` kWh of
             storage delivers ``s * eta_discharge``.
* Limits: charge and discharge power (AC side), lowest and highest state of charge.
* Grid: net = expected use - expected solar + energy into the battery - energy out of the battery (kWh per quarter).
             Import (net > 0) is paid at the buy price, export (net < 0) earns the sell price.
* Threshold: a cost per discharged kWh (wear / minimal margin the plan must earn), not part of the grid cost.
* End value: leftover stored energy at the end of the window is worth ``end_value`` EUR per stored kWh (default:
             what it saves compared with the cheapest purchase in the window). Without it the plan would empty the
             battery just before the window ends.
* Full once: (maintenance charge) the plan has to be full at least once. A second table holds the best cost as long as the battery was not full yet, the plan steps to the ordinary table at the
             moment it is full. So one extra backward pass finds the cheapest moment over the whole window: price, sun, house use, feed-in, losses and wear are all in the cost already.
* Round: the maintenance charge is a round: first empty (``ronde_verkoop``: the house first and the rest to the grid in the dearest quarters, within ``ronde_leeg_doel`` quarters; otherwise only with Nul op de Meter)
             down to the lowest level of the battery itself, then on to 100 % (``PlanParams.ronde``). The grid then runs over
             the wider limits of the round; outside the round the ordinary limits hold. The start of the round is the only extra choice: ``leeg_pad`` gives the cost of a round that begins in a quarter.
* Flanders: optional limit per quarter; import above it costs ``cap_rate`` EUR/kW/month (steers the plan, not part of the cost).

Because the grid flow depends only on the decision and not on the current level, the cost of every decision is
computed once per quarter; the backward pass then is a minimum over a shifted slice, done with ``map`` in C speed.

Action letters of a point: L charge from the grid, Z charge from solar surplus, O discharge for own use,
V feed in from the battery, H hold.

Hold means: do NOT discharge. It never means: let solar surplus go to the grid while the battery could take it in. In a quarter with a
solar surplus that the battery can store (at least one step, room left, power left) the plan therefore never "does nothing": it stores the surplus (Z). It never discharges in a quarter with a solar
surplus, also not to sell (the plan and its amounts have to be what really happens). Hold with a surplus only exists when the battery is full or cannot charge.
"""
from __future__ import annotations

import math
from bisect import insort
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
    geen_laden: bool = False  # no charging from the grid in this quarter: the battery in the maintenance round sells then, and the others may not store that
    geen_verkoop: bool = False  # no feeding in: the battery in the round charges from the grid then, and the others may not fill it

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
class Beurt:
    """Two or more batteries: one at a time does the maintenance round, the others keep working as usual (``plan_beurt``)."""

    eigen: BatterySpec  # the battery of the round with its ordinary limits
    level: float  # what it holds now (kWh); the rest of ``level0`` is in the others
    rest: BatterySpec  # the others together during the round: they hold the whole reserve
    start_kwh: float | None = None  # Flanders with peak shaving: the round may only begin while the others hold this much (kWh); None = always


RONDE_WACHT = 16  # quarters (4 hours): an empty battery waits at most this long for the charge
RONDE_LEEG_MAX = 96  # quarters (a day): the step "empty" lasts at most this long
RONDE_SPELING = 4  # quarters the step "empty" begins earlier than strictly needed, when that costs (almost) nothing
RONDE_SPELING_DEEL = 0.3  # ... and at least this part of the time it needs (a house that uses a fifth less than expected)
RONDE_BULT = 0.05  # part of the capacity: a stretch of solar surplus that stores more than this fills the battery again, so the step "empty" is not planned through it
RONDE_LATER_EUR = 0.01  # a night later only when that saves more than this: with two equal nights the round would move on every night
RONDE_SPELING_EUR = 0.03  # ... that is, no more than this. With sun, starts that differ less than this cost the same (the last percent of the battery is used up or not, by the length of a quarter)
RONDE_WACHT_EXTRA = 4  # ... and this many more when it is empty a little earlier than planned (else it would charge from the grid just before the sun comes)
RONDE_BEGIN = 0.10  # the charge has really begun when this share of the battery is in it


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
    # maintenance charge: the battery has to be full at least once in this plan, at the moment with the lowest total bill (see onderhoud.py and ``plan``)
    vol_een: bool = False
    vol_laatst: int | None = None  # the last quarter the step "full" may still run: when ``vol_uiterlijk`` is not possible any more this one counts, not a cheaper moment after it
    vol_uiterlijk: int | None = None  # full at the END of this quarter index at the latest (later only when the battery cannot do it in time); None = anywhere in the plan
    vol_hoogstens: float | None = None  # EUR: only when it costs at most this much more than the plan without it (waiting for new prices); None = whatever it costs
    vol_extra: tuple[float, ...] | None = None  # per quarter a hair (EUR per kWh from the grid) that only chooses between moments with the same cost
    vol_koop: tuple[float, ...] | None = None  # a fixed contract: the real purchase price per quarter (the plan itself counts with one price); until the charge starts the battery then does what the plan without it does
    vol_rest: float | None = None  # with ``vol_koop``: EUR per kWh left at the end (the plan of a fixed contract itself gives it no value)
    # the maintenance charge as a round: first empty, then full (see ``ronde_*`` in ``plan``)
    ronde: BatterySpec | None = None  # the battery as the round uses it: down to its own lowest level, up to 100 %; ``spec`` (reserve, margin, highest level) holds outside the round
    ronde_leeg: bool = False  # first down to ``ronde.low`` with Nul op de Meter; False = only full (Flanders with peak shaving)
    ronde_fase: str | None = None  # the step that runs now: "leeg" or "vol" (it goes on from here); None = not begun
    ronde_wacht: int = RONDE_WACHT  # quarters the empty battery may still wait for the charge
    ronde_leeg_tot: int | None = None  # the step "empty" ends at the start of this quarter index at the latest
    ronde_verkoop: bool = False  # the step "empty" really discharges: first the house, the rest to the grid in the quarters where that pays most; False = only the house
    ronde_leeg_doel: int = RONDE_LEEG_MAX  # ... and is ready within this many quarters (of a step that runs: what is left of them); longer only when it cannot be done in that time
    ronde_uit_kw: float | None = None  # ... with at most this much to the grid (kW, with the sun); None = no limit
    ronde_hard: bool = False  # a day after that: a chosen moment that is not possible any more is not replaced by a later one, begin now
    ronde_door: bool = False  # the step "empty" may run on through a sunny day (only when a round does not fit otherwise)
    ronde_leeg_max: int = RONDE_LEEG_MAX  # the step "empty" lasts at most this many quarters (less with many batteries and a short period)
    ronde_zon: bool = True  # False: the sun does not go into the battery during the step "empty" (the other batteries take it)
    ronde_loop: tuple[float, ...] | None = None  # what the battery holds at the start of every quarter as long as its round has not begun (it works together with the others until then); one more than there are quarters
    ronde_mag: tuple[bool, ...] | None = None  # per quarter: may the round begin here
    ronde_breed: bool = False  # no round, but the level now is outside the limits: the plan runs over the limits of ``ronde``
    beurt: Beurt | None = None  # two or more batteries: one does the round (``plan_beurt``)
    ronde_dwing: bool = False  # the days to look for a moment are over: when no whole round fits, begin now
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
    vol: dict[str, Any] | None = None  # maintenance charge: {"van", "tot": the quarter indexes of its start and of the quarter at whose end the battery is full, "extra": EUR more than without it, "leeg_van", "leeg_tot": the first and last quarter of the step "empty" (None = not in this plan), "half": it does not get empty, that step ends at the lowest point}; None = not in this plan. "tot" is None when a running round does not get full within the plan


LEEG_DEEL = 0.005  # part of the capacity: the control stops this close above the lowest level (executor.STOP_PCT), so a battery there is empty for the round
BIJNA = 1e4  # EUR: a running round that does not get full within the plan (it goes on in the next one)
NOOIT = 1e6  # EUR: the value of a plan that does not get full in time (maintenance charge); finite, so that sums keep working


def grid_cost(net: float, buy: float, sell: float, sol: tuple[float, float] | None = None) -> float:
    """EUR for ``net`` kWh at the grid: import paid at ``buy``, export earns ``sell``. ``sol`` = (price of the solar surplus, the surplus in kWh): the part of the export that is solar surplus
    earns that price, the rest (battery power) earns ``sell``; without it all export earns ``sell`` (the contract model, the bonus for battery power can be off)."""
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
    if prm.vol_een and prm.beurt is not None:
        return plan_beurt(quarters, spec, level0, prm)
    n = len(quarters)
    if n == 0:
        return PlanResult(False, "no prices")
    if spec.capacity_kwh <= 0.1 or spec.usable <= 0.01:
        return PlanResult(False, "no battery capacity")
    n = min(n, MAX_QUARTERS)
    qs = quarters[:n]
    norm = spec  # the limits outside the round; with a round the grid runs over the wider limits of the round
    if prm.ronde is not None and (prm.vol_een or prm.ronde_breed):
        spec = prm.ronde
    g = max(prm.step, spec.usable / 400, 0.005)
    ns = max(int(round(spec.usable / g)), 1)
    g = spec.usable / ns  # exact: the top level equals the highest allowed level
    i_lo, i_hi = 0, ns  # the grid levels of the limits outside the round
    if norm is not spec:
        i_lo = min(max(int(round((norm.low - spec.low) / g)), 0), ns - 1)
        i_hi = max(min(int(round((norm.high - spec.low) / g)), ns), i_lo + 1)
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
        elif not prm.allow_feed_in or q.geen_verkoop:
            kmin[t] = max(kmin[t], -int(max(need, 0.0) / (eta_d * g) + EPS))  # no more than the house uses
        if not prm.allow_charge or q.geen_laden:
            kmax[t] = min(kmax[t], int(max(-need, 0.0) * eta_c / g + EPS))  # only what the solar surplus can fill
        if not prm.allow_hold and need > 0:
            kneed[t] = min(kd, int(-(-need // (eta_d * g))))  # ceil

    kabs = [int(max(-q.need, 0.0) * eta_c / g + EPS) for q in qs]  # steps of storage the solar surplus of this quarter could fill

    def absorb(t: int, i: int, top: int = i_hi) -> int:
        """Steps the battery must at least take in: the surplus of this quarter, as far as room and power allow (0 = nothing to take in, so a rest is a real hold)."""
        return min(kabs[t], kc_i[i], max(top - i, 0)) if kabs[t] >= 1 else 0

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
        klo = max(kmin[t], -max(i - i_lo, 0), -kd_i[i])
        khi = min(kmax[t], max(i_hi - i, 0), kc_i[i])
        if kneed[t]:
            khi = min(khi, -min(kneed[t], max(i - i_lo, 0)))
        return klo, max(khi, klo)

    V: list[list[float]] = [[0.0] * (ns + 1) for _ in range(n + 1)]
    V[n] = [-end_val * (max(i - i_lo, 0) * g) for i in range(ns + 1)]
    for t in range(n - 1, -1, -1):
        cs, v1, vt = costs[t], V[t + 1], V[t]
        for i in range(ns + 1):
            best = float("inf")
            for klo, khi in ranges(t, i):
                a = klo + kd
                best = min(best, min(map(add, cs[a:khi + kd + 1], v1[i + klo:i + khi + 1])))
            vt[i] = best

    # ---- maintenance charge: the tables for "not full yet" (see the module text). ``Na`` = the cost from a full battery on; ``Nog`` = not full yet, the ordinary rules; ``Laad`` = the full charge is
    # running: only taking in or resting, from the sun and the grid. With the rules open ``Nog`` can do all of that itself, so ``Laad`` is only made when a rule stands in the way or the contract is fixed.
    def tussen(rij: list[float], x: float) -> float:
        """The value between two grid levels (linear)."""
        j = int(x + EPS)
        if j >= ns:
            return rij[ns]
        f = x - j
        return rij[j] if f < EPS else rij[j] * (1 - f) + rij[j + 1] * f

    half, leeg_tot = False, None
    fase = prm.ronde_fase if prm.vol_een and prm.ronde is not None else None
    leegronde = prm.vol_een and prm.ronde is not None and (prm.ronde_leeg and fase is None or fase == "leeg")  # the step "empty" is still to come, or runs
    zacht = fase is not None  # a running round goes on, also when it does not get full within this plan
    i10 = max(int(round(RONDE_BEGIN * ns)), 1)
    vol_aan = prm.vol_een and (i0 < ns or leegronde)
    vast = nom_loop = loopt = False
    rloop = prm.ronde_loop if vol_aan and fase is None else None
    Na, Nog, Laad, vol_kosten, kvol, vol_extra_eur, begin = V, V, None, costs, [0] * n, 0.0, n
    if vol_aan:
        vast = prm.vol_koop is not None
        loopt = vast or rloop is not None  # until the round begins the course is fixed (Nul op de Meter, or together with the other batteries): only the moment is chosen
        koop = prm.vol_koop if vast else [q.buy for q in qs]
        haar = prm.vol_extra or (0.0,) * n
        kosten_nog = costs if not vast else [[c + max(q.need + (k * g / eta_c if k > 0 else k * g * eta_d), 0.0) * (koop[t] - q.buy) for k, c in zip(ks, costs[t])] for t, q in enumerate(qs)]
        vol_kosten = [[c + (haar[t] * max(min(k * g / eta_c, q.need + k * g / eta_c), 0.0) if k > 0 else 0.0) for k, c in zip(ks, kosten_nog[t])] for t, q in enumerate(qs)]
        for t, q in enumerate(qs):  # never above the peak limit for this charge: the plan itself may weigh it, a charge for maintenance may not
            kvol[t] = kc if q.limit is None else min(max(int((q.limit - q.need) * eta_c / g + EPS), 0), kc)
        uiterlijk = n - 1 if prm.vol_uiterlijk is None else min(prm.vol_uiterlijk, n - 1)
        rest_eur = end_val
        if vast:  # after the full moment (and before the charge) a fixed contract is Nul op de Meter: followed at its exact size, with the real prices
            nom_loop = all(q.limit is None for q in qs)  # with a peak limit the battery follows the plan until the charge starts
            rest_eur = prm.vol_rest if prm.vol_rest is not None else end_val

            def nom_stap(t: int, lev: float) -> tuple[float, float]:
                """One quarter of Nul op de Meter from ``lev`` kWh: (the new level, the cost at the real price)."""
                q = qs[t]
                nieuw, a_in, a_uit = apply_decision(lev, -q.need * eta_c if q.need < 0 else -q.need / eta_d, norm)
                nieuw = norm.high if abs(nieuw - norm.high) < EPS else norm.low if abs(nieuw - norm.low) < EPS else nieuw
                return nieuw, grid_cost(q.need + a_in - a_uit, koop[t], q.sell, q.sol)

            vanaf = {x: [0.0] * n + [-rest_eur * (x - norm.low)] for x in (norm.high, norm.low, spec.high)}  # the cost from a full and from an empty battery on; every course ends up in one of them
            for t in range(n - 1, -1, -1):
                for grens, rij in vanaf.items():
                    u, lev, som = t, grens, 0.0
                    while u < n:
                        lev, c = nom_stap(u, lev)
                        som, u = som + c, u + 1
                        if lev in vanaf:
                            break
                    rij[t] = som + (vanaf[lev][u] if lev in vanaf else -rest_eur * (lev - norm.low))
            Na = [[0.0] * ns + [x] for x in vanaf[spec.high]]

        def loop_stap(t: int, lev: float) -> tuple[float, float]:
            """One quarter of that fixed course: (the new level, the cost)."""
            if rloop is None:
                return nom_stap(t, lev)
            q = qs[t]
            a_in, a_uit = decision_flows(rloop[t + 1] - rloop[t], spec)
            return rloop[t + 1], grid_cost(q.need + a_in - a_uit, koop[t], q.sell, q.sol) + prm.threshold * a_uit

        los = not loopt and prm.allow_charge and prm.allow_hold and norm is spec

        def laad_ranges(t: int, i: int) -> tuple[int, int]:
            kab = absorb(t, i, ns)
            top = min(max(kc_i[i], 1), ns - i)  # (a battery that is learned to be slow near the top still gets there: at least one step)
            return min(kab, top), min(max(kvol[t], kab), top)

        def nog_ranges(t: int, i: int) -> list[tuple[int, int]]:
            uit = []
            for klo, khi in ranges(t, i):
                hoog = min(khi, max(kvol[t], absorb(t, i)))
                if los and khi >= 0 and khi == kc_i[i] == 0 < ns - i and kvol[t] > 0:
                    hoog = 1  # the same slow battery near the top
                if hoog >= klo:
                    uit.append((klo, hoog))
            return uit

        Nog = [[NOOIT] * (ns + 1) for _ in range(n + 1)]  # (not used for a fixed contract: see below)
        Laad = None if los else [[NOOIT] * (ns + 1) for _ in range(n + 1)]
        if zacht:
            Laad[n] = [BIJNA + 10 * (ns - i) * g for i in range(ns + 1)]
        for t in range(n - 1, -1, -1):
            if t <= uiterlijk:  # full at the end of this quarter: from there on the ordinary plan
                if not leegronde:
                    Nog[t + 1][ns] = Na[t + 1][ns]
                if Laad is not None:
                    Laad[t + 1][ns] = Na[t + 1][ns]
            else:
                continue
            cs, v1 = vol_kosten[t], Nog[t + 1]
            for i in range(ns):
                best = NOOIT
                if not loopt and not leegronde and not zacht:
                    for klo, khi in nog_ranges(t, i):
                        best = min(best, min(map(add, cs[klo + kd:khi + kd + 1], v1[i + klo:i + khi + 1])))
                if Laad is not None:
                    lo, hi = laad_ranges(t, i)
                    l1 = Laad[t + 1]
                    Laad[t][i] = min(map(add, cs[lo + kd:hi + kd + 1], l1[i + lo:i + hi + 1]))
                    best = min(best, Laad[t][i])
                Nog[t][i] = best
        def start(t: int, i: int) -> tuple[float, str]:
            """The cost when the charge of an (almost) empty battery really begins in quarter ``t``: on the solar surplus of that quarter, or from the grid at full power until ``i10``."""
            uit = (NOOIT, "")
            kab = absorb(t, i, ns)
            if kab >= 1:
                uit = (vol_kosten[t][kab + kd] + Laad[t + 1][i + kab], "zon")
            som, j, u = 0.0, i, t
            while u < n and j < i10:
                k = min(max(kvol[u], absorb(u, j, ns)), max(kc_i[j], 1), ns - j)
                if k < 1:
                    return uit
                som, j, u = som + vol_kosten[u][k + kd], j + k, u + 1
            return min(uit, (som + Laad[u][j], "net")) if j >= i10 or zacht else uit

        def wacht(t: int, i: int, w: int) -> tuple[float, int, str]:
            """The best quarter for that, at most ``w`` quarters from ``t`` (later only when it is not possible before): (cost, quarter, how)."""
            som, uit = 0.0, (BIJNA + 10 * (ns - i) * g if zacht else NOOIT, n, "")
            wacht_zon = prm.ronde_verkoop and prm.ronde_leeg or fase == "vol" and prm.ronde_verkoop  # while it waits for cheaper hours the sun may be sold too
            for s in range(t, n):
                v, hoe = start(s, i)
                if som + v < uit[0] - 1e-9:
                    uit = (som + v, s, hoe)
                if s - t >= w and uit[2] or absorb(s, i, ns) >= 1 and not wacht_zon:
                    break
                som += vol_kosten[s][kd]
            return uit

        def leeg_stap(t: int, lev: float) -> tuple[float, float]:
            """One quarter of the step "empty": Nul op de Meter down to the lowest level of the battery itself. (The new level, the cost.)"""
            q = qs[t]
            if q.need < 0 and not prm.ronde_zon:
                return lev, grid_cost(q.need, koop[t], q.sell, q.sol)
            nieuw, a_in, a_uit = apply_decision(lev, -q.need * eta_c if q.need < 0 else -q.need / eta_d, spec)
            if nieuw > max(lev, norm.high):  # the sun fills it to the ordinary highest level, no further
                nieuw = max(lev, norm.high)
                a_in = (nieuw - lev) / eta_c
            return nieuw, grid_cost(q.need + a_in - a_uit, koop[t], q.sell, q.sol) + prm.threshold * a_uit

        leeg_tot = prm.ronde_leeg_tot if fase == "leeg" else None
        is_leeg = lambda lev: lev <= spec.low + (LEEG_DEEL + 5e-4) * spec.capacity_kwh  # noqa: E731 - (the last bit: rounding)
        W = [wacht(t, 0, prm.ronde_wacht) for t in range(n)] + [(BIJNA + 10 * ns * g if zacht else NOOIT, n, "")] if leegronde else []

        def daarna(u: int, lev: float) -> float:
            """The cost from quarter ``u`` on, with a battery that is empty but for the last bit: that bit does not have to be charged again."""
            v, s, hoe = W[u]
            return v if not hoe else v - max(lev - spec.low, 0.0) / eta_c * (koop[s] if hoe == "net" else qs[s].sell)

        bult = [False] * n  # the quarters of a stretch of sun that fills the battery again
        in_zon = False  # this moment is in such a stretch
        verkoop = leegronde and prm.ronde_verkoop
        if leegronde and not zacht and not verkoop and prm.ronde_zon:
            t = 0
            while t < n:
                u, zon = t, 0.0
                while u < n and qs[u].need < 0:
                    zon, u = zon - qs[u].need * eta_c, u + 1
                if zon > RONDE_BULT * spec.capacity_kwh:
                    bult[t:u], in_zon = [not prm.ronde_door] * (u - t), in_zon or t == 0
                t = max(u, t + 1)

        # Really discharging: in every quarter of the step the battery covers the house, what is left over goes to the grid in the dearest quarters. For a step from ``t`` to ``e`` that is a sum, so every
        # end within the time is tried: the cost of the house and the sun without a battery, less what the battery saves and sells, and the charge after it (``W``).
        p_uit = spec.max_discharge_kw * HOURS
        huis_ac = [min(max(q.need, 0.0), p_uit) for q in qs] if verkoop else []
        net_ac = [0.0 if q.sell < 0 else max(min(p_uit - x, p_uit if prm.ronde_uit_kw is None else prm.ronde_uit_kw * HOURS - max(-q.need, 0.0)), 0.0) for q, x in zip(qs, huis_ac)] if verkoop else []
        zonder = [grid_cost(q.need, koop[t], q.sell, q.sol) for t, q in enumerate(qs)] if verkoop else []

        def leeg_beste(t: int, levs: list[float], tot: int, stap: int = 1) -> list[tuple[float, int, float]]:
            """The best way to get empty from quarter ``t`` for every level of ``levs`` (rising), ready before ``tot``: (cost, the quarter at whose start it is empty, kWh to the grid in quarter ``t``)."""
            uit = [(W[t][0], t, 0.0) if is_leeg(x) else (NOOIT, n, 0.0) for x in levs]
            nodig = [max(x - spec.low, 0.0) * eta_d for x in levs]
            open_ = [j for j, x in enumerate(levs) if not is_leeg(x)]  # the levels the house alone does not empty before ``u``
            rij: list[tuple[float, int, float]] = []  # the quarters so far, dearest feed-in first (with the same price the last one: what the house takes more or less than expected shows itself first)
            basis = waarde = huis = ruimte = 0.0
            for u in range(t, min(n, t + prm.ronde_leeg_max)):
                if not open_:
                    break
                laat = u + 1 > tot
                q_huis, prijs = huis_ac[u], koop[u]
                klaar = [j for j in open_ if nodig[j] <= huis + q_huis + EPS]  # the house empties it in this quarter
                for j in klaar:
                    v = basis + zonder[u] - waarde - (nodig[j] - huis) * prijs + prm.threshold * nodig[j] + W[u + 1][0]
                    if v < uit[j][0] - 1e-9 and not (laat and uit[j][0] < NOOIT / 2):
                        uit[j] = (v, u + 1, 0.0)
                stil = q_huis <= EPS and net_ac[u] <= EPS  # nothing goes out in this quarter: a step does not end with waiting
                if klaar:
                    open_ = [j for j in open_ if nodig[j] > huis + q_huis + EPS]
                basis, waarde, huis, ruimte = basis + zonder[u], waarde + q_huis * prijs, huis + q_huis, ruimte + net_ac[u]
                if net_ac[u] > EPS:
                    insort(rij, (-qs[u].sell, -u, net_ac[u]))
                if stil or (u + 1 - t) % stap and u + 1 != tot and not laat:
                    continue
                k, som, geld, hier, laatste, gelijk = 0, 0.0, 0.0, 0.0, q_huis > EPS, 0.0
                for j in open_:
                    x = nodig[j] - huis
                    if x > ruimte + EPS:
                        break
                    while k < len(rij) and som + rij[k][2] < x - EPS:
                        som, geld = som + rij[k][2], geld - rij[k][0] * rij[k][2]
                        hier = rij[k][2] if rij[k][1] == -t else hier
                        laatste = laatste or rij[k][1] == -u
                        gelijk = rij[k][2] + (gelijk if k and rij[k][0] == rij[k - 1][0] else 0.0)  # what goes out at this same price
                        k += 1
                    deel = x - som if k < len(rij) else 0.0
                    if not laatste and not (deel and rij[k][1] == -u):
                        continue  # empty before the end of the step: a shorter step covers that
                    v = basis - waarde - geld + (deel * rij[k][0] if deel else 0.0) + prm.threshold * nodig[j] + W[u + 1][0]
                    if v < uit[j][0] - 1e-9 and not (laat and uit[j][0] < NOOIT / 2):
                        # quarter ``t`` is the one that is not needed in full: with the same price in the others it goes first at full power and the last bit comes at the end. The other way round every new plan
                        # would put the last bit first again, and the work itself would move on a quarter each time.
                        nu = deel and rij[k][1] == -t
                        uit[j] = (v, u + 1, min(rij[k][2], deel + (gelijk if k and rij[k][0] == rij[k - 1][0] else 0.0)) if nu else hier)
                if laat and all(uit[j][0] < NOOIT / 2 for j in open_):
                    break
            return uit

        def leeg_uit(t: int, lev: float, tot: int) -> tuple[float, float]:
            """One quarter of that step: (the new level, kWh to the grid)."""
            v, _e, x = leeg_beste(t, [lev], tot)[0]
            if v > NOOIT / 2:  # it does not get empty within this plan: as fast as it can
                x = net_ac[t]
            return max(lev - (huis_ac[t] + x) / eta_d, spec.low), x

        def leeg_pad(t: int, lev: float) -> float:
            """The cost of a round that begins in quarter ``t`` with ``lev`` kWh in the battery."""
            if verkoop:
                v = leeg_beste(t, [lev], t + prm.ronde_leeg_doel)[0][0]
                return v if v < NOOIT / 2 or not zacht else BIJNA + 10 * ns * g
            som, u = 0.0, t
            while u < n and not is_leeg(lev):
                if u == leeg_tot:
                    return som + tussen(Laad[u], (lev - spec.low) / g)
                if bult[u] or not zacht and u - t >= prm.ronde_leeg_max:
                    return NOOIT
                lev, c = leeg_stap(u, lev)
                som, u = som + c, u + 1
            return som + (daarna(u, lev) if is_leeg(lev) else BIJNA + 10 * ns * g if zacht else NOOIT)

        if fase == "leeg" and leeg_tot is not None and not verkoop:  # it does not get empty in the time that is left (a lot of sun, a house that uses little): only until its lowest point, then the sun fills it
            lev, laagst, punt = lvl0, lvl0, 0
            for u in range(min(leeg_tot, n)):
                lev = leeg_stap(u, lev)[0]
                if lev < laagst - 1e-6:
                    laagst, punt = lev, u + 1
                if is_leeg(lev):
                    break
            if not is_leeg(laagst):
                leeg_tot, half = punt, True

        if leegronde and fase is None and not loopt:  # the ordinary plan until the round begins; ``Leeg`` = the round begins in this quarter
            Leeg = [W[n][0]] * (ns + 1)
            punten = sorted({*range(0, ns + 1, 8), ns})  # selling: every 8th level is worked out, between them it is a straight line
            for t in range(n - 1, -1, -1) if verkoop else ():
                if t <= uiterlijk:
                    w = [x[0] for x in leeg_beste(t, [spec.low + i * g for i in punten], t + prm.ronde_leeg_doel, 2)]
                    cs, v1 = vol_kosten[t], Nog[t + 1]
                    for a, b, va, vb in zip(punten, punten[1:], w, w[1:]):
                        for i in range(a, b + (b == ns)):
                            best = NOOIT if max(va, vb) > NOOIT / 2 else va + (vb - va) * (i - a) / (b - a)
                            for klo, khi in nog_ranges(t, i):
                                best = min(best, min(map(add, cs[klo + kd:khi + kd + 1], v1[i + klo:i + khi + 1])))
                            Nog[t][i] = min(best, NOOIT)
            for t in range(n - 1, -1, -1) if not verkoop else ():
                q, volgend = qs[t], Leeg
                stap = min(-q.need * eta_c, spec.max_charge_kw * HOURS * eta_c) / g if q.need < 0 else -min(q.need / eta_d, spec.max_discharge_kw * HOURS / eta_d) / g
                kost = leeg_stap(t, (spec.low + spec.high) / 2)[1]  # the same at every level, except near the ends
                heel = math.floor(stap + EPS)
                f = max(stap - heel, 0.0)
                Leeg = [W[t][0]] * (ns + 1)
                if bult[t]:
                    Leeg = [daarna(t, spec.low + i * g) if is_leeg(spec.low + i * g) else NOOIT for i in range(ns + 1)]
                for i in range(1, 1 if bult[t] else ns + 1):
                    if spec.charge_curve or spec.discharge_curve or i + stap < 1 or stap > 0 and i + stap > i_hi - 1:
                        lev, c = leeg_stap(t, spec.low + i * g)
                        x1 = (lev - spec.low) / g
                        if is_leeg(lev):
                            Leeg[i] = c + daarna(t + 1, lev)
                            continue
                        j, f1 = min(int(x1 + EPS), ns), max(x1 - int(x1 + EPS), 0.0)
                    else:
                        c, j, f1 = kost, i + heel, f
                    a, b = volgend[j], volgend[min(j + 1, ns)] if f1 > EPS else volgend[j]
                    Leeg[i] = NOOIT if max(a, b) > NOOIT / 2 else c + a * (1 - f1) + b * f1
                if t <= uiterlijk:
                    cs, v1 = vol_kosten[t], Nog[t + 1]
                    for i in range(ns + 1):
                        best = Leeg[i]
                        for klo, khi in nog_ranges(t, i):
                            best = min(best, min(map(add, cs[klo + kd:khi + kd + 1], v1[i + klo:i + khi + 1])))
                        Nog[t][i] = min(best, NOOIT)

        beste = Nog[0][i0]
        if zacht:
            beste, begin = leeg_pad(0, lvl0) if leegronde else wacht(0, i0, prm.ronde_wacht)[0] if i0 < i10 else Laad[0][i0], 0
            if uiterlijk < n - 1 and beste > BIJNA / 2:  # the moment that was chosen is not possible any more: as soon as it can
                return plan(quarters, norm, level0, replace(prm, vol_uiterlijk=prm.vol_laatst if prm.vol_laatst is not None and uiterlijk < prm.vol_laatst < n - 1 else None, vol_extra=tuple(1e-7 * t for t in range(n))))
            beste = 0.0
        elif loopt and leegronde:  # a fixed course before the round (Nul op de Meter, or together with the others) and in the step "empty": only the quarter in which the round begins is chosen, along the real course
            for _poging in range(2):  # the second time only when nothing fits: then through a sunny day too
                lev, tot_nu, beste = lvl0, 0.0, NOOIT
                kost_per: list[float] = []
                lev_per: list[float] = []
                for t in range(n):
                    if t <= uiterlijk:
                        v = tot_nu + leeg_pad(t, lev) if prm.ronde_mag is None or prm.ronde_mag[t] else NOOIT
                        kost_per.append(v)
                        lev_per.append(lev)
                        if v < beste + 1e-9 and v < NOOIT / 2:  # with the same cost the latest quarter: the reserve is given up no longer than needed
                            beste, begin = min(v, beste), t
                    lev, c = loop_stap(t, lev)
                    tot_nu += c
                if beste < NOOIT / 2 or not any(bult):
                    break
                bult = [False] * n
            eind = lev
            blok: list[int] = []  # the quarters in which it can begin, night by night (between them the sun fills the battery)
            for t in range(len(kost_per) + 1):
                if t < len(kost_per) and kost_per[t] < NOOIT / 2 and not (verkoop and t % RONDE_LEEG_MAX == 0 and blok):  # (selling: the sun is no border, so day by day)
                    blok.append(t)
                elif blok:
                    laagst_v = min(kost_per[b] for b in blok)
                    if laagst_v <= beste + RONDE_LATER_EUR:
                        beste, begin = laagst_v, max(b for b in blok if kost_per[b] < laagst_v + (RONDE_SPELING_EUR if any(bult) else 1e-9))
                        break
                    blok = [t] if t < len(kost_per) and kost_per[t] < NOOIT / 2 else []
            if beste < NOOIT / 2 and not verkoop:  # some room, for a house that uses a little less than expected
                lev, u = lev_per[begin], begin
                while u < n and not is_leeg(lev):
                    lev, u = leeg_stap(u, lev)[0], u + 1
                ruimte = max(RONDE_SPELING, math.ceil(RONDE_SPELING_DEEL * (u - begin)))
                begin = min(t for t in range(max(begin - ruimte, 0), begin + 1) if kost_per[t] <= beste + RONDE_SPELING_EUR)
                lev = eind
            vol_extra_eur = beste - (tot_nu - rest_eur * (lev - norm.low))
        elif loopt:  # before the charge the battery follows the plan without it, so there is only one thing to choose: the quarter in which the charge starts. Counted along the real course of that plan
            loop = None if nom_loop or rloop is not None else plan(quarters, norm, level0, replace(prm, vol_een=False)).points
            lev, tot_nu, beste, klaar = lvl0, 0.0, NOOIT, False
            for t, q in enumerate(qs):
                if not klaar and t <= uiterlijk:
                    v = tot_nu + tussen(Laad[t], (lev - spec.low) / g)
                    if v < beste - 1e-9:
                        beste, begin = v, t
                if loop is None:
                    lev, c = loop_stap(t, lev)
                else:
                    a_in, a_uit = decision_flows(loop[t]["dk"], spec)
                    lev, c = lev + loop[t]["dk"], grid_cost(q.need + a_in - a_uit, koop[t], q.sell, q.sol)
                tot_nu += c
                if not klaar and lev >= spec.high - 0.0005:  # full by itself (only when the highest level is 100 %)
                    klaar = True
                    if t <= uiterlijk and tot_nu + Na[t + 1][ns] < beste + 1e-6:
                        beste, begin = tot_nu + Na[t + 1][ns], n
            vol_extra_eur = beste - (tot_nu - rest_eur * (lev - norm.low))
        else:
            vol_extra_eur = beste - Na[0][i0]
        if beste > NOOIT / 2:  # not possible in time: at the cheapest moment of the whole plan, and when that does not exist either the ordinary plan (or, when the days to look are over, begin now)
            if any(bult):
                return plan(quarters, norm, level0, replace(prm, ronde_door=True))
            if uiterlijk < n - 1 and not (leegronde and prm.ronde_hard):  # (the days to look are over and the chosen moment is not possible any more: not a later one, or it would move on for ever)
                return plan(quarters, norm, level0, replace(prm, vol_uiterlijk=None, ronde_door=False))
            if leegronde and (prm.ronde_dwing or prm.ronde_hard) and not in_zon:  # (in the middle of the sun it would only be filled again: it begins when the sun is over)
                return plan(quarters, norm, level0, replace(prm, ronde_fase="leeg", ronde_leeg_tot=prm.ronde_leeg_max if prm.ronde_leeg_max < n else None))  # (``ronde_leeg_doel`` stays)
            return plan(quarters, norm, level0, replace(prm, vol_een=False))
        if prm.vol_hoogstens is not None and vol_extra_eur > prm.vol_hoogstens:
            return plan(quarters, norm, level0, replace(prm, vol_een=False))

    # forward pass; among equal options the smallest move wins (no pointless churn).
    # The level is now a real number of grid steps ``x`` (not always a whole step): next to the moves of whole steps the plan may also make the exact move of Nul op de Meter
    # (store the whole solar surplus, cover the whole house shortage), whatever its size. In the real executor modes O and Z steer the meter to zero, so these moves
    # exist in reality; the grid of 0.05 kWh would round them off (a surplus of 0.207 kWh stored as 0.200 and the rest sold cheap: over a day 0.35 kWh less stored,
    # a negative saving of 3 cent). The value after such a move is read between two grid levels of the backward pass (linear).
    order = sorted(ks, key=lambda k: (abs(k), k))

    def v_at(t1: int, x: float, tab: list[list[float]] = V) -> float:
        return tussen(tab[t1], x)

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
    stand = None  # the round: None = not begun (or no round), "leeg", "laad"
    leeg_van = leeg_eind = None
    vol_op = False  # the charge begins from the grid: at full power until ``i10``
    if vol_aan and (leegronde or fase == "vol"):
        stand, ronde_begin, begin = (fase or "zoekt"), begin, n
    def naar_laden(t: int, x: float, w: int) -> None:
        """The battery is empty (or the step "empty" is over) at the start of quarter ``t``: when does the charge begin?"""
        nonlocal stand, begin, vol_op
        stand = "laad"
        if x < i10 - EPS and t < n:
            _v, begin, hoe = wacht(t, min(max(int(round(x)), 0), ns), w + RONDE_WACHT_EXTRA)
            vol_op = hoe == "net"
        else:
            begin = t
    if stand == "vol":
        naar_laden(0, float(i0), prm.ronde_wacht)
    elif stand == "leeg" and (is_leeg(lvl0) or leeg_tot == 0):
        leeg_van, leeg_eind = 0, -1
        naar_laden(0, float(i0), prm.ronde_wacht)
    zoekt, vol_van, vol_tot = vol_aan, None, None  # maintenance charge: still to get full; the first quarter of the charge; the quarter at whose end the battery is full
    for t, q in enumerate(qs):
        ix = min(max(int(round(x)), 0), ns)
        rg = ranges(t, ix)
        tab, rij = V, costs[t]  # the table and the costs this quarter is chosen with
        laadt = Laad is not None and (vol_van is not None or t >= begin)  # the charge is running: only taking in or resting until it is full
        if zoekt and not loopt and stand in (None, "zoekt"):
            tab, rij, rg = Nog, vol_kosten[t], nog_ranges(t, ix if stand else min(ix, ns - 1))
        best_dk, best_v, best_kind = 0.0, float("inf"), "k"
        for k in order:
            j = x + k
            if j < -EPS or j > ns + EPS or not any(lo <= k <= hi for lo, hi in rg):
                continue
            v = rij[k + kd] + v_at(t + 1, min(max(j, 0.0), float(ns)), tab)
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
            new_level, e_in, e_out = apply_decision(level_now, want, norm)
            dk = new_level - level_now
            if abs(dk) < EPS:
                continue
            nx = (new_level - spec.low) / g
            if nx < -EPS or nx > ns + EPS:
                continue
            if dk < 0 and kneed[t] and -dk / g < min(kneed[t], max(ix - i_lo, 0)) - EPS:
                continue  # hold forbidden: the shortage must be covered as far as the battery allows
            v = move_cost(q, e_in, e_out) + v_at(t + 1, min(max(nx, 0.0), float(ns)), tab)
            if v < best_v - 1e-9:
                best_v, best_dk, best_kind = v, dk, "x"
        if nom_loop:  # what really happens with a fixed contract, before the charge and after it
            best_dk = apply_decision(level_now, -need * eta_c if need < 0 else -need / eta_d, norm)[0] - level_now
        if rloop is not None and zoekt and t < (ronde_begin if stand == "zoekt" else begin if stand is None else 0):  # still together with the others
            best_dk = rloop[t + 1] - level_now
        if stand == "zoekt" and (t >= ronde_begin if loopt else t <= uiterlijk and leeg_pad(t, level_now) < min(best_v - 1e-6, NOOIT / 2)):  # (as late as possible)
            stand = "leeg"
            if is_leeg(level_now):
                leeg_van, leeg_eind = t, t - 1
                naar_laden(t, x, prm.ronde_wacht)
        if stand == "leeg":
            leeg_van = t if leeg_van is None else leeg_van
            best_dk = (leeg_uit(t, level_now, leeg_van + prm.ronde_leeg_doel) if verkoop else leeg_stap(t, level_now))[0] - level_now
        elif stand == "laad":
            laadt = zoekt and t >= begin
            if zoekt and not laadt:
                best_dk = 0.0  # empty, waiting for the charge
        if zoekt and stand not in ("zoekt", "leeg") and (stand is None or laadt):
            rest = ns - x  # steps to full: not always a whole number, so the last bit is a move of its own
            net_in = lambda k: max(min(k * g / eta_c, need + k * g / eta_c), 0.0)  # noqa: E731 - from the grid
            prijs = lambda k: move_cost(q, k * g / eta_c, 0.0) + ((koop[t] - q.buy) * max(need + k * g / eta_c, 0.0) if vast else 0.0) + haar[t] * net_in(k)  # noqa: E731
            lo, hi = laad_ranges(t, min(ix, ns - 1))
            if Laad is not None and (laadt or not loopt):
                if laadt:
                    best_dk, best_v, best_kind = 0.0, float("inf"), "laad"
                for k in [k for k in range(lo, hi + 1) if k <= rest + EPS] + ([-need * eta_c / g] if need < -EPS and -need * eta_c / g <= min(rest, kc_i[ix]) else []):
                    v = prijs(k) + v_at(t + 1, min(x + k, float(ns)), Laad)
                    if v < best_v - 1e-9:
                        best_v, best_dk, best_kind = v, k * g, "laad"
            if (laadt or not loopt) and 0 < rest <= min(max(kc_i[ix], 1), max(kvol[t], -need * eta_c / g)) + EPS and t <= uiterlijk:
                v = prijs(rest) + Na[t + 1][ns]
                if v < best_v - 1e-9:
                    best_v, best_dk, best_kind = v, rest * g, "laad"
            if vol_op and x < i10 - EPS:
                best_dk = min(max(hi, lo), rest) * g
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
        if stand == "leeg" and (is_leeg(level) or t + 1 == leeg_tot):
            leeg_eind = t
            naar_laden(t + 1, x, prm.ronde_wacht)
        elif zoekt and (stand is None or laadt):
            if vol_van is None and (best_kind == "laad" if Laad is not None else act == "L"):
                vol_van = t
            if x >= ns - (0.02 if loopt and not laadt else 1e-6):
                zoekt, vol_tot = False, t
        points.append({**extra,
            "t": q.t, "buy": round(q.buy, 5), "sell": round(q.sell, 5), "use": round(q.use, 4), "solar": round(q.solar, 4),
            "dk": round(best_dk, 4), "ac_in": round(ac_in, 4), "ac_out": round(ac_out, 4), "net": round(net, 4),
            "cost": round(c, 5), "level": round(level, 3), "soc": round(100 * (level - norm.low) / norm.usable, 1) if norm.usable > 0 else 0.0,  # % of the USABLE capacity (between the lowest and highest level)
            "action": act,
            "power_w": round((ac_in - ac_out) / HOURS * 1000),
        })
    i = x  # the end level in steps (may be between two steps)
    return PlanResult(True, "", points, round(total, 4), round(baseline_none(qs), 4), round(baseline_self(qs, norm, lvl0), 4),
                      round(wear, 4), end_val, spec.low + i * g, g,
                      vol=None if vol_tot is None and not (zacht and vol_aan) else {"van": vol_van if vol_van is not None else vol_tot, "tot": vol_tot, "extra": round(max(vol_extra_eur, 0.0), 4), "leeg_van": leeg_van,
                                                                                    "leeg_tot": leeg_eind if leeg_eind is not None or leeg_van is None else n - 1, "half": half})


def plan_beurt(quarters: list[Quarter], spec: BatterySpec, level0: float, prm: PlanParams) -> PlanResult:
    """The plan with two or more batteries of which one (``prm.beurt``) does the maintenance round. Until the round begins they work together; during the round the battery
    has a plan of its own (first the house and the sun of what it gives and takes) and the others a plan with what is left of the house and the sun, so they keep doing their ordinary work; what the round
    sells they do not store and what the round takes from the grid they do not give. After it they work together again. The points of the round are the sums, with the two parts in "ronde" and "rest"."""
    b, qs = prm.beurt, quarters[:MAX_QUARTERS]
    n = len(qs)
    kaal = replace(prm, vol_een=False, ronde=None, beurt=None)
    samen = plan(qs, spec, level0, kaal)
    if not samen.ok:
        return samen
    # the course of the battery and of the others while they still work together: what goes in is spread by the room each has, what goes out by what each holds
    r_lev, s_lev, lang = [b.level], [max(level0 - b.level, 0.0)], min(max(level0, spec.low), spec.high)
    rest_laag, rest_hoog = max(spec.low - b.eigen.low, 0.0), max(spec.high - b.eigen.high, 0.0)
    for p in samen.points:
        d, lang = p["level"] - lang, p["level"]
        x, y = r_lev[-1], s_lev[-1]
        a, c = (max(b.eigen.high - x, 0.0), max(rest_hoog - y, 0.0)) if d > 0 else (max(x - b.eigen.low, 0.0), max(y - rest_laag, 0.0))
        deel = d * a / (a + c) if a + c > EPS else 0.0
        r_lev.append(x + deel)
        s_lev.append(max(y + d - deel, 0.0))
    fase = prm.ronde_fase
    mag = None if b.start_kwh is None or not prm.ronde_leeg else tuple(y >= b.start_kwh - EPS for y in s_lev[:n])
    ronde = plan(qs, b.eigen, b.level, replace(prm, beurt=None, ronde_loop=None if fase else tuple(r_lev), ronde_mag=mag))
    v = ronde.vol if ronde.ok else None
    if v is None:
        return samen
    tot = n - 1 if v["tot"] is None else v["tot"]
    if not fase and v["leeg_van"] is None and v["van"] is None:  # it gets full by itself, nothing is done for it
        samen.vol = v
        return samen
    van = 0 if fase else v["leeg_van"] if v["leeg_van"] is not None else v["van"]
    # the others: what the battery of the round leaves of the house and of the sun
    deel = b.eigen.capacity_kwh / spec.capacity_kwh
    over_qs = []
    for t in range(van, n):
        q = qs[t]
        if t > tot:  # together again: their part of it
            over_qs.append(replace(q, use=q.use * (1 - deel), solar=q.solar * (1 - deel), limit=None if q.limit is None else q.limit * (1 - deel)))
            continue
        p = ronde.points[t]
        uit, erin = min(p["ac_out"], max(q.need, 0.0)), min(p["ac_in"], max(-q.need, 0.0))
        net = p["ac_in"] - erin - (p["ac_out"] - uit)  # what the round takes from the grid (+) or gives to it (-)
        over_qs.append(replace(q, use=q.use - uit, solar=q.solar - erin, limit=None if q.limit is None else max(q.limit - max(net, 0.0), 0.0), geen_laden=net < -EPS_SURPLUS, geen_verkoop=net > EPS_SURPLUS))
    lev = s_lev[van]
    laag = replace(b.rest, soc_min=max(min(lev / b.rest.capacity_kwh * 100, b.rest.soc_min), 0.0), soc_max=max(min(lev / b.rest.capacity_kwh * 100, 100.0), b.rest.soc_max))
    rest = plan(over_qs, b.rest, lev, kaal if laag == b.rest else replace(kaal, ronde=laag, ronde_breed=True))
    stil = {"dk": 0.0, "ac_in": 0.0, "ac_out": 0.0, "action": "H", "level": round(lev, 3), "power_w": 0}  # no room at all: they only hold the reserve
    points = list(samen.points[:van])
    for t in range(van, tot + 1):
        q, p = qs[t], ronde.points[t]
        o = rest.points[t - van] if rest.ok else {**p, **stil}
        ac_in, ac_out, level = p["ac_in"] + o["ac_in"], p["ac_out"] + o["ac_out"], p["level"] + o["level"]
        net = q.need + ac_in - ac_out
        points.append({"t": q.t, "buy": p["buy"], "sell": p["sell"], "use": p["use"], "solar": p["solar"], "dk": round(p["dk"] + o["dk"], 4), "ac_in": round(ac_in, 4), "ac_out": round(ac_out, 4), "net": round(net, 4),
                       "cost": round(grid_cost(net, q.buy, q.sell, q.sol), 5), "level": round(level, 3), "soc": round(100 * (level - spec.low) / spec.usable, 1) if spec.usable > 0 else 0.0,
                       "action": classify(q.need, max(ac_in - ac_out, 0.0), max(ac_out - ac_in, 0.0), net, 0.05), "power_w": round((ac_in - ac_out) / HOURS * 1000), "ronde": p, "rest": o})
    if tot + 1 < n:
        lev = min(points[-1]["level"], spec.capacity_kwh)
        breed = replace(spec, soc_min=max(min(lev / spec.capacity_kwh * 100, spec.soc_min), 0.0), soc_max=max(lev / spec.capacity_kwh * 100, spec.soc_max))
        na = plan(qs[tot + 1:], spec, lev, kaal if breed == spec else replace(kaal, ronde=breed, ronde_breed=True))
        points += na.points if na.ok else samen.points[tot + 1:]
    return PlanResult(True, "", points, round(sum(p["cost"] for p in points), 4), samen.cost_none, samen.cost_self, round(prm.threshold * sum(p["ac_out"] for p in points), 4), samen.end_value, points[-1]["level"],
                      samen.step, vol=v)
