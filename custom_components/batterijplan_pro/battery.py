"""Battery layer of Batterijplan Pro: adapters that only READ a battery (no Home Assistant imports, no writes).

An adapter says which entities hold the state of the battery and turns their states into one ``BatteryReading`` (total capacity, state of charge, power, power limits). It never controls anything.
A new battery brand is a new adapter class.
"""
from __future__ import annotations

import dataclasses
import math
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Callable, Protocol

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import profielen
except ImportError:  # pragma: no cover
    import profielen  # type: ignore[no-redef]

if TYPE_CHECKING:  # pragma: no cover
    from .batteries import Found

DEFAULT_UNIT_KWH = 5.12  # Marstek Venus E, per unit
STANDBY_AUTO_W = 25.0  # the standard standby use (W) of a Marstek unit (const.STANDBY_W_MARSTEK, a test checks they are equal): "automatic" in the battery details
MONITOR_TAILS = ("cycles", "measured_capacity", "capacity_pct", "warranty_status", "cell_health", "cell_spread", "soc_health", "last_full_charge")  # what Pro reads of Battery Capacity Pro of a unit
BAD = ("unknown", "unavailable", "none", "None", "", "nan")
StateGetter = Callable[[str], "str | None"]  # entity id -> state string (None = entity missing)
AttrGetter = Callable[[str], "dict[str, object]"]  # entity id -> attributes (empty when the entity is missing)


@dataclass(frozen=True)
class UnitExt:
    """What a battery of another brand than Marstek needs on top of ``UnitSpec``: split power entities, the sign of a single power entity, and how it is steered. Marstek has none (``ext`` is None):
    its reading and its writes are exactly what they were."""

    profiel: str  # key of the profile (profielen.py)
    soort: int  # kind of control 1..4
    schrijfwijze: str  # instelpunt | geforceerd | werkmodus | dienst | geen
    power_charge: str | None = None  # sensor: power while charging (W or kW)
    power_discharge: str | None = None  # sensor: power while discharging
    power_sign: float = 1.0  # sign of the single power entity: 1 = plus is charging, -1 = minus is charging, 0 = unknown (the power is then not used)
    ctl: dict[str, str] = field(default_factory=dict)  # control role -> entity id (ctl_work_mode, ctl_action, ctl_direction, ctl_setpoint_w, ctl_power_w, ctl_charge_w, ctl_discharge_w, ctl_target_soc, ctl_limit_*)
    opties: dict[str, str] = field(default_factory=dict)  # known option texts (profile)
    diensten: dict[str, str] = field(default_factory=dict)  # control by actions: charge, discharge, charge_soc, discharge_soc, stop -> "domain.service"
    teken_instelpunt: str | None = None  # "+laden" | "-laden" | None (unknown: the unit is only read)
    eenheid_besturing_w: float | None = None
    leverancier: bool = False  # steered by the supplier: read only
    extra: dict[str, str] = field(default_factory=dict)  # other entities that are read (status, ...)
    platform: str = ""  # the integration of its set point, for a device the user added too
    power_richting: str | None = None  # sensor that says which way the power goes (charging, discharging, static), for a battery whose power has no sign
    blok: str = ""  # why Pro does not steer it although everything is there: ``teken_verkeerd``, ``teken_twijfel``, ``stand_ontbreekt`` and the codes (``batteries.keur``); reading goes on


@dataclass(frozen=True)
class UnitSpec:
    """Entities of one battery unit. Every entity is read, none is written."""

    key: str
    name: str
    soc: str
    power: str
    cutoff: str
    nominal: str | None = None  # sensor: rated capacity of this unit (kWh), used for the automatic total capacity
    max_charge: str | None = None
    max_discharge: str | None = None
    # control entities (names only; written exclusively by actuator.py, and only when steering is unlocked and on)
    ctl_mode: str | None = None  # select: enable / disable (RS485 control)
    ctl_action: str | None = None  # select: stop / charge / discharge
    ctl_charge_w: str | None = None  # number: forcible charge power (W)
    ctl_discharge_w: str | None = None  # number: forcible discharge power (W)
    measured: str | None = None  # sensor of Battery Capacity Pro: the real (measured) capacity of this unit in kWh; shown (the plan uses the measured value of the EMS, see ``read_unit``; this own sensor is only shown)
    type_kwh: float | None = None  # the capacity the type (or the name) of the battery gives beforehand: used when the unit's own entity says nothing, before the default
    type_uit_w: float | None = None  # the highest discharge power of the type when it is another one than the charge power (``type_w``)
    type_w: float | None = None  # the highest charge and discharge power of the type (batteries.TYPE_MAX_W): used when the power-limit entity has no ``max`` attribute, before the default
    power_sign: float = 1.0  # a Marstek found by the registry words with a ``combined_power`` entity: +1 = plus is charging (the standard), -1 = minus is charging (the user turned it round); the units of the strict names keep 1
    gevonden: bool = False  # found by Pro itself (batteries.py): steered only after the user confirmed it (const.CONFIRM_UNIT_KEYS); the two set-up units are always confirmed
    device_id: str = ""  # the device of a found battery: what the confirmation is tied to
    temp: str | None = None  # sensor: temperature (degrees C) of the coldest cell of this unit; read for learning the real power per temperature band (powerlearn.py), never written
    monitor: str | None = None  # start of the entity ids of Battery Capacity Pro (marstek_capacity_monitor) of this unit, e.g. "sensor.<start>_": cycles, measured capacity, health; read only, and only while Pro is connected to the EMS (``zonder_monitor``)
    energy_in: str | None = None  # sensor: the unit's own counter of energy charged (kWh, total increasing); read for the efficiency (wear.WearBook.efficiency), never written
    energy_out: str | None = None  # sensor: the unit's own counter of energy discharged (kWh, total increasing)
    status: str | None = None  # sensor (text): the inverter state of the battery ("Charge", "Standby", "Backup Mode" ...); read only, for the power cut rule (offgrid.py)
    grid_fault: str | None = None  # binary sensor: the battery says its grid voltage is wrong (undervoltage); read only, for the power cut rule
    backup: str | None = None  # select: the Backup Function (emergency power output) of the battery, "enable" = the output is on; read only: Pro never writes it (23-11-2026: no longer used for an automatic reserve; kept so the screens can show it)
    noodstroom: tuple[tuple[str, tuple[str, ...]], ...] = ()  # a battery Pro found: the entities that say it is off the grid, with the values that mean it (offgrid.koppel); read only, for the power cut rule
    ext: UnitExt | None = None  # a battery of another brand than Marstek: None for the two units set up by hand and for a found Marstek


