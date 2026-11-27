"""Switch platform for hass_home_connect."""

from __future__ import annotations

import asyncio
from typing import Any

from homeassistant.components.switch import SwitchEntity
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
    """Set up Home Connect switches."""
    coordinator: HomeConnectCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[SwitchEntity] = []
    for ha_id in coordinator.data or {}:
        entities.extend(
            [
                HomeConnectPowerSwitch(coordinator, ha_id),
                HomeConnectChildLockSwitch(coordinator, ha_id),
            ]
        )
    async_add_entities(entities)


class HomeConnectPowerSwitch(HomeConnectEntity, SwitchEntity):
    """Switch for BSH.Common.Setting.PowerState."""

    _attr_translation_key = "power"

    def __init__(self, coordinator: HomeConnectCoordinator, ha_id: str) -> None:
        super().__init__(coordinator, ha_id, "power")

    @property
    def is_on(self) -> bool:
        return self.runtime_state.snapshot.power_state.endswith(".On")

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.client.set_setting(
            self._ha_id,
            "BSH.Common.Setting.PowerState",
            "BSH.Common.EnumType.PowerState.On",
        )
        self.runtime_state.snapshot.power_state = "BSH.Common.EnumType.PowerState.On"
        self.async_write_ha_state()
        await asyncio.sleep(1.5)
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.client.set_setting(
            self._ha_id,
            "BSH.Common.Setting.PowerState",
            "BSH.Common.EnumType.PowerState.Off",
        )
        self.runtime_state.snapshot.power_state = "BSH.Common.EnumType.PowerState.Off"
        self.async_write_ha_state()
        await asyncio.sleep(1.5)
        await self.coordinator.async_request_refresh()


class HomeConnectChildLockSwitch(HomeConnectEntity, SwitchEntity):
    """Switch for BSH.Common.Setting.ChildLock."""

    _attr_translation_key = "child_lock"

    def __init__(self, coordinator: HomeConnectCoordinator, ha_id: str) -> None:
        super().__init__(coordinator, ha_id, "child_lock")

    @property
    def is_on(self) -> bool | None:
        return self.runtime_state.snapshot.child_lock

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.client.set_setting(self._ha_id, "BSH.Common.Setting.ChildLock", True)
        self.runtime_state.snapshot.child_lock = True
        self.async_write_ha_state()
        await asyncio.sleep(1.5)
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.client.set_setting(self._ha_id, "BSH.Common.Setting.ChildLock", False)
        self.runtime_state.snapshot.child_lock = False
        self.async_write_ha_state()
        await asyncio.sleep(1.5)
        await self.coordinator.async_request_refresh()
