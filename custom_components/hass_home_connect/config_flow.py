"""Config flow for hass_home_connect."""

from __future__ import annotations

from typing import Any

import httpx
import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.httpx_client import get_async_client
from py_home_connect import (
    REGION_ENDPOINTS,
    AsyncHomeConnectClient,
    HomeConnectAuthError,
    HomeConnectError,
    build_authorize_url,
    build_pkce_pair,
)

from .const import (
    CONF_ACCESS_TOKEN,
    CONF_EXPIRES_AT,
    CONF_HC_ID,
    CONF_REFRESH_TOKEN,
    CONF_REGION,
    DEFAULT_REGION,
    DOMAIN,
)


class HomeConnectConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Home Connect (Custom)."""

    VERSION = 1

    def __init__(self) -> None:
        self._region: str = DEFAULT_REGION
        self._code_verifier: str = ""
        self._auth_url: str = ""

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Choose authentication method: OAuth2 PKCE or existing refresh_token."""
        return self.async_show_menu(
            step_id="user",
            menu_options=["pkce", "token"],
        )

    async def async_step_pkce(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Step 1/2 of PKCE: pick region and generate authorization URL."""
        if user_input is not None:
            self._region = user_input[CONF_REGION]
            self._code_verifier, challenge = build_pkce_pair()
            api_base = REGION_ENDPOINTS[self._region][0]
            self._auth_url = build_authorize_url(api_base=api_base, code_challenge=challenge)
            return await self.async_step_pkce_code()

        return self.async_show_form(
            step_id="pkce",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_REGION, default=DEFAULT_REGION): vol.In(["EU", "NA"]),
                }
            ),
        )

    async def async_step_pkce_code(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Step 2/2 of PKCE: paste the hcauth:// redirect URL or authorization code."""
        errors: dict[str, str] = {}
        if user_input is not None:
            code_or_url = user_input["code_or_url"].strip()
            client = AsyncHomeConnectClient(region=self._region, http_client=get_async_client(self.hass))
            try:
                await client.exchange_code(code_or_url, self._code_verifier)
                await client.get_appliances()
                sess = client.export_session()
            except HomeConnectAuthError:
                errors["base"] = "invalid_auth"
            except (HomeConnectError, ValueError, httpx.HTTPError):
                errors["base"] = "cannot_connect"
            else:
                unique = sess["hc_id"] or f"{self._region}_{sess['refresh_token'][:12]}"
                await self.async_set_unique_id(unique)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=f"Home Connect ({self._region})",
                    data=sess,
                )

        return self.async_show_form(
            step_id="pkce_code",
            data_schema=vol.Schema({vol.Required("code_or_url"): str}),
            description_placeholders={"auth_url": self._auth_url},
            errors=errors,
        )

    async def async_step_token(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Authenticate using an existing refresh_token."""
        errors: dict[str, str] = {}
        if user_input is not None:
            region = user_input[CONF_REGION]
            refresh_token = user_input[CONF_REFRESH_TOKEN].strip()
            client = AsyncHomeConnectClient(region=region, http_client=get_async_client(self.hass))
            client.restore_session({"refresh_token": refresh_token, "region": region})
            try:
                await client.refresh_access_token()
                await client.get_appliances()
                sess = client.export_session()
            except HomeConnectAuthError:
                errors["base"] = "invalid_auth"
            except (HomeConnectError, httpx.HTTPError):
                errors["base"] = "cannot_connect"
            else:
                unique = sess["hc_id"] or f"{region}_{refresh_token[:12]}"
                await self.async_set_unique_id(unique)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=f"Home Connect ({region})",
                    data={
                        CONF_REGION: sess["region"],
                        CONF_ACCESS_TOKEN: sess["access_token"],
                        CONF_REFRESH_TOKEN: sess["refresh_token"],
                        CONF_EXPIRES_AT: sess["expires_at"],
                        CONF_HC_ID: sess["hc_id"],
                    },
                )

        return self.async_show_form(
            step_id="token",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_REGION, default=DEFAULT_REGION): vol.In(["EU", "NA"]),
                    vol.Required(CONF_REFRESH_TOKEN): str,
                }
            ),
            errors=errors,
        )
