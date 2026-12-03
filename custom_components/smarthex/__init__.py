"""SmartHex – Pflanzen-Hub (Klima + Bodenfeuchte) für Home Assistant.

Lokal, ohne Cloud: der Hub wird per Zeroconf (`_smarthex._tcp`) gefunden und
über seine JSON-API (`/api/status`) abgefragt.
"""

from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr

from .const import DOMAIN
from .coordinator import SmartHexConfigEntry, SmartHexCoordinator
from .entity import sw_version

PLATFORMS = [Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: SmartHexConfigEntry) -> bool:
    """Hub einrichten."""
    coordinator = SmartHexCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    @callback
    def _track_firmware() -> None:
        """Nach einem (Online-)Update die Firmware-Version am Gerät nachziehen."""
        data = coordinator.data or {}
        registry = dr.async_get(hass)
        device = registry.async_get_device(identifiers={(DOMAIN, data.get("id", ""))})
        version = sw_version(data)
        if device and version and device.sw_version != version:
            registry.async_update_device(device.id, sw_version=version)

    entry.async_on_unload(coordinator.async_add_listener(_track_firmware))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: SmartHexConfigEntry) -> bool:
    """Hub entfernen."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
