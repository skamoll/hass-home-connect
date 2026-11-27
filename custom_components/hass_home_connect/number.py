"""Number platform for hass_home_connect."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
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
    """Set up Home Connect number entities."""
    coordinator: HomeConnectCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities = [
        HomeConnectSignalVolumeNumber(coordinator, ha_id)
        for ha_id in (coordinator.data or {})
    ]
    async_add_entities(entities)


class HomeConnectSignalVolumeNumber(HomeConnectEntity, NumberEntity):
    """Number entity for Cooking.Common.Setting.SignalVolume (1..3)."""

    _attr_translation_key = "signal_volume"
    _attr_native_min_value = 1
    _attr_native_max_value = 3
    _attr_native_step = 1
    _attr_mode = NumberMode.SLIDER
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: HomeConnectCoordinator, ha_id: str) -> None:
        super().__init__(coordinator, ha_id, "signal_volume")

    @property
    def native_value(self) -> float | None:
        val = self.runtime_state.snapshot.raw_settings.get("Cooking.Common.Setting.SignalVolume")
        return float(val) if val is not None else None

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.client.set_setting(
            self._ha_id,
            "Cooking.Common.Setting.SignalVolume",
            int(value),
        )
        await self.coordinator.async_request_refresh()
