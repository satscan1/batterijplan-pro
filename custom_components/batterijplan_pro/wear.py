"""Wear balance between battery units (no Home Assistant imports): measures per unit how hard it is used and turns that into
(1) a share weight for units of EQUAL power, so the less used one takes more of the work, and
(2) a hold level, so one unit does not stay full for long when the plan does not need the charge.

Only arithmetic on numbers it is given. Measured per unit over the last 30 days: energy discharged (cycles = discharged kWh / usable kWh), minutes
above HIGH_PCT and minutes below LOW_PCT of charge. The weights and caps change at most once a quarter (the engine keeps them), so units do not
switch back and forth. One unit works at low demand, the second joins above a limit (see Stager).
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import tijd
except ImportError:  # pragma: no cover
    import tijd  # type: ignore[no-redef]

WINDOW_DAYS = 30
KEEP_DAYS = 95  # 35 days for the wear balance, 95 for the efficiency from the counters (30 to 90 days)
HIGH_PCT = 90.0  # charge level (%) above which a unit counts as "full"
LOW_PCT = 20.0  # charge level (%) below which a unit counts as "empty"
HOLD_PCT = 90.0  # a unit that was full for long stops charging here when the plan does not need more
HOLD_EXTRA_MIN = 60.0  # minutes more at the high level than the other units before a unit gets the hold level
MIN_CYCLE_DIFF = 0.3  # cycles of difference between equal units before the shares are unequal (dead zone: no constant shifting)
MAX_GAP_S = 120.0  # a longer gap between two samples is not counted (Home Assistant was down)
W_MIN, W_MAX = 0.6, 1.4  # limits of a share weight
LOW_FACTOR = 0.5  # share of a unit below LOW_PCT, as long as units with equal power can take over
EQUAL_W = 10.0  # discharge powers closer than this are "equal power"

# ---- which unit leads: ONE unit works at low demand (the leader), the second joins above a limit derived from the losses. Who leads changes per day or
# per week (setting), by the calendar. No calibration or temperature rule, no 75 / 25 share.
# A third choice, "halfuur": not the calendar but the charge level decides, every half hour: the fullest discharges first, the emptiest charges first (``soc_order``). For many
# small batteries: by the calendar the others follow by name, so the first ones are empty long before the last and the power that is left drops.
HALFUUR = "halfuur"
ROTATIONS = (HALFUUR, "dag", "week")  # from short to long, the order on every screen; "dag" stays the default
HALFUUR_S = 1800
SOC_VOORRANG = 5.0  # % a battery that already works in this direction is counted further along: another one only takes over from a difference of this size
MIN_SWITCH_S = 600.0  # at least 10 minutes between two switches of the working units (a shortage of power goes before it)
LEAVE_FRACTION = 0.7  # a second unit leaves again below this fraction of the limit at which it joined (units of REF_W and up: unchanged)
LEAVE_FRACTION_LOW = 0.8  # (17-12-2026, simulation) for a unit with a set limit below REF_W: its margin is smaller, so after a peak the extra units go sooner (the headroom of the others is large)
LEAVE_WAIT_S = 180.0  # ... and only when the demand stayed below that for this long without a break (a peak ends: the extra units go; a short dip changes nothing)
HANDOVER_S = 60.0  # (23-11-2026) a unit near its edge that only stayed for the handover leaves after this long (the new one is running by then), not after 10 minutes
MAX_CARRY = 0.96  # a unit carries at most this part of its rated power before the next one joins

# Loss model: per direction a fixed loss when the unit runs at all (W) and a loss that grows with the square of the power (c, W per W squared),
# for a unit of REF_W. Two equal units on half the power each win above P = sqrt(2 x fixed / c); that is the limit. Other units scale with their rated power (fixed loss in proportion, c inversely).
REF_W = 2500.0
LOSS_FIXED = {"discharge": 60.0, "charge": 54.0}
LOSS_C = {"discharge": 3.0e-5, "charge": 1.35e-5}


def parse_rotation(text: Any) -> str:
    """``dag``, ``week`` or ``halfuur``; anything else (also the old month list of the half-hour rotation of 2026-11-20) gives ``dag``."""
    t = str(text or "").strip().lower()
    return t if t in ROTATIONS else "dag"


def leave_fraction(max_w: float) -> float:
    """The fraction of the joining limit below which a unit leaves again: 0.7 for a unit of REF_W and up, 0.8 for a lower set limit."""
    return LEAVE_FRACTION_LOW if max_w < REF_W else LEAVE_FRACTION


def carry_w(max_w: float, charge: bool) -> float:
    """The power (W) a unit carries alone before the next unit joins: sqrt(2 x fixed loss / c), at most 96 % of its rated power. 2000 W discharging and 2400 W charging for a 2500 W unit."""
    if max_w <= 0:
        return 0.0
    d = "charge" if charge else "discharge"
    ref = max(max_w, REF_W)  # (17-12-2026) the fixed loss of the inverter does not shrink with a low SET limit: a small limit on a big inverter is counted like a unit of REF_W
    fixed, c = LOSS_FIXED[d] * ref / REF_W, LOSS_C[d] * REF_W / ref
    return min(MAX_CARRY * max_w, (2 * fixed / c) ** 0.5)


@dataclass(frozen=True)
class Lead:
    modus: str  # d | w | h
    blok: int  # the number of the day, week or half hour (the leader is this number modulo the number of units; by the half hour the charge level decides, see ``soc_order``)
    leider: int  # index of the unit that leads (0-based)
    volgende: float  # timestamp of the next switch


def lead(now: float, tz: str, rotation: Any, n_units: int) -> Lead:
    """Who leads now and when it changes. A pure function of the time (no state): after a restart in the middle of a day the same unit leads. Days and weeks count in local
    calendar time (a week starts on Monday at midnight), so a clock change never flips the lead twice. Half hours count in absolute time, on the hour and the half hour."""
    if parse_rotation(rotation) == HALFUUR:
        blok = int(now // HALFUUR_S)
        return Lead("h", blok, 0, float((blok + 1) * HALFUUR_S))
    z = tijd.zone(tz)
    local = datetime.fromtimestamp(now, z)
    if parse_rotation(rotation) == "dag":
        mode, blok = "d", local.date().toordinal()
        nxt = datetime.combine(local.date() + timedelta(days=1), datetime.min.time(), tzinfo=z).timestamp()
    else:
        mode, blok = "w", (local.date().toordinal() - 1) // 7  # ordinal 1 = Monday 1 January of year 1
        monday = local.date() - timedelta(days=local.date().weekday())
        nxt = datetime.combine(monday + timedelta(days=7), datetime.min.time(), tzinfo=z).timestamp()
    return Lead(mode, blok, blok % max(n_units, 1), float(nxt))


class Stager:
    """Which units work, per direction (charging and discharging each have their own memory). Kept by the engine, used by the executor.

    ``choose(now, charge, demand_w, items)``: ``items`` are (key, rated power W) of the units that can work, the leader first. The units join one by one: the second when the demand is above
    the limit of the first (``carry_w``), the third above the limits of the first two. A unit leaves again below 70 % of the limit at which it joined. A change needs 10 minutes since the last one,
    except: the units that work cannot give the demand (a shortage of power), or a working unit dropped out (empty, full or offline): then the next unit joins at once."""

    def __init__(self) -> None:
        self.mem: dict[bool, tuple[list[str], float | None]] = {True: ([], None), False: ([], None)}
        self.low_since: dict[bool, float | None] = {True: None, False: None}  # since when the demand is below the leave level of the last unit that joined, without a break

    def choose(self, now: float, charge: bool, demand_w: float, items: list[tuple], edge: set[str] | None = None) -> list[str]:
        """``items``: (key, rated power W) or (key, rated power W, what the unit can take now W, its last measured limit W while that is not proven gone): the third value is the power a unit near full (or near empty) really still takes (``Edges``);
        the shortage of power counts with it, the limits for the second unit stay on the rated power. ``edge``: units near full (charging) or near empty (discharging):
        when only such units work while another unit can, the other one joins at once (no 10 minutes); the near-full unit leaves at the next change, and works only while the others cannot give the demand."""
        keys = [it[0] for it in items]
        mx = {it[0]: (it[2] if len(it) > 2 and it[2] is not None else it[1]) for it in items}
        was = {it[0]: float(it[3]) for it in items if len(it) > 3 and it[3] is not None}
        act, t = self.mem[charge]
        prev = [k for k in keys if k in act]
        edge = edge or set()
        if prev and t is not None and all(k in edge for k in prev) and any(k not in edge for k in keys) and keys[0] not in prev:
            chosen = [k for k in keys if k in prev or k == keys[0]]  # (23-11-2026) the unit near its edge does not lead any more: the next one joins at once; the edge unit leaves at the next change (no gap while the new one starts)
            self.mem[charge] = (chosen, now)
            return chosen
        join = [0.0]
        for it in items[:-1]:
            join.append(join[-1] + carry_w(it[1], charge))

        def spare(lst: list[str]) -> list[str]:  # (23-11-2026) a unit near its edge only works when the others cannot give the demand without it
            rest = [k for k in lst if k not in edge]
            return rest if rest and len(rest) < len(lst) and sum(mx[k] for k in rest) >= demand_w else lst

        if not prev or t is None:  # no history (first call, or the working unit dropped out): by the limits alone
            n = 1
            while n < len(keys) and demand_w > join[n]:
                n += 1
            chosen = spare(keys[:n])
        else:
            target = len(prev)
            while target < len(keys) and demand_w > join[target]:
                target += 1
            leave_ok, by_demand = False, False
            if target == len(prev):
                lower = target
                while lower > 1 and demand_w < leave_fraction(items[lower - 1][1]) * join[lower - 1]:
                    lower -= 1
                if lower < target:  # the demand is below the leave level: count how long it stays there
                    if self.low_since[charge] is None:
                        self.low_since[charge] = now
                    leave_ok = now - self.low_since[charge] >= LEAVE_WAIT_S
                    target, by_demand = lower, True
                else:
                    self.low_since[charge] = None
            else:
                self.low_since[charge] = None
            desired = spare(keys[:target])
            handover = set(desired) < set(prev) and all(k in edge for k in prev if k not in desired) and now - t >= HANDOVER_S
            # a limit that lapsed and is not proven gone still counts when another unit wants to leave (no swapping between two units near full)
            twijfel = set(desired) < set(prev) and sum(min(mx[k], was.get(k, mx[k])) for k in desired) < demand_w <= sum(mx[k] for k in desired)
            if set(desired) == set(prev) or twijfel:
                chosen = list(prev)
            elif by_demand and set(desired) < set(prev) and not handover:  # a peak is over: the extra units go after LEAVE_WAIT_S below the leave level, whatever the last change was
                chosen = desired if leave_ok else list(prev)
            else:
                chosen = list(prev) if (now - t < MIN_SWITCH_S and not handover) else desired
        for k in keys:  # a shortage of power goes before the 10 minutes
            if sum(mx[x] for x in chosen) >= demand_w:
                break
            if k not in chosen:
                chosen.append(k)
        chosen = [k for k in keys if k in chosen]
        if not prev or set(chosen) != set(prev) or t is None:
            self.low_since[charge] = None  # a change of the working units starts the counting again
        self.mem[charge] = (chosen, now if (not prev or set(chosen) != set(prev) or t is None) else t)
        return chosen


# ---- a unit near full or near empty (14:02: MT2 at 98 % was asked 1851 W and took 1101 W, MT1 at 86 % rested, 716 W went to the grid)
EDGE_PCT = 5.0  # within this many % of its highest level (charging) or lowest level (discharging) a unit is "near its edge": it does not lead in that direction (the day rotation stays as it is)
EDGE_HYST = 2.0  # it is near its edge again only when it moved this many % further away (many batteries report the charge level in whole percent: no flipping)
# (stap 2) The trigger is the METER, not the type of battery: no watt limits, no rated power. While Pro regulates zero on the meter and the grid stays outside the band on the
# wrong side (feed-in while charging, import while discharging) and a working unit gives less than it is asked, what it gives is its limit for now; the other unit joins until the meter is back in the band.
METER_BAND_W = 50.0  # the band of zero on the meter (the engine passes the band of the measurement, nomstat.BAND_NARROW_W); also the least shortfall that counts (meter noise)
SHORT_S = 10.0  # the meter and the shortfall must hold this long without a break
SHORT_RUN_S = 20.0  # the unit must have worked this long in the direction (starting up is no shortage)
RELEASE_SOC = 2.0  # the limit is dropped when the charge level moved this many % away from where it was measured (charging: lower, discharging: higher)
RELEASE_REST_S = 900.0  # ... or when the unit did not work in that direction for this long
# (keuze A) A limit is only measured after the learned reaction time of that battery (what it gives is compared with the LOWEST ask of that time: a slow battery that still follows
# is no shortage), and it lapses after a few minutes. Then Pro tries again, one battery at a time per direction, the one farthest from its edge first.
CAP_LIFE_S = 240.0  # a measured limit lasts this long
RETRY_EXTRA_S = 30.0  # the next battery may try again this long (plus the reaction time) after the one before it
RATIO_LO = 0.8  # what a unit normally gives of what is asked is counted at least at this (a learned ratio that is too low does not hide a shortage)


class Edges:
    """Per unit and direction: is it near its edge (``near``), and what can it take now (``cap``, in ASKED watts; None = its rated power). Kept by the engine, in memory only.

    ``update(now, rows, meter)``: ``meter`` = (grid W + import, the target of zero on the meter W, band W) while Pro regulates zero on the meter, else None (then nothing is measured).
    ``rows`` per unit: key, soc, lo (lowest level %), hi (highest level for charging %), asked_w (+ charge, - discharge: what was asked the step before; 0 = nothing),
    measured_w (+ charging), run_s (seconds it has been working in the direction it was asked; None = not working), ratio (what it normally gives of what is asked in that direction; None = unknown),
    steering (only while Pro steers is asked against measured compared), react_s (the reaction time of this battery, s; None or absent = at once)."""

    def __init__(self) -> None:
        self.edge: dict[tuple[str, bool], bool] = {}
        self._since: dict[tuple[str, bool], float] = {}
        self._top: dict[tuple[str, bool], float] = {}  # the most it gave since the shortage began
        self._asks: dict[str, deque[tuple[float, float]]] = {}  # per unit (when, asked W with its sign), as far back as its reaction time
        self._was: dict[tuple[str, bool], tuple[float, float]] = {}  # (when it lapsed, W): the last limit, until the unit gives more than that again, or ``MIN_SWITCH_S`` later
        self._retry: dict[bool, float] = {True: -1e18, False: -1e18}  # until when a battery is trying again, per direction
        self.caps: dict[tuple[str, bool], dict[str, float]] = {}  # (key, charge) -> {"w": asked W it can take, "soc": where measured, "t": last time it worked in this direction, "t0": when it was measured}

    def _lapse(self, now: float, rows: list[dict[str, Any]]) -> None:
        """A limit that is older than ``CAP_LIFE_S`` lapses: one battery at a time per direction, the one farthest from its edge first, so the others keep carrying the demand while it tries again."""
        for c in (True, False):
            if now < self._retry[c]:
                continue
            old = []
            for r in rows:
                cap = self.caps.get((str(r["key"]), c))
                if cap is not None and r.get("soc") is not None and now - cap.setdefault("t0", now) >= CAP_LIFE_S:
                    old.append((-((float(r.get("hi", 100.0)) - float(r["soc"])) if c else (float(r["soc"]) - float(r.get("lo", 0.0)))), str(r["key"]), float(r.get("react_s") or 0.0)))
            if old:
                _, key, react = min(old)
                self._was[(key, c)] = (now, self.caps.pop((key, c))["w"])
                self._since.pop((key, c), None)
                self._retry[c] = now + react + RETRY_EXTRA_S

    def _lowest_ask(self, now: float, key: str, asked: float, react: float) -> float | None:
        """The lowest ask (W, without its sign) of the last ``react`` seconds in this direction; None when it was not asked in this direction all that time."""
        d = self._asks.setdefault(key, deque())
        if d and (d[-1][1] > 0) != (asked > 0):
            d.clear()
        d.append((now, asked))
        while len(d) > 1 and d[1][0] <= now - react:  # the ask before the last one that is old enough still counted at the start of the window
            d.popleft()
        return min(abs(a) for _, a in d) if d[0][0] <= now - react else None

    def update(self, now: float, rows: list[dict[str, Any]], meter: tuple[float, float, float] | None = None) -> None:
        band = float(meter[2]) if meter is not None else METER_BAND_W
        off = None if meter is None else (float(meter[0]) - float(meter[1]))  # + import beyond the target, - feed-in beyond it
        self._lapse(now, rows)
        self._was = {k: v for k, v in self._was.items() if now - v[0] < MIN_SWITCH_S}
        for r in rows:
            key, soc = str(r["key"]), r.get("soc")
            if soc is None:
                self._asks.pop(key, None)
                for c in (True, False):
                    self._since.pop((key, c), None)
                continue
            soc, lo, hi = float(soc), float(r.get("lo", 0.0)), float(r.get("hi", 100.0))
            for c in (True, False):
                k = (key, c)
                dist = (hi - soc) if c else (soc - lo)
                was = self.edge.get(k, False)
                self.edge[k] = dist <= EDGE_PCT + (EDGE_HYST if was else 0.0)
                cap = self.caps.get(k)
                if cap is not None and ((c and soc < cap["soc"] - RELEASE_SOC) or (not c and soc > cap["soc"] + RELEASE_SOC) or now - cap["t"] > RELEASE_REST_S):
                    self.caps.pop(k, None)
            asked, meas, run = float(r.get("asked_w") or 0.0), r.get("measured_w"), r.get("run_s")
            c = asked > 0
            k = (key, c)
            if asked == 0 or meas is None or run is None:
                self._since.pop((key, True), None)
                self._since.pop((key, False), None)
                self._asks.pop(key, None)
                continue
            react = float(r.get("react_s") or 0.0)
            low = self._lowest_ask(now, key, asked, react)
            if k in self.caps:
                self.caps[k]["t"] = now
            self._since.pop((key, not c), None)
            ratio = min(max(float(r.get("ratio") or 1.0), RATIO_LO), 1.0)
            want, got = (abs(asked) if low is None else low) * ratio, (float(meas) if c else -float(meas))
            if k in self._was and got / ratio > self._was[k][1] + band:
                self._was.pop(k)  # it gives more than its last limit: that limit is gone
            meter_off = off is not None and ((c and off < -band) or (not c and off > band))  # the grid outside the band on the side this unit should close
            if not r.get("steering", True) or low is None or run < SHORT_RUN_S + react or not meter_off or want - got <= band:
                self._since.pop(k, None)
                if k in self.caps and got / ratio > self.caps[k]["w"] + band:
                    self.caps[k]["w"] = got / ratio  # it takes more again than its limit: the limit goes up with it
                continue
            t0 = self._since.setdefault(k, now)
            self._top[k] = got if t0 == now else max(self._top.get(k, got), got)
            if now - t0 >= SHORT_S:
                self.caps[k] = {"w": max(self._top[k], 0.0) / ratio, "soc": soc, "t": now, "t0": self.caps.get(k, {}).get("t0", now)}

    def near(self, key: str, charge: bool) -> bool:
        return self.edge.get((key, charge), False)

    def was(self, key: str, charge: bool) -> float | None:
        """The last measured limit (asked W) that lapsed and is not proven gone yet; None = nothing in doubt."""
        v = self._was.get((key, charge))
        return None if v is None else v[1]

    def cap(self, key: str, charge: bool) -> float | None:
        c = self.caps.get((key, charge))
        return None if c is None else c["w"]


@dataclass
class UnitWear:
    key: str
    cycles: float  # equivalent cycles over the window
    hoog_min: float  # minutes at or above HIGH_PCT over the window
    laag_min: float  # minutes at or below LOW_PCT over the window
    soc: float | None
    power_class: float  # discharge power limit (W): units with equal power rotate with each other only
    soc_max: float = 100.0


# ---- efficiency round trip from the unit's own counters
EFF_WINDOW_DAYS = 90
EFF_MIN_DAYS = 1  # the measurement counts from the first valid day on; the window rolls over the last 90 days
EFF_MIN_KWH = 0.0  # no minimum of kWh discharged any more
EFF_LO, EFF_HI = 0.60, 0.95  # limits of the automatic value
EFF_MIN_DAY_KWH = 2.0  # a day with less throughput says nothing
# The own measurement is the unit's battery power (the DC side), the counters count the AC side: counter out / own out is about the discharge efficiency (0.62 to 0.88) and counter in / own in about 1 / the
# charge efficiency (1.05 to 1.4). The bands only have to catch a counter that stood still or jumped that day; a narrow band around 1 would throw away exactly the days with low power and bias the value upward.
EFF_AGREE_IN = (0.95, 1.7)  # counter in / own measurement in
EFF_AGREE_OUT = (0.55, 1.05)  # counter out / own measurement out
COUNTER_FIELDS = ("ci0", "ci1", "co0", "co1", "s0", "s1")  # first and last reading of the day: counter in, counter out (kWh), state of charge (%)


class WearBook:
    """Per day, per unit: energy in and out (kWh) and minutes high and low; and the first and last reading of the unit's counters and charge level of the day (for the efficiency). Kept in Pro's own storage."""

    def __init__(self) -> None:
        self.days: dict[str, dict[str, dict[str, float]]] = {}
        self.last_ts: float | None = None
        self.tuner: dict[str, Any] = {}  # the state of the self-learning regulation (nomleer.Tuner.to_dict), kept in the same store
        self.nom: dict[str, dict[str, Any]] = {}  # how tight Nul op de Meter held the grid, per hour (nomstat.py); kept in the same store
        self.fijn: dict[str, Any] = {}  # (25-11-2026) the regulation on the meter only: profile, reaction times, fine tuning (nomregeling.NomRegeling.to_dict), kept in the same store

    def sample(self, now: float, day: str, units: list[tuple]) -> None:
        """``units``: (key, state of charge %, power W with + charging, - discharging) and optionally (.., counter in kWh, counter out kWh)."""
        dt = 0.0 if self.last_ts is None else now - self.last_ts
        self.last_ts = now
        d = self.days.setdefault(day, {})
        for u in units:  # the counters and the charge level are noted at every call (also the first one), also without a time step
            key, soc = u[0], u[1]
            c_in, c_out = (u[3], u[4]) if len(u) >= 5 else (None, None)
            if c_in is None or c_out is None or soc is None:
                continue
            row = d.setdefault(key, {"in": 0.0, "out": 0.0, "hoog": 0.0, "laag": 0.0})
            if "ci0" not in row:
                row.update({"ci0": float(c_in), "co0": float(c_out), "s0": float(soc)})
            row.update({"ci1": float(c_in), "co1": float(c_out), "s1": float(soc)})
        if dt <= 0 or dt > MAX_GAP_S:
            return
        for u in units:
            key, soc, p = u[0], u[1], u[2]
            row = d.setdefault(key, {"in": 0.0, "out": 0.0, "hoog": 0.0, "laag": 0.0})
            if p is not None:
                if p > 0:
                    row["in"] += p * dt / 3.6e6
                elif p < 0:
                    row["out"] += -p * dt / 3.6e6
            if soc is not None:
                if soc >= HIGH_PCT:
                    row["hoog"] += dt / 60
                if soc <= LOW_PCT:
                    row["laag"] += dt / 60
        for old in sorted(self.days)[:-KEEP_DAYS]:
            del self.days[old]

    def efficiency(self, key: str, today: str, capacity_kwh: float, eta0: float) -> dict[str, Any]:
        """The round-trip efficiency of one unit from its counters over the last 90 complete days: energy out / (energy in - the extra energy stored at the end of the day, valued at the
        charging efficiency ``eta0`` ** 0.5 of the value in use). A day counts only when the counters and the own power measurement agree within the bands above (a counter that stood still or jumped does not count). ``waarde`` (%) is None as long as there is no valid day;
        limited to 60..95 % (``begrensd``)."""
        t = date.fromisoformat(today)
        first = (t - timedelta(days=EFF_WINDOW_DAYS)).isoformat()
        eta_c = max(min(eta0, 1.0), 0.05) ** 0.5
        n, e_in, e_out = 0, 0.0, 0.0
        for day in sorted(self.days):
            if not (first <= day < today):
                continue
            r = self.days[day].get(key)
            if not r or not all(f in r for f in COUNTER_FIELDS):
                continue
            din, dout = r["ci1"] - r["ci0"], r["co1"] - r["co0"]
            if din < EFF_MIN_DAY_KWH or dout < 0 or r["in"] <= 0.5 or r["out"] <= 0.5:
                continue
            if not (EFF_AGREE_IN[0] <= din / r["in"] <= EFF_AGREE_IN[1] and EFF_AGREE_OUT[0] <= dout / r["out"] <= EFF_AGREE_OUT[1]):
                continue
            stored = (r["s1"] - r["s0"]) / 100 * capacity_kwh
            adj = din - stored / eta_c
            if adj <= 0:
                continue
            n, e_in, e_out = n + 1, e_in + adj, e_out + dout
        out: dict[str, Any] = {"dagen": n, "kwh": round(e_out, 1), "nodig_dagen": EFF_MIN_DAYS, "nodig_kwh": EFF_MIN_KWH, "waarde": None, "begrensd": False}
        if n >= EFF_MIN_DAYS and e_out >= EFF_MIN_KWH and e_in > 0:
            v = e_out / e_in
            c = min(max(v, EFF_LO), EFF_HI)
            out.update({"waarde": round(c * 100, 1), "begrensd": abs(c - v) > 1e-9})
        return out

    def totals(self, key: str, today: str, window: int = WINDOW_DAYS) -> dict[str, float]:
        t = date.fromisoformat(today)
        first = (t - timedelta(days=window - 1)).isoformat()
        out = {"in": 0.0, "out": 0.0, "hoog": 0.0, "laag": 0.0}
        for day, units in self.days.items():
            if first <= day <= today and key in units:
                for k in out:
                    out[k] += float(units[key].get(k, 0.0))
        return out

    def to_dict(self) -> dict[str, Any]:
        return {"days": self.days, "nom": self.nom, "tuner": self.tuner, "fijn": self.fijn}

    @classmethod
    def from_dict(cls, d: dict[str, Any] | None) -> "WearBook":
        b = cls()
        for day, units in ((d or {}).get("days") or {}).items():
            if isinstance(units, dict):
                b.days[str(day)] = {str(k): {**{f: float(v.get(f, 0.0) or 0.0) for f in ("in", "out", "hoog", "laag")}, **{f: float(v[f]) for f in COUNTER_FIELDS if isinstance(v.get(f), (int, float))}}
                                    for k, v in units.items() if isinstance(v, dict)}
        if isinstance((d or {}).get("tuner"), dict):
            b.tuner = dict(d["tuner"])
        if isinstance((d or {}).get("fijn"), dict):
            b.fijn = dict(d["fijn"])
        for key, h in ((d or {}).get("nom") or {}).items():
            if isinstance(h, dict) and isinstance(h.get("pieken"), dict):
                b.nom[str(key)] = {"s": float(h.get("s") or 0), "s50": float(h.get("s50") or 0), "s100": float(h.get("s100") or 0), "sb": float(h.get("sb") or 0), "ev_s": float(h.get("ev_s") or 0), "sw": int(h.get("sw") or 0), "pieken": {str(c): int(n) for c, n in h["pieken"].items() if isinstance(n, (int, float))}}
        return b


def share_weights(units: list[UnitWear]) -> dict[str, float]:
    """Share weight per unit for discharging when units of EQUAL power work together at a high demand: the less used one takes a bit more (balance by cycles); a unit below LOW_PCT
    takes less while a unit with equal power can take over. A unit alone in its power class keeps 1.0. Which units work at all is decided by ``Stager``; there is no 75 / 25 on top."""
    out = {u.key: 1.0 for u in units}
    groups: dict[int, list[UnitWear]] = {}
    for u in units:
        groups.setdefault(round(u.power_class / EQUAL_W), []).append(u)
    for g in groups.values():
        if len(g) < 2:
            continue
        cs = [u.cycles for u in g]
        mean = sum(cs) / len(cs)
        spread = max(cs) - min(cs) >= MIN_CYCLE_DIFF
        for u in g:
            w = 1.0
            if spread:
                w = min(max(1 + (mean - u.cycles) / max(mean, 0.5), W_MIN), W_MAX)
            if u.soc is not None and u.soc < LOW_PCT and any(o is not u and o.soc is not None and o.soc >= LOW_PCT for o in g):
                w *= LOW_FACTOR
            out[u.key] = round(w, 3)
    return out


LEAD_MIN_DIFF = 20.0  # cycles of difference between the totals before the one with the fewest leads more often (below it: the plain rotation, a dead zone against flipping)
LEAD_QUANT = 5.0  # the totals are rounded to this many cycles before they decide, so the order of the leaders does not change with every tenth of a cycle
LEAD_W_MIN, LEAD_W_MAX = 0.5, 1.5
_PHI = 0.6180339887498949  # golden ratio: a fixed sequence that spreads the leads evenly over the days or weeks without any state


def lead_shares(units: list[UnitWear], totals: dict[str, float] | None) -> dict[str, float] | None:
    """The share of the leads per unit from the total cycles since purchase (via the EMS), or None for the plain rotation: no totals for every unit, units of different power (the order of leaders
    only differs between units in EQUAL circumstances), a single unit, or a difference below ``LEAD_MIN_DIFF``. The unit with the fewest cycles gets the biggest share (like ``share_weights``)."""
    if not totals or len(units) < 2 or any(totals.get(u.key) is None for u in units):
        return None
    if len({round(u.power_class / EQUAL_W) for u in units}) > 1:
        return None
    c = {u.key: round(float(totals[u.key]) / LEAD_QUANT) * LEAD_QUANT for u in units}
    if max(c.values()) - min(c.values()) < LEAD_MIN_DIFF:
        return None
    mean = sum(c.values()) / len(c)
    w = {k: min(max(1 + (mean - v) / max(mean, 50.0), LEAD_W_MIN), LEAD_W_MAX) for k, v in c.items()}
    tot = sum(w.values())
    return {k: v / tot for k, v in w.items()}


def power_groups(units: list[UnitWear]) -> list[list[UnitWear]]:
    """The units in groups of equal discharge power (less than ``EQUAL_W`` apart), the lowest power first."""
    out: list[list[UnitWear]] = []
    for u in sorted(units, key=lambda x: (x.power_class, x.key)):
        if out and u.power_class - out[-1][-1].power_class < EQUAL_W:
            out[-1].append(u)
        else:
            out.append([u])
    return out


def leaders(units: list[UnitWear], lead: int | None, totals: dict[str, float] | None = None) -> list[str]:
    """The key of the unit that leads: the one at the place ``lead`` (by key) among all units, whatever their power; none without rotation or without units.
    With the total cycles of every unit (``totals``, via the EMS) and units in equal circumstances (``lead_shares``) the unit with the fewest cycles leads more often: the block number picks a place in the
    shares by a fixed sequence (a pure function of the block number and the rounded totals), so the changes stay at the day or week boundary and a restart picks the same unit."""
    if lead is None or not units:
        return []
    ordered = sorted(units, key=lambda u: u.key)
    sh = lead_shares(ordered, totals)
    if sh is None:
        return [ordered[lead % len(units)].key]
    x, acc = ((lead + 1) * _PHI) % 1.0, 0.0
    for u in ordered:
        acc += sh[u.key]
        if x < acc:
            return [u.key]
    return [ordered[-1].key]


def soc_order(socs: dict[str, float | None], charge: bool, working: Any = ()) -> list[str]:
    """The units by charge level (%): discharging the fullest first, charging the emptiest first. A unit that already works in this direction counts ``SOC_VOORRANG`` further along, so units close together do not
    take turns every half hour. Unknown levels last; the same level goes by key."""
    def plek(k: str) -> tuple:
        soc, werkt = socs[k], k in working
        if soc is None:
            return (1, 0.0, werkt, k)
        punten = (-float(soc) if charge else float(soc)) + (SOC_VOORRANG if werkt else 0.0)
        return (0, -round(punten, 3), werkt, k)
    return sorted(socs, key=plek)


def next_change(now: float, tz: str, rotation: Any, units: list[UnitWear], totals: dict[str, float] | None, horizon: int = 60) -> float | None:
    """When the leader really changes next (a timestamp), looking at most ``horizon`` days or weeks ahead; None when the same unit keeps leading. Only for the display: the weighted order can let one unit
    lead two blocks in a row, then the end of the block is no change."""
    if not units:
        return None
    ld = lead(now, tz, rotation, len(units))
    cur = leaders(units, ld.blok, totals)
    t = ld.volgende
    for _ in range(horizon):
        nxt = lead(t + 1.0, tz, rotation, len(units))
        if leaders(units, nxt.blok, totals) != cur:
            return t
        t = nxt.volgende
    return None


def hold_levels(units: list[UnitWear], need_full: bool | None) -> dict[str, float]:
    """Charge level (%) at which a unit stops charging, for the units that were at the high level much longer than the others. Only when the plan
    says the charge is not needed (``need_full`` False); unknown (None) or needed (True) gives nothing."""
    if need_full is not False or len(units) < 2:
        return {}
    out: dict[str, float] = {}
    for u in units:
        others = [o.hoog_min for o in units if o is not u]
        if u.hoog_min - sum(others) / len(others) > HOLD_EXTRA_MIN:
            out[u.key] = min(HOLD_PCT, u.soc_max)
    return out
