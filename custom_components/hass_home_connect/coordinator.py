"""DataUpdateCoordinator for Home Connect appliances."""

from __future__ import annotations

import logging
import re
from dataclasses import asdict, dataclass
from datetime import timedelta

import httpx
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.httpx_client import get_async_client
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from py_home_connect import (
    AsyncHomeConnectClient,
    HobSession,
    HobSessionTracker,
    HobStatusSnapshot,
    HomeAppliance,
    HomeConnectAPIError,
    HomeConnectAuthError,
    parse_hob_status,
)

from .const import (
    CONF_ACCESS_TOKEN,
    CONF_EXPIRES_AT,
    CONF_HC_ID,
    CONF_REFRESH_TOKEN,
    CONF_REGION,
    DEFAULT_ACTIVE_INTERVAL,
    DEFAULT_REGION,
    DEFAULT_STANDBY_INTERVAL,
    DOMAIN,
    EVENT_SESSION_COMPLETED,
)

_LOGGER = logging.getLogger(__name__)

_PRODUCT_SHOT_RE = re.compile(
    r"https://media3\.bsh-group\.com/Product_Shots/[^\"'\s>\\]+_STP_def\.(?:webp|jpg|png)"
)


@dataclass(slots=True)
class ApplianceRuntimeState:
    """Combined appliance metadata, normalized hob snapshot, and session tracker."""

    appliance: HomeAppliance
    snapshot: HobStatusSnapshot
    is_active: bool
    elapsed_seconds: float
    last_completed_session: HobSession | None
    image_url: str | None = None


class HomeConnectCoordinator(DataUpdateCoordinator[dict[str, ApplianceRuntimeState]]):
    """Coordinator managing Home Connect appliances and adaptive 15s/5s polling."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{entry.entry_id}",
            update_interval=timedelta(seconds=DEFAULT_STANDBY_INTERVAL),
        )
        self.entry = entry
        self.client = AsyncHomeConnectClient(
            region=entry.data.get(CONF_REGION, DEFAULT_REGION),
            http_client=get_async_client(hass),
        )
        self.client.restore_session(
            {
                "access_token": entry.data.get(CONF_ACCESS_TOKEN, ""),
                "refresh_token": entry.data.get(CONF_REFRESH_TOKEN, ""),
                "expires_at": entry.data.get(CONF_EXPIRES_AT, 0.0),
                "region": entry.data.get(CONF_REGION, DEFAULT_REGION),
                "hc_id": entry.data.get(CONF_HC_ID, ""),
            }
        )
        self._trackers: dict[str, HobSessionTracker] = {}
        self._image_urls: dict[str, str | None] = {}

    async def _async_resolve_image_url(self, app: HomeAppliance) -> str | None:
        if app.ha_id in self._image_urls:
            return self._image_urls[app.ha_id]

        resolved: str | None = None
        brand = (app.brand or "").strip().lower()
        vib = (app.vib or "").strip()
        if vib and brand == "bosch":
            try:
                http = get_async_client(self.hass)
                resp = await http.get(
                    f"https://www.bosch-home.es/es/product/{vib}",
                    follow_redirects=True,
                    timeout=10.0,
                    headers={"User-Agent": "Mozilla/5.0"},
                )
                if resp.status_code == 200:
                    hits = _PRODUCT_SHOT_RE.findall(resp.text)
                    preferred = [u for u in hits if "/500x/" in u or "/600x337/" in u or "/400x/" in u]
                    resolved = preferred[0] if preferred else (hits[0] if hits else None)
            except Exception:  # noqa: BLE001
                _LOGGER.debug("Could not resolve product image for %s (%s)", app.ha_id, vib)

        self._image_urls[app.ha_id] = resolved
        return resolved

    def _persist_session_if_changed(self) -> None:
        sess = self.client.export_session()
        if (
            sess["access_token"] != self.entry.data.get(CONF_ACCESS_TOKEN)
            or sess["refresh_token"] != self.entry.data.get(CONF_REFRESH_TOKEN)
        ):
            self.hass.config_entries.async_update_entry(
                self.entry,
                data={
                    **self.entry.data,
                    CONF_REGION: sess["region"],
                    CONF_ACCESS_TOKEN: sess["access_token"],
                    CONF_REFRESH_TOKEN: sess["refresh_token"],
                    CONF_EXPIRES_AT: sess["expires_at"],
                    CONF_HC_ID: sess["hc_id"],
                },
            )

    async def _async_update_data(self) -> dict[str, ApplianceRuntimeState]:
        try:
            appliances = await self.client.get_appliances()
        except HomeConnectAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except (HomeConnectAPIError, httpx.HTTPError) as err:
            raise UpdateFailed(f"Error communicating with Home Connect: {err}") from err

        states: dict[str, ApplianceRuntimeState] = {}
        any_active = False

        for app in appliances:
            snapshot = HobStatusSnapshot()
            active = False
            elapsed = 0.0
            last_done: HobSession | None = None

            if app.connected:
                tracker = self._trackers.setdefault(
                    app.ha_id,
                    HobSessionTracker(
                        app.ha_id,
                        device_name=app.name,
                        standby_interval=float(DEFAULT_STANDBY_INTERVAL),
                        active_interval=float(DEFAULT_ACTIVE_INTERVAL),
                    ),
                )
                try:
                    raw_status = await self.client.get_status(app.ha_id)
                    raw_settings = await self.client.get_settings(app.ha_id)
                    snapshot = parse_hob_status(raw_status, raw_settings)
                    active, _, completed = tracker.update(snapshot)
                    if completed is not None:
                        self._fire_session_completed(completed)
                    elapsed = tracker.current_elapsed_seconds
                    last_done = tracker.last_completed_session
                    any_active = any_active or active
                except HomeConnectAuthError as err:
                    raise ConfigEntryAuthFailed(str(err)) from err
                except (HomeConnectAPIError, httpx.HTTPError) as err:
                    _LOGGER.debug("Status fetch failed for %s: %s", app.ha_id, err)

            image_url = await self._async_resolve_image_url(app)
            states[app.ha_id] = ApplianceRuntimeState(
                appliance=app,
                snapshot=snapshot,
                is_active=active,
                elapsed_seconds=elapsed,
                last_completed_session=last_done,
                image_url=image_url,
            )

        self._persist_session_if_changed()
        target_seconds = DEFAULT_ACTIVE_INTERVAL if any_active else DEFAULT_STANDBY_INTERVAL
        self.update_interval = timedelta(seconds=target_seconds)
        return states

    def _fire_session_completed(self, session: HobSession) -> None:
        payload = {k: v for k, v in asdict(session).items() if not k.startswith("_")}
        self.hass.bus.async_fire(EVENT_SESSION_COMPLETED, payload)
