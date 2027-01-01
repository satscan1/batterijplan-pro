"""Source layer of Batterijplan Pro (no Home Assistant imports): every source (grid, solar, house, battery per unit, EV charger, price,
solar forecast) is read through this layer, and every source says where it comes from.

Origin of a source:
* ``eigen``: Pro reads the sensor you chose itself ("own measurement");
* ``ems``: the chosen sensor is a shared EMS Compute Unit (``sensor.ems_*``); it is "via EMS";
* ``berekend``: not measured but calculated by Pro (the house: grid + solar - battery - EV charger).

An EMS source that fails (unavailable, unknown or quality "niet-actueel") falls back on the own measurement you gave for it, and then says so
(``terugval``). Without such a measurement the source is missing: Pro never acts on a stale value. The price comes from the price source (Nord Pool first, see pricesrc.py); a sensor chosen as price source that is an EMS unit is not used for it.

Not connected to the EMS (the switch "Aansluiten op EMS" is off): Pro reads nothing of another app. No shared unit counts, the fixed
names are not subscribed, and only the sensors you chose and your own measurements are read.

Read only: nothing here writes or controls anything.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import ems_koppeling, suite, zonwacht
    from .battery import BAD, number
    from .const import (SUITE_EMS_NAMEN, SUITE_EMS_NAMEN_EENHEID, SUITE_MAP as _SM0, SUITE_UNIT_MAP as _SU0)
    from .const import (CONF_EMS_AANSLUITEN, CONF_EV_ON_USE, CONF_SENSOR_EV, CONF_SENSOR_EV_ON, CONF_SENSOR_EV_OWN, CONF_SENSOR_NET, CONF_SENSOR_NET_EXPORT, CONF_SENSOR_NET_OWN, CONF_SENSOR_SOLAR, CONF_SENSOR_SOLAR_OWN, EMS_PREFIX, SUITE_MAP, SUITE_MAX_CADANS,
                        SUITE_UNIT_MAP)
except ImportError:  # pragma: no cover
    import ems_koppeling  # type: ignore[no-redef]
    import suite  # type: ignore[no-redef]
    import zonwacht  # type: ignore[no-redef]
    from battery import BAD, number  # type: ignore[no-redef]
    from const import SUITE_EMS_NAMEN, SUITE_EMS_NAMEN_EENHEID, SUITE_MAP as _SM0, SUITE_UNIT_MAP as _SU0  # type: ignore[no-redef]
    from const import (CONF_EMS_AANSLUITEN, CONF_EV_ON_USE, CONF_SENSOR_EV, CONF_SENSOR_EV_ON, CONF_SENSOR_EV_OWN, CONF_SENSOR_NET, CONF_SENSOR_NET_EXPORT, CONF_SENSOR_NET_OWN, CONF_SENSOR_SOLAR, CONF_SENSOR_SOLAR_OWN, EMS_PREFIX, SUITE_MAP,  # type: ignore[no-redef]
                       SUITE_MAX_CADANS, SUITE_UNIT_MAP)

EIGEN, EMS, BEREKEND = "eigen", "ems", "berekend"
ACTUEEL, NIET_ACTUEEL, ONTBREEKT = "actueel", "niet-actueel", "ontbreekt"
STALE_NET_S = 600.0  # a grid meter that is not updated for this long is "verouderd" (outdated): only the grid meter, a solar sensor at 0 W at night does not change either
BAD_QUALITY = frozenset({"niet-actueel", "niet actueel", "ontbreekt", "onbekend"})  # CU quality values that mean "do not act on this value"
POWER = {  # kind -> (setting of the chosen sensor, setting of the own measurement to fall back on)
    "net": (CONF_SENSOR_NET, CONF_SENSOR_NET_OWN), "zon": (CONF_SENSOR_SOLAR, CONF_SENSOR_SOLAR_OWN), "laadpaal": (CONF_SENSOR_EV, CONF_SENSOR_EV_OWN)}

# Meters that give taking and feeding in as two sensors which never go below 0: per platform the fixed key of the one the user chose and of its partner, as (translation key, end of the unique id).
# Only integrations of which these keys are certain; any other meter is left to the user.
EXPORT_KEYS = {
    "tibber": (("power", "_rt_power"), ("power_production", "_rt_powerProduction")),
    "dsmr": (("current_electricity_usage", "_current_electricity_usage"), ("current_electricity_delivery", "_current_electricity_delivery")),
    "p1_monitor": (("power_consumption", "_power_consumption"), ("power_production", "_power_production")),
    "dsmr_reader": (("", "electricity_currently_delivered"), ("", "electricity_currently_returned")),
}
TERUG_NUL_W = 5.0  # a meter this close to 0 (or this far below) counts as "at 0" (or "goes below 0")
TERUG_OVER_W = 500.0  # what sun and battery give above the base load of the house before a meter that stays at 0 is suspect
TERUG_NA_S = 1800.0  # ... and for how long: a short moment of balance is normal


def _sleutel(entry: tuple[str, str, str, str], key: tuple[str, str]) -> bool:
    _eid, _platform, uid, tk = entry
    return bool(key[0] and tk == key[0]) or (not tk and str(uid).endswith(key[1]))


def zoek_teruglever(chosen: tuple[str, str, str, str], same_device: list[tuple[str, str, str, str]]) -> str:
    """The sensor for what is fed in that belongs to the chosen meter sensor. Entries are (entity id, platform, unique id, translation key). "" in any doubt: an unknown meter,
    another sensor chosen than the one for taking, or not exactly one partner."""
    keys = EXPORT_KEYS.get(chosen[1])
    if keys is None or not _sleutel(chosen, keys[0]):
        return ""
    found = [e[0] for e in same_device if e[1] == chosen[1] and e[0] != chosen[0] and _sleutel(e, keys[1])]
    return found[0] if len(found) == 1 else ""


class TerugWacht:
    """Says that feeding in is probably missing: the meter stays at 0 while there is clearly more than the house can use. Only for a meter that never went below 0."""

    def __init__(self) -> None:
        self.sinds: float | None = None
        self.gemeld = False

    def stap(self, now: float, net: float | None, over_w: float, kan: bool) -> bool:
        if not kan or net is None or abs(net) >= TERUG_NUL_W or over_w < TERUG_OVER_W:
            self.sinds, self.gemeld = None, False
            return False
        self.sinds = now if self.sinds is None else self.sinds
        self.gemeld = now - self.sinds >= TERUG_NA_S
        return self.gemeld


@dataclass
class Reading:
    soort: str  # net | zon | huis | laadpaal | batterij_<unit> | prijs | zonvoorspelling
    entiteit: str  # the entity really used ("" = none chosen / calculated)
    herkomst: str  # eigen | ems | berekend
    kwaliteit: str  # actueel | niet-actueel | ontbreekt
    terugval: bool = False  # a source that fell back on the own measurement (an EMS unit that failed, or a sensor that failed)
    waarde: float | None = None  # W for the power sources
    leeftijd_s: float | None = None  # seconds since the sensor was last updated (only known for what is judged on its age)
    tweede: str = ""  # the sensor for what is fed in that is subtracted from ``entiteit`` ("" = one sensor)


EMS_IDS: set[str] = set()  # units found by their ``ems_naam`` (with the priority of the coordination): they count as "via EMS" like a ``sensor.ems_*`` unit


def is_ems(entity_id: str) -> bool:
    return str(entity_id or "").startswith(EMS_PREFIX) or str(entity_id or "") in EMS_IDS


class SourceLayer:
    def __init__(self, state: Callable[[str], "str | None"], attrs: Callable[[str], dict[str, Any]], pro: Callable[[], dict[str, Any]],
                 suite_map: dict[str, str] | None = None, unit_map: dict[str, str] | None = None, max_cadans: dict[str, int] | None = None,
                 age: "Callable[[str], float | None] | None" = None) -> None:
        self.eigen: frozenset[str] = frozenset()  # the entity ids of what Pro shares itself, also under another name (looked at once a minute by the coordinator); see ``is_eigen``
        self.net_terug_gevonden = ""  # the partner of the chosen meter sensor (set by the coordinator from the registry)
        self.net_negatief = ""  # the chosen meter sensor that has been below 0: it gives both directions itself
        self.net_gekeken = ""  # the chosen meter sensor whose history was read and holds nothing below 0; without that, "not seen yet" is not "never"
        self.terug = TerugWacht()
        self._state, self._attrs, self._pro = (lambda e: None if self.is_eigen(e) else state(e)), attrs, pro
        self._age = age or (lambda _e: None)  # entity id -> seconds since its last update (None = not known)
        self.suite_map = dict(SUITE_MAP if suite_map is None else suite_map)  # kind -> the fixed name of the shared unit (ARCHITECTUUR.md, "vaste namen")
        self.unit_map = dict(SUITE_UNIT_MAP if unit_map is None else unit_map)  # per battery unit: the fixed names with {unit}
        self.max_cadans = dict(SUITE_MAX_CADANS if max_cadans is None else max_cadans)  # the slowest cadence (seconds) Pro accepts per stream
        self.suite_info: dict[str, Any] = {"aanwezig": False, "eenheden": 0, "contract_versies": []}  # the EMS service seen from the contract (set by the coordinator)
        self.price_id = ""  # the price sensor in use (set by the coordinator)
        self.forecast_ids: list[str] = []  # the solar forecast sensors in use (set by the coordinator)
        self.forecast_energie: list[str] = []  # (1.0.1) the integrations whose forecast comes from the energy platform of Home Assistant (used when no sensor has a forecast)
        self.pv_map: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {}  # power entity of a battery -> its own solar inputs (``batteries.pv_sensoren``)
        self.units: tuple[Any, ...] = ()  # the unit specs of the battery adapter (their soc and power entities can be served by shared units)
        self.ems_lees: "Callable[[str], tuple[float | None, str]] | None" = None  # koppeling v1.1 (21-11-2026): ems_naam -> (number, entity id) of another app; None = not connected: nothing is read from other apps
        self.ems_tekst: "Callable[[str], tuple[str | None, str, dict[str, Any]]] | None" = None  # ems_naam -> (text, entity id, attributes); None = not connected
        self.ems_voorrang: "Callable[[], dict[str, Any]] | None" = None  # the answer of the coordination (``ems_koppeling.lees_voorrang``); None = not connected: Pro uses its own rule
        self.ems_laadplan: "Callable[[float], dict[str, Any]] | None" = None  # (1.1.0) the charge plan of EV-Control Pro (``ems_koppeling.lees_laadplan``); None = not connected: nothing is read
        self.ems_eigen_gezond: "Callable[[], bool] | None" = None  # (1.1.0) does Pro's own shared value car-from-home-battery say "gezond"
        self._unit_found: dict[str, dict[str, str]] = {}
        self.zon = zonwacht.ZonWacht()  # the solar measurement when it drops out or misses a source (stepped by the engine)
        self.ems_gebruikt: dict[str, str] = {}  # ems_naam -> the entity id that served it just now (for ``bronnen`` of the shared units)
        self.ems_batterij: dict[str, str] = {}  # unit key -> the battery id Battery Capacity Pro uses for the same battery (``ems_koppeling.battery_ids``; only while connected)

    @property
    def verbonden(self) -> bool:
        """Connected to the EMS (the switch "Aansluiten op EMS"). False = nothing of another app is read."""
        return bool(self._pro().get(CONF_EMS_AANSLUITEN))

    def is_eigen(self, entity_id: Any) -> bool:
        """A value Pro shares itself is never a source of Pro: it counts as a sensor that is not there, whoever chose it."""
        return str(entity_id or "").startswith(ems_koppeling.EIGEN_START) or entity_id in self.eigen

    def suite_id(self, kind: str) -> str:
        """The shared unit named for ``kind`` ("" = none, or not connected to the EMS)."""
        return self.suite_map.get(kind, "") if self.verbonden else ""

    # ---- the shared unit behind a name: does it exist, follow the contract, is it fresh and fast enough for Pro
    def shared(self, entity_id: str, kind: str, need: str = "number") -> dict[str, Any] | None:
        """The shared unit ``entity_id`` as a source for ``kind``: None when it does not exist or does not follow the contract (then it is not a unit of the
        suite). Otherwise its cadence, quality, value and ``reden``: "" = usable, "traag" = calculated too slowly for Pro (the own measurement stays in use,
        nothing failed), "uitval" = no usable value now (the own measurement takes over and says so). ``need``: "number" (state), "text" (state), "attr:<name>"."""
        if not self.verbonden or not entity_id or self.is_eigen(entity_id) or not suite.is_contract_unit(self._attrs(entity_id)):
            return None
        a = self._attrs(entity_id)
        if ems_koppeling.eigen_waarde(entity_id, a):
            return None
        cad = a.get("cadans_seconden")
        out: dict[str, Any] = {"id": entity_id, "cadans_seconden": cad, "kwaliteit": a.get("kwaliteit"), "waarde": None, "reden": ""}
        lim = self.max_cadans.get(kind)
        try:
            slow = lim is not None and float(cad) > lim
        except (TypeError, ValueError):
            slow = True  # no cadence published: Pro cannot tell how fresh the value is
        if slow:
            out["reden"] = "traag"
            return out
        stale = str(a.get("kwaliteit") or "").strip().lower() in BAD_QUALITY
        raw = self._state(entity_id)
        if need == "number":
            v = self._watt(entity_id) if kind not in ("batterij_soc", "capaciteit_gemeten", "prijs") else number(self._state, entity_id)
            out["waarde"] = None if stale else v
        elif need == "text":
            out["waarde"] = None if (stale or raw is None or str(raw) in BAD) else str(raw)
        else:  # "attr:<name>": the unit is usable when it carries that attribute (the same layout as the own source) and a state
            out["waarde"] = None if (stale or raw is None or str(raw) in BAD or not a.get(need[5:])) else a.get(need[5:])
        if out["waarde"] is None:
            out["reden"] = "uitval"
        return out

    # ---- the state getter the battery adapter reads through: a shared unit of a battery unit is used by itself, with the own entity as fallback
    def get_state(self, entity_id: str) -> "str | None":
        for u in self.units:
            for what, kind, own in (("soc", "batterij_soc", getattr(u, "soc", None)), ("vermogen", "batterij_vermogen", getattr(u, "power", None))):
                if own == entity_id and what in self.unit_map:
                    e = self.shared(self.unit_entity(what, u.key), kind)
                    if e is not None and e["reden"] == "" and e["waarde"] is not None:
                        return str(e["waarde"])
        return self._state(entity_id)

    def _entity(self, kind: str) -> tuple[str, str]:
        a, b = POWER[kind]
        p = self._pro()
        return str(p.get(a) or ""), str(p.get(b) or "")

    def has(self, kind: str) -> bool:
        """A source is chosen (the sensor or its own measurement), or the suite has a usable shared unit for it."""
        return any(self._entity(kind)) or (self.ems_unit(kind) or {}).get("reden") == ""

    def _watt(self, entity_id: str) -> float | None:
        v = number(self._state, entity_id)
        if v is None:
            return None
        return v * 1000 if str(self._attrs(entity_id).get("unit_of_measurement") or "").lower() == "kw" else v

    def _usable(self, entity_id: str, check_age: bool = False) -> tuple[float | None, str, float | None]:
        """(value in W, quality, age in seconds) of one sensor; an EMS unit that says its value is stale or missing gives no value; with ``check_age`` (the grid meter) a value that has not been
        updated for ``STALE_NET_S`` is outdated and gives no value either."""
        v = self._watt(entity_id)
        age = self._age(entity_id) if check_age else None
        if v is None:
            return None, ONTBREEKT, age
        if is_ems(entity_id) and str(self._attrs(entity_id).get("kwaliteit") or "").strip().lower() in BAD_QUALITY:
            return None, NIET_ACTUEEL, age
        if check_age and age is not None and age > STALE_NET_S:
            return None, NIET_ACTUEEL, age
        return v, ACTUEEL, age

    def zon_batterij(self) -> dict[str, tuple[float | None, bool]]:
        """Solar panels on the battery itself, per unit: (W, does it count). W is None while one of the sensors is unknown or too old. It does not count when the user already chose one of
        these sensors as the solar meter: that power is in the meter then."""
        gekozen = set(self._entity("zon"))
        uit: dict[str, tuple[float | None, bool]] = {}
        for u in self.units:
            tel, alle = self.pv_map.get(u.power) or ((), ())
            if tel:
                w = [self._usable(e, True)[0] for e in tel]
                uit[u.key] = (None if any(x is None for x in w) else max(sum(w), 0.0), not gekozen & set(alle))
        return uit

    def net_terug(self) -> str:
        """The sensor that is subtracted from the chosen meter sensor: the one the user chose, else the partner Pro found. "" for a meter that goes below 0 by itself."""
        main = self._entity("net")[0]
        if not main or self.net_negatief == main:
            return ""
        uit = str(self._pro().get(CONF_SENSOR_NET_EXPORT) or "") or self.net_terug_gevonden
        return "" if uit == main else uit

    def _net(self, main: str) -> tuple[float | None, str, float | None, str]:
        """The grid at the chosen meter: (W, quality, age, second sensor). The one place where taking minus feeding in is made. Each sensor is turned into W by itself,
        and when one of the two is unknown or too old the grid is unknown, never half."""
        v, q, age = self._usable(main, True)
        if v is not None and v <= -TERUG_NUL_W:
            self.net_negatief = main
        uit = self.net_terug()
        if not uit or v is None:
            return v, q, age, uit
        e, q2, age2 = self._usable(uit, True)
        if e is None:
            return None, q2, age2, uit
        ages = [a for a in (age, age2) if a is not None]
        return v - e, q, max(ages) if ages else None, uit

    def ems_unit(self, kind: str) -> dict[str, Any] | None:
        """The shared unit named for this source (``suite_map``) with its state; see ``shared``. None when it does not exist or does not follow the contract."""
        return self.shared(self.suite_map.get(kind, ""), kind) if kind in POWER or kind == "huis" else None

    def ems_value(self, kind: str) -> float | None:
        """The value of a shared unit that is usable now (W), else None."""
        e = self.ems_unit(kind)
        return e["waarde"] if e is not None and e["reden"] == "" else None

    def ev_switch_chosen(self) -> str:
        """The chosen on/off sensor of the car, also when Pro looks at the power now (``ev_aan_gebruiken`` off): it is kept, never cleared by that choice."""
        return str(self._pro().get(CONF_SENSOR_EV_ON) or "").strip()

    def ev_switch_id(self) -> str:
        """The on/off sensor of the car that Pro uses (binary_sensor, input_boolean or switch; only read, never operated), "" = none chosen, or chosen but not in use."""
        return self.ev_switch_chosen() if self._pro().get(CONF_EV_ON_USE, True) is not False else ""

    def ev_switch(self) -> bool | None:
        """The on/off sensor of the car: True = on (the car charges), False = off, None = none chosen or no usable state (unknown, unavailable, missing: the next source takes over)."""
        e = self.ev_switch_id()
        raw = None if not e else self._state(e)
        v = "" if raw is None else str(raw).strip().lower()
        return True if v == "on" else False if v == "off" else None

    def ems_session(self) -> bool | None:
        """EV-Control Pro's charging session: True = the car charges, False = not, None = no usable shared unit (Pro recognises the car itself)."""
        if self.ems_tekst is not None:  # connected: the unit with ``ems_naam`` ems.ev.laadt (ja / nee) first
            v, eid, _a = self.ems_tekst("ems.ev.laadt")
            if v in ("ja", "nee"):
                self.ems_gebruikt["ems.ev.laadt"] = eid
                return v == "ja"
            self.ems_gebruikt.pop("ems.ev.laadt", None)
        e = self.shared(self.suite_map.get("laadsessie", ""), "laadsessie", "text")
        if e is None or e["reden"] != "":
            return None
        return str(e["waarde"]).strip().lower() == "laadt"

    def ems_price_id(self) -> str:
        """The shared price unit when it is usable (the same layout as the Nord Pool sensor: ``raw_today``), else "" (Pro reads the Nord Pool sensor)."""
        m = self.suite_map.get("prijs", "")
        e = self.shared(m, "prijs", "attr:raw_today")
        return m if e is not None and e["reden"] == "" else ""

    def ems_forecast_id(self) -> str:
        """The shared solar forecast when it is usable (the same layout as Solcast: ``detailedForecast``), else ""."""
        m = self.suite_map.get("zonvoorspelling", "")
        e = self.shared(m, "zonvoorspelling", "attr:detailedForecast")
        return m if e is not None and e["reden"] == "" else ""

    def _ems(self, naam: str) -> float | None:
        """A number of another app by its ``ems_naam`` (only when connected, contract 1.1 and quality actueel); None = use the own value."""
        if self.ems_lees is None:
            return None
        v, eid = self.ems_lees(naam)
        if v is None:
            self.ems_gebruikt.pop(naam, None)
            return None
        self.ems_gebruikt[naam] = eid
        return v

    def refresh_names(self, ems_map: dict[str, str]) -> None:
        """Where a unit with the ``ems_naam`` of a stream exists, that unit is the shared source of the stream (found by ``ems_naam`` only); where none exists the fixed name stays
        (and then the own measurement). Called once a minute; an empty map puts everything back."""
        for kind, naam in SUITE_EMS_NAMEN.items():
            self.suite_map[kind] = ems_map.get(naam) or _SM0.get(kind, "")
        for what, tpl in SUITE_EMS_NAMEN_EENHEID.items():
            found = {str(u.key).lower(): ems_map.get(tpl.format(unit=str(u.key).lower())) for u in self.units}
            self._unit_found[what] = {k: v for k, v in found.items() if v}
        EMS_IDS.clear()
        EMS_IDS.update(v for v in ems_map.values() if v)

    def unit_entity(self, what: str, unit: str) -> str:
        """The shared unit of one battery for ``soc`` / ``vermogen`` / ``capaciteit_gemeten``: found by ``ems_naam`` first, else the fixed name."""
        u = str(unit).lower()
        return self._unit_found.get(what, {}).get(u) or self.unit_map.get(what, "").format(unit=u)

    def voorrang_info(self) -> dict[str, Any] | None:
        """What the coordination says now (None = not connected)."""
        return None if self.ems_voorrang is None else self.ems_voorrang()

    def net_ids(self) -> set[str]:
        """The sensors of the grid meter now: the chosen one, its own measurement and the shared unit (found by ``ems_naam`` or the fixed name). A change of one of them starts a fast control step."""
        return {e for e in (*self._entity("net"), self.suite_id("net"), self.net_terug()) if e}

    def monitor_battery(self, key: str) -> str:
        """The battery id of Battery Capacity Pro for a unit. A unit set up by hand (it names its own monitor sensors) always has its own name; a battery Pro found itself gets the one found by its
        sensors or its device, else the unit key in lower case; "" when that id belongs to another unit."""
        if any(str(getattr(u, "key", "")) == str(key) and getattr(u, "monitor", None) for u in self.units):
            return str(key).lower()
        spec = next((u for u in self.units if str(getattr(u, "key", "")) == str(key)), None)
        if spec is not None and getattr(spec, "gevonden", False):  # a battery Pro found: only the monitor battery with the same device (``apparaat_id``) or sensors; never the name
            return self.ems_batterij.get(key, "")
        return self.ems_batterij.get(key, str(key).lower())  # a unit set up by hand has its own name and keeps it as the last choice

    def monitor_prefix(self, key: str) -> str | None:
        """The start of the sensor names of Battery Capacity Pro for a unit: the one of a set-up unit, else (a battery Pro found, only while connected to the EMS) of the monitor's battery that was
        found for it; None = none."""
        spec = next((u for u in self.units if str(getattr(u, "key", "")) == str(key)), None)
        pre = getattr(spec, "monitor", None)
        if pre:
            return pre
        b = self.ems_batterij.get(key) if self.ems_lees is not None else None
        return f"sensor.marstek_{b}_" if b else None

    def ems_capacity_factor(self, key: str) -> dict[str, Any] | None:
        """The measured capacity of a unit via the EMS, as the figures the battery reading needs: only when connected, the shared unit is current
        (contract 1.1, ``kwaliteit`` actueel) AND says ``capaciteit_soort`` = ``gemeten`` (the monitor's own setting is not a measurement: then the own value of Pro counts).
        ``factor`` = measured / the usable capacity the monitor itself counts with (``bruikbare_capaciteit``), limited to 0.5 .. 1.15: Pro multiplies its nominal capacity by it, so a battery that holds
        3 % less than the monitor's setting holds 3 % less in the plan, whatever band Pro uses. None = use the own value."""
        if self.ems_tekst is None:
            return None
        v, eid, a = self.ems_tekst(ems_koppeling.capacity_name(self.monitor_battery(key)))
        # the monitor OWNS the usable capacity: Pro uses its ``bruikbare_capaciteit`` per battery (also when its own state is the setting, not a
        # measurement); ``gemeten`` is only passed on to show (None when the monitor says it is not measured). None = no current monitor: Pro calculates its own usable capacity.
        if v is None:
            return None
        # Pro counts with the MEASURED capacity of the monitor (``gemeten_capaciteit``: the kWh the battery really holds between its lowest
        # level and full), not with ``bruikbare_capaciteit`` (the setting: nominal x (100 - 11 %)), also while the monitor's own state is still the setting. No measurement = the own value of Pro.
        gem, bruik = number(lambda _e: str(a.get("gemeten_capaciteit")), "x"), number(lambda _e: str(a.get("bruikbare_capaciteit")), "x")
        if gem is None or gem <= 0:
            return None
        self.ems_gebruikt[ems_koppeling.capacity_name(self.monitor_battery(key))] = eid
        return {"gemeten": gem, "bruikbaar": bruik, "entiteit": eid}

    def ems_capacity(self, key: str) -> float | None:
        """kWh via ``ems.batterij.capaciteit_<unit>`` of another app, only when connected (shown; the plan uses it through ``ems_capacity_factor``)."""
        v = self._ems(ems_koppeling.capacity_name(self.monitor_battery(key)))
        return v if v is not None and v > 0 else None

    def ems_cycles(self, key: str) -> float | None:
        v = self._ems(ems_koppeling.cycles_name(self.monitor_battery(key)))
        return v if v is not None and v >= 0 else None

    def cycles_total(self, key: str) -> tuple[float | None, str | None]:
        """The total cycles of a unit since purchase and where they come from: ``ems`` (the shared unit of Battery Capacity Pro, connected and current), else ``eigen`` (the own sensor ``cycles`` of the
        monitor), else (None, None). Used for the wear and the warranty; with neither of them Pro counts with its own wear book."""
        v = self.ems_cycles(key)
        if v is not None:
            return v, "ems"
        pre = self.monitor_prefix(key)
        own = number(self._state, pre + "cycles") if pre else None
        return (own, "eigen") if own is not None and own >= 0 else (None, None)

    def monitor_age_years(self, key: str) -> float | None:
        """The age of the battery in years as the monitor counts it from the purchase date (attribute ``age_years`` of its sensor ``expected_capacity``); None when the monitor is not there or has no purchase date."""
        pre = self.monitor_prefix(key)
        if not pre:
            return None
        try:
            v = float((self._attrs(pre + "expected_capacity") or {}).get("age_years"))
        except (TypeError, ValueError):
            return None
        return v if v > 0 else None

    def measured_capacity(self, key: str) -> float | None:
        """The real (measured) capacity of a battery unit in kWh from the shared unit of Battery Capacity Pro, only to SHOW; None when there is none."""
        v_ems = self.ems_capacity(key)
        if v_ems is not None:
            return v_ems
        e = self.shared(self.unit_map.get("capaciteit_gemeten", "").format(unit=str(key).lower()), "capaciteit_gemeten")
        if e is not None and e["reden"] == "":
            return e["waarde"]
        spec = next((u for u in self.units if str(getattr(u, "key", "")) == str(key)), None)
        v = number(self._state, getattr(spec, "measured", None))
        return v if v is not None and v > 0 else None

    def zon_stap(self, now: float, dag: bool, kw: float, kwp: float) -> str:
        """One sample of the solar measurement (``zonwacht``); returns its status. Call once per sample, before reading the solar."""
        self.zon.verloop(now)
        return self.zon.stap(now, self._read_source("zon").waarde, dag, kw, kwp)[1]

    def read(self, kind: str) -> Reading:
        """The source as Pro uses it: for the solar with what ``zonwacht`` puts in its place (held value, 0 W at night or by day)."""
        r = self._read_source(kind)
        if kind != "zon" or self.zon.stand is None or not self.has(kind):
            return r
        w, status = self.zon.stand
        if status == zonwacht.ECHT:
            return r if r.waarde is None else Reading(kind, r.entiteit, r.herkomst, r.kwaliteit, r.terugval, w)
        return Reading(kind, r.entiteit, r.herkomst, ONTBREEKT if status == zonwacht.DAG_NUL else ACTUEEL, r.terugval, w, r.leeftijd_s)

    def _read_source(self, kind: str) -> Reading:
        """The source with its origin. A usable shared unit of the suite is used by itself, with the own measurement as fallback (and the label says so);
        a unit that is too slow or does not exist changes nothing: the own measurement or the sensor you chose."""
        e = self.ems_unit(kind)
        own_r = self._read_chosen(kind)
        if e is None or e["reden"] == "traag":
            return own_r
        if e["reden"] == "":
            return Reading(kind, e["id"], EMS, ACTUEEL, False, e["waarde"])
        if own_r.waarde is not None:
            return Reading(kind, own_r.entiteit, EMS, own_r.kwaliteit, True, own_r.waarde)
        return Reading(kind, e["id"], EMS, NIET_ACTUEEL, False, None)

    def _read_chosen(self, kind: str) -> Reading:
        if kind not in POWER:
            return Reading(kind, "", EIGEN, ONTBREEKT)
        main, own = self._entity(kind)
        if not main and not own:
            return Reading(kind, "", EIGEN, ONTBREEKT)
        chk = kind == "net"  # only the grid meter is judged on its age
        if not main:  # only an own measurement is chosen
            v, q, age = self._usable(own, chk)
            return Reading(kind, own, EIGEN, q, False, v, age)
        origin = EMS if is_ems(main) else EIGEN
        uit = ""
        if chk:
            v, q, age, uit = self._net(main)
        else:
            v, q, age = self._usable(main)
        if v is not None:
            return Reading(kind, main, origin, q, False, v, age, uit)
        if own and own != main:  # the chosen sensor failed (EMS unit, or any sensor that has no value or is outdated): the own measurement, and it says so
            v2, q2, age2 = self._usable(own, chk)
            if v2 is not None:
                return Reading(kind, own, origin, q2, True, v2, age2)
        return Reading(kind, main, origin, q, False, None, age, uit)

    def power(self, kind: str) -> float | None:
        return self.read(kind).waarde

    def read_ids(self) -> list[str]:
        """``entity_ids`` without the on/off sensor of the car that is kept but not in use: what Pro really reads now."""
        return [e for e in self.entity_ids() if e == self.ev_switch_id() or e != self.ev_switch_chosen()]

    def entity_ids(self) -> list[str]:
        """Every sensor that is read (to track their changes): the chosen ones, the own measurements and the shared units named by the suite."""
        out: list[str] = []
        for k in POWER:
            out += [e for e in (*self._entity(k), self.suite_id(k)) if e and e not in out]
        if self.net_terug() and self.net_terug() not in out:
            out.append(self.net_terug())
        out += [e for e in (self.suite_id(k) for k in ("huis", "laadsessie", "prijs", "zonvoorspelling")) if e and e not in out]
        if self.ev_switch_chosen() and self.ev_switch_chosen() not in out:
            out.append(self.ev_switch_chosen())  # the on/off sensor of the car; also when it is kept but not in use: switching over then needs no reload
        for u in self.units if self.verbonden else ():
            out += [x for x in (self.unit_entity(w, u.key) for w in ("soc", "vermogen", "capaciteit_gemeten")) if x and x not in out]
        out += [x for u in self.units for x in (self.pv_map.get(u.power) or ((), ()))[0] if x not in out]
        return out

    def alerts(self) -> list[dict[str, Any]]:
        """The chosen sources that have failed: ``probleem`` is ``ontbreekt`` (no value) or ``verouderd`` (the grid meter is not updated any more), ``minuten`` the age when known,
        ``terugval`` whether the own measurement replaces it, ``veilig_standby`` whether the batteries wait (the grid meter without a replacement). Empty when all is well."""
        out: list[dict[str, Any]] = []
        for k in ("net", "zon", "laadpaal"):
            if not self.has(k):
                continue
            r = self.read(k)
            if k == "zon" and self.zon.stand is not None:  # The solar is only told when it stayed away for hours while the forecast expects production
                if not self.zon.lang_weg:
                    continue
            elif r.waarde is not None and not r.terugval:
                continue
            main, _own = self._entity(k)
            q, age = r.kwaliteit, r.leeftijd_s
            if r.terugval and main:  # a replacement is used: why was the chosen sensor not used
                _v, q, age = self._usable(main, k == "net")
            kapot = r.tweede if r.tweede and r.waarde is None and self._usable(main, True)[0] is not None else ""  # name the sensor of the two that fails
            out.append({"soort": k, "probleem": "verouderd" if q == NIET_ACTUEEL else "ontbreekt", "minuten": None if age is None or q != NIET_ACTUEEL else int(age // 60),
                        "entiteit": kapot or main or r.entiteit, "terugval": r.terugval and r.waarde is not None, "veilig_standby": k == "net" and r.waarde is None})
        if self.terug.gemeld:
            out.append({"soort": "net_terug", "probleem": "mist", "minuten": None, "entiteit": self._entity("net")[0], "terugval": False, "veilig_standby": False})
        if self.zon.mist_gemeld and self.has("zon"):
            out.append({"soort": "zon_mist", "probleem": "mist", "minuten": None, "entiteit": self._entity("zon")[0], "terugval": False, "veilig_standby": False})
        return out

    # ---- the overview shown in the panel
    @staticmethod
    def _note(e: dict[str, Any]) -> dict[str, Any]:
        return {"id": e["id"], "cadans_seconden": e["cadans_seconden"], "kwaliteit": e["kwaliteit"], "bruikbaar": e["reden"] == "", "reden": e["reden"]}

    def report(self, units: list[Any], adapter_units: tuple[Any, ...], house: float | None, house_source: str = "berekend", ev_session: bool | None = None) -> list[dict[str, Any]]:
        """One row per source: what it is, the sensor, its origin, its quality and its value. ``units``: the unit readings of the battery."""
        rows: list[dict[str, Any]] = []
        for k in ("net", "zon", "laadpaal"):
            if not self.has(k):
                continue
            r = self.read(k)
            row = {"soort": k, "entiteit": r.entiteit, "herkomst": r.herkomst, "kwaliteit": r.kwaliteit, "terugval": r.terugval, "waarde": None if r.waarde is None else round(r.waarde)}
            if r.leeftijd_s is not None and r.kwaliteit == NIET_ACTUEEL:
                row["leeftijd_min"] = int(r.leeftijd_s // 60)
            e = self.ems_unit(k)
            if e is not None:  # the suite has a unit for this source: say which one, how often it is calculated and whether Pro can use it
                row["ems_beschikbaar"] = self._note(e)
            rows.append(row)
        hrow = {"soort": "huis", "entiteit": self.suite_map.get("huis", "") if house_source == EMS else "", "herkomst": house_source, "kwaliteit": ACTUEEL if house is not None else ONTBREEKT,
                "terugval": False, "waarde": None if house is None else round(house)}
        he = self.ems_unit("huis")
        if he is not None:
            hrow["ems_beschikbaar"] = self._note(he)
        rows.append(hrow)
        # the charging session of EV-Control Pro: only when EV-Control Pro is there. The row names the unit that is really used (``ems.ev.laadt`` by its ems_naam, else the fixed name when that
        # entity exists); a fixed name that does not exist (sensor.ems_laadpaal_sessie) is never shown as a source; without EV-Control Pro the row is not there at all (neutral)
        se = self.shared(self.suite_map["laadsessie"], "laadsessie", "text") if self.suite_map.get("laadsessie") else None
        if se is not None or ev_session is not None:
            ses_ent = self.ems_gebruikt.get("ems.ev.laadt") or (self.suite_map.get("laadsessie", "") if se is not None and ev_session is not None else "")
            srow = {"soort": "laadsessie", "entiteit": ses_ent if ev_session is not None else "", "herkomst": EMS if ev_session is not None else EIGEN,
                    "kwaliteit": ACTUEEL, "terugval": False, "waarde": None}
            if se is not None:
                srow["ems_beschikbaar"] = self._note(se)
            rows.append(srow)
        names = {u.key: u for u in adapter_units}
        for u in units:
            spec = names.get(u.key)
            ok = u.soc is not None and u.power_w is not None
            used = [w for w, own in (("soc", getattr(spec, "soc", None)), ("vermogen", getattr(spec, "power", None))) if own and self.get_state(own) != self._state(own)]
            uid = u.key.lower()
            row = {"soort": f"batterij_{uid}", "entiteit": getattr(spec, "soc", "") or "", "herkomst": EIGEN, "kwaliteit": ACTUEEL if ok else ONTBREEKT, "terugval": False,
                   "waarde": None if u.power_w is None else round(u.power_w)}
            ses = [self.shared(self.unit_entity(w, uid), k) for w, k in (("soc", "batterij_soc"), ("vermogen", "batterij_vermogen")) if w in self.unit_map]
            ses = [x for x in ses if x is not None]
            if ses:
                row["ems_beschikbaar"] = self._note(max(ses, key=lambda x: 0 if x["reden"] == "" else 1 if x["reden"] == "uitval" else 2))
                if used:
                    row["herkomst"], row["entiteit"] = EMS, self.unit_entity("soc", uid)
                elif any(x["reden"] == "uitval" for x in ses):
                    row["herkomst"], row["terugval"] = EMS, True
            mc = self.measured_capacity(u.key)
            row["gemeten_kwh"] = None if mc is None else round(mc, 2)
            if self.ems_lees is not None:  # connected to the EMS: say per figure where it comes from (koppeling v1.1, section 5.5)
                cy = self.ems_cycles(u.key)
                pre = getattr(spec, "monitor", None)
                own_cy = number(self._state, pre + "cycles") if pre else None  # the own value of Battery Capacity Pro (marstek_capacity_monitor) when the EMS has none
                row["gemeten_bron"] = None if mc is None else ("ems" if self.ems_capacity(u.key) is not None else "eigen")
                row["cycli"] = None if (cy if cy is not None else own_cy) is None else round(cy if cy is not None else own_cy, 1)
                row["cycli_bron"] = None if row["cycli"] is None else ("ems" if cy is not None else "eigen")
            rows.append(row)
        vr = self.voorrang_info()
        if ems_koppeling.is_coordinatie(vr):  # only with a coordination (with the priority of the coordination): where the priority for the car and the home battery comes from
            rows.append({"soort": "voorrang", "entiteit": vr.get("entiteit") or "", "herkomst": EMS if vr.get("waarde") else EIGEN, "kwaliteit": ACTUEEL if vr.get("waarde") else ONTBREEKT,
                         "terugval": False, "waarde": None, "voorrang_bron": "ems" if vr.get("waarde") else "eigen"})
        p = self.price_id
        pv = str(self._state(p) or "") if p else ""
        prow = {"soort": "prijs", "entiteit": p, "herkomst": EMS if p and p == self.suite_map.get("prijs") else EIGEN, "kwaliteit": ACTUEEL if p and pv not in BAD else ONTBREEKT,
                "terugval": False, "waarde": None}
        pe = self.shared(self.suite_map.get("prijs", ""), "prijs", "attr:raw_today")
        if pe is not None:
            prow["ems_beschikbaar"] = self._note(pe)
            if pe["reden"] == "uitval":
                prow["herkomst"], prow["terugval"] = EMS, True
        rows.append(prow)
        fc = [e for e in self.forecast_ids if self._state(e) is not None]
        via_energie = bool(self.forecast_energie) and not fc
        frow = {"soort": "zonvoorspelling", "entiteit": ("Energie: " + ", ".join(self.forecast_energie)) if via_energie else ", ".join(self.forecast_ids), "herkomst": EMS if self.forecast_ids and self.forecast_ids[0] == self.suite_map.get("zonvoorspelling") else EIGEN,
                "kwaliteit": ACTUEEL if (fc or via_energie) else ONTBREEKT, "terugval": False, "waarde": None}
        fe = self.shared(self.suite_map.get("zonvoorspelling", ""), "zonvoorspelling", "attr:detailedForecast")
        if fe is not None:
            frow["ems_beschikbaar"] = self._note(fe)
            if fe["reden"] == "uitval":
                frow["herkomst"], frow["terugval"] = EMS, True
        rows.append(frow)
        return rows


# ---- the message in Home Assistant (Meldingen) when a source fails, in plain language
_NAMES = {"nl": {"net": "netmeter", "zon": "zonsensor", "laadpaal": "laadpaalsensor"}, "en": {"net": "grid meter", "zon": "solar sensor", "laadpaal": "EV charger sensor"},
          "de": {"net": "Netzzähler", "zon": "Solarsensor", "laadpaal": "Ladestationssensor"}}


# the tile of Instellingen where the sensor is chosen: the charger has its own tile
_TEGEL = {"nl": ("Meter en zon", "EV en grootverbruikers"), "en": ("Meter and solar", "EV and large consumers"), "de": ("Zähler und Solar", "E-Auto und Großverbraucher")}

_UITVAL = {
    "nl": {"titel": "Batterijplan Pro: stroomuitval, de batterijen draaien op noodstroom", "tekst": "De netmeter is weg en een batterij meldt dat hij los van het net draait. Pro stuurt nu niets en gaat vanzelf verder als de stroom terug is. Deze melding verdwijnt dan vanzelf."},
    "en": {"titel": "Batterijplan Pro: power cut, the batteries run on emergency power", "tekst": "The grid meter is gone and a battery says it runs separately from the grid. Pro sends nothing now and carries on by itself when the power is back. This message then goes away by itself."},
    "de": {"titel": "Batterijplan Pro: Stromausfall, die Batterien laufen mit Notstrom", "tekst": "Der Netzzähler ist weg und eine Batterie meldet, dass sie getrennt vom Netz läuft. Pro sendet jetzt nichts und macht von selbst weiter, wenn der Strom zurück ist. Diese Meldung verschwindet dann von selbst."},
}

_ZON_MIST = {
    "nl": {"titel": "Batterijplan Pro: je zonnemeting mist waarschijnlijk een omvormer of bron", "tekst": "Je levert meer terug dan je zonnesensor en de ontladende batterijen samen kunnen geven. Waarschijnlijk mist je zonnemeting een omvormer of bron. Pro leert je huisverbruik op die momenten niet. Kies in Instellingen, bij de tegel Meter en zon, een sensor die alle omvormers samen meet."},
    "en": {"titel": "Batterijplan Pro: your solar measurement probably misses an inverter or source", "tekst": "You feed in more than your solar sensor and the discharging batteries together can give. Your solar measurement probably misses an inverter or source. At those moments Pro does not learn your house use. In Settings, under the Meter and solar tile, choose a sensor that measures all inverters together."},
    "de": {"titel": "Batterijplan Pro: deiner Solarmessung fehlt wahrscheinlich ein Wechselrichter oder eine Quelle", "tekst": "Du speist mehr ein, als dein Solarsensor und die entladenden Batterien zusammen liefern können. Deiner Solarmessung fehlt wahrscheinlich ein Wechselrichter oder eine Quelle. In diesen Momenten lernt Pro deinen Hausverbrauch nicht. Wähle in den Einstellungen unter der Kachel Zähler und Solar einen Sensor, der alle Wechselrichter zusammen misst."},
}

_TERUG_MIST = {
    "nl": {"titel": "Batterijplan Pro: teruglevering ontbreekt waarschijnlijk", "tekst": "Je netmeter blijft op 0 terwijl zon en batterij meer geven dan je huis kan gebruiken. Kies bij Slimme meter de sensor voor teruglevering. Deze melding verdwijnt vanzelf."},
    "en": {"titel": "Batterijplan Pro: feed-in is probably missing", "tekst": "Your grid meter stays at 0 while solar and battery give more than your house can use. Choose the sensor for feed-in at Smart meter. This message goes away by itself."},
    "de": {"titel": "Batterijplan Pro: die Einspeisung fehlt wahrscheinlich", "tekst": "Dein Netzzähler bleibt bei 0, während Solar und Batterie mehr liefern, als dein Haus nutzen kann. Wähle bei Stromzähler den Sensor für die Einspeisung. Diese Meldung verschwindet von selbst."},
}


def melding_tekst(a: dict[str, Any], lang: str = "nl") -> dict[str, str]:
    """Title and text of the message for one failed source (alert of ``SourceLayer.alerts``). No technical words but the name of the sensor."""
    lg = lang if lang in _NAMES else "en"
    if a["soort"] == "zon_mist":
        return dict(_ZON_MIST[lg])
    if a["soort"] == "net_terug":
        return dict(_TERUG_MIST[lg])
    if a.get("uitval"):  # the grid meter is gone because the power is gone
        return dict(_UITVAL[lg])
    naam = _NAMES[lg].get(a["soort"], a["soort"])
    ent, minuten = a.get("entiteit") or "", a.get("minuten")
    tegel = _TEGEL[lg][a["soort"] == "laadpaal"]
    if lg == "nl":
        wat = f"is al {minuten} minuten niet bijgewerkt" if a["probleem"] == "verouderd" and minuten is not None else "is te oud" if a["probleem"] == "verouderd" else "geeft geen waarde meer"
        gevolg = ("Pro gebruikt nu je eigen meting als vervanging." if a.get("terugval") else "Pro laat de batterijen veilig in stand-by tot de meting terug is." if a.get("veilig_standby")
                  else "Pro rekent verder zonder deze meting.")
        return {"titel": f"Batterijplan Pro: de {naam} valt weg", "tekst": f"De {naam} ({ent}) {wat}. {gevolg} Kies zo nodig een andere sensor in Instellingen, bij de tegel {tegel}. Deze melding verdwijnt vanzelf als de meting terug is."}
    if lg == "de":
        wat = f"wurde seit {minuten} Minuten nicht aktualisiert" if a["probleem"] == "verouderd" and minuten is not None else "ist veraltet" if a["probleem"] == "verouderd" else "liefert keinen Wert mehr"
        gevolg = ("Pro nutzt jetzt deine eigene Messung als Ersatz." if a.get("terugval") else "Pro lässt die Batterien sicher im Standby, bis die Messung zurück ist." if a.get("veilig_standby")
                  else "Pro rechnet ohne diese Messung weiter.")
        return {"titel": f"Batterijplan Pro: {naam} fällt aus", "tekst": f"Der {naam} ({ent}) {wat}. {gevolg} Wähle bei Bedarf einen anderen Sensor in den Einstellungen unter der Kachel {tegel}. Diese Meldung verschwindet von selbst, wenn die Messung zurück ist."}
    wat = f"has not been updated for {minuten} minutes" if a["probleem"] == "verouderd" and minuten is not None else "is outdated" if a["probleem"] == "verouderd" else "no longer gives a value"
    gevolg = ("Pro now uses your own measurement instead." if a.get("terugval") else "Pro keeps the batteries safely on standby until the measurement is back." if a.get("veilig_standby")
              else "Pro carries on without this measurement.")
    return {"titel": f"Batterijplan Pro: the {naam} dropped out", "tekst": f"The {naam} ({ent}) {wat}. {gevolg} Choose another sensor in Settings, under the {tegel} tile, if needed. This message goes away by itself when the measurement is back."}


class SourceWatch:
    """When to tell and when to take the message away. A failure must last ``AFTER_S`` seconds before Pro tells it (a blink is not a failure), it is told once per event, and the message
    goes away when the source is back. ``step(now, alerts)`` returns the actions: ("maak", notification id, alert) and ("weg", notification id, None)."""

    AFTER_S = 120.0
    AFTER = {"net": 300.0, "laadpaal": 600.0}  # longer than an ESPHome update of the meter, and than a charger that sleeps for a moment; a power cut (``uitval``) is told after AFTER_S

    def __init__(self) -> None:
        self.first: dict[str, float] = {}
        self.told: set[str] = set()

    def step(self, now: float, alerts: list[dict[str, Any]]) -> list[tuple[str, str, Any]]:
        out: list[tuple[str, str, Any]] = []
        present = {a["soort"]: a for a in alerts}
        for soort, a in present.items():
            t0 = self.first.setdefault(soort, now)
            if soort not in self.told and now - t0 >= (self.AFTER_S if a.get("uitval") else self.AFTER.get(soort, self.AFTER_S)):
                self.told.add(soort)
                out.append(("maak", f"batterijplan_pro_bron_{soort}", a))
        for soort in [k for k in self.first if k not in present]:
            del self.first[soort]
            if soort in self.told:
                self.told.discard(soort)
                out.append(("weg", f"batterijplan_pro_bron_{soort}", None))
        return out
