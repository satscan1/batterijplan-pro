"""Button entities: back-up of Pro's own settings (make, put back, tuning back to standard values). They only touch Pro's own settings and Pro's own storage."""
from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import BACKUP_BUTTONS
from .coordinator import ProConfigEntry
from .entity import ProEntity


async def async_setup_entry(hass: HomeAssistant, entry: ProConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    async_add_entities(ProButton(entry.runtime_data, k) for k in BACKUP_BUTTONS if entry.runtime_data.first_done())


class ProButton(ProEntity, ButtonEntity):
    _platform_domain = "button"

    async def async_press(self) -> None:
        await self.coordinator.async_button(self._key)
