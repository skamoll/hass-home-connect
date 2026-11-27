"""Binary sensor platform for hass_home_connect."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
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
    """Set up Home Connect binary sensors."""
    coordinator: HomeConnectCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[BinarySensorEntity] = []
    for ha_id in coordinator.data or {}:
        entities.extend(
            [
                HomeConnectActiveBinarySensor(coordinator, ha_id),
                HomeConnectConnectedBinarySensor(coordinator, ha_id),
                HomeConnectWipeProtectionBinarySensor(coordinator, ha_id),
                HomeConnectLocalControlBinarySensor(coordinator, ha_id),
            ]
        )
    async_add_entities(entities)


class HomeConnectActiveBinarySensor(HomeConnectEntity, BinarySensorEntity):
    """True when the hob is powered on or any zone is active."""

    _attr_translation_key = "active"
    _attr_device_class = BinarySensorDeviceClass.RUNNING

    def __init__(self, coordinator: HomeConnectCoordinator, ha_id: str) -> None:
        super().__init__(coordinator, ha_id, "active")

    @property
    def is_on(self) -> bool:
        return self.runtime_state.is_active


class HomeConnectConnectedBinarySensor(HomeConnectEntity, BinarySensorEntity):
    """True when the appliance is connected to the Home Connect cloud."""

    _attr_translation_key = "connected"
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: HomeConnectCoordinator, ha_id: str) -> None:
        super().__init__(coordinator, ha_id, "connected")

    @property
    def is_on(self) -> bool:
        return self.runtime_state.appliance.connected


class HomeConnectWipeProtectionBinarySensor(HomeConnectEntity, BinarySensorEntity):
    """True when wipe protection is active on the hob."""

    _attr_translation_key = "wipe_protection"

    def __init__(self, coordinator: HomeConnectCoordinator, ha_id: str) -> None:
        super().__init__(coordinator, ha_id, "wipe_protection")

    @property
    def is_on(self) -> bool:
        return self.runtime_state.snapshot.wipe_protection_active


class HomeConnectLocalControlBinarySensor(HomeConnectEntity, BinarySensorEntity):
    """True when local control is active on the appliance."""

    _attr_translation_key = "local_control"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: HomeConnectCoordinator, ha_id: str) -> None:
        super().__init__(coordinator, ha_id, "local_control")

    @property
    def is_on(self) -> bool:
        return self.runtime_state.snapshot.local_control_active
