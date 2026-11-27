"""The hass_home_connect integration."""

from __future__ import annotations

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv

from .const import (
    DOMAIN,
    PLATFORMS,
    SERVICE_SET_SETTING,
    SERVICE_START_PROGRAM,
    SERVICE_STOP_PROGRAM,
)
from .coordinator import ApplianceRuntimeState, HomeConnectCoordinator


def _resolve_target(hass: HomeAssistant, ha_id: str | None) -> tuple[HomeConnectCoordinator, ApplianceRuntimeState]:
    entries: dict[str, HomeConnectCoordinator] = hass.data.get(DOMAIN, {})
    for coordinator in entries.values():
        data = coordinator.data or {}
        if ha_id and ha_id in data:
            return coordinator, data[ha_id]
        if not ha_id and len(data) == 1:
            return coordinator, next(iter(data.values()))
    raise HomeAssistantError(f"Home Connect appliance not found for ha_id={ha_id!r}")


async def _async_register_services(hass: HomeAssistant) -> None:
    if hass.services.has_service(DOMAIN, SERVICE_STOP_PROGRAM):
        return

    async def handle_set_setting(call: ServiceCall) -> None:
        coordinator, state = _resolve_target(hass, call.data.get("ha_id"))
        await coordinator.client.set_setting(state.appliance.ha_id, call.data["key"], call.data["value"])
        await coordinator.async_request_refresh()

    async def handle_stop_program(call: ServiceCall) -> None:
        coordinator, state = _resolve_target(hass, call.data.get("ha_id"))
        await coordinator.client.stop_program(state.appliance.ha_id)
        await coordinator.async_request_refresh()

    async def handle_start_program(call: ServiceCall) -> None:
        coordinator, state = _resolve_target(hass, call.data.get("ha_id"))
        await coordinator.client.start_program(
            state.appliance.ha_id,
            call.data["program_key"],
            call.data.get("options"),
        )
        await coordinator.async_request_refresh()

    hass.services.async_register(
        DOMAIN,
        SERVICE_SET_SETTING,
        handle_set_setting,
        schema=vol.Schema(
            {
                vol.Optional("ha_id"): cv.string,
                vol.Required("key"): cv.string,
                vol.Required("value"): vol.Any(str, int, float, bool),
            }
        ),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_STOP_PROGRAM,
        handle_stop_program,
        schema=vol.Schema({vol.Optional("ha_id"): cv.string}),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_START_PROGRAM,
        handle_start_program,
        schema=vol.Schema(
            {
                vol.Optional("ha_id"): cv.string,
                vol.Required("program_key"): cv.string,
                vol.Optional("options"): list,
            }
        ),
    )


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Home Connect (Custom) from a config entry."""
    coordinator = HomeConnectCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await _async_register_services(hass)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    coordinator.async_start_sse()
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        coordinator: HomeConnectCoordinator | None = hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
        if coordinator is not None:
            await coordinator.async_stop_sse()
            await coordinator.client.aclose()
    return unload_ok
