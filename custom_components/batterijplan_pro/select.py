"""Select entities: Pro's own choices (contract, rate, what the Nord Pool price contains). They store a value in Pro's options only."""
from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import fasegrens
from .const import CONF_FUSE, SELECT_OPTIONS
from .coordinator import ProConfigEntry
from .entity import ProSettingEntity


async def async_setup_entry(hass: HomeAssistant, entry: ProConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    async_add_entities(ProSelect(entry.runtime_data, d) for d in entry.runtime_data.setting_defs("select"))


class ProSelect(ProSettingEntity, SelectEntity):
    _platform_domain = "select"

    def __init__(self, coordinator, definition) -> None:
        super().__init__(coordinator, definition)
        self._attr_options = list(SELECT_OPTIONS[definition.key])

    @property
    def options(self) -> list[str]:
        """The fuse list follows the number of phases."""
        if self._def.opt != CONF_FUSE:
            return self._attr_options
        eng = self.coordinator.engine
        sensoren = eng.fase.sensoren if eng is not None else {}
        return fasegrens.keuzes(fasegrens.fasen(self.coordinator.settings, sensoren), self._value)

    @property
    def current_option(self) -> str:
        return self._value

    async def async_select_option(self, option: str) -> None:
        await self._store(option)
