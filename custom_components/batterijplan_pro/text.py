"""Text entities: the sensors Pro reads (net, solar, EV, forecasts, Nord Pool). They store an entity id in Pro's options; Pro only reads those sensors."""
from __future__ import annotations

from homeassistant.components.text import TextEntity, TextMode
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import ProConfigEntry
from .entity import ProSettingEntity
from .settings import for_units


async def async_setup_entry(hass: HomeAssistant, entry: ProConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    async_add_entities(ProText(entry.runtime_data, d) for d in for_units("text", entry.runtime_data.unit_keys()))


class ProText(ProSettingEntity, TextEntity):
    _platform_domain = "text"
    _attr_mode = TextMode.TEXT
    _attr_native_min = 0
    _attr_native_max = 255

    @property
    def native_value(self) -> str:
        return self._value

    async def async_set_value(self, value: str) -> None:
        await self._store(value)
