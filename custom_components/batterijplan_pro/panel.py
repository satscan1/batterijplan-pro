"""The Batterijplan Pro tab in the sidebar: a dashboard delivered by the integration itself, with the Pro card.

Same route as the previous version uses for its own dashboard (the lovelace component's dashboard table and the built-in
panel registration). Own address ``batterijplan-pro``; the address of 2.x (``batterijplan``) is never touched. When the
address is already taken by a dashboard you made yourself, Pro leaves it alone and only logs that. If a future Home
Assistant changes this route, only the tab is missing; the sensors and the card keep working and the error is logged.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.util.hass_dict import HassKey

from . import dashboard as layout
from .const import BASE_UNIT_KEYS, DOMAIN, NAME

_LOGGER = logging.getLogger(__name__)

DASHBOARD_URL = "batterijplan-pro"
DASHBOARD_ICON = "mdi:battery-heart-variant"
DATA_DASHBOARD: HassKey[ProDashboard] = HassKey(f"{DOMAIN}_dashboard")
TRANSLATIONS_DIR = Path(__file__).parent / "translations"


class ProDashboard:
    """Registers and removes the tab."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._raw: dict[str, dict[str, Any]] = {}
        self._json: dict[str, Any] = {}
        self._lovelace: Any = None
        self._built: tuple[str, ...] = ()
        self.panel_registered = False

    def _units(self) -> tuple[str, ...]:
        """The batteries of the running entry (the two base units when there is none)."""
        for entry in self.hass.config_entries.async_entries(DOMAIN):
            coord = getattr(entry, "runtime_data", None)
            if coord is not None:
                return coord.unit_keys()
        return BASE_UNIT_KEYS

    async def async_load_files(self) -> None:
        """One configuration per language, with the row names of the translation files and one line per battery that is there."""
        units = self._units()
        def _read() -> dict[str, dict[str, Any]]:
            out: dict[str, dict[str, Any]] = {}
            for lang in layout.LANGS:
                tr = json.loads((TRANSLATIONS_DIR / f"{lang}.json").read_text(encoding="utf-8"))
                out[lang] = layout.build(lang, tr, units)
            return out

        self._raw = await self.hass.async_add_executor_job(_read)
        self._built, self._json = units, {}

    def language(self, lang: str | None = None) -> str:
        code = (lang or self.hass.config.language or "en").replace("_", "-").split("-")[0].lower()
        return code if code in self._raw else "en"

    def config_for(self, lang: str | None) -> dict[str, Any]:
        return self._raw[self.language(lang)]

    def json_for(self, lang: str | None) -> Any:
        from homeassistant.helpers.json import cached_json_fragment

        code = self.language(lang)
        if code not in self._json:
            self._json[code] = cached_json_fragment(self._raw[code])
        return self._json[code]

    async def async_user_language(self) -> str | None:
        """The profile language of the user who asks, or None (then: the language of Home Assistant)."""
        try:
            from homeassistant.components.frontend.storage import async_user_store
            from homeassistant.components.websocket_api import current_connection

            user = getattr(current_connection.get(), "user", None)
            if user is None:
                return None
            data = (await async_user_store(self.hass, user.id)).data.get("language")
            lang = data.get("language") if isinstance(data, dict) else None
            return lang if isinstance(lang, str) and lang else None
        except Exception:  # noqa: BLE001 - never let this cost the dashboard
            return None

    def _make_lovelace(self) -> Any:
        from homeassistant.components.lovelace.dashboard import LovelaceConfig

        owner = self

        class _Lovelace(LovelaceConfig):
            @property
            def mode(self) -> str:
                return "yaml"

            async def async_get_info(self) -> dict[str, Any]:
                return {"mode": self.mode, "views": len(owner.config_for(None).get("views", []))}

            async def async_load(self, force: bool) -> dict[str, Any]:
                return owner.config_for(await owner.async_user_language())

            async def async_json(self, force: bool) -> Any:
                return owner.json_for(await owner.async_user_language())

        return _Lovelace(self.hass, DASHBOARD_URL, {"mode": "yaml", "title": NAME, "icon": DASHBOARD_ICON,
                                                     "show_in_sidebar": True, "require_admin": True})

    def _address_taken(self, data: Any) -> bool:
        from homeassistant.components import frontend

        existing = data.dashboards.get(DASHBOARD_URL)
        if existing is not None and existing is not self._lovelace:
            return True
        return not self.panel_registered and frontend.async_panel_exists(self.hass, DASHBOARD_URL)

    async def register_panel(self) -> None:
        if self.panel_registered:
            return
        if "lovelace" not in self.hass.config.components or "frontend" not in self.hass.config.components:
            return
        from homeassistant.components import frontend
        from homeassistant.components.lovelace.const import LOVELACE_DATA

        data = self.hass.data.get(LOVELACE_DATA)
        if data is None:
            return
        if self._address_taken(data):
            _LOGGER.info("Address /%s is already in use: Batterijplan Pro does not add its own tab", DASHBOARD_URL)
            return
        if not self._raw or self._built != self._units():
            await self.async_load_files()
        if self._address_taken(data):  # the await above gave other code a chance
            return
        self._lovelace = self._lovelace or self._make_lovelace()
        data.dashboards[DASHBOARD_URL] = self._lovelace
        try:
            frontend.async_register_built_in_panel(
                self.hass, "lovelace", frontend_url_path=DASHBOARD_URL, require_admin=True, show_in_sidebar=True,  # (29-11-2026) administrators only: the panel switches the steering of the batteries
                sidebar_title=NAME, sidebar_icon=DASHBOARD_ICON, config={"mode": "yaml"}, update=False)
        except Exception:
            if data.dashboards.get(DASHBOARD_URL) is self._lovelace:
                data.dashboards.pop(DASHBOARD_URL)
            raise
        self.panel_registered = True

    @callback
    def unregister_panel(self) -> None:
        from homeassistant.components import frontend
        from homeassistant.components.lovelace.const import LOVELACE_DATA

        if self.panel_registered:
            frontend.async_remove_panel(self.hass, DASHBOARD_URL, warn_if_unknown=False)
            self.panel_registered = False
        data = self.hass.data.get(LOVELACE_DATA)
        if data is not None and self._lovelace is not None and data.dashboards.get(DASHBOARD_URL) is self._lovelace:
            data.dashboards.pop(DASHBOARD_URL)


async def async_setup_dashboard(hass: HomeAssistant) -> None:
    """Add the tab. A failure costs only the tab."""
    dash = hass.data.get(DATA_DASHBOARD)
    if dash is None:
        dash = hass.data[DATA_DASHBOARD] = ProDashboard(hass)
    try:
        if dash.panel_registered and dash._built != dash._units():  # after a reload with another number of batteries the screen is made again
            await dash.async_load_files()
        await dash.register_panel()
    except Exception:
        _LOGGER.exception("Batterijplan Pro could not add its tab")


@callback
def async_remove_dashboard(hass: HomeAssistant) -> None:
    dash = hass.data.pop(DATA_DASHBOARD, None)
    if dash is not None:
        dash.unregister_panel()
