"""Live window of Batterijplan Pro (no Home Assistant imports): the numbers behind the Live button, calculated here so the card only draws.

* ``History``: the last minutes of the grid, the solar, the house, the battery and Pro's wish, one point per 10 seconds, in memory only
  (nothing is written to the recorder or to storage; after a restart the line starts again).
* ``flows``: who feeds whom (solar, grid and battery to house, battery, grid and EV) from the measured powers.
* ``remaining``: how long the battery lasts at the present power, or how long until it is full.
* ``scale``: a sensible meter range for the grid, derived from what the grid really did.
* ``day``: the day overview (kWh per quarter, totals, self-sufficiency) from the quarters Pro has settled today.
* ``standby`` / ``combine``: what a resting battery draws, and the figures of all batteries together (one meter for all).
* ``house_periods``: the house use in four blocks of the day (night, morning, day, evening) per day, with a trend per block.

Only arithmetic on numbers it is given: it controls nothing.
"""
from __future__ import annotations

from collections.abc import Callable

from collections import deque
from datetime import date, datetime, timedelta
from typing import Any

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import tijd
except ImportError:  # pragma: no cover
    import tijd  # type: ignore[no-redef]

HIST_S = 1800  # seconds of history kept (30 minutes; was 10)
BUCKET_S = 10  # one point per 10 seconds: the mean over those 10 seconds (23-11-2026; was: the latest values)
GAP_S = 60  # a pause in the values longer than this is not filled in (restart, sources away)
MEAN_S = 60  # the time remaining uses the mean power of the last minute, so it does not jump with every peak
IDLE_W = 50.0  # below this a battery counts as resting
MAX_MIN = 99 * 60 + 59  # a time longer than this is shown as "more than 99 hours"
SCALE_STEPS = (3000, 6000, 9000, 12000, 18000, 24000)  # meter ranges of the grid in W
OVERSHOOT_W = 100.0  # a grid-to-battery flow up to this, while solar feeds the house, is the regulator overshooting: Pro counts it as house use: at that size it is no real charging from the grid
TREND_PCT = 10.0  # a block that differs less than this from the earlier blocks counts as equal (trend)
PERIODS = (("nacht", 0, 6), ("ochtend", 6, 12), ("dag", 12, 18), ("avond", 18, 24))  # the four blocks of the day: id, from hour, to hour


def _num(v: Any) -> float | None:
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


