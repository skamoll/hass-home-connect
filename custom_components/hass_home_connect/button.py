"""Button platform for hass_home_connect."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import HomeConnectCoordinator
from .entity import HomeConnectEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Home Connect buttons."""
    coordinator: HomeConnectCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities = [
        HomeConnectStopProgramButton(coordinator, ha_id)
        for ha_id in (coordinator.data or {})
    ]
    async_add_entities(entities)


class HomeConnectStopProgramButton(HomeConnectEntity, ButtonEntity):
    """Button to stop the active program on the appliance."""

    _attr_translation_key = "stop_program"

    def __init__(self, coordinator: HomeConnectCoordinator, ha_id: str) -> None:
        super().__init__(coordinator, ha_id, "stop_program")

    @property
    def available(self) -> bool:
        """Stop button is only available while a program or zone is active."""
        return super().available and self.runtime_state.is_active

    async def async_press(self) -> None:
        await self.coordinator.client.stop_program(self._ha_id)
        await self.coordinator.async_request_refresh()