@dataclass
class UnitReading:
    """One unit with the values IN USE: its own setting when one is filled in, else its own entities, else a default."""

    key: str
    soc: float | None  # %
    power_w: float | None  # + charging, - discharging (DC side)
    cutoff: float  # % lowest allowed state of charge of this unit
    max_charge_w: float
    max_discharge_w: float
    capacity_kwh: float = 5.12  # the capacity IN USE of this unit: the nominal capacity, times the health factor of Battery Capacity Pro when the EMS says "gemeten" (``factor``); everything calculates with this one
    soc_max: float = 100.0  # % highest allowed state of charge of this unit
    cutoff_batt: float | None = None  # % lowest level the battery itself keeps (read from the battery; None = not known): ``cutoff`` is never below it
    limit_charge_w: float | None = None  # W the battery itself allows for charging (None = not known): ``max_charge_w`` is never above it
    limit_discharge_w: float | None = None  # W the battery itself allows for discharging (None = not known): ``max_discharge_w`` is never above it
    energy_in_kwh: float | None = None  # the unit's own counter of energy charged (kWh): only noted per day for the efficiency
    energy_out_kwh: float | None = None  # the unit's own counter of energy discharged (kWh)
    temp_c: float | None = None  # degrees C of the coldest cell (None = no sensor or no number now): only used to learn and expect the real power, never to steer
    power_raw_w: float | None = None  # W as the battery measured it, before the standby filter (None = same as ``power_w``): ONLY for what Pro asks of the battery; everything that shows, adds up or learns uses ``power_w``
    standby_w: float = 0.0  # W: a measured power between minus and plus this counts as 0 = at rest (0 = no filter)
    reserve_kwh: float = 0.0  # kWh of the minimum reserve that this unit holds (already counted in ``cutoff``; 0 = none), see ``apply_reserve``
    bron: dict[str, str] = field(default_factory=dict)  # per field where the value in use comes from (20-11-2026): "batterij" (the battery itself), "model" (type data), "automatisch" (a known standard), "eigen" (the user filled it in), "onbekend" (nothing found: an emergency value counts, the card shows "unknown, fill in"); shows only, nothing reads it to decide
    nominal_kwh: float | None = None  # the NOMINAL capacity (None = same as ``capacity_kwh``): for the model, the warranty and everything that says "nominaal"
    gemeten_kwh: float | None = None  # the measured usable capacity of Battery Capacity Pro via the EMS, when it is in use (``factor`` is not 1 by it); None = own value
    hoog_batt: float | None = None  # % the highest level that is set in the battery itself (read only, Pro never changes it); None = not known: 100 %
    hangt: bool = False  # a Venus E that stopped just above its lowest level (hangt.py): it counts as empty until it has been charged again
    zonder_meting: dict[str, float] = field(default_factory=dict)  # "max_laden_w" / "max_ontladen_w" -> W it would be without a measured limit (eigengrens.py); absent = the integration itself says the highest power, so nothing is measured
    factor: float = 1.0  # capacity in use / nominal: 1.0 without Battery Capacity Pro (from the monitor's usable capacity)

    @property
    def nominal(self) -> float:
        """The NOMINAL capacity of this unit (what the model and the warranty go by); ``capacity_kwh`` is what the calculations use."""
        return self.capacity_kwh if self.nominal_kwh is None else self.nominal_kwh

    @property
    def cutoff_own(self) -> float:
        """(23-12-2026) The lowest level of this unit without its share of the reserve: the own setting, or what the battery keeps itself. The screens show and store this one; the plan and the execution go by ``cutoff``."""
        return round(self.cutoff - self.reserve_kwh * 100 / self.capacity_kwh, 1) if self.reserve_kwh > 0 and self.capacity_kwh > 0 else self.cutoff

    @property
    def asked_power_w(self) -> float | None:
        """The measured power for the part that decides what Pro asks of the battery: the unfiltered measurement."""
        return self.power_w if self.power_raw_w is None else self.power_raw_w

    @property
    def usable_kwh(self) -> float:
        """USABLE capacity: capacity in use x (highest level - lowest level), WITHOUT the minimum reserve of the user (the reserve is shown apart, ``reserve_kwh``,
        not hidden in the usable capacity; the plan and the execution still keep to it through ``cutoff``)."""
        return max(self.capacity_kwh * (self.soc_max - self.cutoff) / 100 + self.reserve_kwh, 0.0)

    @property
    def usable_now_kwh(self) -> float | None:
        """Energy in the unit between its lowest and highest level now (None while the state of charge is unknown)."""
        if self.soc is None:
            return None
        if self.hangt:
            return 0.0
        return max(self.capacity_kwh * (min(max(float(self.soc), self.cutoff), self.soc_max) - self.cutoff) / 100, 0.0)


