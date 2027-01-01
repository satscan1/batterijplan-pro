"""The settings of Batterijplan Pro as entities (numbers, selects, switches, texts), like the setting entities of the previous version.

Every entity here only reads and writes Pro's OWN settings (the options of Pro's own config entry). None of them controls a battery,
ESPHome, or any other entity: Pro stays a shadow. ``async_set_setting`` is the only function that writes, and it only writes Pro's entry.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
import time
from typing import Any

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import const as C
    from . import leveranciers, migrate, tijd
except ImportError:  # pragma: no cover
    import const as C  # type: ignore[no-redef]
    import leveranciers  # type: ignore[no-redef]
    import migrate  # type: ignore[no-redef]
    import tijd  # type: ignore[no-redef]

# keys whose change needs a reload (sources that are tracked, the battery adapter built at start); every other change is applied live
RELOAD_KEYS = (C.CONF_SENSOR_NET, C.CONF_SENSOR_NET_EXPORT, C.CONF_SENSOR_SOLAR, C.CONF_SENSOR_EV, C.CONF_SENSOR_EV_ON, C.CONF_SENSOR_NET_OWN, C.CONF_SENSOR_SOLAR_OWN, C.CONF_SENSOR_EV_OWN, C.CONF_SOLAR_TODAY, C.CONF_SOLAR_TOMORROW, C.CONF_PRICE_SENSOR, C.CONF_OWN_BUY, C.CONF_OWN_SELL,
               C.CONF_DEFAULT_POWER, C.CONF_COUNTRY, C.CONF_EMS_AANSLUITEN, C.CONF_FIRST_DONE)


@dataclass(frozen=True)
class SettingDef:
    key: str  # entity key: batterijplan_pro_<key>; also the option key unless ``option`` says otherwise
    platform: str  # number | select | switch | text
    icon: str
    option: str = ""  # option key when it differs (eigen_grens is shown in kW, stored in W)
    unit: str | None = None
    lo: float = 0.0
    hi: float = 0.0
    step: float = 1.0
    scale: float = 1.0  # entity value = stored value x scale
    none_default: float | None = None  # shown when the option is None (night hours: country default is filled in by the engine)
    text_kind: str = "sensor"  # text entities: "sensor" (an entity id), "datum" (a date YYYY-MM-DD) or "vrij" (free text, 60 characters)
    domains: tuple[str, ...] = ("sensor",)  # text entities of kind "sensor": the entity domains that are allowed (the on/off sensor of the car: const.EV_ON_DOMAINS)
    runtime: bool = False  # not an option: a state the coordinator holds in memory (the main switch Shadow / Steer)

    @property
    def opt(self) -> str:
        return self.option or self.key


def _n(key: str, icon: str, unit: str, lo: float, hi: float, step: float, **kw: Any) -> SettingDef:
    return SettingDef(key, "number", icon, unit=unit, lo=lo, hi=hi, step=step, **kw)


EUR = "EUR/kWh"
SETTING_DEFS: tuple[SettingDef, ...] = (
    # the main switch: Shadow (default) / Steer; not an option: the coordinator keeps the choice in Pro's own storage and applies it after a restart
    SettingDef(C.CONF_STEER_MODE, "select", "mdi:steering", runtime=True),
    SettingDef(C.CONF_WEAR_ON, "switch", "mdi:battery-sync"), SettingDef(C.CONF_WEAR_COUNT, "switch", "mdi:battery-clock"), SettingDef(C.CONF_EXP_AUTO, "switch", "mdi:flask-outline"), SettingDef(C.CONF_EXP_WEAR, "switch", "mdi:flask-outline"), SettingDef(C.CONF_SPREAD_AUTO, "switch", "mdi:auto-fix"), SettingDef(C.CONF_BONUS_AUTO, "switch", "mdi:weather-sunset-up"), SettingDef(C.CONF_WEAR_ROTATION, "select", "mdi:calendar-sync"), SettingDef(C.CONF_SETUP_DONE, "switch", "mdi:flag-checkered"),
    *(SettingDef(C.PHASE_UNIT_KEYS[u], "select", "mdi:sine-wave") for u in C.UNIT_KEYS),
    *(SettingDef(C.STEER_UNIT_KEYS[u], "switch", "mdi:battery-check" if u == "MT1" else "mdi:battery-check-outline") for u in C.UNIT_KEYS),
    *(SettingDef(C.PAUSE_UNIT_KEYS[u], "switch", "mdi:pause-circle-outline") for u in C.UNIT_KEYS),
    *(SettingDef(C.CONFIRM_UNIT_KEYS[u], "text", "mdi:shield-check" if u == "MT1" else "mdi:shield-check-outline", text_kind="vrij") for u in C.UNIT_KEYS),
    # texts: sources
    SettingDef(C.CONF_SENSOR_NET, "text", "mdi:transmission-tower"), SettingDef(C.CONF_SENSOR_NET_EXPORT, "text", "mdi:transmission-tower-import"), SettingDef(C.CONF_SENSOR_SOLAR, "text", "mdi:solar-power"),
    SettingDef(C.CONF_SENSOR_HP, "text", "mdi:heat-pump"),
    SettingDef(C.CONF_SENSOR_EV, "text", "mdi:ev-station"), SettingDef(C.CONF_SENSOR_EV_ON, "text", "mdi:ev-plug-type2", domains=C.EV_ON_DOMAINS), SettingDef(C.CONF_EV_ON_USE, "switch", "mdi:ev-plug-type2"), SettingDef(C.CONF_SOLAR_TODAY, "text", "mdi:weather-sunny"),
    SettingDef(C.CONF_SOLAR_TOMORROW, "text", "mdi:weather-sunny-alert"), SettingDef(C.CONF_PRICE_SENSOR, "text", "mdi:currency-eur"),
    SettingDef(C.CONF_AWAY_FROM, "text", "mdi:bag-suitcase-outline", text_kind="datum"), SettingDef(C.CONF_AWAY_TO, "text", "mdi:home-import-outline", text_kind="datum"),
    SettingDef(C.CONF_CONTRACT_START, "text", "mdi:calendar-start", text_kind="datum"), SettingDef(C.CONF_SUPPLIER, "text", "mdi:domain", text_kind="vrij"),
    SettingDef(C.CONF_SENSOR_PEAK, "text", "mdi:chart-line-variant"), SettingDef(C.CONF_OWN_BUY, "text", "mdi:cash-minus"), SettingDef(C.CONF_OWN_SELL, "text", "mdi:cash-plus"), SettingDef(C.CONF_SENSOR_NET_OWN, "text", "mdi:transmission-tower-off"), SettingDef(C.CONF_SENSOR_SOLAR_OWN, "text", "mdi:solar-power-variant"), SettingDef(C.CONF_SENSOR_EV_OWN, "text", "mdi:ev-station"),
    # numbers: battery
    _n(C.CONF_ROUND_TRIP, "mdi:swap-horizontal", "%", 50, 100, 1),
    _n(C.CONF_MIN_SPREAD, "mdi:cash-minus", "ct", 0, 30, 1), _n(C.CONF_MARGIN, "mdi:battery-lock", "kWh", 0, 3, 0.1), _n(C.CONF_RESERVE_KWH, "mdi:battery-heart-outline", "kWh", 0, 50, 0.1),
    _n(C.CONF_DEFAULT_POWER, "mdi:flash", "W", 100, 12000, 50), _n(C.CONF_WEAR_CT, "mdi:cash-clock", "ct", 0, 50, 0.1),
    _n(C.CONF_WARM_GRENS, "mdi:thermometer-alert", "°C", 30, 45, 1),  # (v1.2 section 4) shown in the tile Batterijen afwisselen, only with two steered batteries of which one has a temperature
    # one line per battery unit: capacity, charge power, discharge power, lowest and highest level (0 = from the unit's own entities)
    *(d for u in C.UNIT_KEYS for d in (
        _n(C.unit_opt(u, "capaciteit_kwh"), "mdi:battery", "kWh", 0, 100, 0.01), _n(C.unit_opt(u, "max_laden_w"), "mdi:battery-charging", "W", 0, 25000, 50),
        _n(C.unit_opt(u, "max_ontladen_w"), "mdi:battery-arrow-down", "W", 0, 25000, 50), _n(C.unit_opt(u, "soc_min"), "mdi:battery-low", "%", 0, 80, 1),
        _n(C.unit_opt(u, "soc_max"), "mdi:battery-high", "%", 0, 100, 1),
        _n(C.unit_opt(u, "garantie_cycli"), "mdi:battery-sync", "cycli", 0, 30000, 100), _n(C.unit_opt(u, "garantie_jaren"), "mdi:shield-check", "jaar", 0, 30, 1),
        _n(C.unit_opt(u, "standby_w"), "mdi:sleep", "W", 0, 200, 1), _n(C.unit_opt(u, "rendement"), "mdi:swap-horizontal", "%", 0, 100, 1))),
    # selects / switches: contract
    SettingDef(C.CONF_CONTRACT, "select", "mdi:file-document-outline"), SettingDef(C.CONF_TARIFF, "select", "mdi:clock-time-eight-outline"),
    SettingDef(C.CONF_PRICE_BASIS, "select", "mdi:percent"), SettingDef(C.CONF_COUNTRY, "select", "mdi:earth"),
    SettingDef(C.CONF_DAL_FROM, "select", "mdi:weather-night"), SettingDef(C.CONF_DAL_TO, "select", "mdi:weather-sunset-up"),
    SettingDef(C.CONF_AUTO_VAN, "select", "mdi:weather-night"), SettingDef(C.CONF_AUTO_TOT, "select", "mdi:weather-sunset-up"),  # (21-12-2026, 1.2) the night window of the car from the home battery
    SettingDef(C.CONF_FLANDERS, "switch", "mdi:flag"),
    # the connection: phases, main fuse and the responsibility of the user (the guard per phase)
    SettingDef(C.CONF_PHASES, "select", "mdi:sine-wave"), SettingDef(C.CONF_FUSE, "select", "mdi:fuse"),
    _n(C.CONF_FUSE_OWN, "mdi:fuse", "A", 6, 250, 1), SettingDef(C.CONF_FUSE_OK, "switch", "mdi:check-decagram-outline"),
    # numbers: fixed contract (step 0.00001: prices have five decimals)
    _n(C.CONF_PRICE_FIXED, "mdi:currency-eur", EUR, 0, 2, 0.00001), _n(C.CONF_PRICE_DAY, "mdi:white-balance-sunny", EUR, 0, 2, 0.00001),
    _n(C.CONF_PRICE_NIGHT, "mdi:weather-night", EUR, 0, 2, 0.00001), _n(C.CONF_FEED_IN_PRICE, "mdi:transmission-tower-export", EUR, 0, 1, 0.00001),
    # numbers: dynamic contract
    _n(C.CONF_VAT, "mdi:percent", "%", 0, 30, 0.5), _n(C.CONF_PRICE_FACTOR, "mdi:close", "", 0, 3, 0.001), _n(C.CONF_PRICE_FACTOR_FEED, "mdi:close", "", 0, 3, 0.001), _n(C.CONF_STORAGE_FEE, "mdi:plus-circle-outline", EUR, 0, 0.5, 0.00001),
    _n(C.CONF_ENERGY_TAX, "mdi:bank", EUR, 0, 0.5, 0.00001), _n(C.CONF_FEED_IN_MARKUP, "mdi:percent-outline", "%", -50, 100, 0.1),
    _n(C.CONF_FEED_IN_FEE, "mdi:transmission-tower-export", EUR, -0.5, 0.5, 0.00001), _n(C.CONF_FEED_IN_BONUS, "mdi:percent", "%", 0, 50, 1),
    _n(C.CONF_BONUS_FROM, "mdi:weather-sunny", "h", 0, 23, 1), _n(C.CONF_BONUS_TO, "mdi:weather-sunset", "h", 1, 24, 1),
    _n(C.CONF_FEED_IN_FIXED, "mdi:transmission-tower-export", EUR, 0, 0.5, 0.001),
    # contract model: the blocks are switches or values that are neutral at 0
    SettingDef(C.CONF_FIXED_KIND, "select", "mdi:calendar-sync-outline"), SettingDef(C.CONF_FEED_BASIS, "select", "mdi:transmission-tower-export"), SettingDef(C.CONF_BONUS_YEAR, "select", "mdi:calendar-range"),
    _n(C.CONF_FEED_MONTHLY, "mdi:calendar-month", EUR, 0, 1, 0.0001), _n(C.CONF_FEE_TIER_KWH, "mdi:stairs", "kWh", 0, 100000, 10), _n(C.CONF_FEE_ABOVE, "mdi:stairs-up", EUR, -0.5, 0.5, 0.00001),
    SettingDef(C.CONF_FEED_FOLLOWS, "switch", "mdi:chart-line"), _n(C.CONF_FEED_FACTOR, "mdi:close", "", 0, 3, 0.01), _n(C.CONF_FEED_ADD_CT, "mdi:plus-minus-variant", "ct", -50, 50, 0.001),
    SettingDef(C.CONF_MAINT, "select", "mdi:battery-heart-variant"), SettingDef(C.CONF_RESERVE_MODE, "select", "mdi:battery-heart-outline"),
    SettingDef(C.CONF_BONUS_ON, "switch", "mdi:percent-circle-outline"), SettingDef(C.CONF_BONUS_POSITIVE, "switch", "mdi:plus-circle-outline"), SettingDef(C.CONF_BONUS_BATTERY, "switch", "mdi:battery-arrow-down-outline"),
    _n(C.CONF_BONUS_CAP_KWH, "mdi:counter", "kWh", 0, 100000, 10), _n(C.CONF_BONUS_CAP_PRICE, "mdi:cash-lock", EUR, 0, 1, 0.001),
    SettingDef(C.CONF_FLOOR_ON, "switch", "mdi:arrow-collapse-down"), _n(C.CONF_FLOOR, "mdi:arrow-collapse-down", EUR, -0.5, 0.5, 0.00001),
    SettingDef(C.CONF_EEG_NO_NEGATIVE, "switch", "mdi:flash-off-outline"), _n(C.CONF_FEED_START_KWH, "mdi:counter", "kWh", 0, 100000, 1),
    SettingDef(C.CONF_NET_ON, "switch", "mdi:transmission-tower"), _n(C.CONF_NET_HIGH, "mdi:arrow-up-bold-circle-outline", EUR, 0, 0.5, 0.00001), _n(C.CONF_NET_LOW, "mdi:arrow-down-bold-circle-outline", EUR, 0, 0.5, 0.00001),
    _n(C.CONF_NET_FROM, "mdi:clock-start", "h", 0, 23, 1), _n(C.CONF_NET_TO, "mdi:clock-end", "h", 1, 24, 1),
    _n(C.CONF_FIXED_FEE, "mdi:cash-register", "EUR", 0, 200, 0.01), _n(C.CONF_FEED_LIMIT_PCT, "mdi:percent", "%", 0, 100, 1), _n(C.CONF_SOLAR_KWP, "mdi:solar-power", "kWp", 0, 100, 0.1),
    SettingDef(C.CONF_SHOW_ALL, "switch", "mdi:eye-outline"), SettingDef(C.CONF_VOLG_HA, "switch", "mdi:palette-outline"),
    SettingDef(C.CONF_EMS_AANSLUITEN, "switch", "mdi:lan-connect"), SettingDef(C.CONF_EMS_GEVRAAGD, "switch", "mdi:help-network-outline"),  # shared data between SatScan apps
    # numbers: Flanders (own limit shown in kW, stored in W)
    _n(C.CONF_CAP_TARIFF, "mdi:chart-areaspline", "EUR/kW/jaar", 0, 200, 0.01),
    _n("eigen_grens", "mdi:speedometer", "kW", 0, 25, 0.1, option=C.CONF_OWN_LIMIT, scale=0.001),
    # switches: rules
    SettingDef(C.CONF_RULE_CHARGE, "switch", "mdi:battery-charging-high"), SettingDef(C.CONF_RULE_DISCHARGE, "switch", "mdi:battery-arrow-down"),
    SettingDef(C.CONF_RULE_HOLD, "switch", "mdi:battery-lock"), SettingDef(C.CONF_RULE_FEED_IN, "switch", "mdi:transmission-tower-export"),
    SettingDef(C.CONF_RULE_PEAK, "switch", "mdi:chart-areaspline"),
    SettingDef(C.CONF_RULE_EV, "switch", "mdi:ev-station"),
    SettingDef(C.CONF_EV_HOUSE, "select", "mdi:home-battery-outline"),
    _n(C.CONF_EV_ON_W, "mdi:ev-plug-type2", "W", 100, 12000, 50), _n(C.CONF_EV_ON_S, "mdi:timer-play-outline", "s", 0, 600, 5),
    _n(C.CONF_EV_OFF_W, "mdi:ev-plug-type2", "W", 0, 12000, 50), _n(C.CONF_EV_OFF_MIN, "mdi:timer-stop-outline", "min", 0, 30, 1),
    # zero-on-the-meter regulation
    SettingDef(C.CONF_NOM_ON, "switch", "mdi:scale-balance"), _n(C.CONF_NOM_TARGET, "mdi:target", "W", -30, 30, 5),  # a small range around zero, 0 W in the middle
    _n(C.CONF_NOM_HYST, "mdi:arrow-collapse-vertical", "W", 0, 200, 1), _n(C.CONF_NOM_IDLE, "mdi:timer-sand", "s", 0, 60, 1),
    _n(C.CONF_NOM_KP, "mdi:alpha-p-circle-outline", "", 0, 2, 0.05), _n(C.CONF_NOM_KI, "mdi:alpha-i-circle-outline", "", 0, 5, 0.05),
    _n(C.CONF_NOM_KD, "mdi:alpha-d-circle-outline", "", 0, 5, 0.05), _n(C.CONF_NOM_ERR_DAMP, "mdi:sine-wave", "%", 0, 90, 10),
    _n(C.CONF_NOM_OUT_DAMP, "mdi:sine-wave", "%", 0, 90, 10),
    SettingDef(C.CONF_NOM_HIST, "switch", "mdi:history"),
)
BY_KEY = {d.key: d for d in SETTING_DEFS}
BY_PLATFORM: dict[str, tuple[SettingDef, ...]] = {p: tuple(d for d in SETTING_DEFS if d.platform == p) for p in ("number", "select", "switch", "text")}


# what the first start in the panel reads and writes; a new installation gets only these until the first start is finished (per battery: steer, confirm and the two power limits)
FIRST_START = ("contract_soort", "vast_soort", "tarief", "prijs_basis", "prijs_land", "stuurmodus", "setup_done", "vlaanderen", "sensor_net", "sensor_zon", "sensor_ev", "sensor_warmtepomp", "prijs_sensor", "leverancier",
               "prijs_dag", "prijs_nacht", "prijs_vast", "terugleverprijs_vast", "opslag", "energiebelasting", "btw", "teruglever_toeslag", "teruglever_opslag_pct", "capaciteitstarief", "eigen_grens",
               "aansluiting_fasen", "hoofdzekering", "hoofdzekering_eigen", "zekering_bevestigd", "marktprijs_factor", "marktprijs_factor_terug",
               "zon_kwp")  # zon_kwp: the question about the peak power of the panels
FIRST_START_UNIT = ("max_laden_w", "max_ontladen_w")


def in_first_start(key: str) -> bool:
    unit = C.unit_of_key(key)
    if unit:
        return key in (C.STEER_UNIT_KEYS[unit], C.CONFIRM_UNIT_KEYS[unit]) or key in tuple(C.unit_opt(unit, f) for f in FIRST_START_UNIT)
    return key in FIRST_START


def for_units(platform: str, units: Any) -> tuple[SettingDef, ...]:
    """The settings of one platform that get an entity: the general ones and those of the batteries that are there (``const.units_present``)."""
    return tuple(d for d in BY_PLATFORM[platform] if C.unit_of_key(d.key) in ("", *units))


def validate(d: SettingDef, value: Any) -> Any:
    """The value to store for what an entity was given (clipped to its limits, scaled back, right type)."""
    if d.platform == "number":
        v = min(max(float(value), d.lo), d.hi) / d.scale
        v = round(v, 6)
        ints = (C.CONF_MIN_SPREAD, C.CONF_BONUS_FROM, C.CONF_BONUS_TO, C.CONF_NET_FROM, C.CONF_NET_TO, C.CONF_FEE_TIER_KWH, C.CONF_BONUS_CAP_KWH, C.CONF_FEED_START_KWH, C.CONF_FEED_LIMIT_PCT, C.CONF_NOM_TARGET,
                C.CONF_NOM_HYST, C.CONF_NOM_IDLE, C.CONF_NOM_ERR_DAMP, C.CONF_NOM_OUT_DAMP, C.CONF_EV_ON_W, C.CONF_EV_ON_S, C.CONF_EV_OFF_W, C.CONF_EV_OFF_MIN)
        return int(round(v)) if d.opt in ints else (round(v) if d.opt == C.CONF_OWN_LIMIT else v)
    if d.platform == "select":
        if value not in C.SELECT_OPTIONS[d.key]:
            raise ValueError(f"{value} is not an option of {d.key}")
        return str(value)
    if d.platform == "switch":
        return bool(value)
    v = str(value or "").strip()
    if d.text_kind == "vrij":
        return " ".join(v.split())[:60]  # free text: one line, 60 characters
    if d.text_kind == "datum":
        if v:
            try:
                date.fromisoformat(v)
            except ValueError:
                raise ValueError("a date as YYYY-MM-DD or empty") from None
        return v
    if v and not (any(v.startswith(f"{dom}.") and len(v) > len(dom) + 1 for dom in d.domains) and all(c.isalnum() or c in "._" for c in v)):
        raise ValueError(f"an entity id ({' / '.join(f'{dom}.xxx' for dom in d.domains)}) or empty")
    return v


# the settings whose every change goes into Pro's action log with who did it: the contract (steps 1 and 2) and the six rules
CONTRACT_LOG_KEYS: tuple[str, ...] = (
    C.CONF_CONTRACT, C.CONF_FIXED_KIND, C.CONF_CONTRACT_START, C.CONF_SUPPLIER, C.CONF_TARIFF, C.CONF_PRICE_FIXED, C.CONF_PRICE_DAY, C.CONF_PRICE_NIGHT, C.CONF_DAL_FROM, C.CONF_DAL_TO, C.CONF_FEED_IN_PRICE,
    C.CONF_PRICE_BASIS, C.CONF_COUNTRY, C.CONF_VAT, C.CONF_PRICE_FACTOR, C.CONF_PRICE_FACTOR_FEED, C.CONF_STORAGE_FEE, C.CONF_ENERGY_TAX, C.CONF_FEED_BASIS, C.CONF_FEED_IN_FEE, C.CONF_FEE_TIER_KWH, C.CONF_FEE_ABOVE,
    C.CONF_FEED_IN_MARKUP, C.CONF_FEED_MONTHLY, C.CONF_FEED_IN_FIXED, C.CONF_FEED_FOLLOWS, C.CONF_FEED_FACTOR, C.CONF_FEED_ADD_CT, C.CONF_OWN_BUY, C.CONF_OWN_SELL, C.CONF_MAINT, C.CONF_RESERVE_MODE, C.CONF_BONUS_ON, C.CONF_FEED_IN_BONUS, C.CONF_BONUS_AUTO, C.CONF_BONUS_FROM, C.CONF_BONUS_TO,
    C.CONF_BONUS_POSITIVE, C.CONF_BONUS_CAP_KWH, C.CONF_BONUS_YEAR, C.CONF_BONUS_CAP_PRICE, C.CONF_BONUS_BATTERY, C.CONF_FEED_START_KWH, C.CONF_FLOOR_ON, C.CONF_FLOOR,
    C.CONF_EEG_NO_NEGATIVE, C.CONF_FEED_LIMIT_PCT, C.CONF_SOLAR_KWP, C.CONF_NET_ON, C.CONF_NET_HIGH, C.CONF_NET_LOW, C.CONF_NET_FROM, C.CONF_NET_TO, C.CONF_FIXED_FEE,
    C.CONF_FLANDERS, C.CONF_CAP_TARIFF,
    C.CONF_PHASES, C.CONF_FUSE, C.CONF_FUSE_OWN, C.CONF_FUSE_OK,  # who chose the main fuse and confirmed, and when
    C.CONF_RULE_CHARGE, C.CONF_RULE_HOLD, C.CONF_RULE_DISCHARGE, C.CONF_RULE_FEED_IN, C.CONF_RULE_PEAK, C.CONF_RULE_EV, C.CONF_EV_HOUSE,
)
DOOR_KEY = f"{C.DOMAIN}_door"  # hass.data: the writes that are on their way, per entry (who and why), and the contexts other apps put their name on


def rules_for_switch(old: dict[str, Any], values: dict[str, Any]) -> dict[str, Any]:
    """When ``values`` really changes the kind of contract, the rules of the new kind (``const.RULES_PER_CONTRACT``); a rule that ``values`` sets itself wins. Else {}."""
    new_kind = values.get(C.CONF_CONTRACT)
    if new_kind is None or new_kind == old.get(C.CONF_CONTRACT, C.DEFAULTS.get(C.CONF_CONTRACT)):
        return {}
    regels = {k: v for k, v in C.RULES_PER_CONTRACT.get(str(new_kind), {}).items() if k not in values}
    if old.get(C.CONF_VOORZICHTIG) and regels.get(C.CONF_RULE_FEED_IN) and not old.get(C.CONF_RULE_FEED_IN, True):
        del regels[C.CONF_RULE_FEED_IN]  # (29-11-2026) a new installation: feeding in stays off until the user switches it on
    return regels


def note_writer(hass: Any, entry_id: str, keys: Any, door: str, why: dict[str, str] | None = None) -> None:
    """Remember who writes these keys, until the coordinator has seen the change (the update listener runs a moment later)."""
    if hass is None or not hasattr(hass, "data"):
        return
    hass.data.setdefault(DOOR_KEY, {}).setdefault("wacht", {}).setdefault(entry_id, []).append({"keys": set(keys), "door": door, "waarom": dict(why or {})})


def take_writers(hass: Any, entry_id: str) -> list[dict[str, Any]]:
    """The writes noted for this entry (and forget them)."""
    if hass is None or not hasattr(hass, "data"):
        return []
    return hass.data.get(DOOR_KEY, {}).get("wacht", {}).pop(entry_id, [])


SUITE_NAMEN: dict[str, str] = {}  # the tag an app puts on its call -> another name to show for it; empty since 29-11-2026: every app is shown with its own name


def app_name(hass: Any, context_id: str | None) -> str | None:
    """The name another app put on the context of its call (``hass.data[DOOR_KEY]["apps"][context.id] = "another app"``)."""
    if hass is None or not context_id or not hasattr(hass, "data"):
        return None
    naam = hass.data.get(DOOR_KEY, {}).get("apps", {}).get(context_id)
    return None if naam is None else SUITE_NAMEN.get(naam, naam)


def door_from_context(hass: Any, ctx: Any, user_name: str = "", ems: bool = False) -> str:
    """Who made a call, from its Home Assistant context: another app that put its name on the context, a user (with the name),
    an automation or script (the context has a parent), else a service without a user. ``ems``: connected to the EMS; only then the name another app left is read (30-11-2026)."""
    if ctx is None:
        return "dienst zonder gebruiker"
    app = app_name(hass, getattr(ctx, "id", None)) if ems else None
    if app:
        return f"andere app: {app}"
    if getattr(ctx, "user_id", None):
        return f"gebruiker: {user_name}" if user_name else "gebruiker"
    if getattr(ctx, "parent_id", None):
        return "automatisering of script"
    return "dienst zonder gebruiker"


def loslaten(old: dict[str, Any], values: dict[str, Any]) -> dict[str, Any]:
    """The energy tax is written again: the amount that was kept from before 1.2.0 is let go. An amount of Pro's table (also when it is the same number) then follows the
    table per year; any other amount is an own value, as always."""
    return {C.CONF_ENERGY_TAX_FIXED: ""} if C.CONF_ENERGY_TAX in values and old.get(C.CONF_ENERGY_TAX_FIXED) else {}


# The settings whose standard depends on the country, exactly as a new installation in that country gets them (migrate.for_new_install). The energy tax is empty:
# it follows Pro's table per year; a number entity cannot be set to empty, so these go back through the service ``batterijplan_pro.automatisch``, together in one write.
LAND_KEYS = (C.CONF_COUNTRY, C.CONF_VAT, C.CONF_ENERGY_TAX, C.CONF_FEED_IN_FEE, C.CONF_FEED_IN_BONUS, C.CONF_BONUS_ON)


def land_standaard(land: str | None) -> dict[str, Any]:
    """The standard of ``LAND_KEYS`` in this country (option key -> value; None = empty)."""
    nieuw = migrate.for_new_install(dict(C.DEFAULTS), land)
    return {k: None if k == C.CONF_ENERGY_TAX else nieuw[k] for k in LAND_KEYS}


def automatisch(settings: dict[str, Any], keys: Any, ha_country: str | None) -> dict[str, Any]:
    """What "back to standard" writes for these settings. When the country goes back too, the standard of the country of Home Assistant counts, not that of the country that is left."""
    keys = list(keys or ())
    if not keys or any(k not in LAND_KEYS for k in keys):
        raise ValueError(f"not a setting that Pro fills in per country: {keys}")
    std = land_standaard(C.effective_country({} if C.CONF_COUNTRY in keys else settings, ha_country))
    return {k: std[k] for k in keys}


def vandaag(hass: Any) -> str:
    """Today (ISO) in the time zone of Home Assistant."""
    return datetime.fromtimestamp(time.time(), tijd.zone(getattr(getattr(hass, "config", None), "time_zone", None) or "Europe/Amsterdam")).date().isoformat()


async def async_set_settings(hass: Any, entry: Any, values: dict[str, Any], door: str = "", couple: bool = True) -> None:
    """Store settings in the options of Pro's OWN entry (the only write Pro makes). ``values``: option key -> value, already validated.
    ``door``: who writes (for the action log; empty = not known). ``couple``: a real change of the kind of contract also sets the rules of that kind (not for a restore of a back-up)."""
    if not values:
        return
    old = {**dict(entry.data), **dict(entry.options)}
    if old.get(C.CONF_FIRST_DONE) is False and values.get(C.CONF_SETUP_DONE):  # the first start of a new installation is finished: marked once; it is a reload key, so all entities come
        values = {**values, C.CONF_FIRST_DONE: True}
    vouw: dict[str, Any] = {}
    if couple:
        values = {**values, **loslaten(old, values)}
        dag = vandaag(hass)
        vouw = {k: v for k, v in leveranciers.vouw(old, dag).items() if k not in values}  # (22-12-2026, v1.2.0) the first write from 1-1-2027 on: the new values of the supplier profile go into the settings, what the user writes goes over them
        if C.CONF_SUPPLIER in values:  # the profile is chosen or applied again: from now on it changes along on 1-1-2027
            values = {**values, C.CONF_PROFILE_DAY: dag if str(values[C.CONF_SUPPLIER] or "").strip() in leveranciers.PROFIELEN else ""}
    if couple and values.get(C.CONF_SENSOR_EV_ON) and values[C.CONF_SENSOR_EV_ON] != old.get(C.CONF_SENSOR_EV_ON) and C.CONF_EV_ON_USE not in values:
        values = {**values, C.CONF_EV_ON_USE: True}  # another on/off sensor of the car is chosen: Pro uses it, in the same write
    if couple and values.get(C.CONF_EXP_WEAR) is True and old.get(C.CONF_EXP_WEAR) is not True and C.CONF_WEAR_ON not in values:
        values = {**values, C.CONF_WEAR_ON: True}  # the experiment on = the alternating on too
    rules = rules_for_switch(old, values) if couple else {}
    note_writer(hass, entry.entry_id, values, door)
    if rules:
        why = f"contract naar {values[C.CONF_CONTRACT]}"
        note_writer(hass, entry.entry_id, rules, "Pro zelf", {k: why for k in rules})
    if vouw:
        why = "nieuwe waarden van de leverancier vanaf 1-1-2027"
        note_writer(hass, entry.entry_id, vouw, "Pro zelf", {k: why for k in vouw})
    hass.config_entries.async_update_entry(entry, options={**dict(entry.options), **vouw, **values, **rules})


async def async_set_setting(hass: Any, entry: Any, d: SettingDef, value: Any, door: str = "") -> None:
    """Store one setting in the options of Pro's OWN entry."""
    await async_set_settings(hass, entry, {d.opt: validate(d, value)}, door)


def entity_value(d: SettingDef, settings: dict[str, Any]) -> Any:
    """What the entity shows for the current settings."""
    v = settings.get(d.opt, C.DEFAULTS.get(d.opt))
    if d.runtime:
        return str(v)
    if d.platform == "number":
        if v in (None, ""):
            v = d.none_default if d.none_default is not None else d.lo
        return round(float(v) * d.scale, 6)
    if d.platform == "switch":
        return bool(v)
    if d.platform == "select":
        return str(v)
    return str(v or "")
