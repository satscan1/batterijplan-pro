"""How tight Nul op de Meter holds the grid (no Home Assistant imports).

While Pro steers with the regulator, every control step notes the grid power: per hour how long it was inside +-50 W and +-100 W, and how many PEAKS above 300 W there were, each with its cause:

* ``zonsprong``            the solar power changed by 300 W or more in the 20 s before the peak started
* ``auto``                 the charger of the car changed by 300 W or more in those 20 s (the car started or stopped)
* ``wacht_batterij``       the battery was still following a set-point that was changed less than 10 s ago (it is on its way)
* ``haalt_setpoint_niet``  the set-point was older than 10 s and the battery still differed from it by more than 150 W
* ``overig``               none of these

A peak is one continuous stretch above 300 W; it is counted once, at its start. Only the arithmetic here; the engine hands in the numbers. The hours are kept in Pro's own wear store.

Import that is on purpose (``bewust``) is NOT a fault of Nul op de Meter: in a quarter with "hold" or "solar only" (the battery may not discharge), while the battery is at its lowest level, or while the car charges, the grid takes what the house needs. That time is counted apart (``sb``): it is in none of the percentages and in no peak, and is shown as its own figure.
"""
from __future__ import annotations

from collections import deque
from datetime import datetime
from typing import Any

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import tijd
except ImportError:  # pragma: no cover
    import tijd  # type: ignore[no-redef]

PEAK_W = 300.0
BAND_NARROW_W = 50.0
BAND_WIDE_W = 100.0
JUMP_W = 300.0  # a change of the solar or the charger power that explains a peak
LOOK_S = 20.0
MAX_GAP_S = 15.0  # a longer gap between two steps is not counted
KEEP_HOURS = 72  # whole hours are kept this long; older hours are summed into one entry per day (light storage), kept for KEEP_DAYS
KEEP_DAYS = 35
CAUSES = ("zonsprong", "auto", "wacht_batterij", "haalt_setpoint_niet", "overig")
SWING_W = 100.0  # a swing: the set-point goes this far one way and then this far back
FOLLOW_W = 150.0  # the battery differs from the set-point by more than this
SETTLE_S = 10.0  # a set-point younger than this is still being followed


