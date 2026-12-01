"""Number entities: Pro's own numeric settings (prices, battery figures, hours). They store a value in Pro's options and control nothing else."""
from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import ProConfigEntry
from .entity import ProSettingEntity
from .settings import for_units


async def async_setup_entry(hass: HomeAssistant, entry: ProConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    async_add_entities(ProNumber(entry.runtime_data, d) for d in for_units("number", entry.runtime_data.unit_keys()))


class ProNumber(ProSettingEntity, NumberEntity):
    _platform_domain = "number"
    _attr_mode = NumberMode.BOX

    def __init__(self, coordinator, definition) -> None:
        super().__init__(coordinator, definition)
        self._attr_native_min_value = definition.lo
        self._attr_native_max_value = definition.hi
        self._attr_native_step = definition.step
        self._attr_native_unit_of_measurement = definition.unit

    @property
    def native_value(self) -> float:
        return self._value

    async def async_set_native_value(self, value: float) -> None:
        await self._store(self.coordinator.clamp_setting(self._def.key, value))  # the lowest level of a battery never below what the battery itself keeps
