"""Config flow and options flow of Batterijplan Pro: the settings, in steps, all Pro's own.

Steps: sources, battery, contract (fixed or dynamic, Flanders switch), then fixed (single or dual rate, feed-in price, off-peak
hours) or dynamic (Nord Pool sensor, VAT, mark-up, feed-in fee and bonus), then Flanders (capacity tariff, own limit in kW).
The country comes from Home Assistant. When the previous version is present the first start offers to take its settings over once
(contract, prices, off-peak hours, Flanders, sensors); after that Pro never reads 2.x settings again.
"""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import selector

from . import migrate
from .const import (
    CONF_BONUS_FROM, CONF_BONUS_TO, CONF_CAP_TARIFF, CONF_CONTRACT, CONF_DEFAULT_POWER, CONF_FEED_IN_BONUS, CONF_FEED_IN_FEE, CONF_FEED_IN_FIXED,
    CONF_FEED_IN_PRICE, CONF_FLANDERS, CONF_SETUP_DONE, CONF_FIRST_DONE, CONF_LAYOUT, CONF_MARGIN, CONF_RESERVE_KWH, CONF_ENERGY_TAX, CONF_FEED_IN_MARKUP, CONF_CONTRACT_START,
    CONF_OWN_LIMIT, CONF_PRICE_BASIS, CONF_PRICE_DAY, CONF_PRICE_FIXED, CONF_PRICE_NIGHT, CONF_PRICE_SENSOR, CONF_ROUND_TRIP, CONF_SENSOR_EV, CONF_SENSOR_HP,
    CONF_SENSOR_EV_OWN, CONF_SENSOR_EV_ON, CONF_SENSOR_PEAK, CONF_OWN_BUY, CONF_OWN_SELL, CONF_SENSOR_NET, CONF_SENSOR_NET_OWN, CONF_SENSOR_SOLAR, CONF_SENSOR_SOLAR_OWN, CONF_SOLAR_TODAY, CONF_SOLAR_TOMORROW, CONF_PRICE_FACTOR, CONF_PRICE_FACTOR_FEED, CONF_STORAGE_FEE, CONF_TARIFF,
    CONF_MIN_SPREAD, CONF_VAT, CONTRACT_FIXED, DEFAULTS, DOMAIN, NAME, NORDPOOL_DOMAIN, SELECT_OPTIONS, STEP_FIELDS, TARIFF_DUAL,
    TWOX_DOMAIN, UNIT_FIELDS, UNIT_KEYS, unit_opt, BASE_UNIT_KEYS, unit_of_key,
)

SENSOR = selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor"))
ON_OFF_SENSOR = selector.EntitySelector(selector.EntitySelectorConfig(domain=["binary_sensor", "input_boolean"]))
PRICE_SENSOR = selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor", integration=NORDPOOL_DOMAIN))
BOOLEANS = {CONF_FLANDERS}
ENTITIES = {CONF_SENSOR_NET: SENSOR, CONF_SENSOR_SOLAR: SENSOR, CONF_SENSOR_EV: SENSOR, CONF_SENSOR_HP: SENSOR, CONF_SOLAR_TODAY: SENSOR, CONF_SOLAR_TOMORROW: SENSOR,
            CONF_SENSOR_NET_OWN: SENSOR, CONF_SENSOR_SOLAR_OWN: SENSOR, CONF_SENSOR_EV_OWN: SENSOR, CONF_SENSOR_EV_ON: ON_OFF_SENSOR, CONF_SENSOR_PEAK: SENSOR, CONF_OWN_BUY: SENSOR, CONF_OWN_SELL: SENSOR,
            CONF_PRICE_SENSOR: PRICE_SENSOR}
REQUIRED = {CONF_SENSOR_NET, CONF_ROUND_TRIP, CONF_MIN_SPREAD, CONF_MARGIN, CONF_RESERVE_KWH, CONF_DEFAULT_POWER,
            *(unit_opt(u, f) for u in UNIT_KEYS for f in UNIT_FIELDS), CONF_CONTRACT, CONF_FLANDERS, CONF_TARIFF, CONF_FEED_IN_PRICE, CONF_PRICE_FIXED, CONF_PRICE_DAY,
            CONF_PRICE_NIGHT, CONF_PRICE_BASIS, CONF_VAT, CONF_STORAGE_FEE, CONF_FEED_IN_FEE, CONF_FEED_IN_BONUS, CONF_BONUS_FROM, CONF_BONUS_TO,
            CONF_FEED_IN_FIXED, CONF_CAP_TARIFF, CONF_OWN_LIMIT}