@dataclass
class BatteryReading:
    """All units together."""

    ok: bool  # every unit has a state of charge
    capacity_kwh: float  # total capacity = sum of the units (calculated, never set)
    soc_min: float  # % lowest level of the whole battery: the energy at the units' own lowest levels / the total capacity
    stored_kwh: float | None  # stored energy in absolute kWh (soc x capacity per unit), None while a SoC is unknown
    power_w: float | None  # + charging, - discharging, all units (None while a power is unknown)
    max_charge_w: float  # sum of the units
    max_discharge_w: float  # sum of the units
    units: list[UnitReading] = field(default_factory=list)
    soc_max: float = 100.0  # % highest level of the whole battery: the energy at the units' own highest levels / the total capacity
    usable_kwh: float = 0.0  # sum of the units' USABLE capacities (calculated)
    usable_now_kwh: float | None = None  # energy between the units' lowest and highest levels now (None while a state of charge is unknown)
    power_raw_w: float | None = None  # all units, as measured (before the standby filter): ONLY for what Pro asks of the battery

    @property
    def nominal_kwh(self) -> float:
        """The NOMINAL capacity of all units together (what the display says "nominaal"); ``capacity_kwh`` is what the plan calculates with."""
        return sum(u.nominal for u in self.units) if self.units else self.capacity_kwh


class BatteryAdapter(Protocol):
    name: str

    def entity_ids(self) -> list[str]:
        """Every entity the adapter reads (for state tracking). Read-only."""

    def read(self, state: StateGetter, opts: "dict[str, object] | None" = None, attrs: "AttrGetter | None" = None, ems: "dict[str, dict[str, float]] | None" = None) -> BatteryReading:
        """One reading of the battery. ``opts``: Pro's settings, for the per-unit lines (capacity, powers, lowest and highest level). ``attrs``: the attributes of an entity (the limits of the battery itself)."""


def _watts(state: StateGetter, entity_id: str | None, attrs: "AttrGetter | None") -> float | None:
    """A power as W: the number of the entity, times 1000 when its own unit is kW."""
    v = number(state, entity_id)
    if v is None:
        return None
    try:
        unit = str((attrs(entity_id) or {}).get("unit_of_measurement") or "") if attrs is not None and entity_id else ""
    except (AttributeError, TypeError):
        unit = ""
    return v * 1000.0 if unit.lower() == "kw" else v


def ext_power(u: "UnitSpec", state: StateGetter, attrs: "AttrGetter | None") -> float | None:
    """The power of a battery of another brand: + charging, - discharging (W). Two entities (charging, discharging): charging minus discharging. One entity: times its sign; an unknown sign gives None."""
    e = u.ext
    if e is None:
        return number(state, u.power)
    if e.power_charge or e.power_discharge:
        c, d = _watts(state, e.power_charge, attrs), _watts(state, e.power_discharge, attrs)
        if c is None and d is None:
            return None
        return (c or 0.0) - (d or 0.0) if (c is not None and d is not None) else None  # one half missing: the net power is not known
    if e.power_richting:
        kant = {"charging": 1.0, "discharging": -1.0, "static": 0.0}.get(str(state(e.power_richting) or "").strip().lower())
        v = _watts(state, u.power, attrs)
        return None if v is None or kant is None else abs(v) * kant
    if not e.power_sign:
        return None
    v = _watts(state, u.power, attrs)
    return None if v is None else v * e.power_sign


def power_ids(u: "UnitSpec") -> list[str]:
    """The entities that hold the power of a unit Pro can use (none when the unit reports no power or its sign is unknown)."""
    e = u.ext
    if e is None:
        return [u.power] if u.power else []
    if e.power_charge or e.power_discharge:
        return [e.power_charge, e.power_discharge] if e.power_charge and e.power_discharge else []
    if e.power_richting:
        return [u.power, e.power_richting] if u.power else []
    return [u.power] if u.power and e.power_sign else []


