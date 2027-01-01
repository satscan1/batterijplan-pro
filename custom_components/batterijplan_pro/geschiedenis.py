"""Fill the gap after a restart or an update from the history of Home Assistant (no Home Assistant imports).

Only what the recorder has: a value that cannot be found stays empty. The points of the last 30 minutes (Meters, Batteries) and the stored energy and solar power per quarter of the last 24 hours
(the big chart) only draw lines. The quarters that fell in a restart are built by ``kwartier_uit_reeksen`` and are then settled like measured ones (the engine does that, and marks them).
A series is a list of ``(timestamp, value)`` sorted by time, the value held from its moment until the next one. In the series of a state of charge a value can be None: from that moment on the
history itself said it was not known.
"""
from __future__ import annotations

from bisect import bisect_right
from typing import Any, Callable

try:  # the integration, and the tests that load the module on its own
    from . import peak
except ImportError:  # pragma: no cover
    import peak  # type: ignore[no-redef]

QUARTER = 900
BUCKET_S = 10
DREMPEL_KWH = 0.03  # a change of the stored energy in a quarter smaller than this is no charging or discharging
MAX_AGE_S = 6 * 3600  # grid, solar and power: a held value older than this is no value (the sensor was away). Not for a state of charge: a battery at rest reports nothing new for many hours
KORT_WEG_S = 300  # a state of charge that is gone no longer than this (a restart: about half a minute) and is known before and after it makes no gap; the same time as the short drop-out in ``zonwacht.VAST_S``
IDLE_W = 50.0


def waarde(serie: list[tuple[float, float | None]], t: float, max_age: float | None = MAX_AGE_S) -> float | None:
    """The value that holds at moment ``t`` (the last one at or before it), None when there is none or it is older than ``max_age`` (None: it holds until the next entry of the series, whatever its age)."""
    if not serie:
        return None
    i = bisect_right([x[0] for x in serie], t) - 1
    if i < 0 or (max_age is not None and t - serie[i][0] > max_age):
        return None
    return serie[i][1]


def gemiddeld(serie: list[tuple[float, float]], t0: float, t1: float) -> float | None:
    """The mean over ``t0`` to ``t1``, weighted by time (a value counts from its moment until the next one); None when nothing is known in that time."""
    if not serie or t1 <= t0:
        return None
    tijden = [x[0] for x in serie]
    som = secs = 0.0
    t = t0
    i = bisect_right(tijden, t0) - 1
    while t < t1:
        nxt = tijden[i + 1] if i + 1 < len(tijden) else t1
        eind = min(max(nxt, t), t1)
        w = serie[i][1] if i >= 0 and t - serie[i][0] <= MAX_AGE_S else None
        if w is not None and eind > t:
            som += w * (eind - t)
            secs += eind - t
        t = eind if eind > t else t1
        i += 1
    return som / secs if secs > 0 else None


def _zonder_kort_weg(serie: list[tuple[float, float | None]]) -> list[tuple[float, float | None]]:
    """The series without the drop-outs (None) of at most ``KORT_WEG_S`` that have a known value before and after them: the value before it then holds. A longer one, or one that is not over yet, stays."""
    uit: list[tuple[float, float | None]] = []
    weg: list[tuple[float, float | None]] = []
    for p in serie:
        if p[1] is None:
            weg.append(p)
            continue
        if weg and not (uit and p[0] - weg[0][0] <= KORT_WEG_S):
            uit += weg
        weg = []
        uit.append(p)
    return uit + weg


def reeks(states: list[Any], factor_kw: bool = True, gaten: bool = False) -> list[tuple[float, float | None]]:
    """From the states of the recorder (objects with ``state``, ``last_updated`` and ``attributes``) to a series in W (kW times 1000); unknown values are left out.
    ``factor_kw`` False is a state of charge (%): it holds until the history says something else, so there unavailable, unknown and what is no number stay in the series as None, except a short drop-out."""
    out: list[tuple[float, float | None]] = []
    for s in states or []:
        try:
            v = float(s.state)
        except (TypeError, ValueError):
            v = float("nan")
        if v != v or v in (float("inf"), float("-inf")):
            if gaten or not factor_kw:
                out.append((float(s.last_updated.timestamp()), None))
            continue
        unit = str((getattr(s, "attributes", None) or {}).get("unit_of_measurement") or "").lower()
        out.append((float(s.last_updated.timestamp()), v * 1000.0 if factor_kw and unit == "kw" else v))
    out.sort(key=lambda x: x[0])
    return out if factor_kw else _zonder_kort_weg(out)


