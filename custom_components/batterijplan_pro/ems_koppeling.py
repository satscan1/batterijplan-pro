"""Shared data with the EMS, by the agreement for shared data between SatScan apps: what Batterijplan Pro shares and how (no Home Assistant imports).

At first Pro only PUBLISHES its shared data and READS the capacity and the cycles per battery from other apps. It does not yet follow the priority of the
coordination (that comes with the priority of the coordination). The setting "Aansluiten op EMS" is off by default; off = no extra sensors, nothing read from other apps, everything works as before.

Per shared datum exactly two NEW sensors (``sensor.batterijplan_pro_ems_<name>`` and ``..._health``); the existing sensors of Pro stay as they are. Every shared datum has an ``ems_naam``
(``ems.batterij.<quantity>``): other apps find it ONLY by that attribute.

Formulas:

* ``ruimte``: per battery ``max(0, (target SoC - SoC now) / 100 x nominal capacity)`` summed; the target SoC of the plan = the highest charge level the plan reaches over its
                          horizon (% of the usable range between the lowest and the highest allowed level, ``soc`` of the plan points), converted to the own limits of each battery
                          (``cutoff + pct / 100 x (soc_max - cutoff)``); 0 when full or when the plan wants no more charge than there is now.
* ``waarde_opslaan_nu``: ct/kWh = ``max(0, price of the expensive quarters that a stored kWh covers x efficiency - price now when the quarter now is bought from the grid)``; the expensive
                          quarters are the later quarters of the plan in which it discharges, the price is the average buy price weighted by the energy discharged; the efficiency is the setting
                          round trip / 100; "from the grid" = the house needs more than the solar gives in the quarter now. 0 without room (``ruimte`` = 0) or when the plan discharges nowhere.
"""
from __future__ import annotations

import time
from datetime import date, datetime, timedelta
from datetime import time as dtime
from typing import Any, Callable, Iterable

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import contract, ems_poort, prices, tijd
    from .const import SALDEREN_TOT
except ImportError:  # pragma: no cover
    import contract, ems_poort, prices, tijd  # type: ignore[no-redef]  # noqa: E401
    from const import SALDEREN_TOT  # type: ignore[no-redef]

APPS = ("hesc_v4", "marstek_capacity_monitor", "satscan_hub")  # the integrations that count as "another SatScan app is installed"
EIGENAAR = "batterijplan_pro"
DOMEIN = "batterij"
BAD = ("unknown", "unavailable", "none", "None", "", "nan")
CADANS = ems_poort.DELEN  # what every shared value publishes; how often Pro works a value out itself is ``Eenheid.reken_s``
LEEFTIJD_MAX_CADANS = 2  # a value that was not worked out for this many times its own pace is "niet-actueel"
PREFIX = "ems_"  # the key of the sensors (entity id ``sensor.batterijplan_pro_ems_<name>``)

DEFS: dict[str, dict[str, Any]] = {
    "plan": {"ems_naam": "ems.batterij.plan", "eenheid": "geen", "uit": ("ems_naam", "eenheid", "kwartieren", "redenen"),
             "tekst": "Wat het plan van Batterijplan Pro nu met de batterijen doet (de actie van dit kwartier), met in 'kwartieren' het plan per kwartier tot het einde van de bekende prijzen. "
                      "Beantwoordt: wat doen de batterijen nu en straks?"},
    "voordeel_vandaag": {"ems_naam": "ems.batterij.voordeel_vandaag", "eenheid": "EUR", "uit": ("ems_naam", "eenheid", "prijsbasis", "dagen"),
                         "tekst": "Voordeel van Batterijplan Pro vandaag tegenover Nul op de Meter, in euro (positief = Pro was goedkoper). Beantwoordt: wat levert de batterij vandaag op?"},
    "voordeel_totaal": {"ems_naam": "ems.batterij.voordeel_totaal", "eenheid": "EUR", "uit": ("ems_naam", "eenheid", "prijsbasis", "vanaf", "dagen_geteld"),
                        "tekst": "Voordeel van Batterijplan Pro tegenover Nul op de Meter, in euro, opgeteld over alle vergeleken dagen sinds 'vanaf' (per dag het bedrag van het venster Opbrengst, ook onder 0, net als 'dagen' bij het voordeel van vandaag). "
                                 "Beantwoordt: wat heeft de batterij tot nu toe opgeleverd?"},
    "ruimte": {"ems_naam": "ems.batterij.ruimte", "eenheid": "kWh", "uit": ("ems_naam", "eenheid", "per_batterij", "doel_soc"),
               "tekst": "Hoeveel kWh de batterijen samen nog kunnen opnemen tot het doel-SoC van het plan (0 als vol). Beantwoordt: is er ruimte om energie op te slaan?"},
    "waarde_opslaan_nu": {"ems_naam": "ems.batterij.waarde_opslaan_nu", "eenheid": "ct/kWh", "uit": ("ems_naam", "eenheid", "prijsbasis", "dure_uren", "dure_prijs", "rendement", "prijs_nu"),
                          "tekst": "Wat een kWh die nu wordt opgeslagen later bespaart, in cent per kWh (0 zonder ruimte). Beantwoordt: loopt opslaan in de thuisbatterij nu lonend?"},
    "prijs_nu": {"ems_naam": "ems.batterij.prijs_nu", "eenheid": "ct/kWh", "uit": ("ems_naam", "eenheid", "prijsbasis", "prijs_per", "prijs_volgende_kwartieren"),
                 "tekst": "De prijs die je nu echt betaalt voor een kWh van het net, all-in (marktprijs, opslag, energiebelasting en btw), in cent per kWh, met de prijzen van de komende kwartieren. "
                          "Beantwoordt: wat kost een kWh uit het net nu en straks?"},
    "vrij_voor_auto": {"experiment": True, "ems_naam": "ems.batterij.vrij_voor_auto", "eenheid": "kWh", "uit": ("ems_naam", "eenheid", "stand", "stand_reden", "vermogen_w", "van", "tot", "per_kwartier", "prijs_grens", "prijsbasis", "reden", "reden_tekst", "zon_morgen_kwh", "bijgewerkt"),
                       "tekst": "Hoeveel kWh (wisselstroom) de auto vannacht uit de thuisbatterij mag halen, in het nachtvenster (0 = niets), met de verdeling per kwartier. Experiment: 'stand' is kijken (experiment uit of Pro in Schaduw; 'stand_reden' zegt welke: experiment_uit of schaduw): "
                                "Pro rekent en deelt alleen. Bij 'sturen' (experiment aan en Pro stuurt) laat Pro de thuisbatterij in de vrijgegeven kwartieren echt ontladen voor het huis en de auto. Beantwoordt: mag de auto vannacht uit de thuisbatterij laden, en hoeveel?"},
    "prijs_contract": {"ems_naam": "ems.prijs.contract", "eenheid": "geen", "domein": "prijs",
                       "uit": ("ems_naam", "eenheid", "eenheid_bedragen", "prijsbasis", "energiecontract_versie", "leverancier", "btw_pct", "energiebelasting_ct", "opslag_ct", "prijs_vast_ct", "prijs_dag_ct", "prijs_nacht_ct",
                               "daluren_van", "daluren_tot", "daluren_weekend", "teruglevering", "btw_per_veld",
                               "marktprijs_factor", "nettarief_aan", "nettarief_hoog_ct", "nettarief_laag_ct", "nettarief_van", "nettarief_tot",  # (1.2.0) from here on
                               "eigen_prijssensor_inkoop", "eigen_prijssensor_teruglevering", "eigen_prijssensor_inkoop_gekozen", "eigen_prijssensor_teruglevering_gekozen",
                               "teruglevering_regels", "teruglevering_nu"),
                       "tekst": "Het energiecontract zoals het in Batterijplan Pro is ingevuld: het soort contract en de bedragen in cent per kWh, met per veld of dat inclusief of exclusief btw is. Een veld dat niet is ingevuld is leeg (null). "
                                "Alleen om te lezen. Beantwoordt: met welk contract rekent Batterijplan Pro?"},
}
PRIJSBASIS = "all-in (incl. energiebelasting, opslag, btw)"  # every shared price or amount is based on what the user really pays per kWh imported
PRIJS_KEYS = ("voordeel_vandaag", "voordeel_totaal", "waarde_opslaan_nu", "prijs_nu")  # the shared data that carry a price or an amount: they all say ``prijsbasis``
KEYS = tuple(DEFS)


