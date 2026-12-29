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
    websocket_api.async_register_command(hass, settings)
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
        module_url="/pantrymatch-assets/panel.js?v=0.2.0",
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
        connection.send_result(msg["id"], state["result"])


@websocket_api.websocket_command(
    {
        vol.Required("type"): "pantrymatch/settings",
        vol.Optional("save"): vol.Schema(
            {
                vol.Required("inventory_url"): str,
                vol.Required("recipes_url"): str,
                vol.Optional("inventory_key"): str,
                vol.Optional("recipes_key"): str,
                vol.Required("priority"): bool,
                vol.Required("days"): vol.All(int, vol.Range(min=1, max=30)),
                vol.Required("default_list"): str,
            }
        ),
    }
)
@websocket_api.async_response
async def settings(hass, connection, msg):
    from yarl import URL

    def error(reason):
        connection.send_error(msg["id"], "invalid_settings", reason)

    if not connection.user.is_admin:
        connection.send_error(msg["id"], "unauthorized", "Administrator required")
        return
    state = hass.data.get(DOMAIN)
    if not state:
        return error("PantryMatch unavailable")
    if "save" in msg:
        async with state["lock"]:
            data = dict(state["config"])
            values = msg["save"]
            target = values["default_list"]
            if target:
                entity = hass.states.get(target) if target.startswith("todo.") else None
                if not entity or not (
                    entity.attributes.get("supported_features", 0) & 1
                ):
                    return error("Choose a writable to-do list.")
            for source in ("inventory", "recipes"):
                field = source + "_url"
                key = source + "_key"
                url = values[field].strip().rstrip("/")
                try:
                    parsed = URL(url)
                    if (
                        parsed.scheme not in ("http", "https")
                        or not parsed.host
                        or parsed.user is not None
                        or parsed.query
                        or parsed.fragment
                    ):
                        raise ValueError
                except ValueError:
                    return error("Check the service URL.")
                secret = values.get(key, "").strip()
                if url != data[field].rstrip("/") and not secret:
                    return error("Enter a new credential for each changed URL.")
                data[field] = url
                if secret:
                    data[key] = secret
            for field in ("priority", "days", "default_list"):
                data[field] = values[field]
            if any(
                data.get(k) != state["config"].get(k)
                for k in (
                    "inventory_url",
                    "recipes_url",
                    "inventory_key",
                    "recipes_key",
                )
            ):
                try:
                    await load(async_get_clientsession(hass), data)
                except PROVIDER_ERRORS:
                    return error("Connection failed. Check addresses and credentials.")
            hass.config_entries.async_update_entry(state["entry"], data=data)
            state["config"] = data
            state["expires"] = 0
    data = state["config"]
    connection.send_result(
        msg["id"],
        {
            k: data.get(k, v)
            for k, v in {
                "inventory_url": "",
                "recipes_url": "",
                "priority": False,
                "days": 3,
                "default_list": "",
            }.items()
        },
    )
