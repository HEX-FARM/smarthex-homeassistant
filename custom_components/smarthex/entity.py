"""Gemeinsame Basis: alle Entitäten hängen am Gerät „SmartHex <ID>“."""

from __future__ import annotations

from homeassistant.helpers.device_registry import CONNECTION_NETWORK_MAC, DeviceInfo, format_mac
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MANUFACTURER, MODELS
from .coordinator import SmartHexCoordinator


def device_info(coordinator: SmartHexCoordinator) -> DeviceInfo:
    """Geräteeintrag des Hubs aus dem Status-JSON."""
    d = coordinator.data
    return DeviceInfo(
        identifiers={(DOMAIN, d["id"])},
        connections={(CONNECTION_NETWORK_MAC, format_mac(d["mac"]))} if d.get("mac") else set(),
        name=f"SmartHex {d['id']}",
        manufacturer=MANUFACTURER,
        model=MODELS.get(d.get("model", ""), d.get("model")),
        sw_version=sw_version(d),
        configuration_url=f"http://{coordinator.host}/",
    )


def sw_version(d: dict) -> str | None:
    fw = d.get("fw")
    return f"{fw} (Build {d['build']})" if fw and d.get("build") else fw


class SmartHexEntity(CoordinatorEntity[SmartHexCoordinator]):
    """Basis-Entität."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: SmartHexCoordinator, key: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.data['id']}_{key}"
        self._attr_device_info = device_info(coordinator)