def kijkstand(key: str, extra: dict[str, Any] | None) -> bool:
    """A shared datum that is an experiment and only looks along (``stand`` kijken): its health does not count for the colour of the main line, the fault stays
    visible behind the (i). Once the experiment really steers (``stand`` is anything else) it counts like every other datum."""
    return bool(DEFS.get(key, {}).get("experiment")) and str((extra or {}).get("stand") or "kijken") == "kijken"


def sensor_key(k: str) -> str:
    return f"{PREFIX}{k}"


def health_key(k: str) -> str:
    return f"{PREFIX}{k}_health"


def profiel_keys(b: str) -> tuple[str, str]:
    """(v1.2) The keys of the profile datum of battery ``b`` (``mt1``): the outcome and its health record."""
    return sensor_key(f"profiel_{b}"), health_key(f"profiel_{b}")


def temp_keys(b: str) -> tuple[str, str]:
    """(v1.2 section 2) The keys of the cell temperature datum of battery ``b`` (``mt1``): the outcome and its health record."""
    return sensor_key(f"celtemperatuur_{b}"), health_key(f"celtemperatuur_{b}")


def all_sensor_keys() -> tuple[str, ...]:
    return tuple(x for k in KEYS for x in (sensor_key(k), health_key(k)))


def valid(raw: Any) -> bool:
    return raw is not None and str(raw) not in BAD


def contract_ok(v: Any) -> bool:
    """Contract 1.1: read tolerantly (a unit that publishes the number 1.1 instead of the text "1.1" is still contract 1.1)."""
    return str(v).strip() == contract.CONTRACT_VERSIE


EIGEN_START = "sensor.batterijplan_pro_ems_"


def eigen_waarde(entity_id: Any, attrs: dict[str, Any] | None = None) -> bool:
    """Is this a value Pro shares itself? Pro never reads one back as a source: not as the grid meter, the solar, the house, a battery, a price or a forecast. By the
    name Pro gives it, and by its owner when the user gave it another name."""
    a = attrs or {}
    return str(entity_id or "").startswith(EIGEN_START) or bool(a.get("ems_naam")) and a.get("eigenaar") == EIGENAAR


def van_andere_app(entity_id: str, attrs: dict[str, Any] | None, platform: str = "") -> bool:
    """Is this a sensor of another app: of one of the other SatScan integrations, a shared ``sensor.ems_*`` unit, or a sensor with ``ems_naam`` that is not Pro's own."""
    a = attrs or {}
    return platform in APPS or str(entity_id).startswith("sensor.ems_") or bool(a.get("ems_naam")) and a.get("eigenaar") != EIGENAAR


# ---- what to find: another SatScan app, or a sensor with the attribute ems_naam (not Pro's own)
def scan(installed_domains: Iterable[str], items: Iterable[tuple[str, dict[str, Any]]]) -> dict[str, Any]:
    """Is there something to connect to? ``installed_domains``: the integrations that are set up now; ``items``: (entity id, attributes) of the sensors.
    Pro's own sensors never count (owner ``batterijplan_pro``)."""
    apps = sorted(d for d in set(installed_domains) if d in APPS)
    namen: dict[str, str] = {}
    for eid, a in items:
        n = (a or {}).get("ems_naam")
        if n and (a or {}).get("eigenaar") != EIGENAAR and not eid.startswith("sensor.batterijplan_pro_"):
            namen.setdefault(str(n), eid)
    return {"gevonden": bool(apps), "apps": apps, "ems_namen": len(namen)}  # only another SatScan app is something to connect to


def build_map(items: Iterable[tuple[str, str, dict[str, Any]]]) -> dict[str, str]:
    """ems_naam -> entity id of the unit that follows contract 1.1 (state, attributes); the only way a shared datum is found. Pro's own units are left out."""
    out: dict[str, str] = {}
    for eid, _state, a in items:
        n = (a or {}).get("ems_naam")
        if n and contract_ok((a or {}).get("contract_versie")) and not eigen_waarde(eid, a) and not eid.endswith("_health"):
            out.setdefault(str(n), eid)
    return out


def read_shared(naam: str, ems_map: dict[str, str], get: Callable[[str], tuple[str | None, dict[str, Any]]]) -> tuple[float | None, str]:
    """(number, entity id) of the shared datum ``naam``; (None, "") unless it exists, has a valid number and ``kwaliteit`` is "actueel"."""
    eid = ems_map.get(naam)
    if not eid:
        return None, ""
    state, a = get(eid)
    if not valid(state) or (a or {}).get("kwaliteit") != "actueel" or not contract_ok((a or {}).get("contract_versie")):
        return None, eid
    try:
        return float(str(state).replace(",", ".")), eid
    except ValueError:
        return None, eid


