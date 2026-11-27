"""Shared CoordinatorEntity base class for hass_home_connect."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import ApplianceRuntimeState, HomeConnectCoordinator


class HomeConnectEntity(CoordinatorEntity[HomeConnectCoordinator]):
    """Base entity attached to a Home Connect appliance device."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: HomeConnectCoordinator, ha_id: str, key: str) -> None:
        super().__init__(coordinator)
        self._ha_id = ha_id
        self._attr_unique_id = f"{ha_id}_{key}"

    @property
    def runtime_state(self) -> ApplianceRuntimeState:
        """Return current runtime state for this appliance."""
        return self.coordinator.data[self._ha_id]

    @property
    def available(self) -> bool:
        """Return True if coordinator succeeded and appliance is present."""
        return super().available and self._ha_id in (self.coordinator.data or {})

    @property
    def device_info(self) -> DeviceInfo:
        """Return Home Assistant DeviceInfo metadata."""
        app = self.runtime_state.appliance
        return DeviceInfo(
            identifiers={(DOMAIN, app.ha_id)},
            name=app.name,
            manufacturer=app.brand or "BSH",
            model=app.enumber or app.vib or app.type,
            serial_number=app.serial_number or app.ha_id,
        )
