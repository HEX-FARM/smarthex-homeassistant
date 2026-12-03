"""Diagnose-Download (Einstellungen → Geräte → SmartHex → Diagnose herunterladen)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant

from .coordinator import SmartHexConfigEntry

TO_REDACT = {CONF_HOST, "ip", "mac", "host"}


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: SmartHexConfigEntry) -> dict[str, Any]:
    """Status des Hubs ohne Netzwerkdaten."""
    return {
        "entry": async_redact_data(dict(entry.data), TO_REDACT),
        "status": async_redact_data(entry.runtime_data.data, TO_REDACT),
    }