def hoogste_batterij(state: StateGetter, ids: "list[str]") -> float | None:
    """The highest charge level that is set in the battery itself (%), the lowest one when there are more; None when nothing usable is reported."""
    v = [x for x in (number(state, e) for e in ids) if x is not None and 50.0 <= x <= 100.0]
    return min(v) if v else None


def number(state: StateGetter, entity_id: str | None) -> float | None:
    """State of an entity as a number; None when missing, unknown, unavailable or not numeric."""
    if not entity_id:
        return None
    raw = state(entity_id)
    if raw is None or str(raw) in BAD:
        return None
    try:
        v = float(raw)
    except ValueError:
        return None
    return v if math.isfinite(v) else None  # "NaN" or "inf" is no number


VENUS_E_FABRIEK = 12.0  # % the lowest level a Marstek Venus E reports from the factory: v1 and v2 really stop 1 % below it
VENUS_E_LAAGSTE = 11.0  # % what Pro counts with then, also when the battery reports nothing (v3 over Modbus)


def venus_e_laagste(held: float | None) -> float:
    """The lowest level of a Venus E: 11 % when it reports its factory value or nothing; any other value it reports simply counts."""
    return VENUS_E_LAAGSTE if held is None or abs(held - VENUS_E_FABRIEK) < 0.05 else held


MARSTEK_UNITS: tuple[UnitSpec, ...] = ()  # no battery is named in the code: the ones set up by hand come from Pro's own storage (units_from_book), the others are found (batteries.py)


