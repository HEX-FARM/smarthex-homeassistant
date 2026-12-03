"""Einrichtung: automatisch per Zeroconf oder von Hand mit IP/Hostname."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo

from .api import SmartHexError, async_get_status
from .const import DOMAIN


def _title(hub_id: str) -> str:
    return f"SmartHex {hub_id}"


class SmartHexConfigFlow(ConfigFlow, domain=DOMAIN):
    """Hub hinzufügen."""

    VERSION = 1

    def __init__(self) -> None:
        self._host: str | None = None
        self._hub_id: str | None = None

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Von Hand: IP-Adresse oder Hostname eingeben."""
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip().removeprefix("http://").rstrip("/")
            try:
                status = await async_get_status(async_get_clientsession(self.hass), host)
            except SmartHexError:
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id(status["id"])
                self._abort_if_unique_id_configured(updates={CONF_HOST: host})
                return self.async_create_entry(title=_title(status["id"]), data={CONF_HOST: host})
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_HOST, default=(user_input or {}).get(CONF_HOST, "")): str}),
            errors=errors,
        )

    async def async_step_zeroconf(self, discovery_info: ZeroconfServiceInfo) -> ConfigFlowResult:
        """Automatisch gefunden (`_smarthex._tcp`)."""
        hub_id = discovery_info.properties.get("id")
        if not hub_id:
            return self.async_abort(reason="not_smarthex")
        host = str(discovery_info.ip_address)
        await self.async_set_unique_id(hub_id)
        # Bekannter Hub mit neuer IP → nur die Adresse nachziehen
        self._abort_if_unique_id_configured(updates={CONF_HOST: host})
        self._host, self._hub_id = host, hub_id
        self.context["title_placeholders"] = {"name": _title(hub_id)}
        return await self.async_step_zeroconf_confirm()

    async def async_step_zeroconf_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Gefundenen Hub mit einem Klick übernehmen."""
        assert self._host and self._hub_id
        if user_input is not None:
            try:
                await async_get_status(async_get_clientsession(self.hass), self._host)
            except SmartHexError:
                return self.async_abort(reason="cannot_connect")
            return self.async_create_entry(title=_title(self._hub_id), data={CONF_HOST: self._host})
        self._set_confirm_only()
        return self.async_show_form(
            step_id="zeroconf_confirm",
            description_placeholders={"name": _title(self._hub_id), "host": self._host},
        )
