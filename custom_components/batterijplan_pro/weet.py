"""What Pro knows for CERTAIN about the parts of the installation, as the quiet second line under a setting (v1.2.0 point J).

The rule: only what comes from a sensor, the integration, the device registry or a measurement of Pro itself. What Pro does not know is simply NOT in the result: never null, 0, "-", a default or an
estimate. The result holds data only, no sentences and no translated words; the card makes the text in the language of the user. Moments are ISO texts with the offset of the time zone of Home Assistant.
Never in the result: serial numbers, meter identification, MAC or IP addresses, EAN codes, names people gave to things, locations (``tekst`` and ``merk_model`` guard that).

The shape, with the origin of every field:
  meter         merk, model     device registry: the device of the chosen grid meter (else of the own measurement); not for a bare reader board (the maker of the chip says nothing about the meter)
                tempo_s         measured by Pro (``TempoMeter``: at least 31 readings, the last one at most 10 minutes ago); never the pace that belongs to the profile
                dsmr            "5.0": the version sensor of the same device (``DSMR_SLEUTELS``)
                dsmr_uit        true: that sensor exists, but its integration keeps it switched off (the button Aanzetten may switch it on)
                dsmr_bezig      true: just switched on after the button, Home Assistant is loading the integration again
  zon           kwp, kwp_bron   "eigen": filled in by the user (``zon_kwp``); "voorspelling": the power every roof of the forecast IN USE was set up with (``kwp_voorspelling``)
                kwp_voorstel    the same number, only while the user filled in nothing: to propose, Pro never fills in the setting itself
                hoogste_w, hoogste_datum   Pro does not keep these yet: not filled
  voorspelling  bron            the name of the integration the forecast in use comes from
                vandaag_kwh, morgen_kwh    sum of the forecast as it came in (before Pro's own adjustment); only a day that is complete in it
                bijgewerkt      the moment the source itself reports (Solcast: ``last_updated``); never the moment Pro read it
                trefzekerheid_pct          Pro does not keep this yet: not filled
  batterijen    per unit key: merk, model, firmware   device registry, unless a reader board stands between (then the type Pro recognised or the user described, and no firmware)
                capaciteit_kwh  what the battery's own sensor or the user says; never the capacity that belongs to the type or the default
                koppeling       the name of the integration that reads this battery
                fase            measured with the test or chosen by the user
                reactie_s       measured by Pro (``ReactieMeter``: at least 5 jumps); never the default of the connection
  auto          naam            make and model of the charger from the device registry; never the name of the device
                laadt, vermogen_w          the car rule and the charger power it uses now; without a measurement neither of them
  prijs         bron_soort      "integratie", "eigen" (a sensor of the user) or "ems"
                bron            the name of the source, for "integratie"
                tot             the end of the last quarter in the price list (dynamic contract only)
  aansluiting   fasen           1 or 3: the phase sensors of the meter itself, never the choice of the user
                hoogste_a       Pro does not keep this yet: not filled
  meldingen     laatste         the kind of the last message handed to at least one phone without an error (Pro cannot see whether it appeared there): a key of ``meldingen.SOORTEN`` or "dag"; it says what the message was about (a problem, or that it is over)
                tijd            when it was sent. The test message does not count; the text and the phone are never kept
  systeem       versie          the version that runs now
                backup          when Pro's latest back-up was made
                apps            the apps that are there while the EMS connection is on

The calculation functions know nothing of Home Assistant; ``Weet`` at the end reads the registries and states through the coordinator. A fault gives an empty result and one line in the log."""
from __future__ import annotations

import logging
import math
import re
import time
from datetime import date, datetime, timedelta, tzinfo
from typing import Any, Iterable

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import ems_koppeling, ems_status, fasegrens, prices, pricesrc, profielen, sources, tijd
    from .const import CONF_SOLAR_KWP, VERSION, unit_opt
except ImportError:  # pragma: no cover
    import ems_koppeling  # type: ignore[no-redef]
    import ems_status  # type: ignore[no-redef]
    import fasegrens  # type: ignore[no-redef]
    import prices  # type: ignore[no-redef]
    import pricesrc  # type: ignore[no-redef]
    import profielen  # type: ignore[no-redef]
    import sources  # type: ignore[no-redef]
    import tijd  # type: ignore[no-redef]
    from const import CONF_SOLAR_KWP, VERSION, unit_opt  # type: ignore[no-redef]

_LOGGER = logging.getLogger(__name__)

