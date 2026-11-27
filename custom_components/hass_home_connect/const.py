"""Constants for the hass_home_connect integration."""

from __future__ import annotations

from homeassistant.const import Platform

DOMAIN = "hass_home_connect"
PLATFORMS: list[Platform] = [
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.SWITCH,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.BUTTON,
    Platform.IMAGE,
]

CONF_REGION = "region"
CONF_ACCESS_TOKEN = "access_token"
CONF_REFRESH_TOKEN = "refresh_token"
CONF_EXPIRES_AT = "expires_at"
CONF_HC_ID = "hc_id"

DEFAULT_REGION = "EU"
DEFAULT_STANDBY_INTERVAL = 15
DEFAULT_ACTIVE_INTERVAL = 5

EVENT_SESSION_COMPLETED = "hass_home_connect_session_completed"
EVENT_APPLIANCE_EVENT = "hass_home_connect_event"

SERVICE_SET_SETTING = "set_setting"
SERVICE_STOP_PROGRAM = "stop_program"
SERVICE_START_PROGRAM = "start_program"
