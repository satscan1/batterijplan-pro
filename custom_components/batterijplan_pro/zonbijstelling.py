"""Adjusting the solar forecast with the measurement of today (no Home Assistant imports).

The forecast is per half hour. While the day goes on, Pro adds up what the panels really gave in every half hour that is over and compares it with what was forecast for those same half
hours. When the measurement stays clearly behind (or ahead), the rest of the day is scaled with the same ratio, within limits. Not when there is little sun: below ``MIN_VOORSPELD_KWH``
of forecast energy in the half hours that are over, or below ``MIN_DAG_KWH`` forecast for the whole day, nothing is adjusted. Only today is adjusted (a forecast for tomorrow is not touched),
and only from the half hour that is running now. The raw forecast stays what it is; the adjusted one is only what the plan counts with.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import tijd
except ImportError:  # pragma: no cover
    import tijd  # type: ignore[no-redef]

SLOT = 1800
STAP_MAX_S = 120.0  # a longer gap between two samples does not count as time
VOL_S = 1500.0  # a half hour counts as measured when at least this many seconds of it were seen (a restart in the middle leaves a gap)
MIN_VOORSPELD_KWH = 1.0  # the half hours that are over must have been forecast at least this much energy: with less sun the ratio says nothing
MIN_DAG_KWH = 3.0  # and the forecast of the whole day must be at least this much
AAN_PCT = 0.25  # adjust from this much difference (25 %) ...
UIT_PCT = 0.15  # ... and stop adjusting when the difference is back under this (so the factor does not flicker on and off)
FACTOR_MIN, FACTOR_MAX = 0.5, 1.5  # the limits of the factor


class ZonBijstelling:
    def __init__(self) -> None:
        self.dag = ""  # local date of the measurement below
        self.slots: dict[int, list[float]] = {}  # start of the half hour -> [kWh, seconds seen]
        self._vorige: float | None = None
        self.actief = False  # the adjustment was on at the last look (the hysteresis)

    def meet(self, now: float, zon_w: float | None, tz: str) -> None:
        """One sample of the measured solar power (W, the whole installation)."""
        dag = datetime.fromtimestamp(now, tijd.zone(tz)).date().isoformat()
        if dag != self.dag:
            self.dag, self.slots, self.actief = dag, {}, False
            self._vorige = None
        dt = 0.0 if self._vorige is None else min(max(now - self._vorige, 0.0), STAP_MAX_S)
        self._vorige = now
        if zon_w is None or dt <= 0:
            return
        s = int(now // SLOT * SLOT)
        e = self.slots.setdefault(s, [0.0, 0.0])
        e[0] += max(zon_w, 0.0) * dt / 3600000.0
        e[1] += dt

    def status(self, now: float, pv_kw: dict[int, float], tz: str) -> dict[str, Any]:
        """What the measurement says about the forecast now. ``pv_kw``: the RAW forecast (kW per half hour). Keys: ``factor`` (1.0 = no adjustment), ``actief``, ``gemeten_kwh`` and
        ``voorspeld_kwh`` of the half hours that are over, ``verhouding`` (measured / forecast, None when there is too little to say), ``recent`` (the same over the last two half hours)."""
        dag = datetime.fromtimestamp(now, tijd.zone(tz)).date().isoformat()
        uit = {"factor": 1.0, "actief": False, "gemeten_kwh": 0.0, "voorspeld_kwh": 0.0, "verhouding": None, "recent": None, "dag_kwh": 0.0, "dag_bijgesteld_kwh": 0.0}
        if dag != self.dag or not pv_kw:
            self.actief = False
            return uit
        s_nu = int(now // SLOT * SLOT)
        dag_kwh = sum(v * 0.5 for t, v in pv_kw.items() if datetime.fromtimestamp(t, tijd.zone(tz)).date().isoformat() == dag and v and v > 0)
        rows = []  # (slot, measured, forecast) of the half hours that are over and fully seen, while there was light
        for s, (kwh, sec) in sorted(self.slots.items()):
            f = float(pv_kw.get(s, 0.0) or 0.0) * 0.5
            if s + SLOT <= s_nu and sec >= VOL_S and f > 0.025:
                rows.append((s, kwh, f))
        gem, voor = sum(r[1] for r in rows), sum(r[2] for r in rows)
        res = {**uit, "gemeten_kwh": round(gem, 2), "voorspeld_kwh": round(voor, 2), "dag_kwh": round(dag_kwh, 1), "dag_bijgesteld_kwh": round(dag_kwh, 1)}
        last2 = rows[-2:]
        if len(last2) == 2 and sum(r[2] for r in last2) > 0.2:
            res["recent"] = round(sum(r[1] for r in last2) / sum(r[2] for r in last2), 2)
        if voor < MIN_VOORSPELD_KWH or dag_kwh < MIN_DAG_KWH:
            self.actief = False
            return res
        r = gem / voor
        res["verhouding"] = round(r, 2)
        verschil = abs(r - 1.0)
        self.actief = verschil > AAN_PCT or (self.actief and verschil > UIT_PCT)
        if self.actief:
            res["factor"] = round(min(max(r, FACTOR_MIN), FACTOR_MAX), 2)
            res["actief"] = True
            zone = tijd.zone(tz)
            res["dag_bijgesteld_kwh"] = round(sum(v * 0.5 * (res["factor"] if t >= s_nu else 1.0) for t, v in pv_kw.items()
                                                  if v and v > 0 and datetime.fromtimestamp(t, zone).date().isoformat() == dag), 1)  # the whole day: what was, plus the rest times the factor
        return res

    @staticmethod
    def pas_toe(pv_kw: dict[int, float], now: float, tz: str, factor: float) -> dict[int, float]:
        """The forecast for the plan: the half hour that runs now and the rest of today times ``factor``; everything else as it was."""
        if abs(factor - 1.0) < 1e-9:
            return pv_kw
        zone = tijd.zone(tz)
        dag = datetime.fromtimestamp(now, zone).date()
        s_nu = int(now // SLOT * SLOT)
        return {t: (round(v * factor, 4) if t >= s_nu and datetime.fromtimestamp(t, zone).date() == dag else v) for t, v in pv_kw.items()}
