"""Four shared values: the check of the installation, the report, the capacity window and the advice window. Nothing is worked out twice: every figure comes from the
same view or the same function as the screen and the report of Pro. Pure functions: no Home Assistant in here (ems_deler.py reads and keeps the values up to date)."""
from __future__ import annotations

import re
from html import unescape
from typing import Any

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import controle_teksten as ct, report, vensterteksten as vt
except ImportError:  # pragma: no cover
    import controle_teksten as ct  # type: ignore[no-redef]
    import report  # type: ignore[no-redef]
    import vensterteksten as vt  # type: ignore[no-redef]

LANGS = ("nl", "en", "de")
RIJEN_MAX = 10


def _d(v: Any) -> dict[str, Any]:
    return v if isinstance(v, dict) else {}


def _l(v: Any) -> list[Any]:
    return v if isinstance(v, list) else []


def _num(v: Any, n: int = 2) -> float | None:
    try:
        return None if v is None or isinstance(v, bool) else round(float(v), n)
    except (TypeError, ValueError):
        return None


def _drie(t: tuple[str, str, str]) -> dict[str, str]:
    return dict(zip(LANGS, t))


def _plat(html: Any) -> str:
    """The text of a cell of the report, without the markup."""
    return unescape(re.sub(r"<[^>]+>", "", str(html).replace("<br>", " "))).strip()


# ---- 1. the check of the installation
def controle(rijen: list[dict[str, Any]], batterijen: list[str], sinds: dict[str, str]) -> tuple[int, list[dict[str, Any]]]:
    """``rijen``: the rows of installatiecheck (the window "Controleer mijn installatie", same order). ``batterijen``: the ids of the batteries in the order of the adapter (mt1, mt2): the battery
    rows come in that order, the name the user gave a battery is not shared. ``sinds``: id -> time Pro itself saw this colour begin (empty when not known)."""
    uit: list[dict[str, Any]] = []
    i, b = -1, ""
    for r in rijen:
        soort, code = str(r.get("onderdeel")), str(r.get("code"))
        naam = ct.naam(soort) or dict.fromkeys(LANGS, soort)
        oid = soort
        if soort in ("batterij", "fase") and code != "geen_batterij":
            if soort == "batterij":
                i += 1
                b = batterijen[i] if i < len(batterijen) else f"mt{i + 1}"
            oid = f"{soort}_{b}"
            naam = {t: f"{v} · {b.upper()}" for t, v in naam.items()}
        kleur = str(r.get("kleur"))
        uit.append({"id": oid, "naam": naam, "kleur": kleur, "tekst": ct.tekst(soort, code), "oplossen": ct.oplossen(soort, code) if kleur in ("oranje", "rood") else None, "sinds": sinds.get(oid)})
    return sum(1 for x in uit if x["kleur"] in ("oranje", "rood")), uit


# ---- 2. the report
def _kolom(kid: str, naam: tuple[str, str, str], eenheid: str | None = None, decimalen: int | None = None) -> dict[str, Any]:
    return {"id": kid, "naam": _drie(naam), "eenheid": eenheid, "decimalen": decimalen}


TREND = ("trend", "trend", "Trend")
K_PERIODE = [_kolom("trend", TREND), None, _kolom("netverschil", ("netverschil", "grid", "Netz"), "EUR", 2), _kolom("opslag", ("opslag", "storage", "Speicher"), "EUR", 2), _kolom("totaal", ("totaal", "total", "Gesamt"), "EUR", 2)]
K_KERN = [_kolom("dag", ("dag", "day", "Tag")), _kolom("trend", TREND), _kolom("binnen_50w", ("binnen ±50 W", "within ±50 W", "innerhalb ±50 W"), "%", 0), _kolom("binnen_100w", ("binnen ±100 W", "within ±100 W", "innerhalb ±100 W"), "%", 0),
          _kolom("pieken", ("pieken > 300 W", "peaks > 300 W", "Spitzen > 300 W"), None, 0), _kolom("hoofdoorzaak", ("hoofdoorzaak", "main cause", "Hauptursache")), _kolom("bewust", ("bewust afnemen", "import on purpose", "Bezug mit Absicht"), "%", 0),
          _kolom("meer_dan_nom", ("meer dan Nul op de Meter", "more than Zero Grid", "mehr als Null am Zähler"), "EUR", 2)]