VERVERS_S = 60.0  # the registries are looked at once a minute at most
VERVERS_BEZIG_S = 5.0  # shortly after the button Aanzetten: the version must show as soon as it is there
TEMPO_OUD_S = 600.0  # without a reading for this long the measured pace says nothing about now
BE_VERSIE = re.compile(r"^50(\d)\d\d$")
NL_VERSIES = frozenset({"2.2", "3.0", "4.0", "4.2", "5.0"})  # the known versions of the Dutch P1 specification; any other number is not shown

# The DSMR version sensor per P1 integration: platform -> (keys of the Dutch version, keys of the Belgian version). Only what was found in the source of the integration (22-12-2026).
# Not in the table, because no version sensor was found in their source: P1 Monitor, Plugwise, YouLess. The DSMR integration of Home Assistant has none for a Dutch meter, only the choice made at its set-up.
DSMR_SLEUTELS: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "homewizard": (("dsmr_version",), ()),  # home-assistant/core, components/homewizard/sensor.py: key smr_version, translation_key dsmr_version; a whole number (50)
    "dsmr": ((), ("belgium_version_information",)),  # home-assistant/core, components/dsmr/sensor.py: translation_key belgium_version_information, Belgian meters only, off by default; "50217"
    "dsmr_reader": (("dsmr_version",), ()),  # home-assistant/core, components/dsmr_reader/definitions.py: translation_key dsmr_version, off by default; already divided by 10 (5.0); its sensors have no device
    "zonneplan_one": (("dsmr_version",), ()),  # fsaris/home-assistant-zonneplan-one, const.py: translation_key dsmr_version
    # esphome/esphome, components/dsmr/text_sensor.py: p1_version and p1_version_be. An ESPHome entity has no translation key, only the name its maker gave: "DSMR Version" and "DSMR Version Belgium" in
    # every SlimmeLezer file (zuidwijk/dsmr), "dsmr_p1_version" in the ESPHome documentation. Compared as a whole name, never on the word "version" alone.
    "esphome": (("dsmr_version", "p1_version", "dsmr_p1_version"), ("dsmr_version_belgium", "p1_version_be")),
}
AUTO_W = 100.0  # from this power on a car takes something (the same line the engine uses for a charger meter that disagrees)
DSMR_ZONDER_APPARAAT = frozenset({"dsmr_reader"})  # these sensors belong to no device: look among the sensors of the same config entry

CHIPMAKERS = frozenset({"espressif", "raspberry pi", "beken", "realtek", "lightning semi", "nordic", "libretiny"})  # the device is a bare reader board: this is not the make of the meter or the battery
TUSSENLAAG = frozenset({"template", "group", "min_max", "filter", "statistics", "derivative", "integration", "utility_meter"})  # a calculated sensor: the integration says nothing about the source
NAAM_ALS_MODEL = frozenset({"wallbox"})  # home-assistant/core, components/wallbox/entity.py: the "model" is the name the user gave the charger


# ---- helpers
def _num(x: Any) -> float | None:
    if x is None or isinstance(x, bool):
        return None
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def _plat(x: Any) -> str:
    """Letters and digits only, lower case, words joined by ``_``."""
    return re.sub(r"[^a-z0-9]+", "_", str(x or "").lower()).strip("_")


def _iso(ts: float, zone: tzinfo) -> str:
    return datetime.fromtimestamp(ts, zone).isoformat()


def _moment(x: Any) -> str | None:
    """An ISO moment as it came in, None when it is not one (or says no time zone)."""
    try:
        d = x if isinstance(x, datetime) else datetime.fromisoformat(str(x).replace("Z", "+00:00"))
    except ValueError:
        return None
    return d.isoformat() if d.tzinfo is not None else None


def _gevuld(**velden: Any) -> dict[str, Any]:
    """Only the fields that are known."""
    return {k: v for k, v in velden.items() if v is not None and v != "" and v != [] and v != {}}


_LEEG = frozenset({"", "unknown", "unavailable", "none", "null", "n/a", "na", "-", "onbekend", "unbekannt", "generic"})
_GEHEIM = (
    re.compile(r"\d{6,}"),  # a serial number, a meter number
    re.compile(r"(?i)[0-9a-f]{2}(?:[:-][0-9a-f]{2}){5}"),  # a MAC address
    re.compile(r"(?i)\b(?=[0-9a-f]*[a-f])(?=[0-9a-f]*\d)[0-9a-f]{8,}\b"),  # the same without separators, or a part of it
    re.compile(r"@"),  # an e-mail address
    re.compile(r"(?i)\b(?:s/?n|serial|serienummer|seriennummer|ean|mac|imei)\b"),
)
_IP = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")