def verschil(a: list[tuple[float, float]], b: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """``a`` minus ``b`` as one series: a point at every change of either, once both have a value (each holds until its next point)."""
    wijzigingen = sorted([(t, 0, v) for t, v in a] + [(t, 1, v) for t, v in b], key=lambda x: x[0])
    nu: list[float | None] = [None, None]
    uit: dict[float, float] = {}
    for t, welke, v in wijzigingen:
        nu[welke] = v
        if nu[0] is not None and nu[1] is not None:
            uit[t] = nu[0] - nu[1]
    return list(uit.items())


def som(reeksen: list[list[tuple[float, float]]]) -> list[tuple[float, float]]:
    """The series added up: a point at every change of any, once all have a value (each holds until its next point)."""
    wijzigingen = sorted([(t, i, v) for i, r in enumerate(reeksen) for t, v in r], key=lambda x: x[0])
    nu: dict[int, float] = {}
    uit: dict[float, float] = {}
    for t, i, v in wijzigingen:
        nu[i] = v
        if len(nu) == len(reeksen):
            uit[t] = sum(nu.values())
    return list(uit.items())


def _stand(p: float | None) -> str | None:
    if p is None:
        return None
    return "laden" if p >= IDLE_W else "ontladen" if p <= -IDLE_W else "rust"


def live_punten(net: list, zon: list | None, eenheden: list[list], van: float, tot: float, netkant: "Callable[[int, float, float, float], float] | None" = None) -> list[list[Any]]:
    """Points like those of ``live.History`` between ``van`` and ``tot``, one per 10 seconds: ``[ts, net, sol, use, bat, doel, [unit power], geen_doel, regel, [stand], bato, [asked], modus, bat_grid]``.
    ``eenheden``: the power series per unit (+ charging). A point without a grid value is left out. The house use is grid + solar - battery (the car is part of it: not known here).
    ``netkant(unit, power, t0, t1)``: the power of a unit at the grid side of its inverter, for the house use and the extra value [13]; the battery power in the point stays the measured one."""
    out: list[list[Any]] = []
    t = int(van // BUCKET_S + 1) * BUCKET_S
    while t <= tot:
        n = gemiddeld(net, t - BUCKET_S, t)
        if n is not None:
            z = gemiddeld(zon, t - BUCKET_S, t) if zon is not None else None
            ps = [gemiddeld(s, t - BUCKET_S, t) for s in eenheden]
            bat = sum(ps) if ps and all(p is not None for p in ps) else (0.0 if not ps else None)
            bat_net = bat if bat is None or netkant is None or not ps else sum(netkant(i, p, t - BUCKET_S, t) for i, p in enumerate(ps))
            use = None if bat is None or (zon is not None and z is None) else max(n + max(z or 0.0, 0.0) - bat_net, 0.0)
            r = lambda v: None if v is None else round(v)  # noqa: E731
            out.append([float(t), r(n), r(z), r(use), r(bat), None, [r(p) for p in ps], 0, None, [_stand(p) for p in ps], None, [], None, r(bat_net)])
        t += BUCKET_S
    return out


def _niveau(soc: dict[str, list], cap: dict[str, float], t: float) -> float | None:
    """The stored kWh at moment ``t``: capacity x state of charge of every unit, only when all are known. A state of charge holds as long as the history says nothing else, however long ago it was reported."""
    socs = {k: waarde(x, t, None) for k, x in soc.items()}
    if socs and all(v is not None and 0 <= v <= 100 and cap.get(k, 0) > 0 for k, v in socs.items()):
        return round(sum(cap[k] * float(v) / 100.0 for k, v in socs.items()), 3)
    return None


def kwartieren(zon: list | None, soc: dict[str, list], cap: dict[str, float], t0: int, t1: int, bestaand: set[int]) -> dict[int, dict[str, float | None]]:
    """For every quarter from ``t0`` up to ``t1`` that is not in ``bestaand``: ``rl`` (stored kWh at its start: the sum of capacity x state of charge of every unit, only when all are known),
    ``kw`` (the mean solar power of the quarter in kW) and ``ra`` (what the battery did, from the change of the stored kWh to the next quarter: L charging, O discharging, H rest: it is
    about the same; none only when the level at the start or at the end is not known). A quarter with neither ``rl`` nor ``kw`` is left out."""
    out: dict[int, dict[str, float | None]] = {}
    t = (t0 // QUARTER) * QUARTER
    while t < t1:
        if t not in bestaand:
            rl = _niveau(soc, cap, t)
            z = gemiddeld(zon, t, t + QUARTER) if zon is not None else None
            kw = None if z is None else round(max(z, 0.0) / 1000.0, 3)
            if rl is not None or kw is not None:
                na = _niveau(soc, cap, t + QUARTER) if rl is not None else None
                ra = None if na is None else ("L" if na - rl > DREMPEL_KWH else "O" if rl - na > DREMPEL_KWH else "H")
                out[t] = {"rl": rl, "kw": kw, "ra": ra}
        t += QUARTER
    return out


METER_STIL_S = 300  # a grid meter changes all the time: when the history has nothing new for this long, Home Assistant did not record (it was down), and the held value says nothing about that time


def kwartier_uit_reeksen(t: int, meet: Callable[[float], "dict[str, float | None]"]) -> dict[str, Any]:
    """One quarter in the form of ``peak.QuarterSet``, from ``meet(moment)`` (the values of net, sol, use, bat and ev at that moment, None = not known), asked in steps of ``BUCKET_S``.
    What is not known does not count as measured, so the same minimum of measured time decides as for a live quarter."""
    qs = peak.QuarterSet(("net", "sol", "use", "bat", "ev"))
    for s in range(t, t + QUARTER, BUCKET_S):
        qs.observe(float(s), meet(s + BUCKET_S / 2))
    return qs.observe(float(t + QUARTER), {})[0]