K_UUR = [_kolom("uur", ("uur", "hour", "Stunde")), _kolom("oordeel", ("oordeel", "rating", "Bewertung")), _kolom("binnen_50w", ("±50 W", "±50 W", "±50 W"), "%", 1), _kolom("gem_net", ("gem. net", "avg grid", "Ø Netz"), "W", 1),
         _kolom("pieken", ("pieken", "peaks", "Spitzen"), None, 0), _kolom("schommelingen", ("schomm.", "swings", "Schwank."), None, 0), _kolom("plan", ("plan", "plan", "Plan")), _kolom("auto", ("auto", "car", "Auto")),
         _kolom("toestand", ("toestand", "state", "Zustand")), _kolom("leerstap", ("leerstap", "step", "Schritt"))]
K_BAT = [_kolom("batterij", ("batterij", "battery", "Batterie")), _kolom("max_laden", ("max laden", "max charge", "max Laden"), "W", 0), _kolom("max_ontladen", ("max ontladen", "max discharge", "max Entladen"), "W", 0),
         _kolom("bruikbaar", ("bruikbaar", "usable", "Nutzbar"), "kWh", 2), _kolom("laagste", ("laagste", "lowest", "Niedrigste"), "%", 0), _kolom("hoogste", ("hoogste", "highest", "Höchste"), "%", 0),
         _kolom("pro_doet", ("Pro doet", "Pro does", "Pro tut")), _kolom("gestuurd", ("gestuurd", "steered", "gesteuert")), _kolom("celtemperatuur", ("celtemperatuur", "cell temperature", "Zelltemperatur"), "°C", 1)]
K_REGELS = [_kolom("naam", ("onderdeel", "item", "Punkt")), _kolom("waarde", ("waarde", "value", "Wert"))]


def _periodes(rijen: list[dict[str, Any]], sleutel: str, label: tuple[str, str, str], telling: tuple[str, str, str], n: str) -> dict[str, Any]:
    """Per month or per day: the rows of the report itself (``merged_days`` / ``_group``), newest first, at most ten; the total over everything the report holds."""
    uit = [[g[sleutel], report.trend_code(g["total"], rijen[i + 1]["total"] if i + 1 < len(rijen) else None), g[n], round(g["cash"], 2), round(g["stock"], 2), round(g["total"], 2)] for i, g in enumerate(rijen[:RIJEN_MAX])]
    kolommen = [_kolom("periode", label), K_PERIODE[0], _kolom("aantal", telling, None, 0), *K_PERIODE[2:]]
    som = lambda k: round(sum(g[k] for g in rijen), 2)  # noqa: E731
    return {"soort": "tabel", "kolommen": kolommen, "rijen": uit, "totaal": ["totaal", None, sum(g[n] for g in rijen), som("cash"), som("stock"), som("total")]}


