"""Isolated HA API smoke test; no household connection or changes."""

import asyncio
import tempfile
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from homeassistant.core import HomeAssistant

from custom_components import pantrymatch as pm
from custom_components.pantrymatch.config_flow import PantryMatchFlow


async def test():
    with tempfile.TemporaryDirectory() as path:
        hass = HomeAssistant(path)
        hass.http = SimpleNamespace(async_register_static_paths=AsyncMock())
        with patch.object(pm.websocket_api, "async_register_command") as register:
            assert await pm.async_setup(hass, {})
            assert register.call_count == 2
        flow = PantryMatchFlow()
        flow.hass = hass
        with patch.object(flow, "_async_current_entries", return_value=[]):
            form = await flow.async_step_user()
            assert form["step_id"] == "user"
        entry = SimpleNamespace(
            data={
                "inventory_url": "https://a.example",
                "recipes_url": "https://b.example",
                "days": 5,
            },
            options={},
        )
    flow = PantryMatchFlow.async_get_options_flow(entry)
    flow.hass = hass
    with patch.object(type(flow), "config_entry", entry):
        form = await flow.async_step_init()
        values = form["data_schema"]({})
        assert values["days"] == 5
        assert values["result_count"] == "3"
        values = form["data_schema"]({"result_count": "10"})
        entry.options = (await flow.async_step_init(values))["data"]
        assert entry.options["result_count"] == 10
        assert (await flow.async_step_init(values))["data"]["days"] == 5
        assert (
            await flow.async_step_init({**values, "inventory_url": "https://c.example"})
        )["errors"]["inventory_key"] == "new_key"
        assert await pm.async_setup_entry(hass, entry)
        conn = Mock()
        conn.user.is_admin = True
        with (
            patch.object(
                pm, "load", new=AsyncMock(return_value={"meals": []})
            ) as loader,
            patch.object(pm, "async_get_clientsession"),
        ):
            for _ in range(2):
                await pm.suggestions.__wrapped__(
                    hass, conn, {"id": 1, "refresh": False}
                )
            assert loader.await_count == 1 and conn.send_result.call_count == 2
            assert conn.send_result.call_args.args[1]["result_count"] == 10
            conn.user.is_admin = False
            await pm.suggestions.__wrapped__(hass, conn, {"id": 2, "refresh": True})
            conn.send_error.assert_called_once()
        assert await pm.async_unload_entry(hass, entry)
        print(
            "HA panel setup, config form, cached response, access check and unload passed"
        )


asyncio.run(test())