class History:
    """Ring of points ``[ts, net, sol, use, bat, doel, [unit power, ...], geen_doel, regel, [unit stand, ...]]`` (W; net + = import, bat + = charging, doel = what Pro wants the battery to do).
    ``regel``: the parts of the regulator of Nul op de Meter and the ask they make: [sprong, fijn, langzaam, totaal] (W, + charge, - discharge; sprong + fijn + langzaam = totaal
    exactly, see nom.NomRegulator.parts), None while it does not regulate. ``[unit stand, ...]``: per unit, in the order of the units, ``laden`` | ``ontladen`` | ``rust`` (waits, or not needed now) | ``stop`` (full, empty, offline, not steered) | None (unknown).
    ``geen_doel`` (1 / 0): Nul op de Meter is not the aim at this moment: import on purpose (hold / plan H, solar only, battery at its lowest level, the car charges). The
    Live chart hatches those moments grey and leaves them out of its line; it is the same rule as ``nomstat`` (only import counts as on purpose: feeding in is always a fault of Nul op de Meter).
    Every number of a point is the MEAN over its own 10 seconds, weighted by time (was: the latest values won): a value counts from the moment it came in until the
    next one. ``ts`` is the moment of the last value in the point. The state (the stand per unit, regulating or not, on purpose or not) is the one of the end of the point. A pause in the values longer
    than ``GAP_S`` is not filled in. The sum of the three parts of ``regel`` stays exactly its ask.
    Two more values: ``[10]`` what the batteries delivered together in the terms of the ask (the measured power on the battery side divided by the learned ratio of
    the regulator, so the inverter loss of about 15 % on discharge is not shown as a gap; None = not known) and ``[11]`` per unit what Pro asked of it (W, + charge, - discharge).
    ``[12]`` what Pro does as a whole (``modus``: laden_net, nom, ontladen, laden_zon, vasthouden, rust; None = not known), and the stand per unit ``[9]`` now follows
    the measured power of the unit in the point (see ``stand_gemeten``).
    ``[13]`` the batteries together at the grid side of their inverters (+ charging): what the chart draws; ``[4]`` stays the battery side."""

    _NUM = (("net", 1), ("sol", 2), ("use", 3), ("bat", 4), ("doel", 5), ("bato", 10), ("batn", 13))

    def __init__(self) -> None:
        self.pts: deque[list[Any]] = deque()
        self.doel: float | None = None  # last wish of Pro (signed W: + charge, - discharge); a new point inherits it until the control step sets it again
        self.bewust = False  # the last control step said: the grid is not the aim now (the import counts as on purpose); a new point inherits it
        self.regel: list[float] | None = None  # the parts of the regulator of the last control step; a new point inherits them
        self.standen: list[str | None] = []  # the stand per unit of the last control step; a new point inherits it
        self.gevraagd: list[float | None] = []  # per unit what Pro asked in the last control step; a new point inherits it
        self.modus: str | None = None  # (24-11-2026) what Pro does as a whole (see ``modus``); a new point inherits it
        self._held: dict[str, Any] = {"net": None, "sol": None, "use": None, "bat": None, "bato": None, "batn": None, "units": []}  # the values that hold now (until the next ones come in)
        self._t: float | None = None  # when the held values came in
        self._acc: dict[Any, list[float]] = {}  # the point now: per value [sum of value x seconds, seconds]

    def _take(self, seconds: float) -> None:
        """Count the held values for ``seconds`` in the point now."""
        if seconds <= 0:
            return
        vals: list[tuple[Any, Any]] = [(k, self._held[k]) for k, _ in self._NUM if k != "doel"] + [("doel", self.doel)]
        vals += [(("u", i), u) for i, u in enumerate(self._held["units"])]
        vals += [(("r", i), v) for i, v in enumerate(self.regel or [])]
        vals += [(("a", i), v) for i, v in enumerate(self.gevraagd)]
        for key, v in vals:
            if v is None:
                continue
            a = self._acc.setdefault(key, [0.0, 0.0])
            a[0] += float(v) * seconds
            a[1] += seconds

    def _mean(self, key: Any, held: Any) -> float | None:
        a = self._acc.get(key)
        return a[0] / a[1] if a and a[1] > 0 else (None if held is None else float(held))

    def _row(self) -> None:
        """Write the point now from its means (a value without time yet: the held one)."""
        if not self.pts:
            return
        p = self.pts[-1]
        rnd = lambda v: None if v is None else round(v)  # noqa: E731
        p.extend([None] * (14 - len(p)))  # an older row without the values added later
        for k, i in self._NUM:
            p[i] = rnd(self._mean(k, self.doel if k == "doel" else self._held[k]))
        p[6] = [rnd(self._mean(("u", i), u)) for i, u in enumerate(self._held["units"])]
        p[11] = [rnd(self._mean(("a", i), a)) for i, a in enumerate(self.gevraagd)]
        if self.regel is None:
            p[8] = None  # it does not regulate now: the line breaks here
        else:
            sp, lz, tot = (round(self._mean(("r", i), self.regel[i]) or 0.0) for i in (0, 2, 3))
            p[8] = [sp, tot - sp - lz, lz, tot]
        p[7] = self._geen_doel(p[1])
        # the stand per unit follows what the battery REALLY did in this point (its measured mean power), not the command: a small ask the battery does not follow
        # (it stays at rest) is "rust", never "laden". The command only tells "stop" (full, empty, offline, not steered) from "rust" when the battery does not work.
        n = max(len(p[6]), len(self.standen))
        p[9] = [stand_gemeten(p[6][i] if i < len(p[6]) else None, self.standen[i] if i < len(self.standen) else None) for i in range(n)]
        p[12] = self.modus

    def add(self, now: float, net: float | None, sol: float | None, use: float | None, bat: float | None, units: list[float | None], bat_opdr: float | None = None, bat_net: float | None = None) -> None:
        new = not self.pts or int(self.pts[-1][0] // BUCKET_S) != int(now // BUCKET_S)
        if self._t is not None and 0 < now - self._t <= GAP_S:
            start = int(now // BUCKET_S) * BUCKET_S
            if new:
                self._take(min(now, int(self._t // BUCKET_S) * BUCKET_S + BUCKET_S) - self._t)  # the end of the point before
                self._row()
                self._acc = {}
                self._take(now - max(start, self._t))  # the start of this point held the values before
            else:
                self._take(now - self._t)
        elif new:
            self._row()
            self._acc = {}
        self._held = {"net": net, "sol": sol, "use": use, "bat": bat, "bato": bat_opdr, "batn": bat if bat_net is None else bat_net, "units": list(units)}
        self._t = now
        if new:
            self.pts.append([round(now, 1), None, None, None, None, None, [], 0, None, [], None, [], None, None])
        else:
            self.pts[-1][0] = round(now, 1)
        self._row()
        while self.pts and self.pts[0][0] < now - HIST_S:
            self.pts.popleft()

    def _geen_doel(self, net: float | None) -> int:
        return 1 if self.bewust and net is not None and net > 0 else 0

    def set_doel(self, doel: float | None, bewust: bool = False) -> None:
        self.doel = None if doel is None else round(doel)
        self.bewust = bool(bewust)
        self._row()

    def set_regel(self, parts: dict[str, float] | None, standen: list[str | None] | None, totaal: float | None = None) -> None:
        """The parts of the regulator (None: it does not regulate now) and the stand per unit, from the control step; the newest point gets them too.
        With ``totaal`` (the ask to the batteries, + charge, - discharge) the point is [sprong, fijn, langzaam, totaal] and the three parts add up EXACTLY to it: what the
        limits after the regulator took off (surplus, charge level, export limit) counts in the fine part, so the chart shows how the three together make the ask."""
        if parts is None:
            self.regel = None
        else:
            sp, lz = round(float(parts.get("sprong", 0.0))), round(float(parts.get("langzaam", 0.0)))
            tot = round(float(totaal)) if totaal is not None else sp + round(float(parts.get("fijn", 0.0))) + lz
            self.regel = [sp, tot - sp - lz, lz, tot]
        self.standen = list(standen or [])
        self._row()

    def set_modus(self, modus: str | None) -> None:
        """(24-11-2026) What Pro does as a whole in this control step (``modus``); the newest point gets it too."""
        self.modus = modus
        self._row()

    def set_gevraagd(self, asked: list[float | None] | None) -> None:
        """Per unit what Pro asked in this control step (W, + charge, - discharge); the newest point gets it too."""
        self.gevraagd = list(asked or [])
        self._row()

    def voorvullen(self, punten: list[list[Any]], now: float) -> int:
        """Put points from the history of Home Assistant in front of the points that are there: only the time before the first own point, and not older than the history kept.
        Returns how many were added."""
        eerste = self.pts[0][0] if self.pts else now + 1
        nieuw = [list(p) for p in punten if now - HIST_S <= p[0] < eerste - BUCKET_S / 2]
        for p in reversed(nieuw):
            self.pts.appendleft(p)
        return len(nieuw)

    def rows(self) -> list[list[Any]]:
        return [list(p) for p in self.pts]

    def mean(self, now: float, pick: Any, window: float = MEAN_S) -> float | None:
        vals = [v for p in self.pts if p[0] >= now - window for v in [pick(p)] if v is not None]
        return sum(vals) / len(vals) if vals else None


RUST_WHY = ("rust", "bewaard", "")  # a unit that is stopped for one of these reasons only rests (it could work); any other reason (vol, leeg, offline, niet_gestuurd, ...) is a stop


MODI = ("laden_net", "nom", "ontladen", "laden_zon", "vasthouden", "rust")  # what Pro does as a whole, for the strip under the Live chart
# (Meters) the scenario in plain words: also terugleveren, batterijen leeg / vol and auto laadt; vasthouden only when Pro really keeps the charge on purpose
SCENARIOS = ("nom", "laden_net", "terugleveren", "vasthouden", "leeg", "vol", "auto_laadt", "ontladen", "laden_zon", "rust")


def modus(intent: Any) -> str | None:
    """The scenario of Pro as a whole, from its intent (executor.Intent), in this order: ``auto_laadt`` (the car charges and the batteries are held for it), ``laden_net`` (charging from the
    grid), ``leeg`` (empty and not charging: the reason soc_onder, in every mode), ``terugleveren`` (feeding in), ``vol`` (at the highest level: soc_boven), ``vasthouden`` (only a deliberate hold:
    the plan says H, the reason stand_by), ``nom`` (Nul op de Meter: the regulator runs), ``ontladen`` / ``laden_zon`` (by the plan without the regulator), else ``rust`` (stop, power cut,
    a pause for another reason, nothing to do)."""
    if intent is None:
        return None
    m = getattr(intent, "mode", None)
    why = set(getattr(intent, "reasons", None) or ())
    if "auto_laadt" in why or "auto_huis" in why:
        return "auto_laadt"
    if m == "laden_net" and "soc_onder" not in why:
        return "laden_net"
    if "soc_onder" in why:  # (26-11-2026) also a hold, a sale or Nul op de Meter at the lowest level: there is nothing to discharge
        return "leeg"
    if m == "verkopen":
        return "terugleveren"
    if "soc_boven" in why:
        return "vol"
    if m == "stand_by":
        return "vasthouden" if "stand_by" in why and not ({"geen_netmeting", "voorrang_geen"} & why) else "rust"
    if m in ("zelfverbruik", "laden_zon"):
        if getattr(intent, "nom", None) is not None:
            return "nom"
        return "ontladen" if m == "zelfverbruik" else "laden_zon"
    return "rust"


def stand_gemeten(power_w: float | None, cmd_stand: str | None) -> str | None:
    """(24-11-2026) The stand of one unit from its measured power (+ charging): ``laden`` / ``ontladen`` from IDLE_W, else ``stop`` when the command says so, else ``rust``. None: nothing known."""
    if power_w is not None and power_w >= IDLE_W:
        return "laden"
    if power_w is not None and power_w <= -IDLE_W:
        return "ontladen"
    if cmd_stand == "stop":
        return "stop"
    return None if power_w is None and cmd_stand is None else "rust"


def stand(cmd: Any) -> str | None:
    """The stand of one unit for the Live chart, from its command (executor.UnitCmd): laden, ontladen, rust (waits with its relay on, or is not needed now) or stop."""
    if cmd is None:
        return None
    if getattr(cmd, "idle", False):
        return "rust"
    if cmd.action == "charge":
        return "laden"
    if cmd.action == "discharge":
        return "ontladen"
    return "rust" if (cmd.why or "") in RUST_WHY else "stop"


def flows(net: float | None, sol: float | None, bat: float | None, use: float | None, ev: float = 0.0, grid_charge: bool = False) -> dict[str, int] | None:
    """Watts between the nodes. ``net`` + import / - export, ``bat`` + charging / - discharging, ``use`` the house WITHOUT the car, ``ev`` the car (the charger).

    Sources: solar, grid import, battery discharge. Sinks: house, car, battery charge, grid export. The car takes from solar first, then from the grid, and from the battery last (Pro does not
    discharge into the car, so ``bat_auto`` is 0 unless the others cannot give it); the grid feeds the house first, then solar covers the rest, then the battery;
    the battery charges from solar first, then from the grid (so net→battery only when the grid delivers more than the house uses).
    The measurements close by construction (use = net + solar - bat - ev, see ``Engine.sample``), so every watt has a place: solar + grid import + battery discharge = house + car + battery charge +
    grid export, in whole watts (the house is what is left after the car and the battery, so the rounding closes too). None while a measurement is missing.

    The small rest of grid to battery that remains while solar feeds the house (the regulator overshooting, for instance 64 W) is counted as house use:
    that part of the solar goes to the battery and the grid feeds the house for the same amount. The totals per node do not change. This is not done when
    Pro really charges from the grid (``grid_charge``), and not when there is no solar to take its place."""
    if net is None or bat is None or use is None:
        return None
    s = float(round(max(sol or 0.0, 0.0)))  # whole watts from here on, so the sums close exactly
    g, e = float(round(max(net, 0.0))), float(round(max(-net, 0.0)))
    ch, di = float(round(max(bat, 0.0))), float(round(max(-bat, 0.0)))
    car = float(round(max(ev or 0.0, 0.0)))
    house_w = float(round(max(use, 0.0)))
    bal = s + g + di - ch - e - car  # what is left for the house when everything is counted
    if abs(bal - house_w) <= 3.0:
        house_w = max(bal, 0.0)  # a rounding difference of a few watts goes to the house: the five sums close exactly
    left = {"s": s, "g": g, "d": di}

    def take(sink: float, order: str) -> dict[str, float]:
        got: dict[str, float] = {}
        for src in order:
            x = min(sink, left[src])
            if x > 0:
                got[src] = x
                left[src] -= x
                sink -= x
        return got

    auto = take(car, "sgd")
    house = take(house_w, "gsd")  # grid feeds the house first, then solar, then battery
    batt = take(ch, "sg")
    outp = take(e, "sd")
    f = {"zon_huis": house.get("s", 0.0), "zon_bat": batt.get("s", 0.0), "zon_net": outp.get("s", 0.0), "net_huis": house.get("g", 0.0),
         "net_bat": batt.get("g", 0.0), "bat_huis": house.get("d", 0.0), "bat_net": outp.get("d", 0.0),
         "zon_auto": auto.get("s", 0.0), "net_auto": auto.get("g", 0.0), "bat_auto": auto.get("d", 0.0)}
    x = f["net_bat"]
    if not grid_charge and 0 < x <= OVERSHOOT_W and f["zon_huis"] >= x:
        f["zon_bat"] += x
        f["zon_huis"] -= x
        f["net_huis"] += x
        f["net_bat"] = 0.0
    return {k: int(round(v)) for k, v in f.items()}


NET_GRENZEN = {True: (0.75, 1.00), False: (1.00, 1.30)}  # battery side / grid side while charging (True) and discharging: outside this it is not the loss of an inverter


def net_bruikbaar(laden: bool, verhouding: float | None) -> bool:
    lo, hi = NET_GRENZEN[laden]
    return verhouding is not None and lo <= verhouding <= hi


def netkant(power_w: float | None, ac_w: float | None, geleerd: Callable[[], float | None]) -> float | None:
    """The power of one battery at the GRID side of its inverter (+ charging), for the house use and the flows: without it the loss of the inverter counts as house use.
    ``power_w`` is measured at the battery side. First the own AC measurement of the device (``ac_w``: only its size, the sign is the battery's), then ``power_w`` through the learned ratio battery side /
    grid side (``geleerd``), and otherwise ``power_w`` itself. A ratio outside ``NET_GRENZEN`` is not used. A resting battery (below ``IDLE_W``) stays as it is."""
    if power_w is None or abs(power_w) < IDLE_W:
        return power_w
    laden = power_w > 0
    if ac_w and net_bruikbaar(laden, abs(power_w) / abs(ac_w)):
        return abs(ac_w) if laden else -abs(ac_w)
    r = geleerd()
    return power_w / r if net_bruikbaar(laden, r) else power_w


def remaining(power_w: float | None, now_kwh: float | None, total_kwh: float) -> dict[str, Any] | None:
    """How long the battery lasts at this power (discharging), or how long until it is full (charging); resting below 50 W. None while unknown."""
    if power_w is None or now_kwh is None:
        return None
    if power_w <= -IDLE_W:
        return {"soort": "ontladen", "min": min(int(now_kwh * 1000 / -power_w * 60), MAX_MIN), "kwh": round(now_kwh, 2)}
    if power_w >= IDLE_W:
        return {"soort": "laden", "min": min(int(max(total_kwh - now_kwh, 0.0) * 1000 / power_w * 60), MAX_MIN), "kwh": round(now_kwh, 2), "tot_vol": round(max(total_kwh - now_kwh, 0.0), 2)}
    return {"soort": "rust", "min": None, "kwh": round(now_kwh, 2)}


def scale(values: list[float | None]) -> int:
    """Smallest meter range (W) that holds all the given powers."""
    top = max([abs(v) for v in values if v is not None] + [0.0])
    for s in SCALE_STEPS:
        if top <= s:
            return s
    return int(-(-top // 6000) * 6000)


BAR_START_W = 1500  # the bars "Batterijen samen" and "Net" start every night at -1.500 / +1.500 W
BAR_STEP_W = 500  # and grow along, in steps of 500 W, as soon as the power of that day goes beyond them (e.g. the car charging at 11.000 W)


class DayPeak:
    """The range of the bars of "Vermogen nu": per side (e.g. grid import and grid export) the highest power seen today, rounded up to 500 W, at least 1.500 W.
    A new day (local midnight) starts again at 1.500 W. No fixed maximum: it works for any number of batteries and any connection. Kept in memory only
    (after a restart the bars start again at 1.500 W and grow at once with what is measured)."""

    def __init__(self) -> None:
        self.day: str | None = None
        self.top: dict[str, float] = {}

    def update(self, day: str, values: dict[str, float | None]) -> dict[str, int]:
        if day != self.day:
            self.day, self.top = day, {}
        out = {}
        for k, v in values.items():
            top = max(self.top.get(k, 0.0), abs(float(v)) if v is not None else 0.0)
            self.top[k] = top
            out[k] = max(BAR_START_W, int(-(-top // BAR_STEP_W) * BAR_STEP_W))
        return out


def standby(power_w: float | None) -> int | None:
    """What a resting battery draws (W, always positive): its measured power while it is below the idle limit. None while it works, is unknown, or reads exactly 0 W
    (a power sensor that reads 0 at rest does not measure the standby use, so no "0 W" is shown). Pro has no separate measurement of this."""
    if power_w is None or power_w == 0 or abs(power_w) >= IDLE_W:
        return None
    return int(round(abs(power_w)))


def combine(units: list[dict[str, Any]]) -> dict[str, Any] | None:
    """The figures of all batteries together (one meter): power, range, charge, usable kWh, wish and standby. None without batteries."""
    if not units:
        return None
    pw = [u["vermogen_w"] for u in units if u.get("vermogen_w") is not None]
    nu = [u["nu_kwh"] for u in units if u.get("nu_kwh") is not None]
    tot = sum(float(u.get("bruikbaar_kwh") or 0.0) for u in units)
    doel = [(-1 if u.get("actie") == "discharge" else 1 if u.get("actie") == "charge" else 0) * float(u.get("doel_w") or 0.0) for u in units if u.get("actie")]
    sb = [u["standby_w"] for u in units if u.get("standby_w") is not None]
    d = round(sum(doel)) if doel else None
    return {"vermogen_w": round(sum(pw)) if pw else None, "max_laden_w": round(sum(float(u.get("max_laden_w") or 0.0) for u in units)),
            "max_ontladen_w": round(sum(float(u.get("max_ontladen_w") or 0.0) for u in units)), "bruikbaar_kwh": round(tot, 2),
            "nu_kwh": round(sum(nu), 2) if nu and len(nu) == len(units) else None, "soc": round(100 * sum(nu) / tot) if nu and len(nu) == len(units) and tot > 0 else None,
            "doel_w": None if d is None else abs(d), "actie": None if d is None else ("charge" if d >= IDLE_W else "discharge" if d <= -IDLE_W else "stop"),
            "standby_w": sum(sb) if sb else None, "aantal": len(units)}


def house_periods(days: dict[str, list[dict[str, Any]]], today: str, now: float, tz: str, n_days: int = 7) -> dict[str, Any]:
    """The house use (kWh, without the EV charger) per block of the day, for today and the days before, newest first.

    ``days``: settled quarters per local date (rows with ``t`` and ``use`` in kWh). A block is ``klaar`` when all its 24 quarters are settled,
    ``loopt`` while it is still going on, ``deels`` when quarters are missing (for instance after a restart) and empty when it has not started or has no data.
    The trend per block compares the newest ``klaar`` value with the mean of the other ``klaar`` values: ``op``, ``neer`` or ``gelijk`` (within TREND_PCT %);
    None when there is nothing to compare with. A running or partial block never counts for the trend, so an unfinished evening does not look like a drop."""
    zone = tijd.zone(tz)
    t0 = date.fromisoformat(today)
    dates = [(t0 - timedelta(days=i)).isoformat() for i in range(n_days)]
    now_local = datetime.fromtimestamp(now, zone)
    rows = []
    for pid, h0, h1 in PERIODS:
        cells = []
        for d in dates:
            qs = [r for r in days.get(d, []) if h0 <= datetime.fromtimestamp(int(r["t"]), zone).hour < h1]
            started = d < today or (d == today and now_local.hour >= h0)
            running = d == today and h0 <= now_local.hour < h1
            if not qs or not started:
                cells.append({"kwh": None, "status": "loopt" if running else None})
                continue
            kwh = round(sum(float(r.get("use") or 0.0) for r in qs), 2)
            cells.append({"kwh": kwh, "status": "loopt" if running else "klaar" if len(qs) >= (h1 - h0) * 4 else "deels"})
        done = [c["kwh"] for c in cells if c["status"] == "klaar"]
        trend = None
        if len(done) >= 2:
            mean = sum(done[1:]) / len(done[1:])
            pct = 0.0 if mean <= 0 else 100 * (done[0] - mean) / mean
            trend = {"richting": "op" if pct > TREND_PCT else "neer" if pct < -TREND_PCT else "gelijk", "pct": round(pct)}
        rows.append({"id": pid, "van": h0, "tot": h1, "cellen": cells, "trend": trend})
    return {"dagen": dates, "perioden": rows, "n_klaar": max((sum(1 for c in r["cellen"] if c["status"] == "klaar") for r in rows), default=0)}


def day(rows: list[dict[str, Any]], units: dict[str, dict[str, float]]) -> dict[str, Any]:
    """The day overview from the settled quarters of today (``rows``: shadow rows with t, use, sol, net, bat in kWh) and the energy per unit of today.

    Per quarter ``[t, use, sol, import, export, charge, discharge]`` in kWh. Self-sufficiency = the part of the house use that did not come from the grid."""
    qs: list[list[float]] = []
    tot = {"zon": 0.0, "huis": 0.0, "net_in": 0.0, "net_uit": 0.0, "bat_in": 0.0, "bat_uit": 0.0}
    grid_house = 0.0
    for r in sorted(rows, key=lambda x: x["t"]):
        use, sol, net, bat = (float(r.get(k) or 0.0) for k in ("use", "sol", "net", "bat"))
        imp, exp, ch, di = max(net, 0.0), max(-net, 0.0), max(bat, 0.0), max(-bat, 0.0)
        qs.append([int(r["t"]), round(use, 3), round(sol, 3), round(imp, 3), round(exp, 3), round(ch, 3), round(di, 3)])
        for k, v in (("zon", sol), ("huis", use), ("net_in", imp), ("net_uit", exp), ("bat_in", ch), ("bat_uit", di)):
            tot[k] += v
        grid_house += min(imp, use)
    zelf = None if tot["huis"] < 0.1 else round(max(0.0, min(100.0, 100 * (1 - grid_house / tot["huis"]))), 1)
    return {"kwartieren": qs, "totaal": {k: round(v, 2) for k, v in tot.items()}, "zelfvoorziening_pct": zelf,
            "eenheden": {k: {"in": round(float(v.get("in", 0.0)), 2), "uit": round(float(v.get("out", 0.0)), 2)} for k, v in units.items()}}
