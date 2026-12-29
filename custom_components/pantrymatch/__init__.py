"""PantryMatch sidebar and read-only recipe endpoint."""

import asyncio
from pathlib import Path
from time import monotonic

import voluptuous as vol
from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .providers import PROVIDER_ERRORS, load

DOMAIN = "pantrymatch"


async def async_setup(hass, config):
    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(
                "/pantrymatch-assets", str(Path(__file__).parent / "frontend"), False
            )
        ]
    )
    websocket_api.async_register_command(hass, suggestions)
    return True


async def async_setup_entry(hass, entry):
    hass.data[DOMAIN] = {
        "entry": entry,
        "config": entry.data,
        "lock": asyncio.Lock(),
        "expires": 0,
    }
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=DOMAIN,
        webcomponent_name="pantrymatch-panel",
        sidebar_title="PantryMatch",
        sidebar_icon="mdi:food-variant",
        module_url="/pantrymatch-assets/panel.js?v=0.3.0",
        require_admin=True,
    )
    return True


async def async_unload_entry(hass, entry):
    frontend.async_remove_panel(hass, DOMAIN)
    hass.data.pop(DOMAIN, None)
    return True


@websocket_api.websocket_command(
    {
        vol.Required("type"): "pantrymatch/suggestions",
        vol.Optional("refresh", default=False): bool,
    }
)
@websocket_api.async_response
async def suggestions(hass, connection, msg):
    if not connection.user.is_admin:
        connection.send_error(msg["id"], "unauthorized", "Administrator required")
        return
    state = hass.data.get(DOMAIN)
    if not state:
        connection.send_error(msg["id"], "not_loaded", "Integration unavailable")
        return
    async with state["lock"]:
        config = {**state["entry"].data, **state["entry"].options}
        if config != state["config"]:
            state["config"] = config
            state["expires"] = 0
        if msg["refresh"] or monotonic() >= state["expires"]:
            try:
                state["result"] = await load(
                    async_get_clientsession(hass), state["config"]
                )
            except PROVIDER_ERRORS:
                connection.send_error(
                    msg["id"], "provider_error", "Check provider connections"
                )
                return
            state["expires"] = monotonic() + 300
        connection.send_result(
            msg["id"],
            {**state["result"], "default_list": config.get("default_list", "")},
        )
