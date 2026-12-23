"""Config flow and options flow of Batterijplan Pro.

The first installation only asks "Install?"; the questions follow one per screen in Pro's own panel (the first start). When the previous version is present the
installation offers to take its settings over once (contract, prices, off-peak hours, Flanders, sensors); after that Pro never reads 2.x settings again.
The options window holds no fields: every setting is in the app, under Settings (1.2.0).
"""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import HomeAssistant, callback

from . import migrate
from .const import CONF_FIRST_DONE, CONF_LAYOUT, CONF_SETUP_DONE, DEFAULTS, DOMAIN, NAME, NORDPOOL_DOMAIN, TWOX_DOMAIN


def twox_settings(hass: HomeAssistant) -> dict[str, Any] | None:
    """Settings of the the previous version entry (read once, to take over), None when 2.x is not set up."""
    entries = hass.config_entries.async_entries(TWOX_DOMAIN)
    return {**dict(entries[0].data), **dict(entries[0].options)} if entries else None


def nordpool_includes_vat(hass: HomeAssistant) -> bool | None:
    """The VAT flag of the Nord Pool integration entry (None when unknown)."""
    entries = hass.config_entries.async_entries(NORDPOOL_DOMAIN)
    v = entries[0].data.get("VAT") if entries else None
    return v if isinstance(v, bool) else None


class ProConfigFlow(ConfigFlow, domain=DOMAIN):
    """The Home Assistant window only asks "Install?" (like EV-Control Pro). The questions come one per screen in Pro's own panel (the first start); until
    that is finished the entry is in Shadow mode and ``setup_done`` is false."""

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


class ProOptionsFlow(OptionsFlow):
    """Every setting is in the app now: this window only says so. It asks nothing and changes nothing: closing it writes
    nothing, and Submit hands back the options as they are at that moment."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is None:
            return self.async_show_form(step_id="init", data_schema=vol.Schema({}))
        return self.async_create_entry(data=dict(self.config_entry.options))
