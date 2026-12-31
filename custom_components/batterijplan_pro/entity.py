"""Base entity: every Batterijplan Pro entity hangs under one device and has an explicit, Pro-only entity id."""
from __future__ import annotations

from typing import Any

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, NAME, VERSION
from .coordinator import ProCoordinator


def device_info(entry_id: str) -> DeviceInfo:
    return DeviceInfo(identifiers={(DOMAIN, entry_id)}, name=NAME, manufacturer="SatScan", model="Batterijplan Pro (shadow)",
                      sw_version=VERSION, entry_type=DeviceEntryType.SERVICE)


class ProEntity(CoordinatorEntity[ProCoordinator]):
    """Entity id ``<platform>.batterijplan_pro_<key>`` (never ``sensor.batterijplan_<key>`` of the previous version)."""

    _attr_has_entity_name = True
    _platform_domain: str

    def __init__(self, coordinator: ProCoordinator, key: str) -> None:
        super().__init__(coordinator)
        self._key = key
        self.entity_id = f"{self._platform_domain}.{DOMAIN}_{key}"
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = device_info(coordinator.config_entry.entry_id)


class ProSettingEntity(ProEntity):
    """An entity that shows and changes one of Pro's own settings (never anything outside Pro)."""

    def __init__(self, coordinator: ProCoordinator, definition: Any) -> None:
        super().__init__(coordinator, definition.key)
        self._def = definition
        self._attr_icon = definition.icon

    @property
    def _value(self) -> Any:
        return self.coordinator.setting_value(self._def)

    async def _store(self, value: Any) -> None:
        from .settings import async_set_setting

        if self._def.runtime:  # the main switch: runtime state, never an option
            await self.coordinator.async_set_runtime(self._def.opt, value, gebruiker=(await self._door()).startswith("gebruiker"))
            return
        await async_set_setting(self.hass, self.coordinator.config_entry, self._def, value, await self._door())

    async def _door(self) -> str:
        """Who changes this setting, from the context of the call (26-11-2026); see ``settings.door_from_context``."""
        from .settings import door_from_context

        ctx = getattr(self, "_context", None)
        naam = ""
        uid = getattr(ctx, "user_id", None) if ctx is not None else None
        if uid:
            try:
                user = await self.hass.auth.async_get_user(uid)
                naam = (user.name or "") if user is not None else ""
            except Exception:  # noqa: BLE001 - the name is only for the log
                naam = ""
        return door_from_context(self.hass, ctx, naam, ems=self.coordinator.ems_aan)
