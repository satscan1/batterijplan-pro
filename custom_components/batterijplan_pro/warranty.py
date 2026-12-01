"""The wear post weighed by cycles against the warranty (no Home Assistant imports).

Pro counts per battery unit how many full cycles it really makes (discharged kWh / usable kWh, from its own wear book, over the last 30 complete days) and compares that with
the pace the warranty allows (warranty cycles / warranty years / 365 per day). Nothing of the purchase price is used.

    wear post (ct per discharged kWh) = BASE_CT * (pace of the unit / allowed pace), limited to MIN_CT .. MAX_CT

At exactly the allowed pace the post is BASE_CT (2 ct, the fixed post of the first version). A unit that cycles less than the warranty allows has cheaper cycles, a unit that
cycles harder gets dearer ones. The post of all units is the average weighed by what each unit discharged. Where something is unknown the fixed post stays: no warranty data
for a unit, or neither the total cycles with the age (via the EMS, 22-11-2026) nor 30 complete days of own cycle data.

The same warranty data gives the cycle budget (``cycle_budget``) for the switch "Slijtage meerekenen" (29-11-2026, off by default).

The warranty data comes from the model of the battery (the table below, per nominal capacity: Marstek datasheets, the most cautious value where sources differ) or from two
settings per unit (warranty cycles and warranty years; 0 = automatic). The post only steers the learned advice of the price difference (put aside since 29-11-2026).
"""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any

BASE_CT = 2.0  # ct per discharged kWh at exactly the allowed pace (and the fixed post as long as something is unknown)
MIN_CT = 0.5
MAX_CT = 6.0
WINDOW_DAYS = 30  # complete days of own cycle data needed, and the window of the pace
NAME_TOL_KWH = 0.03  # nominal capacities closer than this are the same model

# nominal kWh, model, warranty cycles, warranty years (checked against the data of Marstek Capacity Monitor, 20-10-2026; the new 314 Ah generation: more than 10,000 cycles)
MODELS: tuple[tuple[float, str, float, float], ...] = (
    (5.12, "Venus E", 6000.0, 10.0),
    (2.56, "Venus C / D", 6000.0, 10.0),
    (5.024, "Venus E v4", 10000.0, 10.0),
    (10.048, "Venus E Max", 10000.0, 10.0),
    (2.08, "Venus E Pro", 10000.0, 10.0),
    (2.24, "B2500 v2", 6000.0, 10.0),
)


def model_of(nominal_kwh: float | None) -> tuple[str, float, float] | None:
    """(model, warranty cycles, warranty years) for a nominal capacity, None when the model is not known."""
    if nominal_kwh is None:
        return None
    for kwh, name, cycles, years in MODELS:
        if abs(float(nominal_kwh) - kwh) <= NAME_TOL_KWH:
            return name, cycles, years
    return None


def spec_for(nominal_kwh: float | None, set_cycles: float | None, set_years: float | None) -> dict[str, Any] | None:
    """The warranty of one unit: what the user filled in wins per field (0 = automatic), the rest comes from the model. None when cycles or years stay unknown."""
    m = model_of(nominal_kwh)
    cycles = float(set_cycles) if set_cycles and float(set_cycles) > 0 else (m[1] if m else None)
    years = float(set_years) if set_years and float(set_years) > 0 else (m[2] if m else None)
    if cycles is None or years is None:
        return None
    own = bool(set_cycles and float(set_cycles) > 0) or bool(set_years and float(set_years) > 0)
    return {"model": m[0] if m else None, "cycli": cycles, "jaren": years, "toegestaan_dag": cycles / (years * 365.0), "bron": "eigen" if own else "model"}


def pace(days: dict[str, dict[str, dict[str, float]]], key: str, today: str, usable_kwh: float) -> tuple[float | None, int]:
    """(full cycles per day over the last 30 COMPLETE days, number of those days that have data). The pace is None below 30 days or without a usable capacity."""
    t = date.fromisoformat(today)
    first = (t - timedelta(days=WINDOW_DAYS)).isoformat()
    last = (t - timedelta(days=1)).isoformat()
    have = [d for d in days if first <= d <= last and key in days[d]]
    if len(have) < WINDOW_DAYS or usable_kwh <= 0.1:
        return None, len(have)
    out = sum(float(days[d][key].get("out", 0.0)) for d in have)
    return out / usable_kwh / WINDOW_DAYS, len(have)


MIN_AGE_YEARS = 0.25  # younger than this the total cycles divided by the age says too little