def tekst(x: Any, eigen: Iterable[Any] = (), ip: bool = True) -> str | None:
    """A make, model or version that may be shown, or None. A text that holds anything that can point at this one device is dropped as a whole, never cut: a long run of digits, a MAC or IP address, an
    e-mail address, the word serial number, or one of the identifications of the device itself (``eigen``). ``ip`` False: a version such as 1.2.3.4 looks like an IP address and is not one."""
    s = re.sub(r"\s+", " ", str(x if x is not None else "")).strip()
    if s.lower() in _LEEG or len(s) > 60:
        return None
    if any(p.search(s) for p in _GEHEIM) or ip and _IP.search(s):
        return None
    if sum(c.isdigit() for c in s) >= 9 or any(sum(c.isdigit() for c in w) >= 5 for w in re.findall(r"[A-Za-z0-9]{10,}", s)):
        return None
    kaal = re.sub(r"[^a-z0-9]+", "", s.lower())
    for e in eigen:
        k = re.sub(r"[^a-z0-9]+", "", str(e or "").lower())
        if len(k) >= 4 and k in kaal:
            return None
    return s


def eigen_nummers(device: Any) -> list[str]:
    """Everything in the registry that identifies this one device: the serial number, and the identifiers and connections that hold digits (an identifier can also be a plain word such as the model)."""
    out = [str(getattr(device, "serial_number", None) or "")]
    for groep in (getattr(device, "identifiers", None) or (), getattr(device, "connections", None) or ()):
        for paar in groep:
            out += [str(d) for d in list(paar)[1:] if sum(c.isdigit() for c in str(d)) >= 3]
    return [x for x in out if x]


def merk_model(device: Any) -> dict[str, str]:
    """{"merk", "model"} of a device from the registry, as far as they may be shown; {} for a bare reader board."""
    if device is None or str(getattr(device, "manufacturer", None) or "").strip().lower() in CHIPMAKERS:
        return {}
    nrs = eigen_nummers(device)
    return _gevuld(merk=tekst(getattr(device, "manufacturer", None), nrs), model=tekst(getattr(device, "model", None), nrs))


# ---- 1 the grid meter
def dsmr_versie(x: Any) -> str | None:
    """The version as people know it: 50, "50", 50.0 and "5.0" -> "5.0"; 42 -> "4.2"; the Belgian 50217 -> "5.0.2". None for everything else.
    The Belgian number is XXXYY: XXX the version of the DSMR P1 specification, YY the version of the e-MUCS specification (Fluvius, e-MUCS P1 v1.7.1, section 3.3, example 50215)."""
    s = "" if x is None or isinstance(x, bool) else str(x).strip()
    be = BE_VERSIE.match(re.sub(r"\.0+$", "", s))
    if be:
        return f"5.0.{be.group(1)}"
    m = re.match(r"^(\d)(?:\.(\d)|(\d)(?:\.0+)?)$", s)
    v = f"{m.group(1)}.{m.group(2) or m.group(3)}" if m else ""
    return v if v in NL_VERSIES else None


def dsmr_sleutel(platform: str, rij: dict[str, Any]) -> str:
    """The key of the table this sensor carries, "" for any other sensor. ``rij``: translation_key, unique_id, original_name."""
    sleutels = {k for groep in DSMR_SLEUTELS.get(platform, ()) for k in groep}
    if platform != "esphome":
        k = str(rij.get("translation_key") or "")
        return k if k in sleutels else ""
    uid = re.split(r"text_sensor[-/]", str(rij.get("unique_id") or "").split("@")[0])  # <mac>-text_sensor-<name> or <mac>/<n>/text_sensor/<name>
    return next((k for k in (_plat(uid[-1]) if len(uid) > 1 else "", _plat(rij.get("original_name"))) if k in sleutels), "")


def dsmr_zoek(rijen: list[dict[str, Any]], platform: str, belgie: bool = False) -> tuple[str | None, str]:
    """(the version or None, the sensor that may be switched on or ""). ``rijen``: the sensors of the device of the meter {entity_id, translation_key, unique_id, original_name, uit, waarde}; ``uit`` is ""
    for a sensor that is on, else who switched it off. Only "integration" may be switched on after the button; as soon as the user switched one off, or one is on without a value, nothing is offered."""
    nl, be = DSMR_SLEUTELS.get(platform, ((), ()))
    volgorde = [*be, *nl] if belgie else [*nl, *be]
    hits = sorted(((volgorde.index(k), str(r.get("entity_id") or ""), r) for r in rijen for k in [dsmr_sleutel(platform, r)] if k), key=lambda h: h[:2])
    for _i, _eid, r in hits:
        v = None if r.get("uit") else dsmr_versie(r.get("waarde"))
        if v:
            return v, ""
    if any(r.get("uit") != "integration" for _i, _eid, r in hits):
        return None, ""
    return None, hits[0][1] if hits else ""