def read_text(naam: str, ems_map: dict[str, str], get: Callable[[str], tuple[str | None, dict[str, Any]]]) -> tuple[str | None, str, dict[str, Any]]:
    """(text in lower case, entity id, attributes) of the shared datum ``naam``; text None unless it exists, is valid, contract 1.1 and ``kwaliteit`` "actueel"."""
    eid = ems_map.get(naam)
    if not eid:
        return None, "", {}
    state, a = get(eid)
    a = dict(a or {})
    if not valid(state) or a.get("kwaliteit") != "actueel" or not contract_ok(a.get("contract_versie")):
        return None, eid, a
    return str(state).strip().lower(), eid, a


# ---- the priority of the coordination (``ems.coordinatie.voorrang``) decides how Pro treats a charging car; Pro stays the only one that steers the batteries
NAAM_AANWEZIG = "ems.coordinatie.aanwezig"
NAAM_VOORRANG = "ems.coordinatie.voorrang"
NAAM_EV_LAADT = "ems.ev.laadt"
VOORRANG_WAARDEN = ("thuisbatterij", "beide", "ev", "geen")


def is_coordinatie(voorrang: dict[str, Any] | None) -> bool:
    """Is there a coordination at all? Without its sensor (or when it says it is not there) nothing about "Voorrang" is shown; the rule itself does not change."""
    return bool(voorrang) and bool(voorrang.get("bestaat")) and voorrang.get("aanwezig") != "nee"


def lees_voorrang(ems_map: dict[str, str], get: Callable[[str], tuple[str | None, dict[str, Any]]], nu_iso: str | None = None) -> dict[str, Any]:
    """What the coordination says now. ``waarde`` is one of ``VOORRANG_WAARDEN`` or None (the coordination is missing, not current, says nothing usable, says it is not there, or its answer is expired
    (``geldig_tot`` in the past)): then Pro uses its own rule."""
    v, eid, a = read_text(NAAM_VOORRANG, ems_map, get)
    aan, _e2, _a2 = read_text(NAAM_AANWEZIG, ems_map, get)
    out: dict[str, Any] = {"waarde": None, "entiteit": eid, "reden": str(a.get("reden") or ""), "aanwezig": aan,
                           "bestaat": bool(eid) and get(eid)[0] is not None}
    if v not in VOORRANG_WAARDEN or aan == "nee":
        return out
    gt = a.get("geldig_tot")
    if gt and nu_iso:
        try:
            from datetime import datetime
            if datetime.fromisoformat(str(gt)) < datetime.fromisoformat(nu_iso):
                return out
        except ValueError:
            pass
    out["waarde"] = v
    return out


# ---- the charge plan of EV-Control Pro (``ems.ev.laadplan``): only the quarters with source ``thuisbatterij`` count for the experiment "Auto uit thuisbatterij"
NAAM_LAADPLAN = "ems.ev.laadplan"
LAADPLAN_MAX_LEEFTIJD_S = 30 * 60  # older than this: not used (Afspraak gedeelde waarden, section 3)


def _iso_ts(x: Any) -> float | None:
    try:
        from datetime import datetime
        return datetime.fromisoformat(str(x)).timestamp()
    except (TypeError, ValueError):
        return None


def lees_laadplan(ems_map: dict[str, str], get: Callable[[str], tuple[str | None, dict[str, Any]]], nu: float, bijgewerkt: Callable[[str], float | None] | None = None) -> dict[str, Any]:
    """What EV-Control Pro shares as the charge plan and whether Pro may use it. ``bruikbaar`` only when the value exists, is a number, has ``kwaliteit`` "actueel", contract 1.1, its health sensor says
    "gezond" and it is not older than 30 minutes; otherwise ``reden_niet`` says why (and Pro behaves as before). ``kwartieren``: [{t0, t1, kw}] of the quarters with ``bron`` ``thuisbatterij`` only
    (the attribute ``per_kwartier`` of the agreement, or ``kwartieren`` as EV-Control Pro publishes it); the kW of one quarter are added. ``bijgewerkt``: seconds of the last update of the sensor, a fallback."""
    eid = ems_map.get(NAAM_LAADPLAN)
    uit: dict[str, Any] = {"aanwezig": bool(eid), "bruikbaar": False, "reden_niet": "geen_laadplan", "entiteit": eid or "", "gezondheid": None, "kwaliteit": None, "leeftijd_s": None, "kwartieren": [], "kwh": None}
    if not eid:
        return uit
    state, a = get(eid)
    a = dict(a or {})
    _hs, ha = get(eid + "_health")
    uit["gezondheid"] = _hs
    uit["kwaliteit"] = a.get("kwaliteit")
    if not valid(state):
        uit["reden_niet"] = "geen_waarde"
        return uit
    if a.get("kwaliteit") != "actueel" or not contract_ok(a.get("contract_versie")):
        uit["reden_niet"] = "niet_actueel"
        return uit
    if str(_hs or "").strip().lower() != "gezond":
        uit["reden_niet"] = "niet_gezond"
        return uit
    bij = _iso_ts(a.get("bijgewerkt")) or _iso_ts(a.get("laatst_berekend")) or (bijgewerkt(eid) if bijgewerkt else None)
    if bij is None:
        uit["reden_niet"] = "te_oud"
        return uit
    uit["leeftijd_s"] = int(max(nu - bij, 0))
    if nu - bij > LAADPLAN_MAX_LEEFTIJD_S:
        uit["reden_niet"] = "te_oud"
        return uit
    per: dict[float, dict[str, float]] = {}
    for q in (a.get("per_kwartier") if isinstance(a.get("per_kwartier"), list) else a.get("kwartieren")) or []:
        if not isinstance(q, dict) or str(q.get("bron") or "").lower() != "thuisbatterij":
            continue
        t0, t1 = _iso_ts(q.get("from")), _iso_ts(q.get("till"))
        try:
            kw = float(q.get("kw"))
        except (TypeError, ValueError):
            continue
        if t0 is None or t1 is None or t1 <= t0 or kw <= 0:
            continue
        r = per.setdefault(t0, {"t0": t0, "t1": t1, "kw": 0.0})
        r["kw"] += kw
    uit["kwartieren"] = sorted(per.values(), key=lambda r: r["t0"])
    uit["kwh"] = round(sum(r["kw"] * (r["t1"] - r["t0"]) / 3600.0 for r in uit["kwartieren"]), 3)
    uit["bruikbaar"], uit["reden_niet"] = True, ""
    return uit