def pace_total(cycles_total: float | None, age_years: float | None) -> float | None:
    """Full cycles per day over the whole life: the total cycles since purchase (Marstek Capacity Monitor, via the EMS) divided by the age in days (age from the monitor, from the purchase date). None without a total,
    without an age or below ``MIN_AGE_YEARS``. This is the pace the warranty is about (cycles against years), and it needs no 30 days of own data."""
    if cycles_total is None or age_years is None or float(age_years) < MIN_AGE_YEARS or float(cycles_total) < 0:
        return None
    return float(cycles_total) / (float(age_years) * 365.25)


def cycle_budget(units: list[dict[str, Any]], horizon_days: float) -> dict[str, Any] | None:
    """The cycle budget of the warranty over the whole life, up to the end of the plan window: per unit the cycles the warranty allows until then (warranty cycles / warranty years per day, times the
    age) minus the cycles really made (Marstek Capacity Monitor). ``units``: per unit {id, nominal_kwh, usable_kwh, set_cycles, set_years, cycles_total, age_years}. Returns {ruimte_kwh (what the battery as a
    whole may still discharge in the window: the tightest unit, over the usable capacity of all units), gebruikt, mag (cycles of the tightest unit: made, and allowed so far), id}; None when something
    is unknown for a unit (then nothing is limited). No price and no amounts."""
    rows = []
    for u in units:
        s = spec_for(u.get("nominal_kwh"), u.get("set_cycles"), u.get("set_years"))
        made, age = u.get("cycles_total"), u.get("age_years")
        if s is None or pace_total(made, age) is None or float(u.get("usable_kwh") or 0.0) <= 0.1:
            return None
        now = s["toegestaan_dag"] * float(age) * 365.25
        rows.append({"id": u["id"], "ruimte": s["toegestaan_dag"] * (float(age) * 365.25 + horizon_days) - float(made), "gebruikt": float(made), "mag": now})
    if not rows:
        return None
    tight = min(rows, key=lambda r: r["ruimte"])
    kwh = tight["ruimte"] * sum(float(u["usable_kwh"]) for u in units)
    return {"ruimte_kwh": kwh, "gebruikt": round(tight["gebruikt"]), "mag": round(tight["mag"]), "id": tight["id"]}


def post_ct(unit_pace: float, allowed: float) -> float:
    """The wear post of one unit in ct per discharged kWh."""
    if allowed <= 0:
        return BASE_CT
    return min(max(BASE_CT * unit_pace / allowed, MIN_CT), MAX_CT)


def weighted(units: list[dict[str, Any]]) -> dict[str, Any]:
    """The wear post of the whole battery from the units: ``units`` = per unit {id, naam, nominal_kwh, usable_kwh, set_cycles, set_years, out_kwh (30 days), pace, dagen}.
    Returns {ct, bron: vast | garantie, eenheden: [...], reden}: per unit what was found and what it gives. The average is weighed by what each unit discharged;
    a unit with something unknown keeps the fixed post in that average."""
    rows = []
    for u in units:
        s = spec_for(u.get("nominal_kwh"), u.get("set_cycles"), u.get("set_years"))
        p_ems = pace_total(u.get("cycles_total"), u.get("age_years"))  # the total cycles via the EMS over the age: no waiting for 30 days; the own 30 days only when there is none
        p = p_ems if p_ems is not None else u.get("pace")
        row: dict[str, Any] = {"id": u["id"], "naam": u.get("naam") or u["id"], "dagen": int(u.get("dagen") or 0), "uit_kwh": float(u.get("out_kwh") or 0.0)}
        if u.get("cycles_total") is not None:
            row.update({"cycli_totaal": round(float(u["cycles_total"]), 1), "cycli_bron": u.get("cycles_bron")})
        if p_ems is not None:
            row.update({"pace_bron": u.get("cycles_bron") or "ems", "leeftijd_jaar": round(float(u["age_years"]), 2)})
        if s is None:
            row.update({"reden": "onbekend", "post_ct": BASE_CT})
        elif p is None:
            row.update({"reden": "te_weinig_dagen", "post_ct": BASE_CT, "garantie": s})
        else:
            row.update({"reden": "garantie", "post_ct": round(post_ct(p, s["toegestaan_dag"]), 2), "cycli_dag": round(p, 2), "garantie": s})
        rows.append(row)
    known = [r for r in rows if r["reden"] == "garantie"]
    if not known:
        reden = "onbekend" if any(r["reden"] == "onbekend" for r in rows) or not rows else "te_weinig_dagen"
        return {"ct": BASE_CT, "bron": "vast", "reden": reden, "eenheden": rows}
    w = sum(max(r["uit_kwh"], 0.0) for r in rows)
    ct = sum(r["post_ct"] * max(r["uit_kwh"], 0.0) for r in rows) / w if w > 1e-9 else sum(r["post_ct"] for r in rows) / len(rows)
    return {"ct": round(min(max(ct, MIN_CT), MAX_CT), 2), "bron": "garantie", "reden": "garantie", "eenheden": rows}