class MarstekAdapter:
    """Marstek Venus units, read only."""

    name = "marstek"

    def __init__(self, units: tuple[UnitSpec, ...] | None = None, default_power_w: float = 2500.0, default_cutoff: float = 10.0) -> None:
        self.units = MARSTEK_UNITS if units is None else units
        self.default_power_w = default_power_w  # when a unit has no power-limit entity and no setting
        self.default_cutoff = default_cutoff
        self.venus_e: frozenset[str] = frozenset()  # the units that are a Marstek Venus E, any version (set by the coordinator, which knows the models)
        self.gemeten: dict[str, dict[str, float]] = {}  # per unit key the power that is set in the battery, as Pro measured it: {"laden_w": W, "ontladen_w": W} (set by the engine, eigengrens.py)
        self.marstek_onbekend: frozenset[str] = frozenset()  # the units that are a Marstek of which the model is not known

    def control_entities(self) -> dict[str, dict[str, str | None]]:
        """Per unit key the control entity names (read-only data: what a steering step would write to)."""
        out: dict[str, dict[str, str | None]] = {}
        for u in self.units:
            if u.ext is None:
                out[u.key] = {"mode": u.ctl_mode, "action": u.ctl_action, "charge_w": u.ctl_charge_w, "discharge_w": u.ctl_discharge_w}
            else:  # another brand: its control entities by role (and, for a battery steered by actions, the device that may be written to)
                out[u.key] = {**{r: e for r, e in u.ext.ctl.items() if e}, **({"dienst": f"device:{u.device_id}"} if u.ext.diensten and u.device_id else {})}
        return out

    def entity_ids(self) -> list[str]:
        out: list[str] = []
        for u in self.units:
            out += [e for e in (u.soc, u.power, u.cutoff, u.max_charge, u.max_discharge, u.nominal, u.measured, u.temp, u.energy_in, u.energy_out) if e]
            out += [u.monitor + t for t in MONITOR_TAILS if u.monitor]
            if u.ext is not None:  # the other entities a battery of another brand reads and is steered by (state tracking)
                out += [e for e in (u.ext.power_charge, u.ext.power_discharge, *u.ext.ctl.values(), *u.ext.extra.values()) if e and ":" not in e]  # not "device:<id>": no entities
        return out

    def read_unit(self, u: UnitSpec, state: StateGetter, opts: "dict[str, object] | None" = None, attrs: "AttrGetter | None" = None,
                  ems: "dict[str, dict[str, float]] | None" = None) -> UnitReading:
        """One unit with the values in use. Per field: the unit's own setting (> 0) wins, else the unit's own entity, else a default.
        The charge and discharge power are never above what the battery itself allows (``own_limit``): your own value may be lower, never higher."""
        o = opts or {}

        def own(what: str) -> float:
            try:
                return float(o.get(f"{u.key.lower()}_{what}") or 0)
            except (TypeError, ValueError):
                return 0.0

        written = {e for e in (u.ctl_mode, u.ctl_action, u.ctl_charge_w, u.ctl_discharge_w, *(u.ext.ctl.values() if u.ext is not None else ())) if e}

        def scaled(entity: str | None, v: float | None, kind: str) -> float | None:
            """``v`` of this entity in W (kind "w") or kWh (kind "kwh"), by its unit; None for no value, 0 or less (also "no limit" as -1) and for a unit Pro cannot use (A, Ah)."""
            if v is None or v <= 0:
                return None
            try:
                unit = str((attrs(entity) or {}).get("unit_of_measurement") or "").strip().lower() if attrs is not None else ""
            except (TypeError, AttributeError):
                unit = ""
            if unit in ("a", "ah", "%"):
                return None
            if kind == "w":
                return v * 1000.0 if unit == "kw" else v
            return v / 1000.0 if unit == "wh" else v

        def top_of(entity: str | None) -> float | None:
            """The ``max`` attribute of a number, in W."""
            if attrs is None or not entity:
                return None
            try:
                v = scaled(entity, float((attrs(entity) or {}).get("max")), "w")
            except (TypeError, ValueError):
                return None
            return v if v is not None and 100 < v < 100000 else None  # 100 (Home Assistant's default) or 1000000 says nothing about the battery

        def released(entity: str | None) -> float | None:
            """The power the integration says is released (for example 800 or 2500 W), at most the ``max`` of the number. Never an entity Pro writes itself:
            that is a set point, and reading it back would shrink Pro's own limit."""
            if attrs is None or not entity or entity in written:  # without attributes nothing is known about its unit
                return None
            v, top = scaled(entity, number(state, entity), "w"), top_of(entity)
            if v is not None and v >= 100000:  # a "no limit" figure
                v = None
            return min(v, top) if v is not None and top is not None else v

        def ceiling(what: str) -> float | None:
            """Anker SOLIX and Fox ESS give no entity for the highest power; there the number Pro sets is bounded by the battery itself."""
            if u.ext is None or not u.ext.profiel.startswith(("anker", "foxess", profielen.STREAM_KEY)):
                return None
            c = u.ext.ctl
            if profielen.rust_via_maxima(u.ext):  # here the two maxima are numbers of their own
                return top_of(c.get("ctl_limit_charge_w" if what == "max_laden_w" else "ctl_limit_discharge_w"))
            return top_of(c.get("ctl_setpoint_w") or c.get("ctl_charge_w" if what == "max_laden_w" else "ctl_discharge_w"))

        def own_limit(what: str, entity: str | None) -> "tuple[float | None, str]":
            """(the highest power, where it comes from): the integration first, else the factory value of the model."""
            v = released(entity)
            if v is None and entity not in written and not profielen.stopknop(u.ext):  # the ``max`` of that number is the same for every Indevolt: it says nothing about this battery
                v = top_of(entity)
            if v is None:
                v = ceiling(what)
            if v is not None:
                return v, "batterij"
            lim = u.type_w if u.type_w and u.type_w > 0 else None
            if u.type_uit_w and what == "max_ontladen_w":
                lim = u.type_uit_w
            eigen = own(what)
            zonder[what] = min(eigen, lim or eigen) if eigen > 0 else lim or self.default_power_w
            m = self.gemeten.get(u.key, {}).get(what[4:])  # nothing says it: what Pro measured, when that is lower
            if m and m < (lim or self.default_power_w):
                return m, "gemeten"
            return (lim, "model") if lim is not None else (None, "onbekend")

        bron: dict[str, str] = {}
        zonder: dict[str, float] = {}

        def pick(what: str, entity: str | None, default: float) -> float:
            v = own(what)
            lim, van = own_limit(what, entity) if what in ("max_laden_w", "max_ontladen_w") else (None, "")
            if v > 0:
                bron[what] = "eigen"
                return min(v, lim) if lim is not None else v
            if what in ("max_laden_w", "max_ontladen_w"):
                bron[what] = van
                return lim if lim is not None else default
            e = scaled(entity, number(state, entity), "kwh")
            if e is not None:
                bron[what] = "batterij"
                return e
            bron[what] = "model" if u.type_kwh else "onbekend"
            return default

        held = number(state, u.cutoff)  # the lowest level the battery itself keeps (read from the battery): the user's own value may be higher, never lower
        reserve = number(state, u.ext.extra.get("reserve")) if u.ext is not None and u.ext.extra.get("reserve") else None  # a backup reserve the battery does not go below either: never planned on
        if reserve is not None and 0.0 <= reserve <= 100.0:
            held = reserve if held is None else max(held, reserve)
        laag = venus_e_laagste(held) if u.key in self.venus_e or (held is None and u.key in self.marstek_onbekend) else held  # what Pro takes as the lowest level of the battery itself; a Marstek of an unknown model only when it reports nothing
        van = "batterij" if laag == held else "model"
        grens = None if held is None else laag  # a battery that reports nothing sets no limit to the user's own value
        cut = own("soc_min")
        if cut <= 0:
            cut = self.default_cutoff if laag is None else laag
            bron["soc_min"] = "onbekend" if laag is None else van
        elif grens is not None and cut < grens:
            cut = grens
            bron["soc_min"] = van
        else:
            bron["soc_min"] = "eigen"
        hi = own("soc_max")
        bron["soc_max"] = "eigen" if hi > 0 else "automatisch"
        raw = (lambda v: None if v is None else v * u.power_sign)(number(state, u.power)) if u.ext is None else ext_power(u, state, attrs)
        sb = own("standby_w")  # the ONE place where the measured power of a unit comes in: what a resting battery draws (a measured power between -sb and +sb is 0 = rest; 0 = no filter) is filtered out here, so every reader gets the filtered number
        filtered = 0.0 if raw is not None and sb > 0 and abs(raw) <= sb else raw
        bron["standby_w"] = "automatisch" if sb == STANDBY_AUTO_W else "eigen"  # the standard of the type is the automatic value; 0 (filter off) and anything else is a choice of the user
        nominal = pick("capaciteit_kwh", u.nominal, u.type_kwh or DEFAULT_UNIT_KWH)
        m = (ems or {}).get(u.key)  # the capacity Battery Capacity Pro measured, via the EMS (connected, current, "gemeten"): the shared value is used before the own value
        # Battery Capacity Pro owns the usable capacity (via the EMS): Pro's usable kWh of this unit is the monitor's ``bruikbaar``, between the lowest
        # level of the battery itself and 100 %; the capacity in use follows from it. Without the monitor: the own value (nominal x (highest - lowest level)). Was: nominal x measured / setting.
        base = held if held is not None else cut  # the level the battery reports: the measurement of Battery Capacity Pro runs from there, also for a Venus E Pro counts lower for
        fac = 1.0
        # not the monitor's ``bruikbaar`` (a setting) but its MEASURED capacity: the usable kWh of this unit = ``gemeten`` (between the lowest
        # level of the battery and 100 %), so the kWh in it now = gemeten x (charge level - lowest level) / (100 - lowest level), at every reading. Without a measurement: the own value (bron stays as it was).
        if m and float(m.get("gemeten") or 0) > 0 and nominal > 0 and base < 100:
            fac = float(m["gemeten"]) * 100 / (100 - base) / nominal
            bron["capaciteit_kwh"] = "ems"
        return UnitReading(
            key=u.key, soc=number(state, u.soc), power_w=filtered, power_raw_w=raw, standby_w=sb, cutoff=cut, cutoff_batt=grens,
            max_charge_w=pick("max_laden_w", u.max_charge, self.default_power_w), max_discharge_w=pick("max_ontladen_w", u.max_discharge, self.default_power_w),
            limit_charge_w=own_limit("max_laden_w", u.max_charge)[0], limit_discharge_w=own_limit("max_ontladen_w", u.max_discharge)[0], temp_c=number(state, u.temp), energy_in_kwh=number(state, u.energy_in), energy_out_kwh=number(state, u.energy_out), bron=bron,
            zonder_meting=zonder, capacity_kwh=nominal * fac, nominal_kwh=nominal, gemeten_kwh=float(m["gemeten"]) if m and m.get("gemeten") else None, factor=fac, soc_max=min(hi, 100.0) if hi > 0 else 100.0,
            hoog_batt=None if u.ext is None else hoogste_batterij(state, [u.ext.extra[r] for r in ("soc_max_batt", "soc_max") if u.ext.extra.get(r)]))

    def read(self, state: StateGetter, opts: "dict[str, object] | None" = None, attrs: "AttrGetter | None" = None, ems: "dict[str, dict[str, float]] | None" = None) -> BatteryReading:
        try:
            reserve = float((opts or {}).get("minimale_reserve_kwh") or 0.0)
        except (TypeError, ValueError):
            reserve = 0.0
        # no automatic reserve any more (was: 1 kWh while a battery has its emergency power output on): 0 = no reserve, Pro uses everything down to the
        # lowest level of the battery itself; who wants a reserve fills in the setting. During a power cut Pro still writes nothing (offgrid.py).
        return combine(apply_reserve([self.read_unit(u, state, opts, attrs, ems) for u in self.units], reserve))

    def read_without(self, rows: list[UnitReading], reserve_kwh: float) -> BatteryReading:
        """(1.1.2) The battery of the units that can be used: ``rows`` are readings of ``read`` (their lowest level already holds a share of the reserve); that share is taken off again
        and the whole reserve is spread over the units that are left, so the plan keeps the reserve and the margin of what is there."""
        base = [dataclasses.replace(r, cutoff=round(r.cutoff - r.reserve_kwh * 100 / r.capacity_kwh, 6), reserve_kwh=0.0) if r.reserve_kwh > 0 and r.capacity_kwh > 0 else r for r in rows]
        return combine(apply_reserve(base, reserve_kwh))