# (minimum, maximum, step, unit) of every number field
NUMBERS: dict[str, tuple[float, float, Any, str]] = {
    CONF_ROUND_TRIP: (50, 100, 1, "%"), CONF_MIN_SPREAD: (0, 30, 1, "ct"), CONF_MARGIN: (0, 3, 0.1, "kWh"), CONF_RESERVE_KWH: (0, 50, 0.1, "kWh"),
    **{unit_opt(u, "capaciteit_kwh"): (0, 100, 0.01, "kWh") for u in UNIT_KEYS}, **{unit_opt(u, "max_laden_w"): (0, 25000, 50, "W") for u in UNIT_KEYS},
    **{unit_opt(u, "max_ontladen_w"): (0, 25000, 50, "W") for u in UNIT_KEYS}, **{unit_opt(u, "soc_min"): (0, 80, 1, "%") for u in UNIT_KEYS},
    **{unit_opt(u, "soc_max"): (0, 100, 1, "%") for u in UNIT_KEYS}, **{unit_opt(u, "garantie_cycli"): (0, 30000, 100, "cycli") for u in UNIT_KEYS}, **{unit_opt(u, "garantie_jaren"): (0, 30, 1, "jaar") for u in UNIT_KEYS}, **{unit_opt(u, "standby_w"): (0, 200, 1, "W") for u in UNIT_KEYS}, **{unit_opt(u, "rendement"): (0, 100, 1, "%") for u in UNIT_KEYS},
    CONF_DEFAULT_POWER: (100, 12000, 50, "W"), CONF_FEED_IN_PRICE: (0, 1, "any", "EUR/kWh"), CONF_PRICE_FIXED: (0, 2, "any", "EUR/kWh"),
    CONF_PRICE_DAY: (0, 2, "any", "EUR/kWh"), CONF_PRICE_NIGHT: (0, 2, "any", "EUR/kWh"),
    CONF_VAT: (0, 30, 0.5, "%"), CONF_PRICE_FACTOR: (0, 3, 0.001, ""), CONF_PRICE_FACTOR_FEED: (0, 3, 0.001, ""), CONF_STORAGE_FEE: (0, 0.5, "any", "EUR/kWh"), CONF_ENERGY_TAX: (0, 0.5, "any", "EUR/kWh"), CONF_FEED_IN_MARKUP: (-50, 100, 0.1, "%"), CONF_FEED_IN_FEE: (-0.5, 0.5, 0.001, "EUR/kWh"),
    CONF_FEED_IN_BONUS: (0, 50, 1, "%"), CONF_BONUS_FROM: (0, 23, 1, "h"), CONF_BONUS_TO: (1, 24, 1, "h"), CONF_FEED_IN_FIXED: (0, 0.5, 0.001, "EUR/kWh"),
    CONF_CAP_TARIFF: (0, 200, 0.01, "EUR/kW/jaar"), CONF_OWN_LIMIT: (0, 25, 0.1, "kW"),  # own limit: stored in W, shown in kW (Flanders thinks in kW)
}
HOUR_FIELDS = (CONF_BONUS_FROM, CONF_BONUS_TO)


def field_selector(key: str) -> Any:
    if key in ENTITIES:
        return ENTITIES[key]
    if key in BOOLEANS:
        return selector.BooleanSelector()
    if key == CONF_CONTRACT_START:
        return selector.DateSelector()
    if key in SELECT_OPTIONS:
        return selector.SelectSelector(selector.SelectSelectorConfig(
            options=SELECT_OPTIONS[key], translation_key=key, mode=selector.SelectSelectorMode.DROPDOWN))
    lo, hi, step, unit = NUMBERS[key]
    return selector.NumberSelector(selector.NumberSelectorConfig(
        min=lo, max=hi, step=step, unit_of_measurement=unit, mode=selector.NumberSelectorMode.BOX))


def step_schema(step_id: str, values: dict[str, Any], country: str | None = None, units: tuple[str, ...] = BASE_UNIT_KEYS) -> vol.Schema:
    """The form of one step. Optional fields use ``suggested_value`` so an empty field stays empty."""
    fields: dict[Any, Any] = {}
    for key in STEP_FIELDS[step_id]:
        if unit_of_key(key) not in ("", *units):  # no fields for a battery that is not there
            continue
        v = migrate.form_value(key, values, country)
        if key == CONF_OWN_LIMIT and v not in (None, ""):
            v = round(float(v) / 1000, 3)
        sug = {"suggested_value": v} if v not in (None, "") else {}
        fields[(vol.Required if key in REQUIRED else vol.Optional)(key, description=sug)] = field_selector(key)
    return vol.Schema(fields)


def clean(user_input: dict[str, Any]) -> dict[str, Any]:
    out = dict(user_input)
    for k in HOUR_FIELDS:
        if k in out:
            out[k] = int(out[k])
    for k in (CONF_DEFAULT_POWER, CONF_ROUND_TRIP, CONF_VAT, CONF_FEED_IN_BONUS, *(unit_opt(u, f) for u in UNIT_KEYS for f in UNIT_FIELDS)):
        if k in out:
            out[k] = float(out[k])
    if CONF_OWN_LIMIT in out:
        out[CONF_OWN_LIMIT] = round(float(out[CONF_OWN_LIMIT]) * 1000)  # form is in kW, stored in W
    return out


def twox_settings(hass: HomeAssistant) -> dict[str, Any] | None:
    """Settings of the the previous version entry (read once, to take over), None when 2.x is not set up."""
    entries = hass.config_entries.async_entries(TWOX_DOMAIN)
    return {**dict(entries[0].data), **dict(entries[0].options)} if entries else None


