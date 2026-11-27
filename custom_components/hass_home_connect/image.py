"""Image entity exposing the Home Connect appliance photo."""

from __future__ import annotations

from homeassistant.components.image import ImageEntity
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
    """Set up Home Connect appliance image entities."""
    coordinator: HomeConnectCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities = [
        HomeConnectApplianceImage(hass, coordinator, ha_id)
        for ha_id, state in (coordinator.data or {}).items()
        if state.image_url
    ]
    async_add_entities(entities)


class HomeConnectApplianceImage(HomeConnectEntity, ImageEntity):
    """Official product image for a Home Connect appliance."""

    _attr_translation_key = "appliance_image"

    def __init__(self, hass: HomeAssistant, coordinator: HomeConnectCoordinator, ha_id: str) -> None:
        HomeConnectEntity.__init__(self, coordinator, ha_id, "appliance_image")
        ImageEntity.__init__(self, hass)

    @property
    def image_url(self) -> str | None:
        if self._ha_id not in (self.coordinator.data or {}):
            return None
        return self.runtime_state.image_url