RESERVE_MAX_PCT = 80.0  # the planner works with a lowest level of at most 80 % (engine.py): the reserve never raises the lowest level of a battery above it, so plan and execution keep the same floors


def apply_reserve(rows: list[UnitReading], reserve_kwh: float) -> list[UnitReading]:
    """The minimum reserve: ``reserve_kwh`` that the batteries together always keep available (0 = off). Pro spreads it over the units itself, by their discharge power (two equal
    batteries hold half each), so that together they can still deliver their full power (2 x 2500 W = 5000 W) as long as the reserve lasts; a unit that cannot hold its share (it has less room between its levels)
    passes the rest on to the others. The share is added to the lowest level of the unit (``cutoff``), so the plan and the execution both keep to it: the batteries stop discharging there, and the usual spread
    (one unit at low demand, the lead of the wear balance) works above those levels. The reserve counts in usable kWh, above the lowest level of the unit; more than all units can hold (up to 80 % of their capacity): they hold all they can."""
    if reserve_kwh <= 1e-9 or not rows:
        return rows
    room = {r.key: max(r.capacity_kwh * (min(r.soc_max, RESERVE_MAX_PCT) - r.cutoff) / 100, 0.0) for r in rows}  # never above RESERVE_MAX_PCT: the plan does not count with a lowest level above it
    weight = {r.key: max(float(r.max_discharge_w), 1.0) for r in rows}
    share = {r.key: 0.0 for r in rows}
    left, open_ = float(reserve_kwh), [r.key for r in rows if room[r.key] > 1e-9]
    for _ in range(len(rows) + 1):
        if left <= 1e-9 or not open_:
            break
        total = sum(weight[k] for k in open_)
        give = {k: min(left * weight[k] / total, room[k] - share[k]) for k in open_}
        for k, v in give.items():
            share[k] += v
        left -= sum(give.values())
        open_ = [k for k in open_ if room[k] - share[k] > 1e-9]
    out: list[UnitReading] = []
    for r in rows:
        sh = share[r.key]
        if sh <= 1e-9 or r.capacity_kwh <= 0:
            out.append(r)
            continue
        cut = round(min(r.cutoff + sh / r.capacity_kwh * 100, r.soc_max, max(RESERVE_MAX_PCT, r.cutoff)), 6)
        out.append(dataclasses.replace(r, cutoff=cut, reserve_kwh=round((cut - r.cutoff) * r.capacity_kwh / 100, 3)))  # what the unit really holds (the lowest level can be capped)
    return out