def meter(apparaat: dict[str, str], tempo_s: float | None, tempo_leeftijd_s: float | None, dsmr: str | None, uit: bool = False, bezig: bool = False) -> dict[str, Any]:
    t = _num(tempo_s)
    vers = tempo_leeftijd_s is not None and 0 <= tempo_leeftijd_s <= TEMPO_OUD_S
    return _gevuld(merk=apparaat.get("merk"), model=apparaat.get("model"), tempo_s=t if t is not None and t > 0 and vers else None, dsmr=dsmr,
                   dsmr_uit=True if uit and not dsmr and not bezig else None, dsmr_bezig=True if bezig and not dsmr else None)


# ---- 2 the solar panels
def _wp(x: Any, meer: bool) -> float | None:
    """The peak power (Wp) in one option: a number, or a list with one per roof. One number while other options do hold a list per roof (``meer``) says nothing certain about the sum."""
    if isinstance(x, (list, tuple)):
        v = [_num(y) for y in x]
        return sum(v) if v and all(y is not None and y > 0 for y in v) else None
    n = _num(x)
    return n if n is not None and n > 0 and not meer else None


def kwp_bron(domein: str, opties: dict[str, Any], vlakken: list[dict[str, Any]], daken: list[dict[str, Any]]) -> float | None:
    """The peak power (kWp) one forecast was set up with, None when it does not say so for EVERY roof.
    forecast_solar: ``modules_power`` (Wp) in the options, since its version 3 per roof in a part of its own (``vlakken``). open_meteo_solar_forecast: ``modules_power`` (Wp), a list with more roofs.
    solcast_solar: the sensor of each roof (``daken``: {"uit": switched off, "kwp": its attribute ``capacity_dc``, the panels; ``capacity`` is the inverter}); with excluded roofs the sum is not certain."""
    if domein == "forecast_solar":
        wp = [_wp(v.get("modules_power"), False) for v in (vlakken or [opties])]
        return sum(wp) / 1000.0 if all(x is not None for x in wp) else None  # type: ignore[arg-type]
    if domein == "open_meteo_solar_forecast":
        w = _wp(opties.get("modules_power"), any(isinstance(v, (list, tuple)) and len(v) > 1 for v in opties.values()))
        return None if w is None else w / 1000.0
    if domein == "solcast_solar" and daken and not opties.get("exclude_sites"):
        kw = [None if d.get("uit") else _num(d.get("kwp")) for d in daken]
        return sum(kw) if all(x is not None and x > 0 for x in kw) else None  # type: ignore[misc]
    return None


def kwp_voorspelling(per_bron: list[float | None]) -> float | None:
    """All forecasts in use (of one integration) together; one that does not say it makes the sum unknown."""
    return round(sum(per_bron), 2) if per_bron and all(x is not None and x > 0 for x in per_bron) else None  # type: ignore[arg-type,misc]


def zon(eigen_kwp: Any, voorspeld_kwp: float | None, hoogste: tuple[float, str] | None = None) -> dict[str, Any]:
    """``hoogste``: (W, "YYYY-MM-DD") of the highest solar power Pro measured. Pro does not keep it yet, so the reader below gives nothing."""
    e = _num(eigen_kwp)
    out: dict[str, Any] = {}
    if e is not None and e > 0:
        out = {"kwp": round(e, 2), "kwp_bron": "eigen"}
    elif voorspeld_kwp:
        out = {"kwp": voorspeld_kwp, "kwp_bron": "voorspelling", "kwp_voorstel": voorspeld_kwp}
    if hoogste is not None and (_num(hoogste[0]) or 0) > 0 and hoogste[1]:
        out.update(hoogste_w=round(float(hoogste[0])), hoogste_datum=str(hoogste[1]))
    return out


# ---- 3 the solar forecast
def dag_kwh(pv_kw: dict[int, float], dag: date, zone: tzinfo) -> float | None:
    """The kWh of one day in a forecast of half hours (start -> kW), None when the day is not complete in it: it must run from sunrise to sunset (both ends low, at least six hours apart). A forecast that starts
    in the middle of the day, or that only holds the first minutes of tomorrow, gives no total."""
    rij = sorted((t, float(v)) for t, v in pv_kw.items() if datetime.fromtimestamp(t, zone).date() == dag)
    if not rij or rij[-1][0] - rij[0][0] < 6 * 3600:
        return None
    top = max(v for _t, v in rij)
    if rij[0][1] > 0.25 * top or rij[-1][1] > 0.25 * top:
        return None
    return round(sum(v for _t, v in rij) * 0.5, 1)


