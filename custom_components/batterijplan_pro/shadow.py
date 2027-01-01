"""Shadow comparison of Batterijplan Pro: what Pro WOULD have done against what really happened (no Home Assistant imports).

Per quarter:
1. FREEZE. At the start of the quarter the first point of the plan that was made just before it is copied and kept.
   A plan that is recalculated later never changes what Pro "said" for a quarter that has begun.
2. SETTLE. When the quarter has ended, the measured values are known: house use, solar, grid exchange and the real
   change of the battery's stored energy. Two costs are then compared, both at the prices of that quarter:
   * real cost : the measured grid exchange, import at the buy price, export at the sell price;
   * Pro cost  : the measured grid flow with the real battery taken out and Pro's frozen decision put in, on a SEPARATE
                 simulated battery (same limits: level, power, losses). Everything else stays as measured, so an EV
                 charger or an inexact use figure cancels out. The simulated battery keeps its own level from day to day
                 (like NOM below): it starts at the real stored energy once, at the first quarter that is stored, and is
                 not set back every day, so what Pro stores on one day is used (and counted) once, on the day it is used.
   The difference real - Pro in EUR is positive when Pro would have been cheaper. The plan's forecast is NOT compared
   with measurements; only decisions are, applied to the same measured reality.
3. REFERENCES. Next to Pro, two references are calculated over the same measured quarters: "without battery" (the grid flow with the real battery taken out)
   and Nul op de Meter (NOM): an imaginary battery of its own, as large as the real one (same usable capacity, powers, lowest and highest level and the same
   losses), at the same prices and contract as Pro. It only stores the solar surplus and only covers the house use (never the charger of the car), never charges from
   or feeds to the grid on purpose, and knows nothing of what Pro does. It keeps its own level from day to day (it starts at the real level once, at the first
   quarter that is stored) and is never set back to the real level, so Pro's own grid charging is not given to it. When reality departs from what this
   reference assumes (the car charges, a gap in the measurements) the quarter is marked, so the reference does not drift away unnoticed. The advantage of Pro is the cost of the ordinary zero on the meter minus the Pro cost (and, below it, without battery minus Pro); what really
   happened (the measured grid cost) is shown next to it as information.
4. STORE. One row per quarter in a per-day dictionary (the own storage of Pro, never the recorder).

Nothing here controls anything: it only does arithmetic on numbers it is given.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

try:  # package import (Home Assistant) or flat import (offline tests)
    from .planner import BatterySpec, apply_decision, classify, grid_cost
except ImportError:  # pragma: no cover
    from planner import BatterySpec, apply_decision, classify, grid_cost  # type: ignore[no-redef]

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import tijd
except ImportError:  # pragma: no cover
    import tijd  # type: ignore[no-redef]

KEEP_DAYS = 35
LEDGER_DAYS = 1830  # the ledger of the benefit per day is kept for 5 years (the rows per quarter only for 35 days)
TOL = 0.05  # kWh: below this a quarter's battery movement counts as 'hold' / solar charging in the action letters
QSEC = 900  # seconds in a quarter
EV_TOL = 0.1  # kWh in a quarter: from this on the car counts as charging in that quarter (a mark on the row)
REF_VERSIE = 3  # 3 = Pro's simulated battery also keeps its own level from day to day (2 = only Nul op de Meter did; 1 = both were set back to the real level every day)
MAX_NOTES_DAYS = 35


def reference_row(need: float, buy: float, sell: float, level: float, spec: BatterySpec, ev: float = 0.0, sol: tuple[float, float] | None = None) -> dict[str, Any]:
    """The two references of one quarter: ``cz`` = cost without battery (``need`` = the grid flow without any battery, kWh, + import), and Nul op de Meter on an
    imaginary battery of its own at ``level``: ``cg`` cost, ``ga`` action letter, ``gl`` level at the end of the quarter, ``gs`` level at the start.
    ``ev`` = kWh the charger of the car took in the quarter: that is not house use, so NOM does not discharge for it (the car is paid from the grid)."""
    ev = max(ev, 0.0)
    if need < 0:
        dk = -need * spec.eta_charge  # the solar surplus that would go to the grid is stored
    elif need > 0:
        dk = -max(need - ev, 0.0) / spec.eta_discharge  # only the house use is covered, not the car
    else:
        dk = 0.0
    lvl, ac_in, ac_out = apply_decision(level, dk, spec)
    net = need + ac_in - ac_out
    return {"cz": round(grid_cost(need, buy, sell, sol), 5), "cg": round(grid_cost(net, buy, sell, sol), 5), "ga": classify(need, ac_in, ac_out, net, TOL), "gl": round(lvl, 3), "gs": round(level, 3)}


class ShadowBook:
    """Frozen decision, simulated Pro battery and the per-day rows."""

    def __init__(self) -> None:
        self.frozen: dict[str, Any] | None = None
        self.sim_level: float | None = None  # absolute stored kWh of the simulated Pro battery
        self.sim_day: str = ""
        self.ref_level: float | None = None  # absolute stored kWh of the simulated ordinary battery (the reference)
        self.ref_day: str = ""
        self.days: dict[str, list[dict[str, Any]]] = {}
        self.ledger: dict[str, list[float]] = {}  # day -> [benefit versus ordinary, benefit versus no battery, compared quarters]; long-term, small
        # The stored energy that Pro holds more (or less) than the ordinary battery at the end of a day, valued: day -> [value EUR of the change, kWh change, EUR per kWh, compared quarters, kWh difference at the start of the day]. It is a column of its own:
        # the ledger above stays what the grid cost difference is. Both batteries keep their own level from day to day, so what is stored on one day is valued as a gain on that day and as a loss on the day it is used: it is counted once.
        self.stock: dict[str, list[float]] = {}
        self.ref_versie: int = REF_VERSIE  # a stored book from before this way of calculating is calculated again once (replay)
        self.last_t: int | None = None  # start of the last quarter that was settled (to see a gap in the measurements)
        self.gaps: dict[str, list[list[int]]] = {}  # day -> [[first quarter without a comparison, number of quarters]]: where the reference could not follow the measurements
        self._price_keep: dict[str, float] | None = None  # only during a replay: the price each day was valued at
        self.bereik: list[Any] = []  # [lowest kWh, highest kWh, keys of the paused batteries] the two levels belong to
        self.sprong: dict[str, list[list[float]]] = {}  # day -> [[time, kWh]]: how much a pause or a return moved the difference between the two levels, so that it is no gain or loss
        self.stock_price: float | None = None  # EUR per stored kWh: the lowest purchase price of the plan (set by the engine from the plan; None = the lowest price of the day itself)

    # ---- 1. freeze
    def freeze(self, point: dict[str, Any] | None, quarter_start: int) -> bool:
        """Keep a copy of the plan's first point when it is the quarter that starts now. True when something was frozen."""
        if point is not None and int(point.get("t", -1)) == int(quarter_start):
            self.frozen = dict(point)
            return True
        self.frozen = None
        return False

    def volg_bereik(self, spec: BatterySpec, pauze: "list[str]", now: float, tz: str) -> None:
        """A battery is paused or back: both levels go to the same share of the new range. The energy that leaves with a battery is not lost and not won, so the
        difference between the two levels may jump without counting (see ``_book_stock``). Any other change of the size is left as it was."""
        oud = self.bereik
        self.bereik = [spec.low, spec.high, sorted(pauze)]
        if not oud or oud[2] == self.bereik[2] or oud[1] <= oud[0]:
            return
        naar = lambda v: None if v is None else spec.low + min(max((v - oud[0]) / (oud[1] - oud[0]), 0.0), 1.0) * (spec.high - spec.low)  # noqa: E731
        voor = None if self.sim_level is None or self.ref_level is None else self.sim_level - self.ref_level
        self.sim_level, self.ref_level = naar(self.sim_level), naar(self.ref_level)
        if voor is not None:
            day = datetime.fromtimestamp(now, tijd.zone(tz)).date().isoformat()
            self.sprong.setdefault(day, []).append([float(now), self.sim_level - self.ref_level - voor])
            for d in sorted(self.sprong)[:-KEEP_DAYS]:
                del self.sprong[d]

    # ---- 2. settle
    def settle(self, q: dict[str, Any], spec: BatterySpec, tz: str, real_level_start: float | None) -> dict[str, Any] | None:
        """Row for a finished quarter. ``q``: t, buy, sell, use, solar, net, bat (kWh of the quarter: house use, solar,
        grid exchange + = import, real change of stored energy + = charge). None when the quarter cannot be compared."""
        t = int(q["t"])
        day = datetime.fromtimestamp(t, tijd.zone(tz)).date().isoformat()
        if self.sim_level is None and real_level_start is not None:  # once: the first quarter that is stored; after that Pro's battery keeps its own level (never set back to the real one)
            self.sim_level = min(max(real_level_start, spec.low), spec.high)
        elif self.sim_level is not None:
            self.sim_level = min(max(self.sim_level, spec.low), spec.high)  # the battery of the house may have changed in size
        if self.sim_level is not None:
            self.sim_day = day
        # Counterfactual on the MEASURED grid flow: take the real battery out, put Pro's battery in, leave everything else as
        # measured (EV charger, sensor coverage, rounding in the use figure all cancel out of the comparison).
        # NOM keeps its own level from day to day: it starts at the real level once (the first quarter ever) and is never set back
        if self.ref_level is None and real_level_start is not None:
            self.ref_level = min(max(real_level_start, spec.low), spec.high)
        elif self.ref_level is not None:
            self.ref_level = min(max(self.ref_level, spec.low), spec.high)  # the battery of the house may have changed in size
        self.ref_day = day
        if self.last_t is not None and t - self.last_t > QSEC:
            self._gap(day, self.last_t + QSEC, (t - self.last_t) // QSEC - 1)
        self.last_t = t
        bat = q["bat"]
        real_in = max(bat, 0.0) / spec.eta_charge  # grid-side energy the real battery took
        real_out = max(-bat, 0.0) * spec.eta_discharge  # grid-side energy the real battery gave
        need = q["net"] - real_in + real_out  # grid flow without any battery
        ss = q.get("sell_sol")  # the price of the solar surplus when the bonus does not count for battery power (contract model): then the solar surplus earns that, battery power the lower price
        sol = None if ss is None or ss == q["sell"] else (float(ss), max(-need, 0.0))
        cr = grid_cost(q["net"], q["buy"], q["sell"], sol)
        ra = classify(need, real_in, real_out, q["net"], TOL)
        ev = max(float(q.get("ev") or 0.0), 0.0)
        marks = (["auto"] if ev >= EV_TOL else []) + (["bat_onbekend"] if real_level_start is None else [])
        row: dict[str, Any] = {"t": t, "buy": round(q["buy"], 5), "sell": round(q["sell"], 5), "use": round(q["use"], 4), "ev": round(ev, 4), "af": marks,
                               "sol": round(q["solar"], 4), "net": round(q["net"], 4), "bat": round(bat, 4), "ra": ra,
                               "cr": round(cr, 5), "dk": None, "pa": None, "pn": None, "pl": None, "cp": None,
                               "rl": None if real_level_start is None else round(real_level_start, 3),  # rl = real stored kWh at the start
                               "ps": None if self.sim_level is None else round(self.sim_level, 3)}  # ps = stored kWh of Pro's simulated battery at the start (it keeps its own level from day to day)
        if self.ref_level is not None:  # the references over the same quarter, whether or not Pro had a frozen decision
            row.update(reference_row(need, q["buy"], q["sell"], self.ref_level, spec, ev, sol))
            self.ref_level = row["gl"]
        else:
            row.update({"cz": round(grid_cost(need, q["buy"], q["sell"], sol), 5), "cg": None, "ga": None, "gl": None})
        fz = self.frozen
        if fz is not None and int(fz["t"]) == t and fz.get("level") is not None:  # (13-12-2026) what the followed plan expected the real battery to hold at the END of this quarter: the dashed line of the past in the chart
            row["vw"] = round(float(fz["level"]), 3)
        if fz is not None and int(fz["t"]) == t and fz.get("action"):  # what the plan said when this quarter began, next to what was really done (``ra``)
            row["ap"] = str(fz["action"])
        if fz is not None and int(fz["t"]) == t and self.sim_level is not None:
            lvl, ac_in, ac_out = apply_decision(self.sim_level, float(fz["dk"]), spec)
            pn = need + ac_in - ac_out
            row.update({"dk": round(float(fz["dk"]), 4), "pa": classify(need, ac_in, ac_out, pn, TOL), "pn": round(pn, 4),
                        "pl": round(lvl, 3), "cp": round(grid_cost(pn, q["buy"], q["sell"], sol), 5)})
            self.sim_level = lvl
        self.frozen = None
        self.days.setdefault(day, []).append(row)
        self._prune()
        self._book(day)
        return row

    def _book(self, day: str) -> None:
        """Write the benefit of one day to the ledger (from the rows of that day); the ledger outlives the rows."""
        if day in self.days:
            s = self.day_summary(day)
            self.ledger[day] = [s["voordeel"], s["voordeel_zonder"], s["vergeleken"]]
            self._book_stock(day)
        for d in sorted(self.ledger)[:-LEDGER_DAYS]:
            del self.ledger[d]
        for d in sorted(self.stock)[:-LEDGER_DAYS]:
            del self.stock[d]

    def _book_stock(self, day: str) -> None:
        """The value of the change, over the day, of the stored energy that Pro holds more (or less) than Nul on the Meter. Pro's battery is the real one at the
        start of the day (the simulation is set to it), NOM has its own level; at the end both are known. The difference at the start of the day is already in the
        days before, so only the change counts: over all days this adds up to the value of the difference that exists now. A booked day keeps its price when no
        new price is known (a stored book that is read again does not change the days that are already valued)."""
        rows = sorted((r for r in self.days.get(day, []) if r.get("pl") is not None and r.get("gl") is not None), key=lambda r: r["t"])
        if not rows:
            return
        last, first = rows[-1], rows[0]
        price = self.stock_price
        if self._price_keep is not None and day in self._price_keep:
            price = self._price_keep[day]  # replay: the price of that day
        elif price is None:
            if day in self.stock and int(self.stock[day][3]) == len(rows):
                price = self.stock[day][2]  # nothing new for this day: the price it was valued at stays
            else:
                price = max(min(float(r["buy"]) for r in self.days[day]), 0.0)
        ps, gs = first.get("ps"), first.get("gs")
        if not isinstance(ps, (int, float)):
            ps = first.get("rl")  # a row from before Pro's battery kept its own level: that level was the real one (the replay writes "ps" for every stored row)
        start = float(ps) - float(gs) if isinstance(ps, (int, float)) and isinstance(gs, (int, float)) else 0.0
        start += sum(d for t, d in self.sprong.get(day, []) if first["t"] + QSEC <= t)  # a jump of a pause or a return during the day is not a change Pro made
        end = float(last["pl"]) - float(last["gl"])
        self.stock[day] = [round((end - start) * price, 4), round(end - start, 3), round(price, 4), float(len(rows)), round(start, 3)]

    def total_since(self, since: str) -> dict[str, Any]:
        """The benefit from day ``since`` (ISO date) on, from the ledger: days, compared quarters, benefit versus ordinary and versus no battery, first day with data."""
        ds = sorted(d for d in self.ledger if d >= since and self.ledger[d][2])
        return {"dagen": len(ds), "vergeleken": int(sum(self.ledger[d][2] for d in ds)), "voordeel": round(sum(self.ledger[d][0] for d in ds), 4),
                "voordeel_zonder": round(sum(self.ledger[d][1] for d in ds), 4), "eerste": ds[0] if ds else None}

    def _prune(self) -> None:
        for d in sorted(self.days)[:-KEEP_DAYS]:
            del self.days[d]

    # ---- views
    def day_summary(self, day: str) -> dict[str, Any]:
        rows = self.days.get(day, [])
        comp = [r for r in rows if r["cp"] is not None and r.get("cg") is not None]
        zonder = round(sum(r["cz"] for r in comp), 4)
        gewoon = round(sum(r["cg"] for r in comp), 4)
        pro = round(sum(r["cp"] for r in comp), 4)
        echt = round(sum(r["cr"] for r in comp), 4)
        return {"dag": day, "kwartieren": len(rows), "vergeleken": len(comp), "zonder": zonder, "gewoon": gewoon, "pro": pro, "echt": echt,
                "voordeel": round(gewoon - pro, 4), "voordeel_zonder": round(zonder - pro, 4)}

    def summaries(self) -> list[dict[str, Any]]:
        """Newest day first."""
        return [self.day_summary(d) for d in sorted(self.days, reverse=True)]

    def total(self) -> dict[str, Any]:
        s = self.summaries()
        out = {"dagen": len(s), "vergeleken": sum(x["vergeleken"] for x in s)}
        for k in ("zonder", "gewoon", "pro", "echt", "voordeel", "voordeel_zonder"):
            out[k] = round(sum(x[k] for x in s), 4)
        return out

    def periods(self, today: str) -> dict[str, list[list[Any]]]:
        """The benefit per week, month, quarter and year from the long ledger (newest first): [period, days, benefit versus ordinary, benefit versus no battery].
        Only real days are added up; ``today`` (ISO date) only decides which periods are the newest. Weeks run on ISO weeks."""
        from datetime import date as _d
        out: dict[str, list[list[Any]]] = {}
        sizes = {"week": 12, "maand": 12, "kwartaal": 12, "jaar": 5}
        for kind, n in sizes.items():
            groups: dict[str, list[float]] = {}
            for day in sorted(self.ledger):
                v, vz, q = self.ledger[day]
                if not q:
                    continue
                d = _d.fromisoformat(day)
                if kind == "week":
                    y, w, _x = d.isocalendar()
                    key = f"{y}-W{w:02d}"
                elif kind == "maand":
                    key = f"{d.year}-{d.month:02d}"
                elif kind == "kwartaal":
                    key = f"{d.year}-Q{(d.month - 1) // 3 + 1}"
                else:
                    key = str(d.year)
                g = groups.setdefault(key, [0, 0.0, 0.0])
                g[0] += 1
                g[1] += v
                g[2] += vz
            out[kind] = [[k, g[0], round(g[1], 2), round(g[2], 2)] for k, g in sorted(groups.items(), reverse=True)[:n]]
        return out

    def best_day(self) -> list[Any] | None:
        days = [(self.ledger[d][0], d) for d in self.ledger if self.ledger[d][2]]
        return [max(days)[1], round(max(days)[0], 2)] if days else None

    def action_counts(self) -> dict[str, int]:
        """How many compared quarters of the stored days (35) Pro chose each action (L charge, O discharge, V feed in, H hold, Z solar only)."""
        n: dict[str, int] = {}
        for rows in self.days.values():
            for r in rows:
                if r.get("cp") is not None and r.get("pa"):
                    n[r["pa"]] = n.get(r["pa"], 0) + 1
        return n

    def _gap(self, day: str, first: int, n: int) -> None:
        """Remember where quarters were not compared (battery or measurement unknown, restart): NOM could not follow the measurements there, and says so."""
        if n > 0:
            self.gaps.setdefault(day, []).append([int(first), int(n)])
        for d in sorted(self.gaps)[:-MAX_NOTES_DAYS]:
            del self.gaps[d]

    def notes(self, day: str) -> dict[str, Any]:
        """What departed from the assumptions of NOM on a day: quarters with the car charging (NOM does not discharge for it), quarters in which the battery was unknown,
        the quarters that are missing between two compared quarters, and quarters where the use of the car was estimated (rows from before the charger was measured)."""
        rows = self.days.get(day, [])
        cnt = lambda m: sum(1 for r in rows if m in (r.get("af") or []))  # noqa: E731
        g = self.gaps.get(day, [])
        return {"auto": cnt("auto"), "bat_onbekend": cnt("bat_onbekend"), "geschat": cnt("schatting"), "gaten": sum(x[1] for x in g), "gat_start": [x[0] for x in g]}

    def niet_vergeleken(self, day: str, tz: str) -> int:
        """Quarters of this day that are not in the comparison: missing from the book, or booked without a decision of Pro. Each counted once; a gap that began before midnight only counts from midnight."""
        begin = int(datetime.fromisoformat(day).replace(tzinfo=tijd.zone(tz)).timestamp())
        gaten = sum(max(0, n - max(0, (begin - first) // QSEC)) for first, n in self.gaps.get(day, []))
        return gaten + sum(1 for r in self.days.get(day, []) if r.get("cp") is None or r.get("cg") is None)

    def replay(self, spec: BatterySpec, nom: bool = True) -> int:
        """Calculate Nul on the Meter again over ALL stored quarters in one go, from the first stored quarter on, with one imaginary battery that keeps its own level
        (it starts at the real level of that first quarter), and Pro's simulated battery the same way: it starts at the real level of the first quarter and then applies
        the frozen decisions (``dk``) of the rows, keeping its own level from day to day (it is not set back to the real level every day). The ledger and the value of the
        stored energy are written again from it. Runs once per stored book (``ref_versie``); returns the number of quarters done. ``nom=False``: only Pro's battery is
        calculated again (a book that already has NOM at its own level: the rows of NOM stay as they are).
        A row without a measured use of the charger gets an estimate from what is stored (grid flow without battery minus house use and solar): that is marked."""
        done = 0
        level: float | None = None
        sim: float | None = None
        last_t: int | None = None
        if nom:
            self.gaps = {}
        for day in sorted(self.days):
            rows = sorted(self.days[day], key=lambda r: r["t"])
            for r in rows:
                t = int(r["t"])
                bat = float(r["bat"])
                need = float(r["net"]) - max(bat, 0.0) / spec.eta_charge + max(-bat, 0.0) * spec.eta_discharge
                if nom:
                    marks = [m for m in (r.get("af") or []) if m != "schatting"]
                    if r.get("ev") is None or "schatting" in (r.get("af") or []):
                        ev = need - (float(r.get("use") or 0.0) - float(r.get("sol") or 0.0))
                        ev = ev if ev >= EV_TOL else 0.0
                        r["ev"] = round(ev, 4)
                        if ev > 0:
                            marks = [m for m in marks if m != "auto"] + ["auto", "schatting"]
                    else:
                        ev = float(r["ev"])
                        if ev >= EV_TOL and "auto" not in marks:
                            marks.append("auto")
                    r["af"] = marks
                    if level is None:
                        start = r.get("rl")
                        level = min(max(float(start), spec.low), spec.high) if isinstance(start, (int, float)) else spec.low
                    if last_t is not None and t - last_t > QSEC:
                        self._gap(day, last_t + QSEC, (t - last_t) // QSEC - 1)
                    r.update(reference_row(need, float(r["buy"]), float(r["sell"]), level, spec, ev))
                    level = float(r["gl"])
                if sim is None:
                    start = r.get("rl")
                    sim = min(max(float(start), spec.low), spec.high) if isinstance(start, (int, float)) else spec.low
                sim = min(max(sim, spec.low), spec.high)
                r["ps"] = round(sim, 3)
                if r.get("dk") is not None:  # Pro had a frozen decision for this quarter: apply it on Pro's own battery
                    lvl, ac_in, ac_out = apply_decision(sim, float(r["dk"]), spec)
                    pn = need + ac_in - ac_out
                    r.update({"pa": classify(need, ac_in, ac_out, pn, TOL), "pn": round(pn, 4), "pl": round(lvl, 3), "cp": round(grid_cost(pn, float(r["buy"]), float(r["sell"])), 5)})
                    sim = lvl
                last_t = t
                done += 1
        if last_t is not None and sim is not None:
            self.sim_level = sim
            self.sim_day = max(self.days)
        if nom and last_t is not None and level is not None:
            self.ref_level = level
            self.ref_day = max(self.days)
            self.last_t = last_t
        self.ref_versie = REF_VERSIE
        old_price = {d: v[2] for d, v in self.stock.items()}  # a day keeps the price it was valued at (the price of the plan of now is not the price of that day)
        now_price, self.stock_price, self._price_keep = self.stock_price, None, old_price
        try:
            for day in sorted(self.days):  # the days that are still stored get a new ledger line and a new value of the stored energy (a day without rows keeps what it had)
                self._book(day)
        finally:
            self.stock_price, self._price_keep = now_price, None
        return done

    def backfill(self, spec: BatterySpec) -> int:
        """Once per stored book: calculate NOM and Pro's battery again over the stored quarters (see ``replay``); a book that already has NOM at its own level (``ref_versie`` 2)
        only gets Pro's battery calculated again. Returns the number of quarters done."""
        if self.ref_versie >= REF_VERSIE:
            return 0
        return self.replay(spec, nom=self.ref_versie < 2)

    # ---- storage
    def to_dict(self) -> dict[str, Any]:
        return {"sim_level": self.sim_level, "sim_day": self.sim_day, "ref_level": self.ref_level, "ref_day": self.ref_day, "days": self.days, "ledger": self.ledger, "voorraad": self.stock, "ref_versie": self.ref_versie, "last_t": self.last_t, "gaten": self.gaps, "bereik": self.bereik, "sprong": self.sprong}

    @classmethod
    def from_dict(cls, d: dict[str, Any] | None) -> "ShadowBook":
        b = cls()
        d = d or {}
        lv = d.get("sim_level")
        b.sim_level = float(lv) if isinstance(lv, (int, float)) else None
        b.sim_day = str(d.get("sim_day") or "")
        rl = d.get("ref_level")
        b.ref_level = float(rl) if isinstance(rl, (int, float)) else None
        b.ref_day = str(d.get("ref_day") or "")
        b.ref_versie = int(d["ref_versie"]) if isinstance(d.get("ref_versie"), (int, float)) else 1  # a book without the mark is from before NOM kept its own level
        lt = d.get("last_t")
        b.last_t = int(lt) if isinstance(lt, (int, float)) else None
        b.gaps = {str(k): [[int(x[0]), int(x[1])] for x in v if isinstance(x, list) and len(x) == 2] for k, v in (d.get("gaten") or {}).items() if isinstance(v, list)}
        b.days = {str(k): [dict(r) for r in v if isinstance(r, dict) and "t" in r] for k, v in (d.get("days") or {}).items()
                  if isinstance(v, list)}
        b.ledger = {str(k): [float(x) for x in v] for k, v in (d.get("ledger") or {}).items() if isinstance(v, list) and len(v) == 3 and all(isinstance(x, (int, float)) for x in v)}
        b.stock = {str(k): [float(x) for x in v] for k, v in (d.get("voorraad") or {}).items() if isinstance(v, list) and len(v) in (4, 5) and all(isinstance(x, (int, float)) for x in v)}
        b.stock = {k: v + [0.0] * (5 - len(v)) for k, v in b.stock.items()}
        try:
            r = d.get("bereik") or []
            b.bereik = [float(r[0]), float(r[1]), [str(x) for x in r[2]]] if r else []
            b.sprong = {str(k): [[float(t), float(w)] for t, w in v] for k, v in (d.get("sprong") or {}).items()}
        except (TypeError, ValueError, IndexError, AttributeError):
            b.bereik, b.sprong = [], {}
        for day in b.days:  # a stored book without ledger (or with a day that grew since): the days that are still there count
            b._book(day)
        return b