def combine(rows: list[UnitReading]) -> BatteryReading:
    """Several units as one battery. Everything about the total is CALCULATED from the units: capacity and powers are sums, the stored energy is
    the sum of soc x capacity per unit, the lowest and highest level are the energy at the units' own levels over the total capacity."""
    cap = sum(r.capacity_kwh for r in rows)
    ok = bool(rows) and all(r.soc is not None and 0 <= r.soc <= 100 for r in rows)
    stored = sum(r.capacity_kwh * float(r.soc) / 100 for r in rows) if ok else None
    pw = [r.power_w for r in rows]
    hi = round(sum(r.capacity_kwh * r.soc_max for r in rows) / cap, 6) if cap > 0 else 100.0
    lo = round(sum(r.capacity_kwh * r.cutoff for r in rows) / cap, 6) if cap > 0 else 10.0
    return BatteryReading(
        ok=ok, capacity_kwh=cap, soc_min=lo, stored_kwh=stored,
        power_w=None if any(p is None for p in pw) or not pw else float(sum(pw)),  # type: ignore[arg-type]
        power_raw_w=None if any(r.asked_power_w is None for r in rows) or not rows else float(sum(r.asked_power_w for r in rows)),  # type: ignore[misc]
        max_charge_w=sum(r.max_charge_w for r in rows), max_discharge_w=sum(r.max_discharge_w for r in rows), units=rows, soc_max=hi,
        usable_kwh=sum(r.usable_kwh for r in rows), usable_now_kwh=sum(float(r.usable_now_kwh) for r in rows) if ok else None)


def spec_from_found(key: str, f: "Found", profile: "Any | None" = None, overrides: "dict[str, str] | None" = None) -> UnitSpec:
    """The unit of a battery Pro found by itself: its entities by role (the four control entities too), the capacity of its type beforehand. It is steered only after the user confirmed it.
    A battery of another brand (found in the entity registry, or added by the user) gets ``ext``; ``profile`` is given for a device the user added; ``overrides``: the choices of the user for the sign of the
    set point (``teken_instelpunt``) and of the battery power (``teken_batterijvermogen``)."""
    e = f.entities
    prof = profile if profile is not None else getattr(f, "profiel_obj", None) or (profielen.by_key(getattr(f, "profiel", None)) if getattr(f, "profiel", None) else None)
    if prof is None and getattr(f, "sturing", None):
        prof = profielen.by_key(f.sturing)
    if prof is not None:
        return _spec_other(key, f, prof, overrides or {})
    sign = {"+laden": 1.0, "-laden": -1.0}.get((overrides or {}).get("teken_batterijvermogen") or "", 1.0) if getattr(f, "vermogen_bron", None) == "alt" else 1.0  # only a power found by the registry words has a sign to choose; the default is plus = charging
    return UnitSpec(key, f.naam, e.get("soc") or "", e.get("power") or "", e.get("cutoff") or "", e.get("total"), e.get("max_charge"), e.get("max_discharge"),
                    e.get("ctl_mode"), e.get("ctl_action"), e.get("ctl_charge_w"), e.get("ctl_discharge_w"), type_kwh=f.type_kwh, type_w=f.type_w, gevonden=True, device_id=f.device_id, temp=e.get("temp"), energy_in=e.get("energy_in"), energy_out=e.get("energy_out"), power_sign=sign,
                    noodstroom=getattr(f, "noodstroom", ()))