def voorspelling(bron: str, pv_kw: dict[int, float], nu: float, zone: tzinfo, bijgewerkt: Any = None, trefzekerheid_pct: float | None = None) -> dict[str, Any]:
    """``trefzekerheid_pct``: how well the forecast came true, measured by Pro. Pro does not keep it yet, so the reader below gives nothing."""
    if not pv_kw:
        return {}
    vandaag = datetime.fromtimestamp(nu, zone).date()
    t = _num(trefzekerheid_pct)
    return _gevuld(bron=bron, vandaag_kwh=dag_kwh(pv_kw, vandaag, zone), morgen_kwh=dag_kwh(pv_kw, vandaag + timedelta(days=1), zone), bijgewerkt=_moment(bijgewerkt),
                   trefzekerheid_pct=None if t is None else round(t))


# ---- 4 the batteries
def herkend_type(profiel: Any, zelf_beschreven: bool) -> dict[str, str]:
    """{"merk", "model"} of the type Pro recognised, for a battery behind a reader board: only a Marstek whose model is certain or a battery the user described; a Marstek of unknown model or version
    gives its make only. Other brands have a device of their own in the registry."""
    if profiel is None:
        return {}
    if zelf_beschreven:
        return _gevuld(merk=tekst(profiel.merk_label), model=tekst(" ".join(x for x in (profiel.model, profiel.variant) if x)))
    if profiel.merk != "marstek":
        return {}
    zeker = profiel.key in {m.key for m in profielen.MARSTEK_MODELS}
    return _gevuld(merk=profiel.merk_label, model=" ".join(x for x in (profiel.model, profiel.variant) if x) if zeker else None)


def batterij(apparaat: dict[str, str], firmware: Any = None, capaciteit_kwh: float | None = None, koppeling: str = "", fase: int | None = None, reactie_s: float | None = None) -> dict[str, Any]:
    c, r = _num(capaciteit_kwh), _num(reactie_s)
    return _gevuld(merk=apparaat.get("merk"), model=apparaat.get("model"), firmware=firmware, capaciteit_kwh=round(c, 2) if c is not None and c > 0 else None, koppeling=koppeling,
                   fase=fase if fase in (1, 2, 3) else None, reactie_s=round(r, 1) if r is not None and r > 0 else None)


# ---- 5 the car
def lader_naam(platform: str, device: Any) -> str:
    """Make and model of the charger. The model is left out when the integration puts the name the user gave the charger there: a known one, or a model that is also in the name of the device."""
    x = merk_model(device)
    merk, model = x.get("merk", ""), x.get("model", "")
    if model and (platform in NAAM_ALS_MODEL or _plat(model) in _plat(getattr(device, "name", None))):
        model = ""
    return model if merk and _plat(model).startswith(_plat(merk)) else " ".join(y for y in (merk, model) if y)


def auto(naam: str, toestand: str, w: float | None, eigen: bool = True) -> dict[str, Any]:
    """``toestand`` of the car rule: only "aan" and "uit" say whether the car charges now. ``w``: the charger power, None when nothing was measured (never 0). ``eigen``: Pro recognises the charging from
    that power, with a delay both ways; without a measurement, or while the power says something else, that is not certain. An on/off sensor or EV-Control Pro (``eigen`` False) is believed at once."""
    laadt = {"aan": True, "uit": False}.get(toestand)
    v = _num(w)
    if eigen and laadt is not None and (v is None or laadt != (v >= AUTO_W)):
        laadt = None
    return _gevuld(naam=naam, laadt=laadt, vermogen_w=round(v) if v is not None and v >= 0 and laadt is not False else None)


# ---- 6 the prices
def prijs(soort: str, bron: str, kwartieren: Iterable[int], nu: float, zone: tzinfo) -> dict[str, Any]:
    """``kwartieren``: the start of every quarter in the price list. ``tot`` only when it lies ahead: an old list says nothing about what is known now."""
    tot = max(kwartieren, default=None)
    eind = None if tot is None else tot + prices.QUARTER
    return _gevuld(bron_soort=soort, bron=bron, tot=_iso(eind, zone) if eind is not None and eind > nu else None)


