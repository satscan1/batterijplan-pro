"""The block "Gegevens voor de maker" of the window Iets melden (no Home Assistant imports): what Pro adds to a bug report, anonymously.

The rule is a list of what IS allowed, never a list of what is forbidden. Every field is written out in ``blok`` and passes one of the filters below: a number, a yes or no, a moment, a version, or a word
that stands in a table of Pro itself. Whatever does not fit the filter is not passed on: a free text becomes nothing, or the fixed word "anders" / "eigen invoer". So a name, an entity id, an address, a serial
number or a token cannot come through, also not in a field where nobody expected it.

It uses what Pro already has (the data of the sensors and the report). Nothing is asked from a device, and Pro never sends anything itself: the user reads the block and sends it."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Iterable

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import batteries, const as C, leveranciers, meldingen, pricesrc, profielen, settings as S, weet
except ImportError:  # pragma: no cover
    import batteries  # type: ignore[no-redef]
    import const as C  # type: ignore[no-redef]
    import leveranciers  # type: ignore[no-redef]
    import meldingen  # type: ignore[no-redef]
    import pricesrc  # type: ignore[no-redef]
    import profielen  # type: ignore[no-redef]
    import settings as S  # type: ignore[no-redef]
    import weet  # type: ignore[no-redef]

ANDERS, EIGEN = "anders", "eigen invoer"
VOOR_S, NA_S = 15 * 60, 10 * 60  # what is shown around the moment of the report
MAX_METINGEN, MAX_ACTIES, MAX_FOUTEN, KWARTIEREN = 60, 40, 10, 16
MAX_BATTERIJEN = 9
MAX_TEKENS = 30_000  # of the block as json: far below the 65,536 characters of a message on GitHub, together with the text of the user

# The words Pro itself uses for a reason, a state or a check. A word that is not in this list is written as "anders" (the test compares it with the code, so a new reason is not forgotten).
WOORDEN = frozenset("""
actueel niet_actueel niet-actueel ontbreekt onbekend geen eigen ems berekend automatisch model batterij integratie pro
groen oranje rood grijs ok aan uit
geen_sensor geen_meting geen_prijzen contract_onvolledig geen_voorspelling niet_ingesteld geen_batterij niet_leesbaar niet_stuurbaar zelf_toegevoegd fase_onbekend geen_toestel
sturen schaduw start op_pauze laden_net laden_zon zelfverbruik verkopen stand_by nom ontladen vasthouden rust laden stop charge discharge terugleveren leeg vol auto_laadt
eerst_leeg ruimte slijtage doorgeschoven bewaarniveau fase_ontlasten zeer_goed uitstekend weinig
afnamegrens auto_huis auto_onbekend auto_uit_batterij exportgrens geen_eenheid leverancier_nu geen_netmeting geen_plan niet_gestuurd piek_reserve proefstap regel_laden regel_ontladen regel_terugleveren regel_vasthouden
soc_boven soc_onbekend soc_onder terugleverprijs_negatief vasthouden_zon verkoop_soc voorrang_geen zon_terug bewaard offline ontlast stroomuitval
ander_stuurt ander_stuurt_vast stapel geen_besturing
lerend afgesteld gemeten meten goed redelijk rustig zon wolken avond koken p1_1 p1_5 p1_10 p1_30 traag snel
gezond overgeslagen geblokkeerd fout plan
regulier wijziging
geen_laadplan geen_waarde gefaald ontwerp te_warm uitval niet_gevonden
laadt terug houdt te_klein wint_niets anders
straks wacht bezig opnieuw morgen laden_verkeerd ontladen_verkeerd laden_niets ontladen_niets stopt_niet geweigerd
""".split()) | frozenset(k for t in meldingen.NIET_GESTUURD.values() for k in t)
ONDERDELEN = frozenset(("p1", "prijs", "zon", "batterij", "fase", "meldingen", "ems"))
BRONNEN = frozenset(("net", "zon", "laadpaal", "huis", "laadsessie", "voorrang", "prijs", "zonvoorspelling", *(f"batterij_mt{i}" for i in range(1, MAX_BATTERIJEN + 1))))
SOORTEN = frozenset(("commando", "blokkade", "modus", "vrijgave", "wacht", "instelling", "auto_batterij", "afwezig_achteraf", "fasetest", "volgt_niet", "onderhoud", "zelfcontrole", "vermogen"))
# the fixed sentences Pro itself writes in the log of actions (whole, never a part of one)
ACTIE_TEKSTEN = frozenset(("batterij deed niet wat gevraagd was", "sturen gestart", "sturen gestopt", "sturen gestopt, niets geschreven", "weer vanzelf na 30 rustige minuten", "mag Pro weer sturen: ja", "mag Pro weer sturen: nee", "iets anders stuurt", "batterij weg", "batterij terug", "leverancier stuurt", "leverancier klaar", "batterij ongeldig", "batterij weer geldig",
                           "laden kan niet", "ontladen kan niet", "levert meer dan gevraagd", "volgt Pro niet", "opdracht opnieuw geschreven", "auto uit thuisbatterij", "afwezig achteraf", "reserve vannacht", "fasetest gestart", "fasetest afgebroken", "geen uitslag",
                           "fase 1 gevonden", "fase 2 gevonden", "fase 3 gevonden", "onderhoudslading: batterij loopt leeg", "onderhoudslading: batterij gaat vol", "onderhoudslading: klaar",
                           "zelfcontrole gestart", "zelfcontrole afgebroken", "zelfcontrole goed", "zelfcontrole niet goed", "zelfcontrole zonder uitslag",
                           "ingesteld vermogen gemeten", "ingesteld vermogen niet gemeten"))
DIENSTEN = frozenset(("number.set_value", "select.select_option", "switch.turn_on", "switch.turn_off")) | frozenset(str(d) for p in profielen.PROFILES for d in p.diensten.values())
STANDEN = frozenset(("enable", "disable", "stop", "charge", "discharge", "on", "off")) | frozenset(str(o) for p in profielen.PROFILES for o in p.opties.values())
NIVEAUS = frozenset(("WARNING", "ERROR", "CRITICAL"))
FOUTSOORTEN = frozenset("""AttributeError AssertionError KeyError IndexError TypeError ValueError ZeroDivisionError RuntimeError TimeoutError OSError ConnectionError ImportError ModuleNotFoundError NameError
RecursionError UnicodeDecodeError JSONDecodeError HomeAssistantError ServiceNotFound ServiceValidationError ConfigEntryNotReady UpdateFailed CancelledError OverflowError StopIteration LookupError MemoryError""".split())
ACTIES = frozenset("LZOVH")
_VERSIE = re.compile(r"v?\d{1,4}(\.\d{1,4}){0,2}([.-]?(a|b|rc|beta|dev)\d{0,3})?", re.IGNORECASE)  # at most three numbers: an IP address has four
BESTANDEN = frozenset(p.name for p in Path(__file__).parent.glob("*.py"))  # the files of Pro itself (read once, while the module is loaded)
_OPDRACHT = re.compile(r"(?:MT[1-9]: )?(stop|charge|discharge|rust) (\d{1,5}) W")


def _platforms(o: Any, diep: int = 0) -> Iterable[str]:
    """Every integration that stands in the tables of Pro (batteries, prices)."""
    for a in ("platforms", "alt_platforms"):
        yield from (str(x) for x in getattr(o, a, None) or () if isinstance(x, str))
    if diep < 3:
        if isinstance(o, dict):
            o = tuple(o.values())
        if isinstance(o, (tuple, list, frozenset, set)):
            for x in o:
                yield from _platforms(x, diep + 1)


INTEGRATIES = frozenset(p for m in (batteries, profielen, pricesrc) for v in list(vars(m).values()) if not isinstance(v, type) for p in _platforms(v)) | frozenset(batteries.TCP_CONTROL) | frozenset(weet.DSMR_SLEUTELS) | weet.TUSSENLAAG | frozenset((
    "homewizard", "dsmr", "dsmr_reader", "p1_monitor", "plugwise", "youless", "slimmelezer", "enphase_envoy", "solaredge", "solaredge_local", "goodwe", "growatt_server", "huawei_solar", "sma", "fronius", "solax", "solis",
    "shelly", "tuya", "mqtt", "modbus", "esphome", "zha", "rest", "command_line", "easee", "wallbox", "zaptec", "ocpp", "goecharger", "alfen_wallbox", "peblar", "tesla_wall_connector", "solcast_solar", "forecast_solar",
    "open_meteo_solar_forecast", "energy", "hacs", "nordpool"))  # the usual ones for a grid meter, solar and a charger; another one is "andere integratie"
MODELLEN = frozenset(p.label() for p in batteries.alle_profielen())  # from the same function as the name on the screen: with the version the user named ("Marstek Venus E v1"), or "(versie onbekend)"
PROFIELEN = frozenset(p.key for p in batteries.alle_profielen())
ZELF = "eigen"  # the key of a device the user described (profielen.custom_profile): brand and model are a text of the user


# ---- the filters: a value comes out clean, or not at all
def getal(v: Any, lo: float, hi: float, d: int = 0) -> float | int | None:
    """A real number between two limits; never a text (a text of digits can be a phone or a serial number)."""
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v or not lo <= v <= hi:
        return None
    return round(v) if d == 0 else round(float(v), d)


def janee(v: Any) -> bool | None:
    return v if isinstance(v, bool) else None


def uit(v: Any, toegestaan: Iterable[str], anders: str | None = ANDERS) -> str | None:
    """A word from a table; another text becomes ``anders`` (None = left out), and nothing at all stays nothing."""
    if v is None or v == "":
        return None
    return str(v) if isinstance(v, str) and v in toegestaan else anders


def model(pi: dict[str, Any]) -> str | None:
    """The brand, model and version as Pro shows them. A device the user described is only "eigen invoer"; a known profile with a brand the device gives itself gets the name of the profile in the table."""
    if pi.get("key") == ZELF:
        return EIGEN
    p = profielen.by_key(pi["key"]) if isinstance(pi.get("key"), str) else None
    return uit(pi.get("label"), MODELLEN, p.label() if p is not None else ANDERS)


def versie(v: Any) -> str | None:
    return v if isinstance(v, str) and len(v) <= 16 and _VERSIE.fullmatch(v) else None


def integratie(v: Any) -> str | None:
    """The integration (its technical name); the text "Name (platform)" of the report counts too, only the platform is used."""
    m = re.search(r"\(([a-z0-9_]{2,40})\)$", v) if isinstance(v, str) else None
    return uit(m.group(1) if m else v, INTEGRATIES, "andere integratie")


def moment(v: Any, nu: float) -> int | None:
    """A moment as whole seconds before (-) or after (+) the report was made: that says enough."""
    return None if getal(v, nu - 40 * 86400, nu + 4 * 86400) is None else round(v - nu)


def _d(v: Any) -> dict[str, Any]:
    return v if isinstance(v, dict) else {}


def _l(v: Any) -> list[Any]:
    return list(v) if isinstance(v, (list, tuple)) else []


def _vol(v: Any) -> Any:
    """Leave out what is not known."""
    if isinstance(v, dict):
        w = {k: _vol(x) for k, x in v.items()}
        return {k: x for k, x in w.items() if x is not None and x != {} and x != []}
    if isinstance(v, list):
        return [_vol(x) if isinstance(x, dict) else x for x in v]
    return v


def _eenheid(v: Any) -> str | None:
    return v.upper() if isinstance(v, str) and re.fullmatch(r"mt[1-9]", v, re.IGNORECASE) else None


# ---- the parts
def _instellingen(inst: dict[str, Any], standaard: dict[str, Any]) -> dict[str, Any]:
    """Every setting that differs from the standard. A chosen sensor, a date and a free text only say that something is filled in."""
    out: dict[str, Any] = {}
    for d in S.SETTING_DEFS:
        if d.runtime or d.opt == C.CONF_SUPPLIER or d.opt not in inst:
            continue
        v, s = inst.get(d.opt), standaard.get(d.opt)
        if v == s or (v in (None, "") and s in (None, "")):
            continue
        if d.platform == "switch":
            w: Any = janee(v)
        elif d.platform == "number":
            w = getal(v, -1e6, 1e6, 5)
        elif d.platform == "select":
            w = uit(v, C.SELECT_OPTIONS.get(d.key, ()), ANDERS)
        else:
            w = "eigen sensor gekozen" if d.text_kind == "sensor" and v else "ingevuld" if v else "leeg"
        if w is not None:
            out[d.key] = w
    return out


def _batterij(u: dict[str, Any], grens: dict[str, Any], prof: dict[str, Any], w: dict[str, Any], opdracht: dict[str, Any], niet: Any, versies: dict[str, Any]) -> dict[str, Any]:
    pi = _d(prof.get("profiel_info"))
    platform = integratie(prof.get("integratie"))
    return {
        "batterij": _eenheid(u.get("id")), "profiel": uit(pi.get("key"), PROFIELEN | {ZELF}), "model": model(pi), "integratie": platform,
        "integratie_versie": versie(versies.get(platform or "")), "firmware": versie(w.get("firmware")),
        "capaciteit_kwh": getal(u.get("capaciteit_kwh"), 0, 1000, 2), "bruikbaar_kwh": getal(u.get("bruikbaar_kwh"), 0, 1000, 2), "lading_pct": getal(u.get("soc"), 0, 100, 1),
        "vermogen_w": getal(u.get("vermogen_w"), -1e5, 1e5), "gevraagd_w": getal(u.get("doel_w"), -1e5, 1e5), "max_laden_w": getal(u.get("max_laden_w"), 0, 1e5), "max_ontladen_w": getal(u.get("max_ontladen_w"), 0, 1e5),
        "laagste_pct": getal(u.get("soc_min"), 0, 100, 1), "hoogste_pct": getal(u.get("soc_max"), 0, 100, 1), "laagste_van_batterij_pct": getal(grens.get("soc_min_batterij"), 0, 100, 1),
        "waarden_uit": {k: uit(v, WOORDEN) for k, v in _d(grens.get("bron")).items() if k in ("soc_min", "soc_max", "standby_w", "capaciteit_kwh", "max_laden_w", "max_ontladen_w", "rendement")},
        "rendement_pct": getal(_d(grens.get("rendement")).get("waarde"), 0, 100, 1), "temperatuur_c": getal(u.get("temp_c"), -40, 100, 1), "temperatuursensor": janee(u.get("temp_sensor")),
        "gestuurd": janee(u.get("gestuurd")), "niet_gestuurd_reden": uit(niet or (prof.get("reden_niet") if u.get("gestuurd") is False else None), WOORDEN), "actie": uit(u.get("actie"), WOORDEN), "reden": uit(opdracht.get("reden"), WOORDEN),
        **({"zelfcontrole": {"stand": uit(z.get("stand"), WOORDEN), "uitkomst": uit(z.get("code") or None, WOORDEN),
                             "gevraagd_gemeten_w": [[getal(x, -1e5, 1e5) for x in b[:2]] for b in _l(z.get("blokken"))[:5] if isinstance(b, list)]}} if (z := _d(prof.get("zelfcontrole"))) else {}),
    }


def _bronnen(rijen: list[Any], extra: dict[str, Any], versies: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for r in rijen:
        r = _d(r)
        soort = uit(r.get("soort"), BRONNEN, None)
        if soort is None:
            continue
        x = _d(extra.get(soort))
        p = integratie(x.get("platform"))
        oud = getal(x.get("leeftijd_s"), 0, 1e8)
        out.append({"soort": soort, "integratie": p, "integratie_versie": versie(versies.get(p or "")), "herkomst": uit(r.get("herkomst"), WOORDEN), "kwaliteit": uit(r.get("kwaliteit"), WOORDEN), "terugval": janee(r.get("terugval")),
                    "leeftijd_s": oud if oud is not None else None if getal(r.get("leeftijd_min"), 0, 1e6) is None else round(r["leeftijd_min"] * 60)})
    return out


def _actie(r: list[Any], nu: float) -> dict[str, Any] | None:
    """One line of the log of actions: the moment, the kind and what stands in the tables. Never the entity, and never a text as it is."""
    r = [*r, *[None] * 7][:7]
    soort, t = uit(r[1], SOORTEN, None), moment(r[0], nu)
    if soort is None or t is None:
        return None
    out: dict[str, Any] = {"s": t, "soort": soort, "batterij": _eenheid(r[6])}
    if soort == "commando":
        m = _OPDRACHT.fullmatch(r[5]) if isinstance(r[5], str) else None
        out.update(dienst=uit(r[2], DIENSTEN), waarde=getal(r[4], -1e5, 1e5) if not isinstance(r[4], str) else uit(r[4], STANDEN), opdracht=f"{m.group(1)} {int(m.group(2))} W" if m else None)
    elif soort == "instelling":
        out["instelling"] = uit(r[2], {d.key for d in S.SETTING_DEFS} | {d.opt for d in S.SETTING_DEFS} | ACTIE_TEKSTEN)
    elif isinstance(r[2], str):
        out["wat"] = [r[2]] if r[2] in ACTIE_TEKSTEN else [uit(x, WOORDEN) for x in r[2].removeprefix("was: ").split(",") if x][:4]
    return out


def _meting(p: list[Any], nu: float) -> dict[str, Any] | None:
    """One point of the measurements: net, solar, house, and per battery what Pro asked and what it gave (W; + is charging, - is discharging)."""
    p = [*p, *[None] * 13][:13]
    t = moment(p[0], nu)
    if t is None:
        return None
    w = lambda v: getal(v, -1e6, 1e6)  # noqa: E731
    return {"s": t, "net_w": w(p[1]), "zon_w": w(p[2]), "huis_w": w(p[3]), "gevraagd_w": [w(x) for x in _l(p[11])[:MAX_BATTERIJEN]], "geleverd_w": [w(x) for x in _l(p[6])[:MAX_BATTERIJEN]]}


def _fout(f: dict[str, Any], nu: float) -> dict[str, Any] | None:
    """A warning or fault of Pro: which file and line, which kind and how often. The text itself is not passed on: with the version, the file and the line the maker finds it."""
    if f.get("bestand") in (None, ""):
        return None
    return {"s": moment(f.get("tijd"), nu), "niveau": uit(f.get("niveau"), NIVEAUS), "bestand": uit(f.get("bestand"), BESTANDEN), "regel": getal(f.get("regel"), 1, 99999), "soort": uit(f.get("soort"), FOUTSOORTEN), "aantal": getal(f.get("aantal"), 1, 1e6)}


def blok(inv: dict[str, Any]) -> dict[str, Any]:
    """The block, never longer than ``MAX_TEKENS``: when it is, fewer measurements (spread over the same time) and fewer actions."""
    b = _blok(inv)
    while len(json.dumps(b, ensure_ascii=False)) > MAX_TEKENS and (len(b.get("metingen", ())) > 4 or len(b.get("acties", ())) > 4):
        b["metingen"], b["acties"] = b.get("metingen", [])[::2], b.get("acties", [])[: max(2, len(b.get("acties", ())) // 2)]
        b["ingekort"] = True
    return b


def _blok(inv: dict[str, Any]) -> dict[str, Any]:
    """The whole block. ``inv``: data (the data of the coordinator), instellingen, standaard, nu and moment (seconds), ha_versie, kaart (build numbers), versie, vorige_versie, gestart (seconds since the start),
    bron_extra {source: {platform, leeftijd_s}}, integratie_versies {integration: version}, fouten [{tijd, niveau, bestand, regel, soort, aantal}]."""
    data, inst, nu = _d(inv.get("data")), _d(inv.get("instellingen")), float(inv["nu"])
    m = getal(inv.get("moment"), nu - 40 * 86400, nu + 60)
    toen = nu if m is None else float(inv["moment"])
    plan, live, uitv, bron = (_d(data.get(k)) for k in ("plan", "live", "uitvoering", "bronnen"))
    versies, gev, wt = _d(inv.get("integratie_versies")), _d(bron.get("gevonden")), _d(bron.get("weet"))
    prof = {str(r.get("unit")): r for r in _l(gev.get("batterij_profielen")) if isinstance(r, dict) and r.get("unit")}
    opdr = {str(x.get("id")): x for x in _l(uitv.get("eenheden")) if isinstance(x, dict)}
    niet = {str(x.get("id")): x.get("reden") for x in _l(_d(uitv.get("sturing")).get("niet")) if isinstance(x, dict)}
    lev, kw, fase, nl = inst.get(C.CONF_SUPPLIER), _d(inv.get("kaart")), _d(data.get("fasebewaking")), _d(uitv.get("nom_leren"))
    van, tot = toen - VOOR_S, toen + NA_S
    rond = [p for p in _l(live.get("historie")) if isinstance(p, (list, tuple)) and p and getal(p[0], van, tot) is not None]
    stap = max(1, -(-len(rond) // MAX_METINGEN))
    acties = [a for a in (_actie(list(r), nu) for r in _l(data.get("acties_log")) if isinstance(r, (list, tuple)) and r and getal(r[0], van, tot) is not None) if a][:MAX_ACTIES]
    pts = [p for p in _l(plan.get("punten")) if isinstance(p, (list, tuple)) and len(p) >= 8]
    prijs, pv = _d(wt.get("prijs")), _d(plan.get("prijsverschil_nu"))
    land = uit(gev.get("land"), {str(x) for x in C.COUNTRIES})
    ems = _d(bron.get("ems"))
    oude = versie(inv.get("vorige_versie"))
    return _vol({
        "versies": {"pro": versie(inv.get("versie")), "home_assistant": versie(inv.get("ha_versie")), "kaart": sorted({v for v in kw.values() if isinstance(v, str) and re.fullmatch(r"[0-9a-f]{8}", v)})[:10]},
        "start": {"uren_sinds_start": getal(None if getal(inv.get("gestart"), 0, 1e9) is None else inv["gestart"] / 3600, 0, 1e5, 1), "net_bijgewerkt": oude is not None and oude != inv.get("versie"), "vorige_versie": oude},
        "gemeld_s": round(toen - nu),
        "contract": {"land": land, "leverancier": "geen profiel" if not lev else uit(lev, leveranciers.PROFIELEN, EIGEN), "soort": uit(inst.get(C.CONF_CONTRACT), C.CONTRACTS), "vlaanderen": janee(inst.get(C.CONF_FLANDERS)),
                     "prijsbron": uit(prijs.get("bron_soort"), WOORDEN), "prijs_per": {900: "kwartier", 3600: "uur"}.get(_d(plan.get("prijsbron_info")).get("stap_s"))},
        "aansluiting": {"fasen": uit(inst.get(C.CONF_PHASES), C.SELECT_OPTIONS[C.CONF_PHASES]), "zekering_a": getal(fase.get("zekering_a"), 0, 500), "zekering_gekozen": janee(fase.get("gekozen")), "meting_per_fase": janee(fase.get("meting"))},
        "batterijen": [_batterij(u, _d(data.get(f"grenzen_{str(u.get('id')).lower()}")), _d(prof.get(str(u.get("id")))), _d(_d(wt.get("batterijen")).get(str(u.get("id")))), _d(opdr.get(str(u.get("id")))), niet.get(str(u.get("id"))), versies)
                       for u in _l(live.get("eenheden"))[:MAX_BATTERIJEN] if isinstance(u, dict)],
        "bronnen": _bronnen(_l(bron.get("bronnen")), _d(inv.get("bron_extra")), versies),
        "controle": [{"onderdeel": uit(x.get("onderdeel"), ONDERDELEN), "kleur": uit(x.get("kleur"), WOORDEN), "uitkomst": uit(x.get("code"), WOORDEN)} for x in _l(bron.get("check")) if isinstance(x, dict)],
        "sturen": {"gevraagd": uit(uitv.get("stuurmodus"), WOORDEN), "actief": uit(uitv.get("actief"), WOORDEN), "blokkades": [uit(x, WOORDEN) for x in _l(uitv.get("blokkades"))][:10], "nu": uit(uitv.get("state"), WOORDEN),
                   "redenen": [uit(x, WOORDEN) for x in _l(uitv.get("redenen"))][:10], "gevraagd_w": getal(uitv.get("setpoint_w"), -1e6, 1e6)},
        "regels": {x["regel"]: {"aan": janee(x.get("aan")), "nu": uit(x.get("nu"), ACTIES), "anders": uit(x.get("anders_actie"), ACTIES), "verschil_eur": getal(x.get("verschil_eur"), -1e4, 1e4, 4)}
                   for x in _l(uitv.get("regels")) if isinstance(x, dict) and x.get("regel") in C.RULE_KEYS},
        "afwijkend_van_standaard": _instellingen(inst, _d(inv.get("standaard"))),
        "ems": {"aan": janee(ems.get("aan")), "gevonden": janee(ems.get("gevonden")), "stand": uit(_d(ems.get("ems_status")).get("kleur"), WOORDEN),
                "delen": {x["key"]: uit(x.get("status"), WOORDEN) for x in _l(ems.get("eenheden")) if isinstance(x, dict) and x.get("key") in EMS_DELEN}},
        "nul_op_de_meter": {"leren": uit(nl.get("toestand"), WOORDEN), "kwaliteit": uit(nl.get("woord"), WOORDEN), "dagen_geleerd": getal(nl.get("dagen_geleerd"), 0, 1e5), "tempo_s": getal(nl.get("tempo_s"), 0, 1e4, 1), "reactie_s": getal(nl.get("reactie_s"), 0, 1e4, 1),
                            "waarden": {k: getal(_d(nl.get("waarden")).get(k), -1e4, 1e4, 3) for k in ("nom_kp", "nom_ki", "nom_kd", "nom_hysterese_w")}, "fout_w": getal(_d(uitv.get("nom")).get("fout_w"), -1e6, 1e6)},
        "verbruik_leren": {"betrouwbaarheid_pct": getal(_d(plan.get("leren")).get("betrouwbaarheid"), 0, 100)},
        "plan": {"gemaakt_s": moment(plan.get("berekend"), nu), "kwaliteit": uit(plan.get("kwaliteit"), WOORDEN), "geen_plan": True if plan.get("geen_prijzen") or not pts else None,
                 "reden": {"soort": uit(pv.get("soort"), WOORDEN), "verschil_ct": getal(pv.get("verschil_ct"), -1e4, 1e4, 1), "nodig_ct": getal(pv.get("nodig_ct"), -1e4, 1e4, 1), "genoeg": janee(pv.get("genoeg"))},
                 "kwartieren": [{"s": moment(p[0], nu), "inkoop_ct": getal(p[1] * 100 if getal(p[1], -100, 100, 6) is not None else None, -1e4, 1e4, 1), "actie": uit(p[6], ACTIES), "lading_kwh": getal(p[7], 0, 1e4, 2)} for p in pts[:KWARTIEREN]]},
        "acties": acties,
        "metingen": [x for x in (_meting(list(p), nu) for p in rond[::stap]) if x],
        "metingen_er_niet_meer": True if not rond else None,
        "fouten": [x for x in (_fout(_d(f), nu) for f in _l(inv.get("fouten"))[:MAX_FOUTEN]) if x],
    })


EMS_DELEN = frozenset(("plan", "voordeel_vandaag", "voordeel_totaal", "ruimte", "waarde_opslaan_nu", "prijs_nu", "prijs_contract", "vrij_voor_auto"))