def rapport(data: dict[str, Any], meta: dict[str, Any]) -> list[dict[str, Any]]:
    """The parts of the report that are shared. ``data`` and ``meta``: exactly what the report page gets (``report.render_html``), so the figures are the same."""
    vang: dict[str, dict[str, Any]] = {}
    for taal in LANGS:
        vang[taal] = {}
        report.render_html(data, {**meta, "lang": taal}, vang[taal])
    data = report._zonder_namen(data)  # noqa: SLF001 - as the page: no names of users
    titel = lambda sid: {t: vang[t]["titels"].get(sid, "") for t in LANGS}  # noqa: E731 - the headings of the page itself
    deel = lambda sid, inhoud: {"id": sid, "titel": titel(sid), **inhoud}  # noqa: E731
    uit = []

    shadow = _d(data.get("shadow"))
    per_taal = {t: {i: (lbl, html) for i, lbl, html in vang[t]["samenvatting"]} for t in LANGS}
    regels = []
    for i in per_taal["nl"]:
        naam = {t: per_taal[t][i][0] for t in LANGS}
        waarde: Any = {t: _plat(per_taal[t][i][1]) for t in LANGS}
        if i in ("dit_contractjaar", "dit_kalenderjaar"):
            naam = {t: f"{naam[t]} (EUR)" for t in LANGS}
            waarde = _num(vang["nl"]["contractjaar_eur"])
        elif i == "vergeleken":
            naam = {t: f"{naam[t]} (/96)" for t in LANGS}
            waarde = None if shadow.get("vergeleken") is None else int(shadow.get("vergeleken") or 0)
        elif i == "aantekening" and not waarde["nl"]:
            continue
        regels.append([naam, waarde])
    uit.append(deel("summary", {"soort": "regels", "kolommen": K_REGELS, "rijen": regels, "totaal": None}))

    days = report.merged_days(_d(data.get("total")))
    if days:
        uit.append(deel("months", _periodes(report._group(days, lambda d: d[:7]), "k", ("maand", "month", "Monat"), ("dagen", "days", "Tage"), "n")))  # noqa: SLF001
        uit.append(deel("days", _periodes(days, "d", ("dag", "day", "Tag"), ("kwartieren", "quarters", "Viertelst."), "q")))

    oorzaak = lambda c: _drie(report.CAUSE_TXT[c]) if c in report.CAUSE_TXT else None  # noqa: E731
    kern = report.core_rows(_l(_d(data.get("uitvoering")).get("nom_dagen")), days)[:RIJEN_MAX]
    uit.append(deel("core", {"soort": "tabel", "kolommen": K_KERN, "totaal": None, "rijen": [
        [r["dag"], None if r["p50"] is None else report.trend_code(r["p50"], r["ouder"]), r["p50"], r["p100"], None if r["pieken"] is None else int(r["pieken"]), oorzaak(str(r["oorzaak"])) if r["pieken"] else None, r["bewust"], _num(r["meer"])]
        for r in kern]}))

    uren = _d(_d(data.get("nom_leren")).get("nom_uren"))
    woord = lambda tabel, k: _drie(tabel[k]) if k in tabel else (k or None)  # noqa: E731
    uit.append(deel("nomhist", {"soort": "tabel", "kolommen": K_UUR, "totaal": None, "rijen": [
        [str(h.get("uur") or ""), woord(report.OORDEEL_TXT, str(h.get("oordeel") or "")), _num(h.get("p50"), 1), _num(h.get("gem_w"), 1), int(h.get("pieken") or 0), int(h.get("sw") or 0), h.get("plan") or None, bool(h.get("ev")),
         woord(report.TOESTAND_TXT, str(h.get("toestand") or "")), h.get("leerstap") or None]
        for h in (_l(uren.get("uren"))[:RIJEN_MAX] if uren.get("aan") else [])]}))

    units = [u for u in _l(_d(data.get("live")).get("eenheden")) if isinstance(u, dict)]
    if units:
        uit.append(deel("batteries", {"soort": "tabel", "kolommen": K_BAT, "totaal": None, "rijen": [
            [str(u.get("id") or "").upper(), _num(u.get("max_laden_w"), 0), _num(u.get("max_ontladen_w"), 0), _num(u.get("bruikbaar_kwh")), _num(u.get("soc_min_eigen", u.get("soc_min")), 0), _num(u.get("soc_max"), 0),
             u.get("actie") or None, bool(u.get("gestuurd")), _num(u.get("temp_c"), 1) if u.get("temp_sensor") else None] for u in units[:RIJEN_MAX]]}))

    werking = {t: vang[t]["werking"] for t in LANGS}
    regels = [[{t: werking[t][i][0] for t in LANGS}, {t: _plat(werking[t][i][1]) for t in LANGS}] for i in range(len(werking["nl"]))]
    regels += [[dict.fromkeys(LANGS, k.replace("_health", "").replace("_", " ")), {t: f"{st or '–'} · {ok or '–'}" for t in LANGS}] for k, st, ok in vang["nl"]["rekeneenheden"]]
    uit.append(deel("runtime", {"soort": "regels", "kolommen": K_REGELS, "rijen": regels, "totaal": None}))
    return uit