def _spec_other(key: str, f: "Found", prof: Any, ov: "dict[str, str]") -> UnitSpec:
    e = f.entities
    sign = ov.get("teken_batterijvermogen") or prof.teken_batterijvermogen
    ctl = {r: v for r, v in e.items() if v and r.startswith("ctl_")}
    lezen = bool(getattr(f, "alleen_lezen", False))  # whatever the user described: nothing is written to it
    ext = UnitExt(profiel=prof.key, soort=profielen.KIND_READONLY if lezen else prof.soort, schrijfwijze="geen" if lezen else prof.schrijfwijze, power_charge=e.get("power_charge"), power_discharge=e.get("power_discharge"),
                  power_sign={"+laden": 1.0, "-laden": -1.0}.get(sign, 0.0), ctl=ctl, opties=dict(prof.opties), diensten=dict(prof.diensten),
                  teken_instelpunt=ov.get("teken_instelpunt") or prof.teken_instelpunt, eenheid_besturing_w=prof.eenheid_besturing_w, leverancier=prof.leverancier,
                  extra={**{r: v for r, v in e.items() if v and r in ("status", "huis_uit_w", "soc_max_batt", "soc_max", "reserve", "max_in", "max_uit")},
                         **({"vermogen": e.get("power") or "", "capaciteit": e.get("total") or ""} if prof.schrijfwijze == "ocean" else {}), "device_id": f.device_id, **({"overname_vlag": f.overname_vlag} if getattr(f, "overname_vlag", "") else {})},
                  platform=getattr(f, "platform", ""), blok=getattr(f, "blok", ""), power_richting=e.get("richting"))
    if prof.merk == "sessy" and not e.get("max_discharge"):
        e = {**e, "max_discharge": e.get("max_charge")}  # one maximum for both directions
    prof_in, prof_uit = (prof.max_charge_w, prof.max_discharge_w) if profielen.stopknop(ext) else (None, None)  # the first Indevolt charges faster than it discharges
    both = prof.max_charge_w if prof.max_charge_w and prof.max_charge_w == prof.max_discharge_w else None
    return UnitSpec(key, f.naam, e.get("soc") or "", e.get("power") or "", e.get("cutoff") or "", e.get("total"), e.get("max_charge"), e.get("max_discharge"), type_kwh=f.type_kwh or prof.capacity_kwh, type_w=both or f.type_w or prof_in, type_uit_w=prof_uit,
                    gevonden=True, device_id=f.device_id, temp=e.get("temp"), energy_in=e.get("energy_in"), energy_out=e.get("energy_out"), noodstroom=getattr(f, "noodstroom", ()), ext=ext)


def zonder_monitor(units: tuple[UnitSpec, ...]) -> tuple[UnitSpec, ...]:
    """Not connected to the EMS: Pro reads nothing of Battery Capacity Pro, so a unit loses every field that points at it (rated and measured
    capacity, cycles, age, health). Copies: the set-up units themselves stay as they are."""
    return tuple(dataclasses.replace(u, nominal=None, measured=None, monitor=None) if u.monitor else u for u in units)


UNIT_ENTITY_FIELDS = ("soc", "power", "cutoff", "nominal", "max_charge", "max_discharge", "ctl_mode", "ctl_action", "ctl_charge_w", "ctl_discharge_w", "measured", "temp", "energy_in", "energy_out",
                      "monitor", "status", "grid_fault", "backup")  # the entity fields of a unit that is set up by hand (apparaten.DeviceBook.eenheden)


def units_from_book(eenheden: "dict[str, dict[str, Any]] | None") -> tuple[UnitSpec, ...]:
    """The units an installation set up by hand, from Pro's own storage: per key (MT1, MT2 ...) a name and the entities. A unit without a state-of-charge and a power entity is left out.
    These units are always confirmed (they are not ``gevonden``): the user described them himself."""
    out: list[UnitSpec] = []
    for key in sorted((eenheden or {}), key=lambda k: (len(k), k)):
        d = (eenheden or {}).get(key) or {}
        if not (d.get("soc") and d.get("power")):
            continue
        out.append(UnitSpec(key, str(d.get("naam") or key), str(d["soc"]), str(d["power"]), str(d.get("cutoff") or ""),
                            **{f: str(d[f]) for f in UNIT_ENTITY_FIELDS if f not in ("soc", "power", "cutoff") and d.get(f)}))
    return tuple(out)


def resolve_units(state: StateGetter, found: "list[Found | None]", keys: tuple[str, ...], registered: Callable[[str], bool] | None = None, overrides_of: "Callable[[str], dict[str, str]] | None" = None,
                  own: "tuple[UnitSpec, ...] | None" = None) -> tuple[UnitSpec, ...]:
    """The units Pro works with. The units that are set up by hand (``own``: Pro's own storage) stay exactly as they are as soon as one of their state-of-charge entities exists (it has a state, or it is
    in the entity registry: right after a start the template sensors may not have a state yet, and the found batteries must not take their place then), so an existing installation does not change.
    Without them the batteries Pro found take their place (at most one per unit key). When nothing is found and nothing is set up by hand there is no unit at all: Pro never falls back on a battery
    that is not there. A ``None`` in the list is a place that stays empty: the batteries after it keep their key."""
    own = MARSTEK_UNITS if own is None else own
    if own and (any(state(u.soc) is not None or (registered is not None and registered(u.soc)) for u in own) or not any(found)):
        return own
    return tuple(spec_from_found(k, f, None, overrides_of(f.device_id) if overrides_of is not None else None) for k, f in zip(keys, found) if f is not None)


ADAPTERS: dict[str, Callable[..., BatteryAdapter]] = {"marstek": MarstekAdapter}
