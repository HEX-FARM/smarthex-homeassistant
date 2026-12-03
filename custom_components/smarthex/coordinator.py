"""Datenabruf: ein Status-Abruf pro Intervall für alle Entitäten des Hubs."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import SmartHexError, async_get_status
from .const import DOMAIN, LOGGER, SCAN_INTERVAL

type SmartHexConfigEntry = ConfigEntry[SmartHexCoordinator]


class SmartHexCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Fragt /api/status des Hubs ab."""

    config_entry: SmartHexConfigEntry

    def __init__(self, hass: HomeAssistant, entry: SmartHexConfigEntry) -> None:
        super().__init__(hass, LOGGER, config_entry=entry, name=DOMAIN, update_interval=SCAN_INTERVAL)
        self.host: str = entry.data[CONF_HOST]
        self._session = async_get_clientsession(hass)

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            return await async_get_status(self._session, self.host)
        except SmartHexError as err:
            raise UpdateFailed(f"SmartHex-Hub nicht erreichbar ({err})") from err