# ---- 3. the capacity window
def capaciteit(a: dict[str, Any]) -> tuple[float | None, dict[str, Any]]:
    """``a``: the attribute 'capaciteit' of the total sensor, the one the window Capacity draws. Value: what is available now (kWh)."""
    perioden, totalen = {}, {}
    geteld = _d(a.get("geteld"))
    for soort, rijen in _d(a.get("perioden")).items():
        aantallen = _l(geteld.get(soort))
        perioden[soort] = [{"periode": c[0], "nodig_kwh": _num(c[8] if c[8] is not None else c[3]), "beschikbaar_kwh": _num(c[9] if c[9] is not None else (c[7][0] + c[7][1]) / 2), "ideaal_kwh": c[3],
                            "dagen_geteld": aantallen[i] if i < len(aantallen) else None} for i, c in enumerate(rijen)]
        t = _d(_d(a.get("totalen")).get(soort))
        if t:
            totalen[soort] = {"nodig_kwh_per_dag": _num(t.get("nodig_gem")), "ideaal_kwh": a.get("optimaal"), "ideaal_dagen": a.get("dagen") if a.get("optimaal") else None,
                              "opgebracht_eur": _num(t.get("opgebracht")), "mogelijk_eur": _num(t.get("mogelijk")), "benut_pct": t.get("benut_pct")}
    n, b = int(a.get("dagen") or 0), _num(a.get("beschikbaar"))
    if a.get("status") == "te_weinig_dagen":
        zin = vt.drie(vt.CAPACITEIT["weinig"], n=n, min=int(a.get("min_dagen") or 7))
    elif b is None:
        zin = None
    else:
        zin = vt.drie(vt.CAPACITEIT["f4"], b=vt.getal(b, 1), o=vt.getal(float(a.get("nodig_gem") or 0), 1))
    return b, {"beschikbaar_kwh": b, "perioden": perioden, "totalen": totalen, "slotzin": zin}


# ---- after a start : is something gone that was there?
def _gevuld(x: Any, pad: tuple[Any, ...], tel: dict[tuple[Any, ...], int]) -> None:
    """How many figures and texts there are, per place: per part of the report and per column, whatever the row."""
    if isinstance(x, dict):
        for k, v in x.items():
            _gevuld(v, (*pad, x.get("id"), k), tel)
    elif isinstance(x, (list, tuple)):
        for i, v in enumerate(x):
            if isinstance(v, (list, tuple)):  # a row: its cells by column
                for j, cel in enumerate(v):
                    _gevuld(cel, (*pad, j), tel)
            else:
                _gevuld(v, pad, tel)
    elif x is not None and str(x).strip() not in ("", "-", "–", "—"):
        tel[pad] = tel.get(pad, 0) + 1


def armer(oud: Any, nieuw: Any) -> bool:
    """The new value misses something the old one had."""
    a: dict[tuple[Any, ...], int] = {}
    b: dict[tuple[Any, ...], int] = {}
    _gevuld(oud, (), a)
    _gevuld(nieuw, (), b)
    return any(b.get(k, 0) < n for k, n in a.items())


# ---- 4. the advice window
def advies(plan: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    """``plan``: the attributes of the plan sensor, the ones the window Advice reads. Value: the number of advices with something to change (an orange dot in the window)."""
    le, adv = _d(plan.get("leren")), _d(plan.get("advies"))
    dagen = le.get("dagen")
    staat = str(le.get("staat") or "lerend")
    x = min(int(dagen or 0) + 1, 7 if staat == "grof" else 3)
    stand = vt.drie(vt.ADVIES["izKlaar"] if staat == "prima" else vt.ADVIES["izGrof"] if staat == "grof" else vt.ADVIES["izNogLeren"], x=x)
    rijen, aantal = [], 0
    ps = _d(adv.get("prijsverschil"))
    if ps.get("status"):  # as the window: only then the line is shown
        a = _num(ps.get("advies"), 0)
        aantal += 1 if ps.get("afwijking") and a is not None else 0
        rijen.append({"naam": _drie(vt.ADVIES["izSpreadNaam"]), "nu": _num(ps.get("nu"), 0), "advies": a, "eenheid": "ct", "waarom": _drie(vt.ADVIES["izGeen7"] if a is None else vt.ADVIES["izSpreadSub"])})
    pct = adv.get("betrouwbaarheid")
    if pct is not None:
        rijen.append({"naam": _drie(vt.ADVIES["izMargeNaam"]), "nu": _num(adv.get("marge_nu")), "advies": None, "eenheid": "kWh", "waarom": vt.drie(vt.ADVIES["izMargeWhy"], p=pct)})
    profiel = _l(le.get("profiel"))
    return aantal, {"leren": {"stand": staat, "tekst": stand, "dagen_geleerd": dagen, "sinds": le.get("gestart"), "betrouwbaarheid_pct": le.get("betrouwbaarheid")},
                    "adviezen": rijen, "huisverbruik_per_uur": profiel if len(profiel) == 24 else []}