def gelezen(ems_map: dict[str, str], get: Callable[[str], tuple[str | None, dict[str, Any]]], unit_keys: Iterable[str] = (), apps: Iterable[str] = (), nu_iso: str | None = None) -> list[dict[str, Any]]:
    """What Pro READS from other apps, with the state of each value (23-11-2026, ; for the (i) of the line EMS-koppeling): the capacity and the cycles per battery of Battery Capacity Pro,
    ``ems.ev.laadt`` of EV-Control Pro and, only when the coordination is installed and a unit publishes it, the car priority ``ems.coordinatie.voorrang``. Per item: ``naam``, ``entiteit`` ("" = not found), ``waarde`` (text), ``kwaliteit``,
    ``status`` ("ok", "niet_actueel", "geen_waarde", "contract", "niet_gevonden")."""
    apps = set(apps)
    namen = [(NAAM_VOORRANG, False)] if "satscan_hub" in apps else []  # (01-12-2026) the line of the priority only when the coordination is installed; the priority itself is followed as before
    cm = "marstek_capacity_monitor" in apps
    unit_keys = [u for u in unit_keys if u]
    namen += [(capacity_name(u), cm) for u in unit_keys] + [(cycles_name(u), cm) for u in unit_keys] + [(NAAM_EV_LAADT, "hesc_v4" in apps)]
    items: list[dict[str, Any]] = []
    for naam, altijd in namen:
        eid = ems_map.get(naam)
        if not eid:
            if altijd:
                items.append({"naam": naam, "entiteit": "", "waarde": None, "kwaliteit": None, "status": "niet_gevonden", "contract_getal": False})
            continue
        state, a = get(eid)
        a = dict(a or {})
        cv = a.get("contract_versie")
        if not valid(state):
            status = "geen_waarde"
        elif a.get("kwaliteit") != "actueel":
            status = "niet_actueel"
        elif not contract_ok(cv):
            status = "contract"
        else:
            status = "ok"
        items.append({"naam": naam, "entiteit": eid, "waarde": None if not valid(state) else str(state).strip(), "kwaliteit": a.get("kwaliteit"), "status": status, "eigenaar": a.get("eigenaar")})
    return items


def voorrang_besluit(voorrang: dict[str, Any] | None, auto_laadt: bool) -> dict[str, Any]:
    """The rule for the batteries. ``voorrang``: ``lees_voorrang`` or None (not connected). ``auto_laadt``: Pro's own answer to "the car charges" (the fallback).
    thuisbatterij / beide: the batteries follow the plan even while the car charges (no stand-by); ev: stand-by as now when the car charges; geen: follow the plan but do not charge
    from the grid; no usable answer (or not connected): the rule as before, the car charges means stand-by.
    ev means "the car goes first WHEN it charges": only Pro's own answer (the car really charges, and the rule Auto laadt is on) holds the batteries.
    Before, ev held the batteries always, also with the car off and the rule off (reason auto_laadt while nothing charged)."""
    w = (voorrang or {}).get("waarde")
    if w in ("thuisbatterij", "beide"):
        return {"regel": "thuisbatterij" if w == "thuisbatterij" else "beide", "bron": "ems", "ev_charging": False, "geen_net": False}
    if w == "ev":
        return {"regel": "ev", "bron": "ems", "ev_charging": bool(auto_laadt), "geen_net": False}
    if w == "geen":
        return {"regel": "geen", "bron": "ems", "ev_charging": False, "geen_net": True}
    return {"regel": "eigen", "bron": "eigen", "ev_charging": bool(auto_laadt), "geen_net": False}


def voordeel(cash: Any, voorraad: Any = 0.0) -> float | None:
    """The shared benefit of one day is the amount of the window Opbrengst: the day ledger plus the value of the stored energy (``dagboek`` + ``dagboek_voorraad``), each in whole
    cents as the window gets them; also below 0."""
    try:
        return round(round(float(cash), 2) + round(float(voorraad or 0.0), 2), 2)
    except (TypeError, ValueError):
        return None


DAGEN_DELEN = 30  # the benefit of the last this many days is shared with ems.batterij.voordeel_vandaag


def _vergeleken(ledger: dict[str, list[float]], stock: dict[str, list[float]], today: str, vandaag: float | None) -> dict[str, float]:
    """The amount of every compared day. Today comes from the running day (``vandaag``, None = nothing compared yet), not from the ledger."""
    uit = {d: v[0] for d, v in ledger.items() if d < today and len(v) > 2 and v[2]}
    if vandaag is not None:
        uit[today] = vandaag
    return {d: b for d, v in uit.items() if (b := voordeel(v, (stock.get(d) or [0.0])[0])) is not None}


def voordeel_dagen(ledger: dict[str, list[float]], stock: dict[str, list[float]], today: str, vandaag: float | None) -> list[dict[str, Any]]:
    """The benefit per day of the last ``DAGEN_DELEN`` days (newest last): ``datum`` (ISO) and ``euro``. From Pro's own ledger (shadow.ledger and shadow.stock, own storage, not the recorder); only days that
    were compared."""
    out = _vergeleken(ledger, stock, today, vandaag)
    return [{"datum": d, "euro": out[d]} for d in sorted(out)[-DAGEN_DELEN:]]


def voordeel_totaal(ledger: dict[str, list[float]], stock: dict[str, list[float]], today: str, vandaag: float | None) -> dict[str, Any] | None:
    """The one shared total: every compared day in Pro's own ledger (own storage, all days), the sum of what the days show, plus today from the running day. ``vanaf`` = the first day that
    counts. None = nothing compared yet."""
    out = _vergeleken(ledger, stock, today, vandaag)
    if not out:
        return None
    return {"state": round(sum(out.values()), 2), "vanaf": min(out), "dagen_geteld": len(out)}