# ---- 7 the connection
def aansluiting(sensoren: dict[int, str], fase_uit: bool = False, hoogste_a: dict[int, float] | None = None) -> dict[str, Any]:
    """``fase_uit``: a sensor of phase 2 or 3 exists but is switched off, so "only phase 1" proves nothing. ``hoogste_a``: phase -> the highest current of today; Pro does not keep it yet."""
    n = fasegrens.gevonden_fasen(sensoren)
    return _gevuld(fasen=None if n is None or (n == "1" and fase_uit) else int(n), hoogste_a={f"L{p}": round(float(a), 1) for p, a in sorted((hoogste_a or {}).items()) if _num(a) is not None})


# ---- 8 the messages
def meldingen(bezorgd: dict[str, Any] | None, zone: tzinfo) -> dict[str, Any]:
    """``bezorgd``: {"soort", "ts"} (and "weer": it said that the problem is over) of the last message handed to a phone without an error (``meldingen.Meldingen.bezorgd``), None = none yet."""
    return {"laatste": bezorgd["soort"], "tijd": _iso(bezorgd["ts"], zone), **({"weer": True} if bezorgd.get("weer") else {})} if bezorgd else {}


# ---- 9 the system
def systeem(versie: str, backup: Any, apps: Iterable[str], verbonden: bool) -> dict[str, Any]:
    """``apps``: the domains of the other apps that are set up; only while the EMS connection is on are they connected."""
    namen = [ems_status.APP_NAMEN[d] for d in ems_koppeling.APPS if d in set(apps) and d in ems_status.APP_NAMEN] if verbonden else []
    return _gevuld(versie=versie, backup=_moment(backup) if backup else None, apps=namen)