def nordpool_includes_vat(hass: HomeAssistant) -> bool | None:
    """The VAT flag of the Nord Pool integration entry (None when unknown)."""
    entries = hass.config_entries.async_entries(NORDPOOL_DOMAIN)
    v = entries[0].data.get("VAT") if entries else None
    return v if isinstance(v, bool) else None


class _SettingsSteps:
    """The steps, shared by the config flow and the options flow. Needs ``self._values`` and ``_finish()``."""

    _values: dict[str, Any]

    def _form(self, step_id: str) -> ConfigFlowResult:
        return self.async_show_form(step_id=step_id, data_schema=step_schema(step_id, self._values, self.hass.config.country, self._units()))  # type: ignore[attr-defined]

    def _units(self) -> tuple[str, ...]:
        """The batteries of the running entry (the options form); the two base units while Pro is being set up."""
        coord = getattr(getattr(self, "config_entry", None), "runtime_data", None) if isinstance(self, OptionsFlow) else None
        return coord.unit_keys() if coord is not None else BASE_UNIT_KEYS

    async def _step(self, step_id: str, user_input: dict[str, Any] | None, nxt: Any) -> ConfigFlowResult:
        if user_input is None:
            return self._form(step_id)
        self._values.update(clean(user_input))
        for key in STEP_FIELDS[step_id]:  # an optional field left empty is absent from the input: it is cleared
            if key not in REQUIRED and key not in user_input:
                self._values[key] = "" if key in ENTITIES or key == CONF_CONTRACT_START else None
        return await nxt()

    async def async_step_bronnen(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return await self._step("bronnen", user_input, lambda: self.async_step_batterij())

    async def async_step_batterij(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return await self._step("batterij", user_input, lambda: self.async_step_contract())

    async def async_step_contract(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        async def nxt() -> ConfigFlowResult:
            return await (self.async_step_vast() if self._values.get(CONF_CONTRACT) == CONTRACT_FIXED else self.async_step_dynamisch())
        return await self._step("contract", user_input, nxt)

    async def async_step_vast(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        async def nxt() -> ConfigFlowResult:
            return await (self.async_step_vast_dubbel() if self._values.get(CONF_TARIFF) == TARIFF_DUAL else self.async_step_vast_enkel())
        return await self._step("vast", user_input, nxt)

    async def async_step_vast_enkel(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return await self._step("vast_enkel", user_input, lambda: self._after_prices())

    async def async_step_vast_dubbel(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return await self._step("vast_dubbel", user_input, lambda: self._after_prices())

    async def async_step_dynamisch(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return await self._step("dynamisch", user_input, lambda: self._after_prices())

    async def _after_prices(self) -> ConfigFlowResult:
        if self._values.get(CONF_FLANDERS):
            return await self.async_step_vlaanderen()
        return await self._finish()

    async def async_step_vlaanderen(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return await self._step("vlaanderen", user_input, lambda: self._finish())

    async def _finish(self) -> ConfigFlowResult:  # pragma: no cover - implemented by the two flows
        raise NotImplementedError


class ProConfigFlow(ConfigFlow, domain=DOMAIN):
    """The Home Assistant window only asks "Install?" (like EV-Control Pro). The questions come one per screen in Pro's own panel (the first start); until
    that is finished the entry is in Shadow mode and ``setup_done`` is false. The long forms below stay as the options flow (a way back, nothing removed)."""

    VERSION = 1

    def __init__(self) -> None:
        self._values: dict[str, Any] = {}

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        await self.async_set_unique_id(DOMAIN, raise_on_progress=False)
        self._abort_if_unique_id_configured()
        if twox_settings(self.hass) is not None:
            return self.async_show_menu(step_id="user", menu_options=["takeover", "start"])
        return await self.async_step_start()

    async def async_step_takeover(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Once: start from the settings of the previous version (the first start in the panel shows them filled in)."""
        if user_input is None:
            return self.async_show_form(step_id="takeover", data_schema=vol.Schema({}))
        self._values = migrate.initial_settings(self.hass.config.country, twox_settings(self.hass), nordpool_includes_vat(self.hass))
        return await self._finish()

    async def async_step_start(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is None:
            return self.async_show_form(step_id="start", data_schema=vol.Schema({}))
        self._values = migrate.for_new_install(migrate.initial_settings(self.hass.config.country, None, nordpool_includes_vat(self.hass)), self.hass.config.country)
        return await self._finish()

    async def _finish(self) -> ConfigFlowResult:
        return self.async_create_entry(title=NAME, data={**DEFAULTS, **self._values, CONF_SETUP_DONE: False, CONF_FIRST_DONE: False, CONF_LAYOUT: True})

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: Any) -> OptionsFlow:
        return ProOptionsFlow()


class ProOptionsFlow(_SettingsSteps, OptionsFlow):
    def __init__(self) -> None:
        self._values: dict[str, Any] = {}

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        self._values = {**DEFAULTS, **dict(self.config_entry.data), **dict(self.config_entry.options)}
        return await self.async_step_bronnen()

    async def _finish(self) -> ConfigFlowResult:
        return self.async_create_entry(data=self._values)