def plan_kwartieren(points: list[dict[str, Any]], nu_ts: float, tijd_tekst: Callable[[float], str]) -> list[dict[str, Any]]:
    """The plan per quarter from the quarter now to the end of the plan (= the end of the known prices): ``tijd`` (ISO, local, start of the quarter), ``stand`` (the plan letter: Z solar charging,
    H hold, O self-consumption, L charging from the grid, V feeding in), ``vermogen_w`` (expected battery power, + charging, - discharging), ``kwh`` (expected energy into (+) or out of (-) the battery in the quarter,
    on the grid side) and ``laadstand_pct`` (expected charge level at the end of the quarter)."""
    q0 = int(nu_ts // 900 * 900)
    out = []
    for p in sorted((p for p in points if isinstance(p, dict) and float(p.get("t", 0)) >= q0), key=lambda p: float(p["t"])):
        kwh = float(p.get("ac_in", 0.0) or 0.0) - float(p.get("ac_out", 0.0) or 0.0)
        out.append({"tijd": tijd_tekst(float(p["t"])), "stand": str(p.get("action") or ""), "vermogen_w": round(kwh / 0.25 * 1000), "kwh": round(kwh, 3),
                    "laadstand_pct": None if p.get("soc") is None else round(float(p["soc"]), 1)})
    return out


MONITOR = "marstek_capacity_monitor"
BATTERY_NAMES = ("ems.batterij.capaciteit_", "ems.batterij.cycli_")


def monitor_batteries(items: Iterable[tuple[str, dict[str, Any]]]) -> dict[str, set[str]]:
    """Battery id of Battery Capacity Pro -> the source sensors its shared values name (``bronnen``). ``items``: (entity id, attributes) of the sensors."""
    out: dict[str, set[str]] = {}
    for _eid, a in items:
        naam = str((a or {}).get("ems_naam") or "")
        for start in BATTERY_NAMES:
            if naam.startswith(start) and (a or {}).get("eigenaar") == MONITOR:
                bron = out.setdefault(naam[len(start):], set())
                bron.update(str(x.get("id")) for x in (a.get("bronnen") or []) if isinstance(x, dict) and x.get("id"))
    return out


def monitor_apparaten(items: Iterable[tuple[str, dict[str, Any]]]) -> dict[str, str]:
    """Battery id of Battery Capacity Pro -> the ``apparaat_id`` its shared values carry (the device of the battery in Home Assistant); only a real one ("geen" and
    empty are left out)."""
    out: dict[str, str] = {}
    for _eid, a in items:
        naam = str((a or {}).get("ems_naam") or "")
        dev = str((a or {}).get("apparaat_id") or "")
        for start in BATTERY_NAMES:
            if naam.startswith(start) and (a or {}).get("eigenaar") == MONITOR and dev and dev != "geen":
                out.setdefault(naam[len(start):], dev)
    return out


def battery_ids(units: Iterable[tuple[str, set[str], str]], monitor: dict[str, set[str]], device_of: Callable[[str], str], apparaten: dict[str, str] | None = None) -> dict[str, str]:
    """Unit key -> the monitor's battery id for the same battery. ``units``: (key, the sensors of the unit, its device id or ""); ``device_of``: entity id -> device id ("" unknown).
    (v1.2) First by the ``apparaat_id`` of the monitor's values (the device of the battery); then, for a monitor without it, by a sensor or a device the two have in common. Never by the name
    (``<b>``): two apps do not choose the same short name. A monitor battery that fits two units fits none."""
    units = list(units)
    apparaten = apparaten or {}
    out: dict[str, str] = {}
    for key, _ents, device in units:
        hits = [b for b, dev in sorted(apparaten.items()) if device and dev == device and b not in out.values()]
        if len(hits) == 1:
            out[key] = hits[0]
    for key, ents, device in units:
        if key in out:
            continue
        hits = [b for b, bron in sorted(monitor.items()) if b not in out.values() and b not in apparaten and (bron & ents or (device and any(device_of(e) == device for e in bron)))]
        if len(hits) == 1:
            out[key] = hits[0]
    return out


def capacity_name(unit_key: str) -> str:
    return f"ems.batterij.capaciteit_{str(unit_key).lower()}"


def cycles_name(unit_key: str) -> str:
    return f"ems.batterij.cycli_{str(unit_key).lower()}"


# ---- the two new calculations
def ruimte(units: list[dict[str, Any]], points: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Room in kWh until the target SoC of the plan; None when it cannot be told (no plan, or no battery with a known SoC).
    ``units``: dicts with key, soc (%), capacity_kwh, cutoff (%), soc_max (%); ``points``: the plan points (``soc`` = % of the usable range)."""
    pcts = [float(p["soc"]) for p in points if isinstance(p, dict) and isinstance(p.get("soc"), (int, float))]
    if not pcts:
        return None
    pct = max(pcts)
    per: dict[str, float] = {}
    cap_sum = doel_sum = 0.0
    for u in units:
        soc = u.get("soc")
        if not isinstance(soc, (int, float)):
            continue
        lo, hi, cap = float(u["cutoff"]), float(u["soc_max"]), float(u["capacity_kwh"])
        doel = lo + pct / 100.0 * (hi - lo)
        per[str(u["key"]).lower()] = round(max(0.0, (doel - float(soc)) / 100.0 * cap), 3)
        cap_sum += cap
        doel_sum += doel * cap
    if not per:
        return None
    return {"state": round(sum(per.values()), 3), "per_batterij": per, "doel_soc": round(doel_sum / cap_sum, 1) if cap_sum > 0 else None}


def waarde_opslaan_nu(points: list[dict[str, Any]], ruimte_kwh: float, rendement_pct: float, uur_van: Callable[[float], int] | None = None) -> dict[str, Any]:
    """ct/kWh that a kWh stored now saves later (see the module text). ``points``: plan points in time order, the first is the quarter now; ``uur_van``: timestamp -> local hour (for ``dure_uren``)."""
    eta = max(min(float(rendement_pct), 100.0), 0.0) / 100.0
    nu = points[0] if points else {}
    prijs_nu = float(nu.get("buy") or 0.0)
    uit = [p for p in points[1:] if float(p.get("ac_out") or 0.0) > 1e-9]
    kwh = sum(float(p["ac_out"]) for p in uit)
    if ruimte_kwh <= 1e-9 or kwh <= 0.0:
        return {"state": 0.0, "dure_uren": [], "dure_prijs": "geen", "rendement": round(eta * 100, 1), "prijs_nu": round(prijs_nu * 100, 2)}
    duur = sum(float(p["buy"]) * float(p["ac_out"]) for p in uit) / kwh
    van_net = float(nu.get("use") or 0.0) - float(nu.get("solar") or 0.0) > 1e-9
    waarde = duur * eta - (prijs_nu if van_net else 0.0)
    return {"state": round(max(0.0, waarde) * 100, 2), "dure_uren": sorted({uur_van(float(p["t"])) for p in uit}) if uur_van is not None else [], "dure_prijs": round(duur * 100, 2), "rendement": round(eta * 100, 1), "prijs_nu": round(prijs_nu * 100, 2)}


# ---- the price basis: every shared price or amount is the all-in price of an imported kWh (market price, supplier mark-up, energy tax, VAT)
def prijs_ontbreekt(contract: str, basis: str, opslag: float, belasting: float, btw: float, vast: float, dag: float, nacht: float) -> str:
    """What is missing to know the all-in price of an imported kWh; empty text = Pro knows it. The price per quarter (``prices.prices_split``) is, for a dynamic contract, the market price plus the mark-up of
    the supplier plus the energy tax, times (1 + VAT), unless the price source is already all-in; a fixed contract (or dual rate) is the price the user fills in. When the source is a bare market price
    and neither mark-up nor energy tax is filled in, the price Pro works with is the bare market price (with VAT): that is not what the user pays, so it is never shared as the price."""
    if contract == "vast":
        return "" if vast > 0 else "de vaste prijs per kWh is niet ingevuld"
    if contract == "dag_nacht":
        return "" if dag > 0 and nacht > 0 else "de dagprijs en de nachtprijs per kWh zijn niet ingevuld"
    if basis == "all-in":
        return ""
    if opslag <= 0 and belasting <= 0:
        return "de opslag van de leverancier en de energiebelasting zijn niet ingevuld (beide 0): de marktprijs alleen is niet de prijs die je betaalt"
    if btw <= 0:
        return "de btw is niet ingevuld"
    return ""


def _teruglever_regels(m: Any, dag: str, ct: Callable[[Any], float | None]) -> list[dict[str, Any]] | None:
    """(E2) How the feed-in price is made, per period from today on (``dag``, ISO): who reads this on 31 December knows the rules of 1 January too. One row per period in which the
    rules stay the same (the first one, ``vanaf`` None, counts now); read from the price model at noon of the first day of that period, no rule is written here. None = a feed-in price that does not follow the market price per quarter."""
    if m.contract != "dynamisch" or m.feed_basis not in ("markt", "markt_opslag", "afname_zonder_eb"):
        return None
    na = lambda d: (date.fromisoformat(d) + timedelta(days=1)).isoformat()  # noqa: E731
    modellen = (m, *((m.wissel or ())[1:]))
    grens = {m.wissel[0]} if m.wissel else set()  # the first days of a new period
    if m.feed_basis == "afname_zonder_eb":
        grens.add(na(SALDEREN_TOT))
        grens |= {d for x in modellen if x.fee_in_bonus and x.wettelijk_min for d in (x.wettelijk_min[0], na(x.wettelijk_min[1]))}
    vanaf = [max((d for d in grens if d <= dag), default=None), *sorted(d for d in grens if d > dag)]
    uit = []
    for i, d in enumerate(vanaf):
        local = datetime.combine(date.fromisoformat(d or dag), dtime(12), tijd.zone(m.time_zone))
        x = prices.van_dag(m, local)
        kaal, bonus = prices.zonder_btw(x, local), x.bonus_on and x.feed_in_bonus
        zon = x.bonus_auto and x.location is not None
        wet = x.wettelijk_min if kaal and x.wettelijk_min and x.wettelijk_min[0] <= local.date().isoformat() <= x.wettelijk_min[1] else None
        uit.append({"vanaf": d if i else None, "tot_en_met": (date.fromisoformat(vanaf[i + 1]) - timedelta(days=1)).isoformat() if i + 1 < len(vanaf) else None,
                    "btw": "excl" if kaal else "incl" if x.feed_basis == "afname_zonder_eb" else "geen",
                    "toeslag_ct": None if x.feed_basis == "markt" else ct(prices.toeslag(x, local)), "toeslag_alleen_bonustijd": kaal,
                    "bonus_pct": round(x.feed_in_bonus, 2) if bonus else None, "bonus_van": ("zonsopkomst" if zon else f"{x.bonus_from:02d}:00") if bonus else None,
                    "bonus_tot": ("zonsondergang" if zon else f"{x.bonus_to:02d}:00") if bonus else None, "bonus_max_kwh": (round(x.bonus_cap_kwh) or None) if bonus else None,
                    "salderen": bool(x.salder_tot) and local.date().isoformat() <= x.salder_tot, "ondergrens_pct": round(wet[2] * 100, 2) if wet else None})
    return uit


def energiecontract(m: Any, leverancier: Any, daluren: tuple[int, int], weekend: bool, eigen_gekozen: tuple[bool, bool] = (False, False)) -> tuple[str, dict[str, Any]]:
    """``ems.prijs.contract``: (kind of contract, the fields) from the price model Pro calculates with. Amounts in ct/kWh, VAT in percent. An amount that is 0 in the
    settings was not filled in (as in ``prijs_ontbreekt``): it is None, never 0; a field that does not belong to this kind of contract is None too (an old value of another contract is never shared).
    ``btw_per_veld``: "incl" / "excl" VAT, "geen" = Pro takes the amount as filled in and adds or removes no VAT (feed-in). Only reads: the prices themselves are made in ``prices.py``.

    Also: ``marktprijs_factor`` (purchase, dynamic only; 1.0 = no factor, shared as 1.0 like the factor of the feed-in), the time-dependent network tariff
    (``nettarief_*``, dynamic only: ``prices._split_calc`` does not add it to a fixed or dual rate price; off = the amounts and hours are None; ``nettarief_tot`` can be "24:00") and whether an own
    price sensor is in use (any contract): ``eigen_prijssensor_*`` = Pro takes its prices from it NOW, ``..._gekozen`` = the user chose one (``eigen_gekozen``: purchase, feed-in). Only true or
    false, never which sensor. Chosen but listing no prices ahead (or not readable yet): chosen true, in use false, because Pro then calculates the price itself.

    (E2) The fields hold what counts TODAY: from 1-1-2027 the profile Zonneplan has the add-on without VAT (1.65 ct) and ``btw_per_veld.teruglevering`` "excl". ``teruglevering_regels`` =
    the rules per period (``_teruglever_regels``), ``teruglevering_nu`` = whether saldering and the bonus still have room in the year that runs now (true or false, no kWh)."""
    def ct(v: float | None) -> float | None:
        return None if v is None or abs(v) < 1e-9 else round(v * 100, 3)

    dyn, dn = m.contract == "dynamisch", m.contract == "dag_nacht"
    net = dyn and bool(m.net_on)
    nu = datetime.fromtimestamp(time.time(), tijd.zone(m.time_zone))
    regels = _teruglever_regels(m, nu.date().isoformat(), ct)
    t: dict[str, Any] = {"soort": "vast", "prijs_ct": None, "toeslag_ct": None, "factor": None, "opslag_pct": None, "bonus_pct": None}
    if dyn:
        t["soort"] = m.feed_basis
        if m.feed_basis == "vast":
            t["prijs_ct"] = ct(m.fixed_feed_in)
        else:
            if m.feed_basis == "maandindex":
                t["prijs_ct"] = ct(m.feed_monthly)
            else:
                t["factor"] = round(m.factor_sell, 4)
            if m.feed_basis in ("markt_opslag", "afname_zonder_eb"):
                t["toeslag_ct"] = ct(prices.toeslag(m, nu))
            t["opslag_pct"] = round(m.feed_in_markup, 2) or None
            t["bonus_pct"] = (round(m.feed_in_bonus, 2) or None) if m.bonus_on else None
    elif m.fixed_follows:
        t.update(soort="volgt_markt", factor=round(m.fixed_factor, 4), toeslag_ct=ct(m.fixed_add))
    else:
        t["prijs_ct"] = ct(m.feed_in_price)
    return m.contract, {
        "eenheid_bedragen": "ct/kWh", "prijsbasis": PRIJSBASIS,
        "leverancier": str(leverancier or "").strip() or None,
        "btw_pct": round(m.vat * 100, 2) or None,
        "energiebelasting_ct": ct(m.energy_tax) if dyn else None, "opslag_ct": ct(m.storage_fee) if dyn else None,
        "prijs_vast_ct": ct(m.price_fixed) if m.contract == "vast" else None, "prijs_dag_ct": ct(m.price_day) if dn else None, "prijs_nacht_ct": ct(m.price_night) if dn else None,
        "daluren_van": f"{daluren[0]:02d}:00" if dn else None, "daluren_tot": f"{daluren[1]:02d}:00" if dn else None, "daluren_weekend": bool(weekend) if dn else None,
        "teruglevering": t,
        "btw_per_veld": {"energiebelasting_ct": "excl", "opslag_ct": "excl", "prijs_vast_ct": "incl", "prijs_dag_ct": "incl", "prijs_nacht_ct": "incl",
                         "teruglevering": "excl" if dyn and prices.zonder_btw(m, nu) else "incl" if dyn and m.feed_basis == "afname_zonder_eb" else "geen", "nettarief_hoog_ct": "excl", "nettarief_laag_ct": "excl"},
        "marktprijs_factor": round(m.factor_buy, 4) if dyn else None,
        "nettarief_aan": net if dyn else None, "nettarief_hoog_ct": ct(m.net_hi) if net else None, "nettarief_laag_ct": ct(m.net_lo) if net else None,
        "nettarief_van": f"{m.net_from:02d}:00" if net else None, "nettarief_tot": f"{m.net_to:02d}:00" if net else None,
        "eigen_prijssensor_inkoop": m.own_buy is not None, "eigen_prijssensor_teruglevering": m.own_sell is not None,
        "eigen_prijssensor_inkoop_gekozen": bool(eigen_gekozen[0]), "eigen_prijssensor_teruglevering_gekozen": bool(eigen_gekozen[1]),
        "teruglevering_regels": regels,
        "teruglevering_nu": None if regels is None else {"salderen": prices.salderen(m, nu), "bonus": bool(m.bonus_on and m.feed_in_bonus) and not (m.bonus_cap_kwh > 0 and m.ytd_kwh >= m.bonus_cap_kwh)}}


_GEEN_INHOUD = ("ems_naam", "eenheid", "eenheid_bedragen", "prijsbasis", "btw_per_veld", "energiecontract_versie",  # what describes the fields, not the contract itself
                "eigen_prijssensor_inkoop", "eigen_prijssensor_teruglevering",  # (1.2.0) the state of now: it changes when a sensor fails and comes back; the choice of the user (``..._gekozen``) counts
                "teruglevering_nu")  # (1.2.0) the room that is left changes by itself in the course of the year


def energiecontract_versie(oud_soort: Any, oud: dict[str, Any], soort: str, nieuw: dict[str, Any]) -> int:
    """The number of the contract of the user: 1 for the first one, one higher only when the kind or a field really differs from the last shared contract (which is stored, so it survives a restart). Not
    ``contract_versie``: that is by the agreement for shared data between SatScan apps always the text "1.1" (the version of the way of sharing). A field an older version of Pro did not share yet is no change."""
    n = oud.get("energiecontract_versie")
    if oud_soort is None or not isinstance(n, int):
        return 1
    anders = soort != oud_soort or any(k in oud and oud[k] != v for k, v in nieuw.items() if k not in _GEEN_INHOUD)
    return n + 1 if anders else n


def prijs_nu(points: list[dict[str, Any]], nu_ts: float, tijd_tekst: Callable[[float], str]) -> dict[str, Any] | None:
    """The all-in price of the quarter now in ct/kWh and, in ``prijs_volgende_kwartieren``, the same price for every quarter from the quarter now through the end of the known prices (today and, once it
    is known, tomorrow): ``tijd`` (ISO, local) and ``prijs`` (ct/kWh). ``points``: ``t`` and ``buy`` (EUR/kWh, what an imported kWh costs: ``prices.price_series``), in time order. Only quarters from the quarter
    that holds ``nu_ts`` count; None when that quarter has no price (nothing is shared then: never the price of another quarter)."""
    q0 = int(nu_ts // 900 * 900)
    pts = sorted((p for p in points if isinstance(p, dict) and p.get("buy") is not None and float(p["t"]) >= q0), key=lambda p: float(p["t"]))
    if not pts or int(float(pts[0]["t"])) != q0:
        return None
    return {"state": round(float(pts[0]["buy"]) * 100, 2), "prijs_volgende_kwartieren": [{"tijd": tijd_tekst(float(p["t"])), "prijs": round(float(p["buy"]) * 100, 2)} for p in pts]}


# ---- one shared datum: its value, quality and health, with the behaviour of the agreement for shared data between SatScan apps
NOG_GEEN = "geen"  # the state of the benefit of today while the new day has no figure yet (a state is never None)
REDEN_NIEUWE_DAG = "nieuwe_dag"
REDENEN_VOORDEEL = {REDEN_NIEUWE_DAG: {"nl": "Nieuwe dag: er is nog geen kwartier vergeleken.", "en": "New day: no quarter has been compared yet.", "de": "Neuer Tag: noch keine Viertelstunde verglichen."}}
NIEUWE_DAG_S = 2100  # two quarters (one that may be incomplete and the first whole one) and five minutes of slack


def nieuwe_dag(nu: float, dag_begin: float, gestart: float) -> bool:
    """Is it still normal that today has no figure? Shortly after the start of the local day, or after a restart around that moment."""
    begin = max(dag_begin, gestart) if dag_begin - 900 < gestart < dag_begin + NIEUWE_DAG_S else dag_begin
    return 0 <= nu - begin < NIEUWE_DAG_S


class Eenheid:
    """The state of one shared datum. ``update`` = a new value (gezond), ``blokkeer`` = a source is gone (the last value stays, niet-actueel, geblokkeerd),
    ``faal`` = Pro itself failed (the last value stays, bron_tot onbekend, gefaald), ``herstel`` = after a restart the stored value is passed on (overgeslagen)."""

    def __init__(self, key: str, defn: dict[str, Any] | None = None, reken_s: int | None = None) -> None:
        self.key = key
        self.defn = defn or DEFS[key]  # (v1.2) a datum per battery has its own definition (``profiel_delen``)
        self.reken_s = reken_s or CADANS[0]  # the pace Pro works it out at (seconds), never slower than it is shared
        self.waarde: Any = None
        self.extra: dict[str, Any] = {}
        self.laatst_berekend: str | None = None
        self.bron_tot: str = "onbekend"
        self.kwaliteit = "niet-actueel"
        self.gebeurtenis = "bootstrap"
        self.status = "geblokkeerd"
        self.fout = "nog geen waarde"
        self.uitvoering: str | None = None
        self.succes: str | None = None
        self.duur: float | str = "n.v.t."
        self.aantal = 0
        self.ooit = False  # a valid value was there once
        self.laatste_fout: dict[str, str] | None = None  # (1.1.0) the last reason this datum was not healthy, with the moment it started; kept when it is healthy again and over a restart
        self._fout_open = False  # the datum is in a fault now (a new moment is only written when a new fault starts or the reason changes)

    def _noteer_fout(self, tekst: str, nu: str) -> None:
        if not self._fout_open or not self.laatste_fout or self.laatste_fout.get("tekst") != tekst:
            self.laatste_fout = {"tijd": nu, "tekst": tekst}
        self._fout_open = True

    @property
    def ems_naam(self) -> str:
        return self.defn["ems_naam"]

    def update(self, waarde: Any, extra: dict[str, Any], bron_tot: str, nu: str, duur: float, gebeurtenis: str = "regulier") -> None:
        eerste = not self.ooit
        self.waarde, self.extra, self.ooit = waarde, dict(extra), True
        self.laatst_berekend = self.uitvoering = self.succes = nu
        self.bron_tot, self.kwaliteit, self.gebeurtenis = bron_tot, "actueel", ("bootstrap" if eerste and gebeurtenis == "regulier" else gebeurtenis)
        self.status, self.fout, self.duur, self.aantal = "gezond", "geen", round(duur, 3), 1
        self._fout_open = False

    def blokkeer(self, reden: str, nu: str) -> None:
        self.uitvoering, self.kwaliteit, self.status, self.fout, self.aantal = nu, "niet-actueel", "geblokkeerd", reden, 0
        self._noteer_fout(reden, nu)
        if self.gebeurtenis in ("herstel", "bootstrap"):
            self.gebeurtenis = "regulier" if self.ooit else self.gebeurtenis

    def leeg(self, extra: dict[str, Any], bron_tot: str, nu: str, duur: float) -> None:
        """Healthy, but there is no figure of today yet: no amount, ``niet-actueel`` so that no app counts it."""
        self.update(NOG_GEEN, extra, bron_tot, nu, duur)
        self.kwaliteit = "niet-actueel"

    def oude_dag(self, vandaag: str) -> None:
        """The amount of an earlier day never stays in the place of that of today."""
        if self.key == "voordeel_vandaag" and self.ooit and str(self.laatst_berekend or "")[:10] != vandaag:
            self.waarde = NOG_GEEN

    def faal(self, fout: str, nu: str) -> None:
        self.uitvoering, self.bron_tot, self.kwaliteit, self.status, self.fout, self.aantal = nu, "onbekend", "niet-actueel", "gefaald", fout, 0
        self._noteer_fout(fout, nu)

    def herstel(self, d: dict[str, Any] | None, nu: str) -> None:
        """After a restart: the stored value is passed on unchanged (``gebeurtenis herstel``, health ``overgeslagen``); without one nothing changes."""
        lf = (d or {}).get("laatste_fout")
        if isinstance(lf, dict) and lf.get("tekst"):
            self.laatste_fout = {"tijd": str(lf.get("tijd") or ""), "tekst": str(lf["tekst"])}
        if not d or d.get("waarde") is None:
            return
        self.waarde, self.extra, self.ooit = d["waarde"], dict(d.get("extra") or {}), True
        self.laatst_berekend, self.bron_tot, self.succes = d.get("laatst_berekend"), str(d.get("bron_tot") or "onbekend"), d.get("succes")
        self.kwaliteit, self.gebeurtenis, self.status, self.fout, self.uitvoering, self.aantal, self.duur = "niet-actueel", "herstel", "overgeslagen", "geen", nu, 0, "n.v.t."

    def to_dict(self) -> dict[str, Any]:
        return {"waarde": self.waarde, "extra": self.extra, "laatst_berekend": self.laatst_berekend, "bron_tot": self.bron_tot, "succes": self.succes, "laatste_fout": self.laatste_fout}

    @property
    def beschikbaar(self) -> bool:
        """``unavailable`` only when there never was a valid value (the agreement for shared data between SatScan apps); the state is never None otherwise."""
        return self.ooit and self.waarde is not None

    def verouderd(self, nu_ts: float, laatst_ts: float | None) -> bool:
        return laatst_ts is None or nu_ts - laatst_ts > LEEFTIJD_MAX_CADANS * self.reken_s

    def uitkomst(self, berekening_id: str, versie: str, bronnen: list[dict[str, Any]], nu: str) -> dict[str, Any]:
        """The sensor section: ``state`` and the attributes (contract attributes + ``ems_naam`` + ``eenheid`` + the own extensions); no other attribute."""
        extra = {"ems_naam": self.ems_naam, "eenheid": self.defn["eenheid"], **self.extra}
        c = contract.canon(berekening_id=berekening_id, versie=versie, eigenaar=EIGENAAR, cadans_s=CADANS[0], cadans_tekst=CADANS[1], bronnen=bronnen, bron_tot=self.bron_tot,
                           kwaliteit=self.kwaliteit, gebeurtenis=self.gebeurtenis, laatst_berekend=self.laatst_berekend or nu, extra=extra)
        return {"state": self.waarde if self.beschikbaar else None, **extra, **c}

    def gezondheid(self, nu: str) -> dict[str, Any]:
        h = contract.health(status=self.status, uitvoering=self.uitvoering or nu, succes=self.succes or "onbekend", duur=self.duur, aantal=self.aantal, fout=self.fout,
                            omschrijving=self.defn["tekst"], eigenaar=EIGENAAR, domein=self.defn.get("domein", DOMEIN), levensloop="draft", gebeurtenis=self.gebeurtenis)
        h["ems_naam"] = self.ems_naam
        h["uitbreidingen"] = ["ems_naam"]
        return h
