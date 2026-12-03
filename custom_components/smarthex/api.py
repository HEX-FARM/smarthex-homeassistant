"""Minimaler Client für die lokale JSON-API des SmartHex-Hubs."""

from __future__ import annotations

import asyncio
from typing import Any

import aiohttp

from .const import TIMEOUT


class SmartHexError(Exception):
    """Hub nicht erreichbar oder Antwort unbrauchbar."""


async def async_get_status(session: aiohttp.ClientSession, host: str) -> dict[str, Any]:
    """GET /api/status – liefert das Status-JSON des Hubs."""
    try:
        async with asyncio.timeout(TIMEOUT):
            resp = await session.get(f"http://{host}/api/status")
            resp.raise_for_status()
            data = await resp.json(content_type=None)
    except (aiohttp.ClientError, TimeoutError, ValueError) as err:
        raise SmartHexError(f"{host}: {err}") from err
    if not isinstance(data, dict) or data.get("project") != "SmartHex" or not data.get("id"):
        raise SmartHexError(f"{host}: kein SmartHex-Hub")
    return data
