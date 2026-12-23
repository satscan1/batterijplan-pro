"""How much of the home battery the car may take at night (no Home Assistant imports; v1.1.0, experiment "Auto uit thuisbatterij", ).

Pro only calculates and shares (``stand`` = ``kijken``): nothing is delivered to the car and the steering of the batteries is not touched. The rules are the decisions of the user of 16-12-2026:

1. Order: the house first, then the car, then selling. Exception: when selling later earns at least ``VERKOOP_VOORDEEL`` more per kWh than the car pays at night from the grid, Pro keeps that
   energy for the sale and the car charges from the grid.
2. The car is always ready on time (EV-Control Pro watches the end time); what the battery does not give comes from the grid.
3. Night window: the own setting of Pro (``Engine.auto_nacht``: from, to; standard 23:00 to 07:00; apart from the off-peak hours of the contract; no weekend rule). From == to: no night, nothing is released (``geen_venster``).
4. The house stays covered until the sun takes over (also after 07:00), and the sun has to bring back what the car took. When the energy the house then has to buy the next evening costs more than
   what the car saves at night, that energy is not released.
5. All batteries whose charge Pro knows count (also in Shadow).
6. An incomplete price (energy tax, surcharge or VAT missing): nothing is released.
7. No solar forecast: 0 kWh with a reason, no fault.

All amounts of energy that leave the battery are AC (what the battery really delivers to the house and the car): the loss of the inverter is taken off beforehand.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import prices, tijd
except ImportError:  # pragma: no cover
    import prices  # type: ignore[no-redef]
    import tijd  # type: ignore[no-redef]

NACHT_STANDAARD = (23, 7)  # local hours (from, to) when none are given: tests and offline use; Pro passes its own night window
VERKOOP_VOORDEEL = 0.02  # EUR/kWh: selling later must earn this much more than the night price for the energy to be kept for the sale
BUFFER_KWH = 0.0  # the margin and the reserve are in the lowest level of the battery already (``spec.low``): they are not taken off a second time
ZON_MORGEN_MIN_KWH = 0.2  # less sun than this tomorrow counts as no forecast
REDENEN = ("geen_venster", "vrij", "te_weinig", "niet_voordelig", "geen_zonverwachting", "zon_morgen_te_laag", "verkopen_gaat_voor", "wacht_op_prijzen", "prijs_onvolledig")
QUARTER = 900


def venster(now: float, tz: str, nacht: tuple[int, int] = NACHT_STANDAARD) -> tuple[int, int]:
    """(start, end) in seconds of the night window that is running or the next one. ``nacht``: (from hour, to hour); from > to wraps midnight, from < to is inside one day."""
    van, tot = nacht
    zone = tijd.zone(tz)
    loc = datetime.fromtimestamp(now, zone)
    day = loc.date()
    if van > tot:
        if loc.hour < tot:
            day = day - timedelta(days=1)  # we are in the window that began yesterday evening
        start = datetime(day.year, day.month, day.day, van, tzinfo=zone)
        end = datetime(day.year, day.month, day.day, tot, tzinfo=zone) + timedelta(days=1)
    else:
        if loc.hour >= tot:
            day = day + timedelta(days=1)  # today's window is over: the next one
        start = datetime(day.year, day.month, day.day, van, tzinfo=zone)
        end = datetime(day.year, day.month, day.day, tot, tzinfo=zone)
    return int(start.timestamp()), int(end.timestamp())


def _uit(waarde: float, reden: str, **extra: Any) -> dict[str, Any]:
    return {"waarde": round(waarde, 2), "reden": reden, "stand": "kijken", "vermogen_w": 0, "per_kwartier": [], **extra}


def _bereken(qs: list[Any], spec: Any, level0: float | None, now: float, tz: str, threshold: float, prijs_ontbreekt: str = "", nacht: tuple[int, int] = NACHT_STANDAARD) -> dict[str, Any]:
    """The release for the coming night. ``qs``: the quarters of the plan (``planner.Quarter``: buy, sell, sell_sol, use, solar), ``spec``: the battery (all batteries together), ``level0``: stored kWh
    now, ``threshold``: EUR per kWh the plan needs on top (2 ct plus wear). A text under ``geblokkeerd`` means: no value can be made now (the last one stays, the health says so)."""
    w0, w1 = venster(now, tz, nacht)
    van, tot = datetime.fromtimestamp(w0, tijd.zone(tz)).isoformat(), datetime.fromtimestamp(w1, tijd.zone(tz)).isoformat()
    basis = {"van": van, "tot": tot}
    if nacht[0] == nacht[1]:  # no night window set (from = to): there is no night, so nothing is released (an answer, not a fault)
        return _uit(0.0, "geen_venster", **basis)
    if spec is None or level0 is None or not qs:
        return {"geblokkeerd": "batterij onbekend of geen plan", **basis}
    if prijs_ontbreekt:  # 6: without the real price "worth it" cannot be judged
        return _uit(0.0, "prijs_onvolledig", **basis, uitleg=prijs_ontbreekt)
    q0 = prices.quarter_start(now)  # the first quarter of the plan: in the last 90 seconds of a quarter that is the next one (a plan made then starts there)
    qs = [q for q in qs if q.t >= q0]
    if not qs or qs[0].t > q0:
        return {"geblokkeerd": "geen prijs voor dit kwartier", **basis}
    eta_c, eta_d = spec.eta_charge, max(spec.eta_discharge, 0.05)
    rt = max(min(spec.round_trip, 1.0), 0.05)
    cap_q = spec.max_charge_kw * QUARTER / 3600.0 * eta_c  # most that goes in per quarter (stored side)
    if qs[-1].t + QUARTER < w1:  # the prices of the whole night are not known yet (they come about the middle of the afternoon)
        return _uit(0.0, "wacht_op_prijzen", **basis)
    sun = [i for i, q in enumerate(qs) if q.t >= max(w0, q0) and -q.need > 0.001]
    if not sun:
        morgen = sum(max(float(getattr(q, "solar", 0.0) or 0.0), 0.0) for q in qs if w1 <= q.t < w1 + 16 * 3600)  # the sun of the day after the night: there is a forecast, but it never gets above the house
        if morgen > ZON_MORGEN_MIN_KWH:
            return _uit(0.0, "zon_morgen_te_laag", **basis, zon_morgen_kwh=round(morgen, 1))
        return _uit(0.0, "geen_zonverwachting", **basis)
    k = sun[0]  # the sun takes over here
    nodig_ac = sum(max(q.need, 0.0) for q in qs[:k])  # the house, from now until the sun takes over
    nodig = nodig_ac / eta_d
    low, high = spec.low, spec.high
    boven = level0 - low - BUFFER_KWH
    over = boven - nodig
    info = {"boven_kwh": round(max(boven, 0.0) * eta_d, 2), "huis_tot_zon_kwh": round(nodig_ac, 2)}
    if over <= 1e-6:
        return _uit(0.0, "te_weinig", **basis, **info)
    t_zon = qs[k].t
    dag = [q for q in qs[k:] if q.t < t_zon + 16 * 3600]
    zon = sum(min(max(-q.need, 0.0) * eta_c, cap_q) for q in dag)  # what the sun of that day can put in (stored side)
    ruimte = max(high - (level0 - nodig), 0.0)  # the room at sunrise when the car takes nothing
    terug = max(zon - ruimte, 0.0)  # what the sun can bring back on top of filling the room
    info["zon_vult_kwh"] = round(terug * eta_d, 2)
    sel = [q for q in qs if w0 <= q.t < w1]
    sur = [(q.sell_sol if q.sell_sol is not None else q.sell, max(-q.need, 0.0)) for q in dag if -q.need > 0.001]
    sell_sun = sum(p * e for p, e in sur) / sum(e for _p, e in sur) if sur else 0.0
    grens = sell_sun / rt + threshold  # the night price above which the kWh from the battery is worth more than the sun that brings it back
    avond = [q.buy for q in qs if t_zon + 8 * 3600 <= q.t < t_zon + 20 * 3600]
    gem_nacht = sum(q.buy for q in sel) / len(sel) if sel else 0.0
    vrij_opgeslagen = min(over, terug)
    if avond and gem_nacht > max(avond):  # the house would buy the next evening, but that costs less than the car saves at night: it may take more
        vrij_opgeslagen = over
    info["prijs_grens"] = round(grens * 100, 2)
    ac = vrij_opgeslagen * eta_d
    if ac <= 1e-6:
        return _uit(0.0, "niet_voordelig", **basis, **info)
    later = [q.sell for q in qs if q.t >= w1]
    best_sale = max(later) if later else 0.0
    kand, verkoop = [], 0
    for q in sel:
        if q.t < max(q0, w0):
            continue
        if q.buy <= grens:
            continue
        if later and best_sale - q.buy >= VERKOOP_VOORDEEL:
            verkoop += 1  # 1: keeping it for the sale earns more than the car saves
            continue
        kand.append(q)
    if not kand:
        return _uit(0.0, "verkopen_gaat_voor" if verkoop else "niet_voordelig", **basis, **info)
    rest, rows = ac, []
    for q in sorted(kand, key=lambda x: (-x.buy, x.t)):  # the dearest night quarters first
        ruimte_q = max(spec.max_discharge_kw * QUARTER / 3600.0 - q.use, 0.0)  # the house goes first
        kwh = min(rest, ruimte_q)
        if kwh > 0.005:
            rows.append((q.t, kwh))
            rest -= kwh
        if rest <= 1e-6:
            break
    if not rows:
        return _uit(0.0, "te_weinig", **basis, **info)
    rows.sort()
    zone = tijd.zone(tz)
    pk = [{"from": datetime.fromtimestamp(t, zone).isoformat(), "till": datetime.fromtimestamp(t + QUARTER, zone).isoformat(), "kwh": round(kwh, 3), "w": int(round(round(kwh, 3) / (QUARTER / 3600.0) * 1000))} for t, kwh in rows]
    totaal = sum(r[1] for r in rows)
    return {"waarde": round(totaal, 2), "reden": "vrij", "stand": "kijken", "vermogen_w": max(p["w"] for p in pk), "per_kwartier": pk, **basis, **info}


TEKSTEN = {"vrij": "er is iets vrij", "te_weinig": "te weinig over voor het huis", "niet_voordelig": "bewaren is voordeliger", "geen_zonverwachting": "geen zonverwachting",
           "zon_morgen_te_laag": "zon morgen te laag ({x} kWh verwacht)", "verkopen_gaat_voor": "later verkopen levert meer op", "wacht_op_prijzen": "wacht op de prijzen van morgen",
           "prijs_onvolledig": "de stroomprijs is niet volledig ingevuld", "geen_venster": "geen nachtvenster ingesteld"}


def bereken(qs: list[Any], spec: Any, level0: float | None, now: float, tz: str, threshold: float, prijs_ontbreekt: str = "", nacht: tuple[int, int] = NACHT_STANDAARD) -> dict[str, Any]:
    """:func:`_bereken` plus ``reden_tekst``: the reason in plain words (Dutch), for the shared value."""
    r = _bereken(qs, spec, level0, now, tz, threshold, prijs_ontbreekt, nacht)
    tekst = TEKSTEN.get(str(r.get("reden") or ""))
    if tekst:
        x = r.get("zon_morgen_kwh")
        r["reden_tekst"] = tekst.replace("{x}", f"{x:.1f}".replace(".", ",") if isinstance(x, (int, float)) else "?")
    return r