# ---- the reader: everything that needs the coordinator
class Weet:
    """Reads the registries and states through the coordinator, at most once a minute, and hands out the same dict as long as nothing changed. Looks only; the one thing that is ever switched on
    (the DSMR version sensor) is done by the coordinator after the button."""

    def __init__(self, coord: Any, er: Any, dr: Any) -> None:
        self.c, self.er, self.dr = coord, er, dr
        self.data: dict[str, Any] = {}
        self.at: float | None = None
        self.bezig_tot = 0.0
        self.gemeld = False

    def view(self, eng: Any) -> dict[str, Any]:
        nu = time.monotonic()
        if self.at is not None and nu - self.at < (VERVERS_BEZIG_S if self.bezig_tot else VERVERS_S):
            return self.data
        self.at = nu
        try:
            nieuw = self._lees(eng, time.time())
        except Exception as fout:  # noqa: BLE001 - extra information only: a fault never stops Pro
            nieuw = {}
            if not self.gemeld:
                self.gemeld = True
                tb = fout.__traceback__
                while tb is not None and tb.tb_next is not None:
                    tb = tb.tb_next
                _LOGGER.warning("Batterijplan Pro: the extra information with the settings could not be read (%s, line %s)", type(fout).__name__, tb.tb_lineno if tb is not None else "?")
        if nieuw != self.data:
            self.data = nieuw
        return self.data

    def aangezet(self, seconden: float) -> None:
        """The version sensor was just switched on: look again at once, and often until Home Assistant has loaded the integration."""
        self.bezig_tot, self.at = time.time() + seconden, None

    # ---- the registries
    def _reg(self) -> Any:
        return self.er.async_get(self.c.hass)

    def _apparaat(self, entry: Any) -> Any:
        """The device of an entity, None when it has none or the registry cannot be read."""
        dev = getattr(entry, "device_id", None)
        try:
            return self.dr.async_get(self.c.hass).async_get(dev) if dev else None
        except (AttributeError, KeyError, TypeError):
            return None

    def _van_apparaat(self, device_id: str) -> list[Any]:
        try:
            return list(self.er.async_entries_for_device(self._reg(), device_id, include_disabled_entities=True))
        except (AttributeError, KeyError, TypeError):
            return []

    def _van_entry(self, entry_id: Any) -> list[Any]:
        """Every entity of one config entry, the switched-off ones too."""
        return list(self.er.async_entries_for_config_entry(self._reg(), entry_id)) if entry_id else []

    def _toestand(self, eid: str) -> tuple[Any, dict[str, Any]]:
        st = self.c.hass.states.get(eid) if eid else None
        return (None, {}) if st is None or st.state in ("unknown", "unavailable") else (st.state, dict(st.attributes))

    @staticmethod
    def _uit(entry: Any) -> str:
        """"" for an entity that is on, else who switched it off ("integration", "user", "device", "config_entry")."""
        d = getattr(entry, "disabled_by", None)
        return str(getattr(d, "value", d) or "")

    def _bron(self, soort: str) -> tuple[Any, Any]:
        """(registry entry, device) of the chosen sensor for ``net`` or ``laadpaal``, else of the own measurement: the first with a device (or of an integration without devices). A shared unit of the EMS
        or of another SatScan app is not the meter itself."""
        reg = self._reg()
        for sleutel in sources.POWER[soort]:
            eid = str(self.c.settings.get(sleutel) or "")
            e = reg.async_get(eid) if eid and not sources.is_ems(eid) else None
            if e is None or getattr(e, "platform", "") in ems_koppeling.APPS:
                continue
            d = self._apparaat(e)
            if d is not None or getattr(e, "platform", "") in DSMR_ZONDER_APPARAAT:
                return e, d
        return None, None

    def _integratie(self, eid: str) -> str:
        """The name of the integration of an entity; "" for a calculated sensor and for one the registry does not know."""
        platform = str(getattr(self._reg().async_get(eid), "platform", "") or "") if eid else ""
        return "" if not platform or platform in TUSSENLAAG else ems_status.APP_NAMEN.get(platform) or self.c.integratie_naam(platform) or platform

    # ---- the parts
    def _dsmr(self) -> tuple[Any, Any, str | None, str]:
        """(entry and device of the grid meter, the DSMR version or None, the sensor that may be switched on or "")."""
        e, d = self._bron("net")
        platform = str(getattr(e, "platform", "") or "")
        if e is None or platform not in DSMR_SLEUTELS:
            return e, d, None, ""
        alle = self._van_apparaat(e.device_id) if d is not None else self._van_entry(getattr(e, "config_entry_id", None))
        rijen = [{"entity_id": x.entity_id, "translation_key": getattr(x, "translation_key", None), "unique_id": getattr(x, "unique_id", None), "original_name": getattr(x, "original_name", None),
                  "uit": self._uit(x), "waarde": self._toestand(x.entity_id)[0]} for x in alle if getattr(x, "platform", "") == platform and str(x.entity_id).startswith("sensor.")]
        return e, d, *dsmr_zoek(rijen, platform, self.c.country() == "be")

    def dsmr_aan_te_zetten(self) -> str:
        """The one sensor the button may switch on, looked up at the moment of the press; "" when there is nothing to switch on."""
        return self._dsmr()[3]

    def _meter(self, eng: Any, nu: float) -> dict[str, Any]:
        _e, d, versie, uit = self._dsmr()
        if versie or nu >= self.bezig_tot:
            self.bezig_tot = 0.0
        tm = eng.nr.tempo
        return meter(merk_model(d), tm.tempo(), nu - tm.ts[-1] if tm.ts else None, versie, bool(uit), bool(self.bezig_tot))

    def _voorspelling(self, eng: Any) -> tuple[str, float | None, Any]:
        """(name of the source, the kWp it was set up with, when it was updated) of the forecast in use: the sensors with a forecast, else the forecasts of the energy settings (as ``forecast.choose``)."""
        reg, ce = self._reg(), self.c.hass.config_entries
        ids = [e for e in eng.sources.forecast_ids if self._toestand(e)[1].get("detailedForecast")]
        if ids:
            ent = [reg.async_get(e) for e in ids]
            entries = {getattr(e, "config_entry_id", None) if getattr(e, "platform", "") == "solcast_solar" else None for e in ent}
            naam = self._integratie(ids[0])
        elif eng.sources.forecast_energie:
            entries = set(self.c._epv_entries) if len(eng.sources.forecast_energie) == 1 else {None}  # two integrations can both describe the same roof: then the sum proves nothing
            naam = ", ".join(ems_status.APP_NAMEN.get(p) or self.c.integratie_naam(p) or p for p in eng.sources.forecast_energie)
        else:
            return "", None, None
        kwp: list[float | None] = []
        bijgewerkt = None
        for entry_id in entries:
            x = ce.async_get_entry(entry_id) if entry_id else None
            if x is None:
                kwp.append(None)
                continue
            daken = []
            for s in self._van_entry(entry_id) if x.domain == "solcast_solar" else ():
                k = getattr(s, "translation_key", None)
                if k == "site_data":
                    daken.append({"uit": bool(self._uit(s)), "kwp": self._toestand(s.entity_id)[1].get("capacity_dc")})  # nothing else of this sensor: it also knows the place
                elif k == "last_updated" and len(entries) == 1 and not self._uit(s):
                    bijgewerkt = self._toestand(s.entity_id)[0]
            vlakken = [dict(p.data) for p in (getattr(x, "subentries", None) or {}).values() if getattr(p, "subentry_type", "") == "plane"]
            kwp.append(kwp_bron(x.domain, dict(x.options), vlakken, daken))
        return naam, kwp_voorspelling(kwp), bijgewerkt

    def _batterijen(self, eng: Any, nu: float) -> dict[str, Any]:
        out: dict[str, Any] = {}
        reg = self._reg()
        gelezen = {u.key: u for u in getattr(eng.reading, "units", ())}
        for u in getattr(eng.adapter, "units", ()):
            prof, f = self.c._profiel_van(eng, u)
            e = reg.async_get(u.soc)
            platform = str(getattr(e, "platform", "") or "")
            wat, firmware = {}, None
            if e is not None and platform != "esphome" and platform not in ems_koppeling.APPS:  # with ESPHome the device is the reader board, not the battery
                d = self._apparaat(e)
                wat = merk_model(d)
                firmware = tekst(re.sub(r"\s*\(.*$", "", str(getattr(d, "sw_version", None) or "")), eigen_nummers(d), ip=False) if wat else None
            if not wat.get("model"):
                wat = herkend_type(prof, getattr(f, "profiel_obj", None) is not None) or wat
            r = gelezen.get(u.key)
            kwh = _num(eng.pro.get(unit_opt(u.key, "capaciteit_kwh")))
            if not kwh and r is not None and r.bron.get("capaciteit_kwh") in ("batterij", "ems") and (_num(self._toestand(u.nominal or "")[0]) or 0) > 0:
                kwh = r.nominal  # "ems" replaced where the number came from: only when the battery has a sensor for it is this its own number
            rm = eng.nr.reactie.get(u.key)
            x = batterij(wat, firmware, kwh, self._integratie(u.soc), eng.fase.herkomst(u.key)[0], rm.reactie_s(nu) if rm is not None else None)
            if x:
                out[u.key] = x
        return out

    def _auto(self, eng: Any) -> dict[str, Any]:
        if eng.zonder_auto():
            return {}
        e, d = self._bron("laadpaal")
        v = eng.ev_view()
        w = v.get("w") if v.get("bron_w") else None  # without a source the engine counts with 0 W: nobody measured that
        return auto(lader_naam(str(getattr(e, "platform", "") or ""), d) if d is not None else "", str(v.get("toestand") or ""), w, v.get("bron") not in ("schakelaar", "ems"))

    def _prijs(self, eng: Any, nu: float, zone: tzinfo) -> dict[str, Any]:
        eid = self.c._price_id
        if not eid or eng.fixed_contract():
            return {}
        sleutel = "" if sources.is_ems(eid) else pricesrc.source_of(self.c.price_found(), eid)
        s = pricesrc.BY_KEY.get(sleutel)
        soort = "ems" if not sleutel else "integratie" if s is not None else "eigen"
        return prijs(soort, re.sub(r"\s*\(.*\)$", "", s.label) if s is not None else "", prices.list_prices(self.c._price_attrs(eid)), nu, zone)

    def _aansluiting(self, eng: Any) -> dict[str, Any]:
        sensoren = eng.fase.sensoren
        uit = False
        if set(sensoren) == {1}:
            dev = getattr(self._reg().async_get(sensoren[1]), "device_id", None)
            uit = any(self._uit(x) and fasegrens.fase_van(x.entity_id, (getattr(x, "original_name", None), getattr(x, "translation_key", None), getattr(x, "unique_id", None)),
                                                          getattr(x, "device_class", None) or getattr(x, "original_device_class", None), getattr(x, "unit_of_measurement", None)) in (2, 3)
                      for x in (self._van_apparaat(dev) if dev else ()))
        return aansluiting(sensoren, uit)

    def _lees(self, eng: Any, nu: float) -> dict[str, Any]:
        zone = tijd.zone(eng.tz)
        bron, kwp, bijgewerkt = self._voorspelling(eng)
        return _gevuld(meter=self._meter(eng, nu), zon=zon(eng.pro.get(CONF_SOLAR_KWP), kwp), voorspelling=voorspelling(bron, eng.pv_kw_ruw, nu, zone, bijgewerkt), batterijen=self._batterijen(eng, nu),
                       auto=self._auto(eng), prijs=self._prijs(eng, nu, zone), aansluiting=self._aansluiting(eng), meldingen=meldingen(self.c.mld.bezorgd, zone),
                       systeem=systeem(VERSION, self.c.backup_meta.get("gemaakt"), self.c._ems_info.get("apps") or (), bool(self.c.ems_aan)))
