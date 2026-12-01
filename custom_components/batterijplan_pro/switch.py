"""Switch entities: Pro's own on/off settings (rules, Flanders, weekend off-peak). They store a value in Pro's options and switch nothing else."""
from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import ProConfigEntry
from .entity import ProSettingEntity
from .settings import for_units


async def async_setup_entry(hass: HomeAssistant, entry: ProConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    async_add_entities(ProSwitch(entry.runtime_data, d) for d in for_units("switch", entry.runtime_data.unit_keys()))


class ProSwitch(ProSettingEntity, SwitchEntity):
    _platform_domain = "switch"

    @property
    def is_on(self) -> bool:
        return bool(self._value)

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._store(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._store(False)