class NomStats:
    def __init__(self, hours: dict[str, dict[str, Any]] | None = None) -> None:
        self.hours: dict[str, dict[str, Any]] = hours if hours is not None else {}
        self.last_t: float | None = None
        self.in_peak = False
        self._hist: deque[tuple[float, float, float]] = deque()  # (time, solar W, charger W)
        self._sw_ext: float | None = None  # swings of the set-point: the last extreme and the direction (+1 up, -1 down, 0 not yet)
        self._sw_dir = 0

    def _ago(self, now: float, idx: int, current: float) -> float | None:
        for t, *vals in self._hist:
            if now - t <= LOOK_S:
                return vals[idx]
        return None

    def sample(self, now: float, tz: str, grid_w: float | None, sol_w: float | None, ev_w: float | None, setpoint_w: float | None, bat_w: float | None, setpoint_age_s: float | None, bewust: bool = False, ev_active: bool = False) -> None:
        """One control step while Pro regulates. ``setpoint_age_s``: how long ago the set-point last changed by more than 25 W."""
        sol, ev = float(sol_w or 0.0), float(ev_w or 0.0)
        old_sol, old_ev = self._ago(now, 0, sol), self._ago(now, 1, ev)
        self._hist.append((now, sol, ev))
        while self._hist and now - self._hist[0][0] > LOOK_S * 2:
            self._hist.popleft()
        prev, self.last_t = self.last_t, now
        if grid_w is None or prev is None or now - prev <= 0 or now - prev > MAX_GAP_S:
            self.in_peak = False if grid_w is None else self.in_peak
            return
        dt = now - prev
        key = datetime.fromtimestamp(now, tijd.zone(tz)).strftime("%Y-%m-%dT%H")
        h = self.hours.setdefault(key, {"s": 0.0, "s50": 0.0, "s100": 0.0, "pieken": {}})
        a = abs(grid_w)
        if ev_active:
            h["ev_s"] = h.get("ev_s", 0.0) + dt  # the car charged: Pro does not learn from such an hour
        if setpoint_w is not None:
            self._swing(h, float(setpoint_w))
        if bewust and grid_w > 0:  # import on purpose (hold, solar only, battery at its lowest level, the car): counted apart, not as a fault
            h["sb"] = h.get("sb", 0.0) + dt
            self.in_peak = False
            return
        h["s"] += dt
        if a <= BAND_NARROW_W:
            h["s50"] += dt
        if a <= BAND_WIDE_W:
            h["s100"] += dt
        if a > PEAK_W:
            if not self.in_peak:
                self.in_peak = True
                c = self.cause(sol, old_sol, ev, old_ev, setpoint_w, bat_w, setpoint_age_s)
                h["pieken"][c] = h["pieken"].get(c, 0) + 1
        else:
            self.in_peak = False
        self.compact()

    def _swing(self, h: dict[str, Any], sp: float) -> None:
        """Swings: the set-point goes at least SWING_W one way and then at least SWING_W back (a regulation that hunts). One count per reversal."""
        if self._sw_ext is None:
            self._sw_ext = sp
            return
        ext, d = self._sw_ext, self._sw_dir
        if d == 0:
            if sp - ext >= SWING_W:
                self._sw_dir, self._sw_ext = 1, sp
            elif ext - sp >= SWING_W:
                self._sw_dir, self._sw_ext = -1, sp
        elif d == 1:
            if sp > ext:
                self._sw_ext = sp
            elif ext - sp >= SWING_W:
                h["sw"] = h.get("sw", 0) + 1
                self._sw_dir, self._sw_ext = -1, sp
        else:
            if sp < ext:
                self._sw_ext = sp
            elif sp - ext >= SWING_W:
                h["sw"] = h.get("sw", 0) + 1
                self._sw_dir, self._sw_ext = 1, sp

    def compact(self) -> None:
        """Hours older than ``KEEP_HOURS`` are summed into one entry per day (key ``YYYY-MM-DD``); days older than ``KEEP_DAYS`` go. A few dozen small entries, not one per second or per hour for ever."""
        hourly = sorted(k for k in self.hours if len(k) == 13)
        for old in hourly[:-KEEP_HOURS]:
            h = self.hours.pop(old)
            d = self.hours.setdefault(old[:10], {"s": 0.0, "s50": 0.0, "s100": 0.0, "pieken": {}})
            for f in ("s", "s50", "s100"):
                d[f] += h[f]
            d["sb"] = d.get("sb", 0.0) + h.get("sb", 0.0)
            d["ev_s"] = d.get("ev_s", 0.0) + h.get("ev_s", 0.0)
            d["sw"] = d.get("sw", 0) + h.get("sw", 0)
            for c, n in h["pieken"].items():
                d["pieken"][c] = d["pieken"].get(c, 0) + n
        for old in sorted(k for k in self.hours if len(k) == 10)[:-KEEP_DAYS]:
            del self.hours[old]

    def days(self, limit: int = 14) -> list[dict[str, Any]]:
        """Per day, newest first (the pattern of the report): seconds measured, % inside +-50 W and +-100 W, the peaks above 300 W, their causes and the main cause. A day with under 10 minutes measured
        stays in the list with ``None`` for these figures: only the share of import on purpose is known then."""
        acc: dict[str, dict[str, Any]] = {}
        for key, h in self.hours.items():
            d = acc.setdefault(key[:10], {"s": 0.0, "s50": 0.0, "s100": 0.0, "sb": 0.0, "pieken": {}})
            for f in ("s", "s50", "s100"):
                d[f] += h[f]
            d["sb"] += h.get("sb", 0.0)
            for c, n in h["pieken"].items():
                d["pieken"][c] = d["pieken"].get(c, 0) + n
        out = []
        for day in sorted(acc, reverse=True):
            d = acc[day]
            if d["s"] + d["sb"] <= 0:
                continue
            gemeten = d["s"] >= 600  # the time on purpose is not part of d["s"]
            main = max(CAUSES, key=lambda c: d["pieken"].get(c, 0)) if gemeten and d["pieken"] else None
            out.append({"dag": day, "s": round(d["s"]), "p50": round(100 * d["s50"] / d["s"], 1) if gemeten else None, "p100": round(100 * d["s100"] / d["s"], 1) if gemeten else None,
                        "pieken": sum(d["pieken"].values()) if gemeten else None, "bewust": round(100 * d["sb"] / (d["s"] + d["sb"]), 1), "hoofdoorzaak": main,
                        "oorzaken": {c: d["pieken"][c] for c in CAUSES if d["pieken"].get(c)} if gemeten else {}})
            if len(out) >= limit:
                break
        return out

    @staticmethod
    def cause(sol: float, old_sol: float | None, ev: float, old_ev: float | None, setpoint_w: float | None, bat_w: float | None, age_s: float | None) -> str:
        if old_ev is not None and abs(ev - old_ev) >= JUMP_W:
            return "auto"
        if old_sol is not None and abs(sol - old_sol) >= JUMP_W:
            return "zonsprong"
        if setpoint_w is not None and bat_w is not None and abs(setpoint_w - bat_w) > FOLLOW_W:
            return "wacht_batterij" if age_s is not None and age_s < SETTLE_S else "haalt_setpoint_niet"
        return "overig"

    def rows(self, limit: int = 48) -> list[dict[str, Any]]:
        """Newest hour first: seconds measured, % of the time inside +-50 W and +-100 W, the number of peaks and their causes. Hours with under a minute of data are left out."""
        out = []
        for key in sorted((k for k in self.hours if len(k) == 13), reverse=True):
            h = self.hours[key]
            if h["s"] < 60:
                continue
            out.append({"uur": key, "s": round(h["s"]), "p50": round(100 * h["s50"] / h["s"], 1), "p100": round(100 * h["s100"] / h["s"], 1),
                        "pieken": sum(h["pieken"].values()), "bewust": round(100 * h.get("sb", 0.0) / (h["s"] + h.get("sb", 0.0)), 1), "oorzaken": {c: h["pieken"][c] for c in CAUSES if h["pieken"].get(c)}})
            if len(out) >= limit:
                break
        return out
