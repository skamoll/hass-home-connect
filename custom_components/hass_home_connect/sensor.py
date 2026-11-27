"""Sensor platform for hass_home_connect."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    EntityCategory,
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import HomeConnectCoordinator
from .entity import HomeConnectEntity


def _tail(value: str) -> str:
    return value.rsplit(".", 1)[-1].lower() if value else "unknown"


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Home Connect sensors."""
    coordinator: HomeConnectCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[SensorEntity] = []
    for ha_id, state in (coordinator.data or {}).items():
        entities.extend(
            [
                HomeConnectOperationStateSensor(coordinator, ha_id),
                HomeConnectPowerStateSensor(coordinator, ha_id),
                HomeConnectAlarmClockSensor(coordinator, ha_id),
                HomeConnectActiveTimeSensor(coordinator, ha_id),
                HomeConnectLastSessionSensor(coordinator, ha_id),
                HomeConnectWifiRssiSensor(coordinator, ha_id),
            ]
        )
        for zone_id in state.snapshot.zones:
            entities.extend(
                [
                    HomeConnectHobZoneSensor(coordinator, ha_id, zone_id),
                    HomeConnectHobZoneTemperatureSensor(coordinator, ha_id, zone_id),
                    HomeConnectHobZoneRemainingSensor(coordinator, ha_id, zone_id),
                ]
            )
    async_add_entities(entities)


class HomeConnectOperationStateSensor(HomeConnectEntity, SensorEntity):
    """Appliance operation state sensor."""

    _attr_translation_key = "operation_state"

    def __init__(self, coordinator: HomeConnectCoordinator, ha_id: str) -> None:
        super().__init__(coordinator, ha_id, "operation_state")

    @property
    def native_value(self) -> str:
        return _tail(self.runtime_state.snapshot.operation_state)


class HomeConnectPowerStateSensor(HomeConnectEntity, SensorEntity):
    """Appliance power state sensor."""

    _attr_translation_key = "power_state"

    def __init__(self, coordinator: HomeConnectCoordinator, ha_id: str) -> None:
        super().__init__(coordinator, ha_id, "power_state")

    @property
    def native_value(self) -> str:
        return _tail(self.runtime_state.snapshot.power_state)


class HomeConnectAlarmClockSensor(HomeConnectEntity, SensorEntity):
    """Remaining alarm clock / kitchen timer seconds."""

    _attr_translation_key = "alarm_clock"
    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.SECONDS
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: HomeConnectCoordinator, ha_id: str) -> None:
        super().__init__(coordinator, ha_id, "alarm_clock")

    @property
    def native_value(self) -> int | None:
        return self.runtime_state.snapshot.alarm_clock_seconds


class HomeConnectActiveTimeSensor(HomeConnectEntity, SensorEntity):
    """Elapsed active cooking time in current session."""

    _attr_translation_key = "active_cooking_time"
    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.SECONDS
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: HomeConnectCoordinator, ha_id: str) -> None:
        super().__init__(coordinator, ha_id, "active_cooking_time")

    @property
    def native_value(self) -> float:
        return self.runtime_state.elapsed_seconds


class HomeConnectLastSessionSensor(HomeConnectEntity, SensorEntity):
    """Duration of the last completed cooking session."""

    _attr_translation_key = "last_session_duration"
    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.SECONDS

    def __init__(self, coordinator: HomeConnectCoordinator, ha_id: str) -> None:
        super().__init__(coordinator, ha_id, "last_session_duration")

    @property
    def native_value(self) -> float | None:
        sess = self.runtime_state.last_completed_session
        return sess.active_seconds if sess else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        sess = self.runtime_state.last_completed_session
        if sess is None:
            return {}
        return {
            "started_at": sess.started_at,
            "ended_at": sess.ended_at,
            "zones_used": sess.zones_used,
            "peak_power_by_zone": sess.peak_power_by_zone,
        }


class HomeConnectWifiRssiSensor(HomeConnectEntity, SensorEntity):
    """Wi-Fi signal strength diagnostic sensor."""

    _attr_translation_key = "wifi_rssi"
    _attr_device_class = SensorDeviceClass.SIGNAL_STRENGTH
    _attr_native_unit_of_measurement = SIGNAL_STRENGTH_DECIBELS_MILLIWATT
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: HomeConnectCoordinator, ha_id: str) -> None:
        super().__init__(coordinator, ha_id, "wifi_rssi")

    @property
    def native_value(self) -> int | None:
        return self.runtime_state.snapshot.wifi_rssi


class HomeConnectHobZoneSensor(HomeConnectEntity, SensorEntity):
    """Per-zone power level sensor for a Home Connect hob."""

    def __init__(self, coordinator: HomeConnectCoordinator, ha_id: str, zone_id: str) -> None:
        super().__init__(coordinator, ha_id, f"zone_{zone_id}")
        self._zone_id = zone_id
        self._attr_name = f"Zone {zone_id}"

    @property
    def native_value(self) -> int | str | None:
        zone = self.runtime_state.snapshot.zones.get(self._zone_id)
        if zone is None:
            return None
        if zone.power_level is not None:
            return zone.power_level
        return _tail(zone.power_level_raw)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        zone = self.runtime_state.snapshot.zones.get(self._zone_id)
        if zone is None:
            return {}
        return {
            "selector": _tail(zone.selector),
            "state": _tail(zone.state),
            "operation_state": _tail(zone.operation_state),
            "power_level_raw": zone.power_level_raw,
            "current_temp": zone.current_temp,
            "heatup_progress": zone.heatup_progress,
            "duration_seconds": zone.duration_seconds,
            "elapsed_seconds": zone.elapsed_seconds,
            "remaining_seconds": zone.remaining_seconds,
            "frying_sensor_level": _tail(zone.frying_sensor_level) if zone.frying_sensor_level else None,
            "join_zone": zone.join_zone,
        }


class HomeConnectHobZoneTemperatureSensor(HomeConnectEntity, SensorEntity):
    """Per-zone current temperature sensor for a Home Connect hob."""

    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: HomeConnectCoordinator, ha_id: str, zone_id: str) -> None:
        super().__init__(coordinator, ha_id, f"zone_{zone_id}_temperature")
        self._zone_id = zone_id
        self._attr_name = f"Zone {zone_id} temperature"

    @property
    def native_value(self) -> float | None:
        zone = self.runtime_state.snapshot.zones.get(self._zone_id)
        return zone.current_temp if zone is not None else None


class HomeConnectHobZoneRemainingSensor(HomeConnectEntity, SensorEntity):
    """Per-zone remaining timer seconds for a Home Connect hob."""

    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.SECONDS
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: HomeConnectCoordinator, ha_id: str, zone_id: str) -> None:
        super().__init__(coordinator, ha_id, f"zone_{zone_id}_remaining_time")
        self._zone_id = zone_id
        self._attr_name = f"Zone {zone_id} remaining time"

    @property
    def native_value(self) -> int | None:
        zone = self.runtime_state.snapshot.zones.get(self._zone_id)
        return zone.remaining_seconds if zone is not None else None
