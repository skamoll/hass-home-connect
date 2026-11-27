"""Select platform for hass_home_connect."""

from __future__ import annotations

import asyncio

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import HomeConnectCoordinator
from .entity import HomeConnectEntity

POWER_MANAGEMENT_KEY = "Cooking.Hob.Setting.PowerManagement"
POWER_MANAGEMENT_PREFIX = "Cooking.Hob.EnumType.PowerManagement."
POWER_MANAGEMENT_OPTIONS = [
    "off",
    "1000w",
    "1500w",
    "2000w",
    "2500w",
    "3000w",
    "3500w",
    "4000w",
    "4500w",
    "5000w",
    "5500w",
    "6000w",
    "6500w",
    "7000w",
    "7500w",
    "8000w",
    "8500w",
    "9000w",
]
_OPTION_TO_ENUM = {
    opt: f"{POWER_MANAGEMENT_PREFIX}{'Off' if opt == 'off' else opt.upper()}"
    for opt in POWER_MANAGEMENT_OPTIONS
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Home Connect select entities."""
    coordinator: HomeConnectCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities = [
        HomeConnectPowerManagementSelect(coordinator, ha_id)
        for ha_id, state in (coordinator.data or {}).items()
        if POWER_MANAGEMENT_KEY in state.snapshot.raw_settings
    ]
    async_add_entities(entities)


class HomeConnectPowerManagementSelect(HomeConnectEntity, SelectEntity):
    """Select entity for Cooking.Hob.Setting.PowerManagement."""

    _attr_translation_key = "power_management"
    _attr_options = POWER_MANAGEMENT_OPTIONS
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: HomeConnectCoordinator, ha_id: str) -> None:
        super().__init__(coordinator, ha_id, "power_management")

    @property
    def current_option(self) -> str | None:
        raw = self.runtime_state.snapshot.raw_settings.get(POWER_MANAGEMENT_KEY)
        if not raw:
            return None
        tail = str(raw).rsplit(".", 1)[-1].lower()
        return tail if tail in POWER_MANAGEMENT_OPTIONS else None

    async def async_select_option(self, option: str) -> None:
        enum_val = _OPTION_TO_ENUM.get(option)
        if not enum_val:
            raise ValueError(f"Unsupported PowerManagement option: {option!r}")
        await self.coordinator.client.set_setting(self._ha_id, POWER_MANAGEMENT_KEY, enum_val)
        self.runtime_state.snapshot.raw_settings[POWER_MANAGEMENT_KEY] = enum_val
        self.async_write_ha_state()
        await asyncio.sleep(1.5)
        await self.coordinator.async_request_refresh()
