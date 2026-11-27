# hass-home-connect

Home Assistant custom integration for Home Connect appliances powered by [`py-home-connect`](https://github.com/skamoll/py-home-connect).

## Features

- UI configuration flow with two options:
  - OAuth2 PKCE login flow (opens Home Connect / SingleKey ID authorization URL and exchanges the redirect code).
  - Direct `refresh_token` entry (obtained via `home-connect-cli login`).
- Automatic `access_token` and `refresh_token` rotation persisted in the Home Assistant config entry.
- Adaptive polling: 15s in standby, automatically switching to 5s while cooking.
- Per-zone hob sensors (`100`–`400`: power level, selector, temperature, heatup progress, timers), switches (`power`, `child_lock`), signal volume number, and `stop_program` button.
- Tracks cooking sessions (`active_cooking_time`, `last_session_duration`, and `hass_home_connect_session_completed` event).
- Multi-language support (`en`, `es`).

## Installation (HACS)

1. Add `https://github.com/skamoll/hass-home-connect` as a custom repository in HACS (category: Integration).
2. Install **Home Connect (Custom)** and restart Home Assistant.
3. Add the integration via **Settings -> Devices & Services -> Add Integration -> Home Connect (Custom)**.
