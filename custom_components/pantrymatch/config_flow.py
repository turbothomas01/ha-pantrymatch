"""Configure one pair of providers."""

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from yarl import URL

from .providers import INVENTORY, PROVIDER_ERRORS, RECIPES, label_choices, load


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

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return PantryMatchOptions()


class PantryMatchOptions(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        entry = self.config_entry
        current = {**entry.data, **entry.options}
        errors = {}
        if user_input is not None:
            updated = dict(entry.data)
            for provider in ("inventory", "recipes"):
                field = provider + "_url"
                key = provider + "_key"
                address = user_input[field].strip().rstrip("/")
                try:
                    url = URL(address)
                    if (
                        url.scheme not in ("http", "https")
                        or not url.host
                        or url.user is not None
                        or url.query_string
                        or url.fragment
                    ):
                        raise ValueError
                    _ = url.port
                except ValueError:
                    errors[field] = "invalid_url"
                    continue
                token = user_input.get(key, "").strip()
                if address != current[field].rstrip("/") and not token:
                    errors[key] = "new_key"
                updated[field] = address
                if token:
                    updated[key] = token
            if not errors and updated != entry.data:
                try:
                    await load(async_get_clientsession(self.hass), updated)
                except PROVIDER_ERRORS:
                    errors["base"] = "cannot_connect"
                else:
                    self.hass.config_entries.async_update_entry(entry, data=updated)
            if not errors:
                return self.async_create_entry(
                    title="",
                    data={
                        "result_count": int(user_input["result_count"]),
                        "default_list": user_input.get("default_list") or "",
                        "priority": user_input["priority"],
                        "days": int(user_input["days"]),
                        "hide_drinks": user_input.get("hide_drinks", True),
                        "include_labels": user_input.get("include_labels", []),
                        "exclude_labels": user_input.get("exclude_labels", []),
                    },
                )
        values = user_input if user_input is not None else current
        fields = {
            vol.Optional(
                "default_list",
                description={"suggested_value": values["default_list"]}
                if values.get("default_list")
                else {},
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(filter={"domain": "todo"})
            ),
            vol.Required("priority", default=values.get("priority", False)): bool,
            vol.Required(
                "result_count", default=str(values.get("result_count", 3))
            ): vol.In([str(i) for i in range(1, 11)]),
            vol.Required("days", default=values.get("days", 3)): vol.All(
                vol.Coerce(int), vol.Range(min=1, max=30)
            ),
        }
        if current.get("recipes") == "mealie":
            fields[
                vol.Required("hide_drinks", default=values.get("hide_drinks", True))
            ] = bool
            try:
                choices = await label_choices(
                    async_get_clientsession(self.hass), current
                )
            except PROVIDER_ERRORS:
                choices = {}
            for key in ("include_labels", "exclude_labels"):
                for value in values.get(key, []):
                    choices.setdefault(value, value)
            if choices:
                options = [{"value": k, "label": v} for k, v in sorted(choices.items())]
                for key in ("include_labels", "exclude_labels"):
                    fields[vol.Optional(key, default=values.get(key, []))] = (
                        selector.SelectSelector(
                            selector.SelectSelectorConfig(
                                options=options,
                                multiple=True,
                                mode=selector.SelectSelectorMode.DROPDOWN,
                            )
                        )
                    )
        for provider in ("inventory", "recipes"):
            field = provider + "_url"
            fields[vol.Required(field, default=values[field])] = str
            fields[vol.Optional(provider + "_key")] = selector.TextSelector(
                selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
            )
        return self.async_show_form(
            step_id="init", data_schema=vol.Schema(fields), errors=errors
        )
