"""Battery profiles of Batterijplan Pro (no Home Assistant imports): one profile per battery model, and what is known per kind of control .

A profile is data. It says how a model is recognised and steered, and what is known of it beforehand. Every field names its source in ``Profile.bron`` ("opdracht": the order of the user
of 20-11-2026; "bestaand": already in Pro and checked against real hardware; "ontwerp": a choice of Pro itself, not measured yet; "onbekend": not found anywhere, so ``None``).
A field that is ``None`` is unknown: it shows as "unknown, fill in" and Pro never calculates with an invented number. Only Marstek has entity names (``roles``) and is ``gecontroleerd``:
for every other brand no entity names exist in this code base, so the user chooses them (``custom_profile``) until a checked profile arrives (the "Nieuw apparaat" message).

Four kinds of control (``KINDS``): 1 one set point in W, 2 forced charge or discharge (mode + power, sometimes a target level), 3 work mode + limits, 4 read only. Marstek is kind 1 by decision, but its
writes stay what they are (mode + forcible action + two forcible powers): ``schrijfwijze`` is "marstek" and ``executor.commands`` writes it exactly as before (test_marstek_ongewijzigd.py).

``batteries.MARSTEK`` is built from the Marstek profiles here with the same regular expressions, letter for letter.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from typing import Any

# ---- kinds of control -------------------------------------------------------------------------------------------------------------------------------------------------------------
KIND_SETPOINT, KIND_FORCED, KIND_WORKMODE, KIND_READONLY = 1, 2, 3, 4
KINDS: dict[int, dict[str, Any]] = {
    # reaction_s: how long a battery of this kind takes to follow a new order (design value, not measured; Pro should measure it later)
    # tempo_start_s and tempo_min_s: for a device the user added by hand; a model of its own has both in its profile, with the source (``Tempo``)
    # grens_s: the wait of 1.2.0, still the longest one when a limit (peak, feed-in, phase) is hit and the battery must give relief: no battery may protect a fuse later than it did
    KIND_SETPOINT: {"naam": "instelpunt", "reactie_s": 3.0, "tempo_start_s": 30.0, "tempo_min_s": 30.0, "grens_s": 5.0, "per_seconde": True, "bron": "ontwerp"},
    KIND_FORCED: {"naam": "geforceerd", "reactie_s": 30.0, "tempo_start_s": 60.0, "tempo_min_s": 60.0, "grens_s": 60.0, "per_seconde": False, "bron": "ontwerp"},
    KIND_WORKMODE: {"naam": "werkmodus", "reactie_s": 120.0, "tempo_start_s": 900.0, "tempo_min_s": 900.0, "grens_s": 900.0, "per_seconde": False, "bron": "ontwerp"},
    KIND_READONLY: {"naam": "alleen_uitlezen", "reactie_s": None, "tempo_start_s": None, "tempo_min_s": None, "grens_s": None, "per_seconde": None, "bron": "ontwerp"},
}
WRITE_WAYS = ("marstek", "instelpunt", "geforceerd", "werkmodus", "dienst", "geen")
SIGN_CHARGE_PLUS, SIGN_CHARGE_MINUS = "+laden", "-laden"  # the sign of the battery power a brand reports: Pro itself always counts plus = charging
SUPPLIER_KEY = "leverancier"  # a battery the supplier steers (Tibber Smart Battery on Solis, Zonneplan Nexus): read only, calculated along

NUMERIC_FIELDS = ("capacity_kwh", "max_charge_w", "max_discharge_w", "soc_min", "soc_max", "standby_w", "rte", "warranty_cycles", "warranty_years", "reaction_s", "min_step_w", "phases")
INFO_FIELDS = ("capacity_kwh", "max_charge_w", "max_discharge_w", "soc_min", "soc_max", "standby_w", "rte", "warranty_cycles", "warranty_years", "reaction_s", "min_step_w", "phases")


@dataclass(frozen=True)
class Reg:
    """How a brand is recognised in the entity registry (not by entity id, which depends on the name of the device): the platform, the model of the device, and per role the domain and the
    keys (the translation key, or the end of the unique id, or the original name, written in lower case with underscores). Entities are grouped per device; an entity belongs to the role of its
    LONGEST matching key. ``require``: the roles a device must have to count as a battery of this brand."""

    platforms: tuple[str, ...] = ()  # () = any platform (a brand that is set up with a package of Modbus and template entities)
    device_model: str = ""  # pattern of the model of the device ("" = any)
    zonder_apparaat: bool = False  # entities without a device count too (a package of template entities has none)
    require: tuple[str, ...] = ("soc",)
    roles: dict[str, tuple[str, tuple[str, ...]]] = field(default_factory=dict)  # role -> ("domain" or "domain|domain", keys)


@dataclass(frozen=True)
class Profile:
    """One battery model. ``None`` = unknown."""

    key: str
    merk: str  # brand key
    merk_label: str
    model: str
    variant: str = ""
    soort: int = KIND_READONLY
    schrijfwijze: str = "geen"
    roles: dict[str, tuple[str, str]] = field(default_factory=dict)  # role -> (entity domain, end of the object id); empty = the user chooses the entities
    match: str = ""  # pattern in the text of the device (name, model) that recognises this model
    naam_hint: str = ""  # pattern in the text of a device that hints at the brand (only used to preselect a profile, never to steer)
    capacity_kwh: float | None = None
    max_charge_w: float | None = None
    max_discharge_w: float | None = None
    soc_min: float | None = None
    soc_max: float | None = None
    standby_w: float | None = None
    rte: float | None = None  # start value of the round-trip efficiency (factory); Pro learns the real one from the counters later
    warranty_cycles: float | None = None
    warranty_years: float | None = None
    reaction_s: float | None = None
    tempo_start_s: float | None = None  # the round in which Pro regulates and writes until the reaction time is measured
    tempo_min_s: float | None = None  # ... and the fastest round ever, whatever is measured: faster can do harm. None = the values of the kind (``tempo``)
    tempo_bron: str = ""  # where the fastest round comes from
    tempo_reden: str = ""  # why it is what it is
    min_step_w: float | None = None
    phases: str | None = None  # "1", "3" or "1/3" (a choice)
    teken_batterijvermogen: str = SIGN_CHARGE_PLUS
    ronde: int = 1
    leverancier: bool = False  # steered by the supplier: read only, label "gestuurd door je leverancier"
    gecontroleerd: bool = False  # entities and limits checked against a real installation
    registry: Reg | None = None  # recognition in the entity registry (platform + keys per device); None = Marstek (by the end of the entity id)
    opties: dict[str, str] = field(default_factory=dict)  # known option texts of the select entities: charge, discharge, stop, self, sturen (the option that hands control to Pro), los (the option that gives it back)
    diensten: dict[str, str] = field(default_factory=dict)  # control by actions of the integration: charge, discharge, charge_soc, discharge_soc, stop -> "domain.service"
    teken_instelpunt: str | None = None  # the sign of the set point: "+laden" (plus = charging) or "-laden"; None = unknown, then the unit is only read until the user chooses it
    eenheid_besturing_w: float | None = None  # watts per unit of the power number that is written when its own unit says nothing (1000 when the number is in kW)
    bijzonderheden: str = ""
    bron: dict[str, str] = field(default_factory=dict)  # per field: opdracht | bestaand | ontwerp | onbekend

    def kind(self) -> dict[str, Any]:
        return KINDS[self.soort]

    def value(self, name: str) -> Any:
        """The value of a numeric field; the reaction time falls back on the one of the kind (design value)."""
        v = getattr(self, name)
        if v is None and name == "reaction_s":
            return self.kind()["reactie_s"]
        return v

    def source(self, name: str) -> str:
        if getattr(self, name) is None:
            return "ontwerp" if name == "reaction_s" and self.kind()["reactie_s"] is not None else "onbekend"
        return self.bron.get(name, "onbekend")

    @property
    def can_write(self) -> bool:
        return self.soort != KIND_READONLY and self.schrijfwijze != "geen" and not self.leverancier

    def label(self) -> str:
        zelfde = self.model.strip().casefold() == self.merk_label.strip().casefold()  # make and model the same word: shown once ("Sessy", not "Sessy Sessy")
        return " ".join(x for x in (self.merk_label, "" if zelfde else self.model, self.variant) if x)

    def as_dict(self) -> dict[str, Any]:
        """What the screens show: every field with its source; unknown stays None (the card says "unknown, fill in")."""
        out: dict[str, Any] = {"key": self.key, "merk": self.merk, "merk_label": self.merk_label, "model": self.model, "variant": self.variant, "label": self.label(), "soort": self.soort,
                               "schrijfwijze": self.schrijfwijze, "ronde": self.ronde, "leverancier": self.leverancier, "gecontroleerd": self.gecontroleerd,
                               "kan_sturen": self.can_write, "teken_batterijvermogen": self.teken_batterijvermogen, "bijzonderheden": self.bijzonderheden, "entiteiten_vast": bool(self.roles)}
        for f in INFO_FIELDS:
            out[f] = self.value(f)
            out[f + "_bron"] = self.source(f)
        return out


def _r(domain: str, tail: str) -> tuple[str, str]:
    return domain, tail


def _k(domain: str, *keys: str) -> tuple[str, tuple[str, ...]]:
    return domain, keys


# ---- Marstek: the roles and the models of batteries.MARSTEK (regular expressions letter for letter as they were) -----------------------------------------------------------------------
MARSTEK_ROLES: dict[str, tuple[str, str]] = {
    "soc": _r("sensor", r"_marstek_battery_state_of_charge"), "power": _r("sensor", r"_marstek_battery_power"), "total": _r("sensor", r"_marstek_battery_total_energy"),
    "cutoff": _r("number", r"_marstek_discharging_cutoff_capacity"), "max_charge": _r("number", r"_marstek_max_charge_power"),
    "max_discharge": _r("number", r"_marstek_max_discharge_power"),
    "ctl_mode": _r("select", r"_marstek_rs485_control_mode"), "ctl_action": _r("select", r"_marstek_forcible_charge_discharge"),
    "ctl_charge_w": _r("number", r"_marstek_forcible_charge_power"), "ctl_discharge_w": _r("number", r"_marstek_forcible_discharge_power"),
    "temp": _r("sensor", r"_marstek_min_cell_temperature"),
    "energy_in": _r("sensor", r"_marstek_total_charging_energy"), "energy_out": _r("sensor", r"_marstek_total_discharging_energy"),
}
_MB = {"capacity_kwh": "bestaand", "max_charge_w": "bestaand", "max_discharge_w": "bestaand", "standby_w": "bestaand", "soc_min": "onbekend"}
_M = dict(merk="marstek", merk_label="Marstek", soort=KIND_SETPOINT, schrijfwijze="marstek", roles=MARSTEK_ROLES, standby_w=25.0, gecontroleerd=True, naam_hint=r"marstek|venus",
          bijzonderheden="Writes mode + forcible action + two forcible powers (kind 1 by decision, written as before). Warranty: table in warranty.py.", bron={**_MB, "standby_w": "bestaand"})
# the order is the order of the words of the types: the first that matches counts (as in batteries.MARSTEK.types)
MARSTEK_MODELS: tuple[Profile, ...] = (
    Profile(key="marstek_b2500_v2", model="B2500", variant="v2", match=r"b2500", capacity_kwh=2.24, **_M),
    Profile(key="marstek_venus_e_v4", model="Venus E", variant="v4", match=r"venus_?e_?(v_?4|4_0)", capacity_kwh=5.024, **_M),
    Profile(key="marstek_venus_e_max", model="Venus E", variant="Max", match=r"venus_?e_?max", capacity_kwh=10.048, **_M),
    Profile(key="marstek_venus_e_pro", model="Venus E", variant="Pro", match=r"venus_?e_?pro", capacity_kwh=2.08, **_M),
    Profile(key="marstek_venus_e_v3", model="Venus E", variant="v3", match=r"vnse3|venus_?e_?(v_?3|3_0|gen_?3)", capacity_kwh=5.12, max_charge_w=2500.0, max_discharge_w=2500.0, **_M),
    Profile(key="marstek_venus_d", model="Venus D", match=r"vnsd|venus_?d($|_)", capacity_kwh=2.56, **_M),
    Profile(key="marstek_venus_c", model="Venus C", match=r"venus_?c($|_)", capacity_kwh=2.56, **_M),
    Profile(key="marstek_venus_e", model="Venus E", variant="v1/v2", match=r"(^|_)hmg($|_)|venus_?e_?(v_?[12]|2_0)", capacity_kwh=5.12, **_M),
)
MARSTEK_TYPE_NAMES = {"marstek_b2500_v2": "B2500 v2", "marstek_venus_e_v4": "Venus E v4", "marstek_venus_e_max": "Venus E Max", "marstek_venus_e_pro": "Venus E Pro", "marstek_venus_e_v3": "Venus E v3",
                      "marstek_venus_d": "Venus D", "marstek_venus_c": "Venus C", "marstek_venus_e": "Venus E"}  # the type names batteries.MARSTEK has always used (warranty.py looks them up)

# ---- the other round-1 profiles: kind and way of writing from the order of the user (20-11-2026); the registry keys, option texts and actions are those of the public source of the common
# integrations (delivered by the user as knowledge, 20-11-2026: "bron": "opdracht"); capacity and limits per model stay UNKNOWN (None) --------------------------------------------------------------
_O = {"soort": "opdracht", "schrijfwijze": "opdracht", "registry": "opdracht", "opties": "opdracht"}
HUAWEI_REG = Reg(("huawei_solar",), r"^batteries$", False, ("soc", "power"), {
    "soc": _k("sensor", "storage_state_of_capacity"), "total": _k("sensor", "storage_rated_capacity"), "power": _k("sensor", "storage_charge_discharge_power"), "status": _k("sensor", "storage_running_status"),
    "ctl_work_mode": _k("select", "storage_working_mode_settings"), "max_charge": _k("number", "storage_maximum_charging_power"), "max_discharge": _k("number", "storage_maximum_discharging_power"),
    "soc_max_batt": _k("number", "storage_charging_cutoff_capacity"), "cutoff": _k("number", "storage_discharging_cutoff_capacity"), "grid_charge_w": _k("number", "storage_power_of_charge_from_grid"),
    "grid_charge_switch": _k("switch", "storage_charge_from_grid_function")})
SESSY_REG = Reg(("sessy",), "", False, ("soc", "power_charge", "power_discharge"), {
    "soc": _k("sensor", "state_of_charge"), "power_charge": _k("sensor", "charge_power"), "power_discharge": _k("sensor", "discharge_power"), "status": _k("sensor", "battery_system_state"),
    "ctl_work_mode": _k("select", "battery_strategy", "power_strategy"), "ctl_setpoint_w": _k("number", "power_setpoint"), "max_charge": _k("number", "maximum_power", "maximumpower"), "cutoff": _k("number", "minimum_state_of_charge"),
    "grid_target_w": _k("number", "grid_target")})
ZENDURE_REG = Reg((), "", False, ("soc", "power_charge", "power_discharge", "ctl_setpoint_w"), {  # the platform name of the official integration is not given: any platform, recognised by its own keys
    "soc": _k("sensor", "electric_level"), "total": _k("sensor", "total_kwh", "kwh"), "power_charge": _k("sensor", "output_pack_power"), "power_discharge": _k("sensor", "pack_input_power"), "huis_uit_w": _k("sensor", "output_home_power"),
    "ctl_work_mode": _k("select", "operation"), "ctl_setpoint_w": _k("number", "manual_power"), "max_charge": _k("number", "input_limit"), "max_discharge": _k("number", "output_limit"),
    "cutoff": _k("number", "min_soc"), "soc_max_batt": _k("number", "soc_set"), "ac_mode": _k("select", "ac_mode")})
ANKER_REG = Reg(("anker_solix_official",), "", False, ("soc", "power_charge", "power_discharge"), {
    "soc": _k("sensor", "battery_soc"), "total": _k("sensor", "rated_energy"), "power_charge": _k("sensor", "battery_charging_power"), "power_discharge": _k("sensor", "battery_discharging_power"),
    "energy_in": _k("sensor", "cumulative_charge_energy"), "energy_out": _k("sensor", "cumulative_discharge_energy"),
    "max_charge": _k("number|sensor", "max_charge_power"), "max_discharge": _k("number|sensor", "max_discharge_power"),
    "ctl_work_mode": _k("select", "operating_mode"), "ctl_direction": _k("select", "battery_power_direction"), "ctl_setpoint_w": _k("number", "battery_power_setpoint", "battery_charge_discharge_setpoint"),
    "soc_max_batt": _k("number", "charging_limit_soc"), "cutoff": _k("number", "discharge_limit_soc")})
SUNGROW_REG = Reg((), "", True, ("soc", "ctl_work_mode", "ctl_action"), {  # normally a package of Modbus and template entities: no platform, no device
    "soc": _k("sensor", "battery_level"), "power": _k("sensor", "battery_power"), "total": _k("sensor", "battery_capacity_high_precision", "uid_battery_capacity_high_precision"),
    "ctl_work_mode": _k("select", "ems_mode", "uid_ems_mode"), "ctl_action": _k("select", "battery_forced_charge_discharge"), "ctl_power_w": _k("number", "battery_forced_charge_discharge_power"),
    "max_charge": _k("number", "battery_max_charge_power"), "max_discharge": _k("number", "battery_max_discharge_power")})
FOXESS_REG = Reg(("foxess_modbus",), "", False, ("soc", "ctl_action"), {
    "soc": _k("sensor", "battery_soc"), "ctl_work_mode": _k("select", "work_mode"), "ctl_action": _k("select", "force_charge_mode"),
    "ctl_charge_w": _k("number", "force_charge_power"), "ctl_discharge_w": _k("number", "force_discharge_power"),  # these two numbers are in kW
    "soc_max_batt": _k("number", "force_charge_max_soc"), "cutoff": _k("number", "min_soc"), "soc_max": _k("number", "max_soc"), "cutoff_grid": _k("number", "min_soc_on_grid")})
# Recognised by the platform of the integration and fixed keys .
SIGENERGY_REG = Reg(("sigen",), "", False, ("soc", "power"), {  # the whole plant; power in kW, + = charging; the limits are in kW and count as the power in a command mode
    "soc": _k("sensor", "plant_ess_soc"), "power": _k("sensor", "plant_ess_power"), "total": _k("sensor", "plant_ess_rated_energy_capacity"),
    "max_charge": _k("sensor", "plant_ess_rated_charging_power"), "max_discharge": _k("sensor", "plant_ess_rated_discharging_power"), "ctl_work_mode": _k("switch", "plant_remote_ems_enable"), "ctl_action": _k("select", "plant_remote_ems_control_mode"),
    "ctl_charge_w": _k("number", "plant_ess_max_charging_limit"), "ctl_discharge_w": _k("number", "plant_ess_max_discharging_limit")})
VICTRON_REG = Reg(("victron_gx", "victron"), "", False, ("soc", "power"), {  # the two usual ways a GX device is read: the system values, + = charging
    "max_charge": _k("number", "system_ess_max_charge_power"), "max_discharge": _k("number", "system_ess_max_inverter_power_limit"),
    "soc": _k("sensor", "system_dc_battery_soc", "system_battery_soc"), "power": _k("sensor", "system_dc_battery_power", "system_battery_power")})
# The batteries of one integration that serves many brands (Voltdeer, Sunpura, Lunergy, AEG Solarcube, TSUN and more): recognised by the platform and the fixed keys of its entities, never
# by a name. Every hub is its own device with its own entities (the entity ids of the second and third hub get a suffix), so the match is per device on the unique id or the translation key. A set point number
# (plus = charging, minus = discharging, 0 = rest) and a work mode select. In a stack only the master has the set point: a device without it is only read.
HUB_REG = Reg(("aecc_battery",), "", False, ("soc", "power"), {
    "soc": _k("sensor", "battery_soc"), "power": _k("sensor", "battery_power"), "energy_in": _k("sensor", "energy_charged"), "energy_out": _k("sensor", "energy_discharged"),
    "cutoff": _k("number", "discharge_limit"), "soc_max_batt": _k("number", "charge_limit"),
    "ctl_setpoint_w": _k("number", "signed_power_setpoint", "power_setpoint"), "ctl_direction": _k("select", "battery_direction"),  # (1.0.9) the signed set point first; without it the direction and the unsigned slider
    "ctl_work_mode": _k("select", "work_mode")})
HUB_KEY = "hub_batterij"
# Profiles round 1: recognised by the platform and the fixed keys of the entities (translation key, end of the unique id or original name), never by a name.
ECOFLOW_REG = Reg(("ha_ecoflow_official",), "", False, ("soc", "ctl_setpoint_w"), {  # the local Modbus integration of EcoFlow (STREAM, PowerOcean): the key is the register
    "soc": _k("sensor", "reg_020e"), "power": _k("sensor", "reg_020c"), "energy_in": _k("sensor", "reg_08b0"), "energy_out": _k("sensor", "reg_08c0"),
    "ctl_setpoint_w": _k("number", "reg_023a"), "ctl_work_mode": _k("select", "reg_0263"), "soc_max_batt": _k("number", "reg_2201"), "cutoff": _k("number", "reg_2200")})
MYGRID_REG = Reg(("mqtt",), "", False, ("soc", "power", "ctl_setpoint_w"), {  # ModuleTwo over MQTT discovery: the object ids soc, power, power_setpoint (the Wh counters are not read: Pro counts kWh)
    "soc": _k("sensor", "soc", "state_of_charge"), "power": _k("sensor", "power"), "ctl_setpoint_w": _k("number", "power_setpoint")})
HOMEVOLT_REG = Reg(("homevolt",), "", False, ("soc", "ctl_work_mode", "ctl_action", "ctl_power_w"), {  # the system level; the battery blades have no key of their own here
    "soc": _k("sensor", "state_of_charge"), "ctl_work_mode": _k("switch", "local_mode"), "ctl_action": _k("select", "battery_mode"), "ctl_power_w": _k("number", "setpoint")})
GOODWE_REG = Reg(("goodwe",), "", False, ("soc", "ctl_work_mode"), {  # the inverter with a battery: sensors are named by the original name, the select by its translation key
    "soc": _k("sensor", "battery_state_of_charge"), "power": _k("sensor", "battery_power"), "ctl_work_mode": _k("select", "operation_mode")})
# the set point of the inverter and the ESS mode sit on other devices than the battery values; they are added when there is exactly one of each (batteries._victron_control)
# (17-12-2026, punt 9 and 10) read only until a practical test. Plug-in battery: the level and the active power of the battery device itself (the P1 meter has the power key but no level, so it never counts).
HOMEWIZARD_REG = Reg(("homewizard",), "", False, ("soc", "power"), {"soc": _k("sensor", "state_of_charge_pct"), "power": _k("sensor", "active_power_w")})
# MS-A2 over MQTT discovery: the object ids soc and bat_p; the select ems_mode and the number power_ctrl are not read (no control roles: nothing to steer with).
HOYMILES_MSA2_REG = Reg(("mqtt",), "", False, ("soc", "power"), {"soc": _k("sensor", "soc"), "power": _k("sensor", "bat_p")})
# ---- the pace per model ------------------------------------------------------------------------------------------------------------------------------
# The round of the regulation and of the writes = the slowest of: the meter, the measured reaction time, ``tempo_min_s``. The rule for ``tempo_min_s``: proof that faster is safe = that pace; proof of harm = the safe
# limit; no proof = never more often than Pro wrote in practice until 1.2.0 (30 s for a set point, 60 s for a forced command), only slower when the battery turns out slower.
def _tempo(start: float, snelst: float, bron: str, reden: str) -> dict[str, Any]:
    return {"tempo_start_s": start, "tempo_min_s": snelst, "tempo_bron": bron, "tempo_reden": reden}


_T_ZENDURE = _tempo(30.0, 5.0, "zenSDK docs/en_properties.md; Zendure-HA device.py and const.py", "smartMode 1: 'Parameters are not written to flash', 'Recommended for frequent configuration changes'; the integration sets it with every power and regulates every 4 s itself")
_T_VICTRON = _tempo(30.0, 5.0, "Victron, ESS mode 2 and 3 (manual)", "the external control is made for an own control loop: 'update the set-point frequently', at least every 60 s; wear is only named for the setting in register 2700, which Pro does not write")
_T_FOXESS = _tempo(30.0, 10.0, "foxess_modbus remote_control_manager.py and inverter_adapters.py (_DEFAULT_POLL_RATE)", "the integration itself writes the power to the inverter again at every poll, standard every 10 s; the number Pro writes is only its input")
_T_ANKER = _tempo(30.0, 30.0, "Anker SOLIX Modbus protocol V1.0.0; the official integration", "neither says how often the set point may be written ('may take several seconds to process'): no proof, so not faster")
_T_SESSY = _tempo(30.0, 30.0, "Sessy local API; the integration", "no limit named; the example of the maker of the integration writes every minute: no proof, so not faster")
_T_ECOFLOW = _tempo(30.0, 30.0, "the local Modbus integration of EcoFlow", "a poll of 5 s and a heartbeat of 20 s, no word about writing the set point: no proof, so not faster")
_T_MYGRID = _tempo(30.0, 30.0, "MyGrid ModuleTwo, MQTT", "applies the set point about once a second, 'not a recommended polling rate', and 'writes stay on the device across a reboot' (it is kept): no proof, so not faster")
_T_HUB = _tempo(30.0, 30.0, "aecc-battery-local coordinator.py", "every set point rewrites a time slot of the schedule on the device (3003): no proof that it may be faster")
_T_HUAWEI = _tempo(60.0, 60.0, "huawei_solar (four registers per command, a poll of 30 s); a project that measured the writes", "over 4,300 writes a day on the SDongle at a write every 5 to 10 s, brought back to 120 s there: no proof that faster is safe")
_T_SUNGROW = _tempo(60.0, 60.0, "Sungrow Modbus protocol V1.1.11", "the writable registers 'do not support frequent periodic reading and setting' through a WiNet-S, WiNet-S2 or Logger1000")
_T_SIGENERGY = _tempo(60.0, 60.0, "Sigenergy Modbus protocol V2.9 and V2.10", "only the shortest time between two requests is named (1000 ms, 100 ms), not how often a setting may be written: no proof, so not faster")
_T_HOMEVOLT = _tempo(60.0, 60.0, "Homevolt: the library of the integration (sched_set)", "every command replaces the whole schedule on the device, a poll of 15 s: no proof, so not faster")
_T_SOLIS = _tempo(60.0, 60.0, "Solis Modbus document; esphome-solis", "part of the registers is EEPROM ('too frequent operation will lead to irreversible hardware damage'), the forced power (43135, 43136) is not; the user picks the entities, so never faster than it was")
_T_GOODWE = _tempo(900.0, 900.0, "GoodWe: the select of the integration", "only a work mode can be chosen, no power: once a quarter of an hour, as it was")
_T_MARSTEK_TCP = _tempo(10.0, 5.0, "decision and simulation of 23-12-2026 (sim_bijsturen.py)", "comes to rest in about a minute; no source says how often may be written, so not under the pace of a usual meter")
_T_MARSTEK_API = _tempo(60.0, 60.0, "marstek_local_api README", "'Faster intervals than 60s can lead to the battery becoming unresponsive'")
_Z = dict(**_T_ZENDURE, merk="zendure", merk_label="Zendure", soort=KIND_SETPOINT, schrijfwijze="instelpunt", naam_hint=r"zendure|solarflow", registry=ZENDURE_REG, bron=_O, teken_instelpunt=None,
          opties={"sturen": "Manual Power", "los": "Smart Matching", "stop": "Off"}, teken_batterijvermogen=SIGN_CHARGE_PLUS,
          bijzonderheden="HEMS in the Zendure app must be OFF, otherwise two systems steer at once. Charge power = output_pack_power, discharge power = pack_input_power. The sign of the set point manual_power is not given: unknown until the user chooses it.")
_ANK_REG = dict(**_T_ANKER, merk="anker", merk_label="Anker SOLIX", soort=KIND_SETPOINT, schrijfwijze="instelpunt", naam_hint=r"anker|solix|solarbank", registry=ANKER_REG, bron=_O,
                opties={"sturen": "third_party_control", "charge": "charge", "discharge": "discharge"},
                bijzonderheden="Through entities of the official Anker SOLIX integration: operating_mode third_party_control hands control to Pro, battery_power_direction (charge or discharge) plus the set point battery_power_setpoint (a power, never negative). "
                                "A device that only offers the signed number battery_charge_discharge_setpoint (no direction select) is steered with that one number: its sign is not given, so it is unknown until the user chooses it.")
PROFILES_OTHER: tuple[Profile, ...] = (
    Profile(key="zendure_solarflow_800", model="SolarFlow", variant="800", **_Z),
    Profile(key="zendure_solarflow_1600_ac_plus", model="SolarFlow", variant="1600 AC+", **_Z),
    Profile(key="zendure_solarflow_2400_ac", model="SolarFlow", variant="2400 AC", capacity_kwh=2.88, max_charge_w=2400.0, max_discharge_w=2400.0, **_Z),  # factory values with one AB3000X 
    Profile(key="zendure_solarflow_ac_plus", model="SolarFlow", variant="AC+", **_Z),
    Profile(key="zendure_solarflow_pro", model="SolarFlow", variant="Pro", **_Z),
    Profile(key="anker_solix_official", model="Solarbank", variant="via de officiële integratie", **_ANK_REG),
    Profile(key="anker_solarbank_max_ac", model="Solarbank", variant="Max AC", match=r"max_?ac", capacity_kwh=7.0, max_charge_w=3500.0, max_discharge_w=3500.0, **_ANK_REG),  # factory values 
    Profile(key="sessy", **_T_SESSY, merk="sessy", merk_label="Sessy", model="Sessy", soort=KIND_SETPOINT, schrijfwijze="instelpunt", naam_hint=r"sessy", registry=SESSY_REG, bron=_O, teken_instelpunt=None,
            bijzonderheden="Power from Charge Power and Discharge Power (the plain Power sensor is not used: its sign is not given). Power Strategy is a select, Power Setpoint a number; the sign of the set point is not given: unknown until the user chooses it."),
    Profile(key="huawei_luna2000", **_T_HUAWEI, merk="huawei", merk_label="Huawei", model="SUN2000 + LUNA2000", soort=KIND_FORCED, schrijfwijze="dienst", naam_hint=r"huawei|sun2000|luna2000", registry=HUAWEI_REG, bron=_O,
            diensten={"charge": "huawei_solar.forcible_charge", "discharge": "huawei_solar.forcible_discharge", "charge_soc": "huawei_solar.forcible_charge_soc",
                      "discharge_soc": "huawei_solar.forcible_discharge_soc", "stop": "huawei_solar.stop_forcible_charge"}, teken_batterijvermogen=SIGN_CHARGE_PLUS,
            bijzonderheden="Steered by actions of the integration (device_id, duration in minutes, power), allowed by design: forcible_charge, forcible_discharge, forcible_charge_soc, forcible_discharge_soc, stop_forcible_charge. The battery device has the model Batteries."),
    Profile(key="sungrow_sh", **_T_SUNGROW, merk="sungrow", merk_label="Sungrow", model="SH", soort=KIND_FORCED, schrijfwijze="geforceerd", naam_hint=r"sungrow", registry=SUNGROW_REG, bron=_O,
            opties={"sturen": "Forced mode", "los": "Self-consumption mode (default)", "stop": "Stop (default)", "charge": "Forced charge", "discharge": "Forced discharge"}, teken_batterijvermogen="onbekend",
            bijzonderheden="Normally a package of Modbus and template entities (no platform, no device). EMS mode Forced mode, then the forced charge or discharge select and the forced power. The sign of Battery power is not given: unknown, the power is not used until the user chooses it."),
    Profile(key="foxess", **_T_FOXESS, merk="foxess", merk_label="Fox ESS", model="Fox ESS", soort=KIND_FORCED, schrijfwijze="geforceerd", naam_hint=r"fox_?ess|foxess", registry=FOXESS_REG, bron=_O, eenheid_besturing_w=1000.0,
            teken_batterijvermogen="onbekend", bijzonderheden="The forced powers force_charge_power and force_discharge_power are in kW (Pro converts to W by the unit of the number, else x1000). The option texts of force_charge_mode are taken from the entity itself. No battery power entity is given: the power is not read."),
    Profile(key="sigenergy_sigenstor", **_T_SIGENERGY, merk="sigenergy", merk_label="Sigenergy", model="SigenStor", soort=KIND_FORCED, schrijfwijze="geforceerd", naam_hint=r"sigen", registry=SIGENERGY_REG, bron=_O,
            opties={"sturen": "on", "charge": "Command Charging (PV First)", "discharge": "Command Discharging (ESS First)", "stop": "Standby"}, teken_batterijvermogen=SIGN_CHARGE_PLUS,
            bijzonderheden="The level and power of the whole plant (power in kW, plus = charging). Remote EMS switch, then the control mode and the charge or discharge limit in kW."),
    Profile(key="victron_gx", **_T_VICTRON, merk="victron", merk_label="Victron", model="GX", soort=KIND_SETPOINT, schrijfwijze="instelpunt", naam_hint=r"victron|venus_os|cerbo", registry=VICTRON_REG, bron=_O,
            opties={"sturen": "external_control"}, teken_instelpunt=SIGN_CHARGE_PLUS, teken_batterijvermogen=SIGN_CHARGE_PLUS,
            bijzonderheden="The system battery level and DC battery power of the GX device (plus = charging). Steering: ESS mode external control and the AC power set point of the inverter, split over its phases."),
    Profile(key="ecoflow_stream", **_T_ECOFLOW, merk="ecoflow", merk_label="EcoFlow", model="STREAM", soort=KIND_SETPOINT, schrijfwijze="instelpunt", naam_hint=r"ecoflow|stream|powerocean", registry=ECOFLOW_REG, bron=_O, teken_instelpunt=None,
            opties={"sturen": "0", "los": "1"}, teken_batterijvermogen="onbekend",
            bijzonderheden="Through the local integration of EcoFlow: the number reg_023a (battery charge/discharge setpoint, W) and the select reg_0263 (battery control mode: 0 Remote hands control to Pro, 1 Local gives it back). The sign of the set point and of the battery power is not given: unknown until the user chooses it."),
    Profile(key="mygrid_moduletwo", **_T_MYGRID, merk="mygrid", merk_label="MyGrid", model="ModuleTwo", soort=KIND_SETPOINT, schrijfwijze="instelpunt", naam_hint=r"mygrid|moduletwo", registry=MYGRID_REG, bron=_O, teken_instelpunt=SIGN_CHARGE_PLUS,
            teken_batterijvermogen=SIGN_CHARGE_PLUS, max_charge_w=1200.0, max_discharge_w=800.0, min_step_w=50.0,
            bijzonderheden="Local MQTT discovery. Power and Power Setpoint in W, plus = charging, minus = discharging, 0 = idle; 50 W steps, default -800 to +1200 W. The set point can only be written when the user chose Home Assistant control in the MyGrid app; "
                           "else it is unavailable. The battery keeps the last set point when Home Assistant stops, so a hand-back always writes 0."),
    Profile(key="homevolt", **_T_HOMEVOLT, merk="homevolt", merk_label="Homevolt", model="Homevolt", soort=KIND_FORCED, schrijfwijze="geforceerd", naam_hint=r"homevolt", registry=HOMEVOLT_REG, bron=_O,
            opties={"sturen": "on", "charge": "inverter_charge", "discharge": "inverter_discharge", "stop": "idle"}, teken_batterijvermogen="onbekend",
            bijzonderheden="Integration of Home Assistant itself. The switch Local mode hands control to Pro, the select Battery mode (idle, inverter_charge, inverter_discharge) is the action and the number Power setpoint (0 to 11000 W, never negative) the power. "
                           "The select and the number are only available when local mode is on. The sign of the power sensor is not given: the power is not read."),
    Profile(key="goodwe_eco", **_T_GOODWE, merk="goodwe", merk_label="GoodWe", model="Hybrid", soort=KIND_WORKMODE, schrijfwijze="werkmodus", naam_hint=r"goodwe", registry=GOODWE_REG, bron=_O,
            opties={"charge": "eco_charge", "discharge": "eco_discharge", "stop": "general"}, teken_batterijvermogen="onbekend",
            bijzonderheden="Limited: only the select Inverter operation mode (general, eco_charge, eco_discharge): charging and discharging at a fixed speed, the power cannot be set; only per quarter. The sign of the battery power is not given: the power is not read."),
    Profile(key=HUB_KEY, **_T_HUB, merk="hub", merk_label="Generic", model="battery", soort=KIND_SETPOINT, schrijfwijze="instelpunt", naam_hint=r"voltdeer|sunpura|lunergy|solarcube|tsun", registry=HUB_REG, bron=_O,
            opties={"sturen": "Custom / Manual", "los": "Self-Consumption (AI)", "charge": "Charge", "discharge": "Discharge"}, teken_instelpunt=SIGN_CHARGE_PLUS, teken_batterijvermogen=SIGN_CHARGE_PLUS,
            bijzonderheden="Set point number (plus = charging, minus = discharging, 0 = rest) and a work mode that Pro keeps before the first command and puts back exactly."),
    Profile(key="homewizard_plugin_battery", merk="homewizard", merk_label="HomeWizard", model="Plug-In Battery", soort=KIND_READONLY, schrijfwijze="geen", naam_hint=r"homewizard", registry=HOMEWIZARD_REG, bron=_O,
            teken_batterijvermogen=SIGN_CHARGE_PLUS, bijzonderheden="Read only until a practical test. Reads the level and the active power per battery (plus = charging, minus = delivering). Steering is later possible only through the group on the P1 or kWh meter: "
            "the select Battery group charging strategy (Net zero, Net zero charge only, Net zero discharge only, One-time full charge, Standby, Smart charging); there is no watt set point and discharging cannot go above the own consumption. "
            "Plan for later: Pro picks the mode per quarter hour (charge = One-time full charge, hold = Standby or Net zero charge only, Nul op de Meter = Net zero)."),
    Profile(key="hoymiles_msa2", merk="hoymiles", merk_label="Hoymiles", model="MS-A2", soort=KIND_READONLY, schrijfwijze="geen", naam_hint=r"hoymiles|ms-?a2", registry=HOYMILES_MSA2_REG, bron=_O,
            teken_batterijvermogen="onbekend", bijzonderheden="Read only until a practical test. Reads the level (soc) and the battery power (bat_p) over MQTT discovery. Only the master or a stand-alone device counts. "
            "The sign of bat_p is not given: unknown, the power is not used until the user chooses it. The select ems_mode (general, mqtt_ctrl) and the number power_ctrl (-1000 to 1000 W) are not used; the sign of power_ctrl is unknown."),
    Profile(key="solis", **_T_SOLIS, merk="solis", merk_label="Solis", model="Solis", soort=KIND_FORCED, schrijfwijze="geforceerd", naam_hint=r"solis", ronde=2, bron={"soort": "opdracht", "schrijfwijze": "opdracht"},
            bijzonderheden="No entity keys are known: the user chooses the entities."),
)
# a Marstek that Home Assistant reads over Modbus TCP and that has the control entities: steered by forced charge and discharge. Only used to steer (``Found.sturing``);
# what the screens show of the model still comes from the Marstek profiles.
MARSTEK_TCP = "marstek_modbus_tcp"
MARSTEK_TCP_PROFILE = Profile(key=MARSTEK_TCP, **_T_MARSTEK_TCP, merk="marstek", merk_label="Marstek", model="Venus", variant="Modbus TCP", soort=KIND_FORCED, schrijfwijze="geforceerd", bron={"soort": "opdracht", "schrijfwijze": "opdracht"},
                              opties={"stop": "standby", "charge": "charge", "discharge": "discharge", "sturen": "on"}, standby_w=25.0)
# a Marstek read by an integration that has an action to force a power for a number of seconds: steered with that action (only when Home Assistant knows it)
MARSTEK_PASSIVE = "marstek_local_api"
PASSIVE_SERVICE = "marstek_local_api.set_passive_mode"
MARSTEK_PASSIVE_PROFILE = Profile(key=MARSTEK_PASSIVE, **_T_MARSTEK_API, merk="marstek", merk_label="Marstek", model="Venus", variant="Local API", soort=KIND_FORCED, schrijfwijze="dienst", bron={"soort": "opdracht", "schrijfwijze": "opdracht"},
                                  diensten={"charge": PASSIVE_SERVICE, "discharge": PASSIVE_SERVICE, "stop": PASSIVE_SERVICE}, teken_instelpunt=SIGN_CHARGE_MINUS, standby_w=25.0)
SUPPLIER_PROFILE = Profile(key=SUPPLIER_KEY, merk="leverancier", merk_label="Leverancier", model="Gestuurd door je leverancier", soort=KIND_READONLY, schrijfwijze="geen", leverancier=True, bron={"soort": "opdracht"},
                           bijzonderheden="The supplier decides when to charge and discharge (for example Tibber Smart Battery on Solis, Zonneplan Nexus). Pro writes nothing and calculates the behaviour along.")
PROFILES: tuple[Profile, ...] = (*MARSTEK_MODELS, *PROFILES_OTHER, MARSTEK_TCP_PROFILE, MARSTEK_PASSIVE_PROFILE, SUPPLIER_PROFILE)


def by_key(key: str) -> Profile | None:
    return next((p for p in PROFILES if p.key == key), None)


@dataclass(frozen=True)
class Tempo:
    """The pace of one battery that is not a Marstek over RS485 (ESPHome) or MQTT."""

    start_s: float  # until the reaction time is measured
    min_s: float  # never faster
    mee: bool = True  # False: a battery that only gets a work mode per quarter; it does not make the round of the others longer


def tempo(ext: Any) -> Tempo | None:
    """The pace of a unit (``battery.UnitExt``): of its profile, else of its kind. None = Marstek over RS485 or MQTT (``ext`` is None: its round is the meter or its reaction, as always) or a unit that is only read."""
    if ext is None:
        return None
    p, k = by_key(ext.profiel), KINDS[ext.soort]
    a, b = (p.tempo_start_s, p.tempo_min_s) if p is not None and p.tempo_min_s is not None else (k["tempo_start_s"], k["tempo_min_s"])
    return None if b is None else Tempo(float(a), float(b), ext.soort != KIND_WORKMODE)


def guess_in(candidates: list[Profile], text: str) -> list[Profile]:
    """The first profile among ``candidates`` whose variant (for example "1600 AC+") stands in the text of the device; empty when none does (the caller then takes the first model)."""
    t = re.sub(r"[^a-z0-9]+", "_", str(text or "").lower()).strip("_")
    return [p for p in candidates if p.variant and re.search(r"(^|_)" + re.sub(r"[^a-z0-9]+", "_", p.variant.lower()).strip("_") + r"($|_)", t)][:1]


def models_of(merk: str) -> list[Profile]:
    return [p for p in PROFILES if p.merk == merk]


def brands() -> list[tuple[str, str]]:
    """(key, label) of every brand, in the order of the profiles."""
    seen: dict[str, str] = {}
    for p in PROFILES:
        seen.setdefault(p.merk, p.merk_label)
    return list(seen.items())


def guess(text: str) -> Profile | None:
    """The profile a device text (name, model, maker) hints at: the first model whose own pattern matches, else the first model of a brand whose name hint matches. Only a suggestion for the user."""
    t = re.sub(r"[^a-z0-9]+", "_", str(text or "").lower()).strip("_")
    for p in PROFILES:
        if p.match and re.search(p.match, t):
            return p
    for p in PROFILES:
        if p.naam_hint and re.search(p.naam_hint, t):
            return p
    return None


# ---- batteries.Brand for Marstek ------------------------------------------------------------------------------------------------------------------------------------------------------
def marstek_roles() -> dict[str, tuple[str, str]]:
    return dict(MARSTEK_ROLES)


def marstek_types() -> tuple[tuple[str, str, float | None], ...]:
    """(pattern, type name, nominal kWh) in the order of the words of the types."""
    return tuple((p.match, MARSTEK_TYPE_NAMES[p.key], p.capacity_kwh) for p in MARSTEK_MODELS)


def marstek_type_max_w() -> dict[str, float]:
    """Highest charge and discharge power per type, only what is certain."""
    return {MARSTEK_TYPE_NAMES[p.key]: float(p.max_charge_w) for p in MARSTEK_MODELS if p.max_charge_w and p.max_charge_w == p.max_discharge_w}


# ---- a device the user adds by hand (unknown model) --------------------------------------------------------------------------------------------------------------------------------------
USER_ROLES = ("soc", "power", "power_charge", "power_discharge", "ctl_direction", "ctl_mode", "ctl_action", "ctl_charge_w", "ctl_discharge_w", "ctl_setpoint_w", "ctl_power_w", "ctl_target_soc", "ctl_work_mode", "ctl_limit_charge_w", "ctl_limit_discharge_w",
              "cutoff", "max_charge", "max_discharge", "energy_in", "energy_out", "temp")
ROLES_PER_KIND: dict[int, tuple[str, ...]] = {  # which control roles a kind uses (every other role is for reading)
    KIND_SETPOINT: ("ctl_setpoint_w",), KIND_FORCED: ("ctl_action", "ctl_power_w", "ctl_target_soc"), KIND_WORKMODE: ("ctl_work_mode", "ctl_limit_charge_w", "ctl_limit_discharge_w"), KIND_READONLY: (),
}
_ENTITY = re.compile(r"^[a-z_]+\.[a-z0-9_]+$")
_OPTION_WORDS: dict[str, tuple[str, ...]] = {  # words of an option text of a select entity that say what the option does (nothing is invented: only options the entity itself offers are proposed)
    "charge": ("charge", "laden", "laad", "force_charge", "forced_charge", "forcible_charge", "opladen", "laden_net"),
    "discharge": ("discharge", "ontlad", "force_discharge", "forced_discharge", "forcible_discharge", "ontladen"),
    "stop": ("stop", "idle", "standby", "stand_by", "hold", "vasthouden", "off", "uit", "none", "geen"),
    "self": ("self", "zelf", "auto", "eigen", "self_consumption", "self_use", "zelfverbruik", "normal", "default"),
}


def propose_options(options: list[str] | tuple[str, ...]) -> dict[str, str | None]:
    """From the options a select entity itself offers: the option for charge, discharge, stop and self-consumption (None where no option fits). The user can change every choice."""
    out: dict[str, str | None] = {k: None for k in _OPTION_WORDS}
    norm = {o: re.sub(r"[^a-z0-9]+", "_", str(o).lower()).strip("_") for o in options}
    for what in ("discharge", "charge", "stop", "self"):  # "discharge" first: it contains "charge"
        for o, n in norm.items():
            if o in out.values():
                continue
            if any(w == n or w in n for w in _OPTION_WORDS[what]) and not (what == "charge" and "discharge" in n) and not (what == "charge" and "ontlad" in n):
                out[what] = o
                break
    return out


def custom_profile(data: dict[str, Any]) -> tuple[Profile | None, list[str]]:
    """A profile from what the user filled in for an unknown device: ``{"merk", "model", "soort", "entiteiten": {role: entity_id}, "opties": {...}, <numeric fields>}``.
    Returns (profile, problems); a profile only when nothing is wrong. Nothing is invented: a field the user left empty stays unknown."""
    problems: list[str] = []
    merk = str(data.get("merk") or "").strip()[:40]
    model = str(data.get("model") or "").strip()[:40]
    if not merk or not model:
        problems.append("merk_model")
    try:
        soort = int(data.get("soort"))
    except (TypeError, ValueError):
        soort = 0
    if soort not in KINDS:
        problems.append("soort")
        soort = KIND_READONLY
    ents = {str(k): str(v) for k, v in (data.get("entiteiten") or {}).items() if v}
    for role, eid in ents.items():
        if role not in USER_ROLES:
            problems.append(f"rol:{role}")
        elif not _ENTITY.match(eid):
            problems.append(f"entiteit:{role}")
    if not ents.get("soc") or not (ents.get("power") or (ents.get("power_charge") and ents.get("power_discharge"))):
        problems.append("soc_vermogen")  # a battery needs at least its charge level and its power
    nums: dict[str, float | None] = {}
    for f in NUMERIC_FIELDS:
        v = data.get(f)
        try:
            nums[f] = float(v) if v not in (None, "", 0, "0") else None
        except (TypeError, ValueError):
            nums[f] = None
            problems.append(f"getal:{f}")
    if problems:
        return None, problems
    roles = {r: (e.split(".", 1)[0], "^" + re.escape(e.split(".", 1)[1]) + "$") for r, e in ents.items()}
    way = {KIND_SETPOINT: "instelpunt", KIND_FORCED: "geforceerd", KIND_WORKMODE: "werkmodus", KIND_READONLY: "geen"}[soort]
    lev = bool(data.get("leverancier"))  # the user says the supplier steers this battery: read only, calculated along, label "gestuurd door je leverancier"
    can = soort != KIND_READONLY and bool(ents.get(ROLES_PER_KIND[soort][0])) and not lev  # no entity for the first control role of the kind: the device is only read
    sign = data.get("teken") if data.get("teken") in (SIGN_CHARGE_PLUS, SIGN_CHARGE_MINUS) else SIGN_CHARGE_PLUS  # the sign of the battery power: what the user chose, else plus = charging (the form shows the present reading so the user can check it; sturen only after confirmation)
    ts = data.get("teken_instelpunt") if data.get("teken_instelpunt") in (SIGN_CHARGE_PLUS, SIGN_CHARGE_MINUS) else None
    opts = {k: str(v) for k, v in (data.get("opties") or {}).items() if v and k in ("charge", "discharge", "stop", "self", "sturen", "los")}
    return Profile(key="eigen", merk="eigen", merk_label=merk, model=model, soort=soort if can else KIND_READONLY, schrijfwijze=way if can else "geen", roles=roles,
                   teken_batterijvermogen=sign, teken_instelpunt=ts, opties=opts, leverancier=lev, gecontroleerd=False, bron={f: "eigen" for f, v in nums.items() if v is not None},
                   **nums), []


_PRIVATE = re.compile(r"(https?://\S+|\b\d{1,3}(?:\.\d{1,3}){3}\b|[\w.+-]+@[\w-]+\.[\w.-]+|\b[0-9a-f]{8,}\b|\b(?:[0-9a-f]{2}[:-]){5}[0-9a-f]{2}\b)", re.I)


def _clean(text: Any, limit: int = 40) -> str:
    return _PRIVATE.sub("…", str(text or "").strip())[:limit]


def share_payload(profile: Profile, version: str, entities: dict[str, str] | None = None, options: dict[str, str | None] | None = None) -> dict[str, Any]:
    """The anonymous "Nieuw apparaat" message: brand, model, kind, per role only the DOMAIN of the entity (never its name), the numbers the user filled in, and the version of Pro.
    No device names, entity ids, addresses, keys or user names. The user sees this before anything is sent."""
    ents = entities if entities is not None else {r: f"{d}.x" for r, (d, _t) in profile.roles.items()}
    return {"soort_melding": "nieuw_apparaat", "merk": _clean(profile.merk_label), "model": _clean(profile.model), "variant": _clean(profile.variant),
            "soort": profile.soort, "schrijfwijze": profile.schrijfwijze, "teken_batterijvermogen": profile.teken_batterijvermogen,
            "rollen": {r: re.split(r"[.:]", str(e), maxsplit=1)[0] for r, e in sorted(ents.items())},  # only the kind: "device:<id>" loses what follows too
            "opties": {k: bool(v) for k, v in sorted((options or {}).items())},  # which options were matched, not the option texts (those could carry a name)
            "gegevens": {f: getattr(profile, f) for f in NUMERIC_FIELDS if getattr(profile, f) is not None}, "versie_pro": _clean(version, 30)}


# (12-12-2026, punt 28) the words of a unique_id that may be shared: technical words only. Everything else (a serial number, a MAC, a name somebody typed) is shown as "…".
_WORDS = frozenset("""ac active accu akku akkumulator backup bat battery batterie batterij bms capacity charge charged charger charging command control current cutoff cycle cycles dc dis discharge
discharged discharging ems energie energy force forced grid house input kw kwh laden lading level limit load max meter min mode net number ontladen operating output percent percentage phase
plant power puissance pv reactive register remote reserve running self select sensor set setpoint soc soh solar state status stop storage switch system target temp temperature total use user
vermogen voltage w watt work ess pcs inverter battery1 battery2 on off enable day today""".split())


def mask_id(value: Any, limit: int = 80) -> str:
    """The shape of a unique_id: the technical words and the separators stay, numbers of one or two digits stay, the rest becomes "…"."""
    parts = re.split(r"([_\-. :/])", str(value or "")[:200])
    out = "".join(t if i % 2 else (t if not t or t.lower() in _WORDS or (t.isdigit() and len(t) <= 2) else "…") for i, t in enumerate(parts))
    return re.sub(r"…(?:[_\-. :/]…)+", "…", out)[:limit]


def _version(value: Any) -> str:
    """A firmware version stays readable (1.2.3.4 is no address here), an address inside the home does not."""
    t = str(value or "").strip()[:30]
    return t if re.fullmatch(r"[vV]?\d{1,4}(\.\d{1,4}){1,4}", t) and not re.match(r"(10|192\.168|172)\.", t) else _clean(t, 30)


def share_details(roles: dict[str, dict[str, Any]], device: dict[str, Any] | None, ha_version: str) -> dict[str, Any]:
    """What the message "Nieuw apparaat" says about the entities and the device (punt 28). ``roles``: per role ``platform``, ``unique_id``, ``translation_key``, ``device_class``, ``unit``,
    ``min``, ``max``, ``step``, ``options``. ``device``: ``manufacturer``, ``model``, ``sw_version``. Never a name, an entity id or a device id."""
    out: dict[str, dict[str, Any]] = {}
    for role, e in sorted(roles.items()):
        row: dict[str, Any] = {}
        platform = str(e.get("platform") or "")
        if platform:
            row["integratie"] = _clean(platform, 40)
        if e.get("unique_id"):
            row["unique_id"] = mask_id(e["unique_id"])
        for key, name in (("translation_key", "translation_key"), ("device_class", "device_class"), ("unit", "eenheid")):
            if e.get(key):
                row[name] = _clean(e[key], 60)
        for key, name in (("min", "min"), ("max", "max"), ("step", "stap")):
            if isinstance(e.get(key), (int, float)):
                row[name] = e[key]
        own = platform in ("template", "group", "") or platform.startswith("input_")  # the options of a helper the user made can carry a name
        if e.get("options") and not own:
            row["opties"] = [_clean(o, 30) for o in list(e["options"])[:12]]
        out[str(role)] = row
    d = device or {}
    return {"entiteiten": out, "apparaat": {k: v for k, v in (("fabrikant", _clean(d.get("manufacturer"))), ("model", _clean(d.get("model"))), ("firmware", _version(d.get("sw_version")))) if v},
            "versie_ha": _clean(ha_version, 30)}


# ---- (15-12-2026) a battery Pro does not know: every entity of the same device, anonymously, and a proposal for the control entities --------------------------------------------------------
MAX_DUMP = 120


def device_dump(items: list[dict[str, Any]], device: dict[str, Any] | None, ha_version: str) -> dict[str, Any]:
    """All entities of ONE Home Assistant device, in the same anonymous shape as ``share_details``: the domain, the integration, the masked unique id, the translation key, the unit, min, max, step
    and the options (never a name, an entity id or a device id). ``items``: per entity ``entity_id`` (only its domain is used), ``platform``, ``unique_id``, ``translation_key``, ``device_class``, ``unit``,
    ``min``, ``max``, ``step``, ``options``. The same order every time."""
    rows: list[dict[str, Any]] = []
    for e in items:
        row: dict[str, Any] = {"domein": _clean(str(e.get("entity_id") or "").split(".", 1)[0], 20)}
        platform = str(e.get("platform") or "")
        if platform:
            row["integratie"] = _clean(platform, 40)
        if e.get("unique_id"):
            row["unique_id"] = mask_id(e["unique_id"])
        for key, name in (("translation_key", "translation_key"), ("device_class", "device_class"), ("unit", "eenheid")):
            if e.get(key):
                row[name] = _clean(e[key], 60)
        for key, name in (("min", "min"), ("max", "max"), ("step", "stap")):
            if isinstance(e.get(key), (int, float)) and not isinstance(e.get(key), bool):
                row[name] = e[key]
        own = platform in ("template", "group", "") or platform.startswith("input_")
        if e.get("options") and not own:
            row["opties"] = [_clean(o, 30) for o in list(e["options"])[:12]]
        rows.append(row)
    rows.sort(key=lambda r: (r.get("domein", ""), r.get("unique_id", ""), r.get("translation_key", ""), str(r.get("eenheid", ""))))
    d = device or {}
    return {"apparaat_entiteiten": rows[:MAX_DUMP],
            "apparaat": {k: v for k, v in (("fabrikant", _clean(d.get("manufacturer"))), ("model", _clean(d.get("model"))), ("firmware", _version(d.get("sw_version")))) if v},
            "versie_ha": _clean(ha_version, 30)}


_MODE_SELF = re.compile(r"self|auto|zelf|eigen|ai$|smart|normal|default", re.I)
_MODE_MANUAL = re.compile(r"manual|custom|external|remote|third_?party|handmatig|extern|api|passive|control", re.I)


def propose_controls(items: list[dict[str, Any]]) -> dict[str, Any]:
    """What Pro proposes for a battery it does not know, from all entities of its device: a number in W or kW with min < 0 < max is the set point, a select with modes is the work mode (the option that
    hands control to Pro and the one that gives it back, only when the select itself offers them). Nothing is chosen for the user: it is a proposal that the user confirms. ``items``: per entity
    ``entity_id``, ``unit``, ``min``, ``max``, ``options``, ``device_class``. Empty when nothing fits. Returns ``{"entiteiten": {role: entity id}, "opties": {...}, "eenheid_w": 1|1000}``."""
    sets = [e for e in items if str(e.get("entity_id", "")).startswith("number.") and str(e.get("unit") or "") in ("W", "kW") and isinstance(e.get("min"), (int, float)) and isinstance(e.get("max"), (int, float))
            and e["min"] < 0 < e["max"]]
    sets.sort(key=lambda e: (-(e["max"] - e["min"]) * (1000.0 if e.get("unit") == "kW" else 1.0), str(e["entity_id"])))
    modes = [e for e in items if str(e.get("entity_id", "")).startswith("select.") and len(e.get("options") or []) >= 2]
    modes.sort(key=lambda e: (0 if any(_MODE_MANUAL.search(str(o)) for o in e["options"]) and any(_MODE_SELF.search(str(o)) for o in e["options"]) else 1, str(e["entity_id"])))
    out: dict[str, Any] = {"entiteiten": {}, "opties": {}}
    if sets:
        out["entiteiten"]["ctl_setpoint_w"] = str(sets[0]["entity_id"])
        out["eenheid_w"] = 1000 if sets[0].get("unit") == "kW" else 1
    if modes and out["entiteiten"]:
        opts = [str(o) for o in modes[0]["options"]]
        manual = next((o for o in opts if _MODE_MANUAL.search(o)), None)
        own = next((o for o in opts if _MODE_SELF.search(o) and o != manual), None)
        if manual and own:
            out["entiteiten"]["ctl_work_mode"] = str(modes[0]["entity_id"])
            out["opties"] = {"sturen": manual, "los": own}
    return out if out["entiteiten"] else {}


def share_unknown(entities: dict[str, str], version: str) -> dict[str, Any]:
    """The anonymous message for a battery Pro does not know yet (no profile): only the kind (domain) of the entities Pro found, and the version of Pro."""
    return {"soort_melding": "nieuw_apparaat", "merk": "", "model": "", "variant": "", "soort": 0, "schrijfwijze": "", "rollen": {r: re.split(r"[.:]", str(e), maxsplit=1)[0] for r, e in sorted(entities.items())},
            "opties": {}, "gegevens": {}, "versie_pro": _clean(version, 30)}


def with_overrides(profile: Profile, **kw: Any) -> Profile:
    return replace(profile, **kw)
