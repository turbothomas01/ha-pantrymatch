"""Configure one pair of providers."""

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from yarl import URL

from .providers import INVENTORY, PROVIDER_ERRORS, RECIPES, load


class PantryMatchFlow(config_entries.ConfigFlow, domain="pantrymatch"):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        fields = {}
        errors = {}
        for kind, registry in [("inventory", INVENTORY), ("recipes", RECIPES)]:
            fields[vol.Required(kind, default=next(iter(registry)))] = vol.In(
                list(registry)
            )
            fields[vol.Required(kind + "_url")] = str
            fields[vol.Required(kind + "_key")] = selector.TextSelector(
                selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
            )
        fields[vol.Optional("aliases")] = selector.TextSelector(
            selector.TextSelectorConfig(multiline=True)
        )
        if user_input is not None:
            data = dict(user_input)
            try:
                for kind in ("inventory", "recipes"):
                    url = URL(data[kind + "_url"].strip())
                    if (
                        url.scheme not in ("http", "https")
                        or not url.host
                        or url.user is not None
                        or url.query_string
                        or url.fragment
                    ):
                        raise ValueError
                    data[kind + "_url"] = str(url).rstrip("/")
                aliases = {}
                for line in data.get("aliases", "").splitlines():
                    if not line.strip():
                        continue
                    a, b = [x.strip().casefold() for x in line.split("=", 1)]
                    if not a or not b:
                        raise ValueError
                    aliases[a] = b
                data["aliases"] = aliases
            except ValueError:
                errors["base"] = "invalid_input"
            else:
                try:
                    await load(async_get_clientsession(self.hass), data)
                except PROVIDER_ERRORS:
                    errors["base"] = "cannot_connect"
                else:
                    return self.async_create_entry(title="PantryMatch", data=data)
        return self.async_show_form(
            step_id="user", data_schema=vol.Schema(fields), errors=errors
        )
