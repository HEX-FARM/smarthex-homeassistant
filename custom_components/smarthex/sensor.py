"""Sensoren: Klima, Bodenfeuchte je Zone, Pflanzenzustand, Diagnose."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
    EntityCategory,
    UnitOfInformation,
    UnitOfPressure,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.typing import StateType
from homeassistant.util import dt as dt_util

from .const import CALIBRATION, PLANT_STATES, ZONES
from .coordinator import SmartHexConfigEntry, SmartHexCoordinator
from .entity import SmartHexEntity

PARALLEL_UPDATES = 0  # alles kommt aus einem gemeinsamen Abruf

Data = dict[str, Any]


def _climate(d: Data) -> Data | None:
    c = d.get("climate")
    return c if isinstance(c, dict) and c.get("ok") else None


@dataclass(frozen=True, kw_only=True)
class HubSensorDescription(SensorEntityDescription):
    """Sensor des Hubs (eine Instanz pro Hub)."""

    value_fn: Callable[[Data], StateType]
    available_fn: Callable[[Data], bool] = lambda d: True
    exists_fn: Callable[[Data], bool] = lambda d: True


HUB_SENSORS: tuple[HubSensorDescription, ...] = (
    HubSensorDescription(
        key="temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda d: _climate(d)["t"],
        available_fn=lambda d: _climate(d) is not None,
    ),
    HubSensorDescription(
        key="humidity",
        device_class=SensorDeviceClass.HUMIDITY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda d: _climate(d)["rh"],
        available_fn=lambda d: _climate(d) is not None,
    ),
    HubSensorDescription(
        key="vpd",
        translation_key="vpd",
        device_class=SensorDeviceClass.PRESSURE,
        native_unit_of_measurement=UnitOfPressure.KPA,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda d: _climate(d)["vpd"],
        available_fn=lambda d: _climate(d) is not None,
    ),
    HubSensorDescription(
        key="plant_state",
        translation_key="plant_state",
        device_class=SensorDeviceClass.ENUM,
        options=PLANT_STATES,
        value_fn=lambda d: d.get("state") if d.get("state") in PLANT_STATES else None,
    ),
    HubSensorDescription(
        key="rssi",
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.get("rssi"),
    ),
    HubSensorDescription(
        key="reset_reason",
        translation_key="reset_reason",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: (d.get("wifi") or {}).get("rst"),
    ),
    HubSensorDescription(
        key="last_crash",
        translation_key="last_crash",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: ((d.get("crash") or {}).get("panic") or "–")[:255],
        exists_fn=lambda d: "crash" in d,
    ),
    HubSensorDescription(
        key="heap_free",
        translation_key="heap_free",
        device_class=SensorDeviceClass.DATA_SIZE,
        native_unit_of_measurement=UnitOfInformation.BYTES,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d["heap"]["free"],
        exists_fn=lambda d: isinstance(d.get("heap"), dict),
    ),
    HubSensorDescription(
        key="heap_min",
        translation_key="heap_min",
        device_class=SensorDeviceClass.DATA_SIZE,
        native_unit_of_measurement=UnitOfInformation.BYTES,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d["heap"]["min"],
        exists_fn=lambda d: isinstance(d.get("heap"), dict),
    ),
)

ZONE_NAMES = ("top", "middle", "bottom")  # Z1 oben … Z3 unten


@dataclass(frozen=True, kw_only=True)
class ProbeSensorDescription(SensorEntityDescription):
    """Sensor einer Bodensonde (pro Port, ggf. pro Zone)."""

    value_fn: Callable[[Data], StateType]


def _zone(i: int, field: str) -> Callable[[Data], StateType]:
    def get(p: Data) -> StateType:
        z = p.get("z") or []
        return z[i].get(field) if i < len(z) else None

    return get


PROBE_SENSORS: tuple[ProbeSensorDescription, ...] = (
    *(
        ProbeSensorDescription(
            key=f"z{i + 1}_moisture",
            translation_key=f"soil_{ZONE_NAMES[i]}",
            device_class=SensorDeviceClass.MOISTURE,
            native_unit_of_measurement=PERCENTAGE,
            state_class=SensorStateClass.MEASUREMENT,
            suggested_display_precision=0,
            value_fn=_zone(i, "pct"),
        )
        for i in range(ZONES)
    ),
    *(
        ProbeSensorDescription(
            key=f"z{i + 1}_capacitance",
            translation_key=f"capacitance_{ZONE_NAMES[i]}",
            native_unit_of_measurement="pF",
            state_class=SensorStateClass.MEASUREMENT,
            suggested_display_precision=1,
            entity_category=EntityCategory.DIAGNOSTIC,
            entity_registry_enabled_default=False,
            value_fn=_zone(i, "c"),
        )
        for i in range(ZONES)
    ),
    ProbeSensorDescription(
        key="calibration",
        translation_key="calibration",
        device_class=SensorDeviceClass.ENUM,
        options=list(CALIBRATION.values()),
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda p: CALIBRATION.get(p.get("cal")),
    ),
    ProbeSensorDescription(
        key="wet_duration",
        translation_key="wet_duration",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda p: p.get("wetH"),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SmartHexConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Sensoren anlegen – neue Sonden/Felder kommen beim nächsten Abruf dazu."""
    coordinator = entry.runtime_data
    known: set[str] = set()

    @callback
    def _add_new() -> None:
        data = coordinator.data or {}
        new: list[SensorEntity] = []
        for desc in HUB_SENSORS:
            if desc.key not in known and desc.exists_fn(data):
                known.add(desc.key)
                new.append(HubSensor(coordinator, desc))
        if "last_boot" not in known and "uptime" in data:
            known.add("last_boot")
            new.append(LastBootSensor(coordinator))
        for probe in data.get("soil") or []:
            port = probe.get("port")
            if port and f"probe_{port}" not in known:
                known.add(f"probe_{port}")
                new.extend(ProbeSensor(coordinator, port, desc) for desc in PROBE_SENSORS)
        if new:
            async_add_entities(new)

    _add_new()
    entry.async_on_unload(coordinator.async_add_listener(_add_new))


class HubSensor(SmartHexEntity, SensorEntity):
    """Wert aus dem Hub-Status."""

    entity_description: HubSensorDescription

    def __init__(self, coordinator: SmartHexCoordinator, description: HubSensorDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def available(self) -> bool:
        return super().available and self.entity_description.available_fn(self.coordinator.data)

    @property
    def native_value(self) -> StateType:
        return self.entity_description.value_fn(self.coordinator.data)


class ProbeSensor(SmartHexEntity, SensorEntity):
    """Wert einer Bodensonde an einem Port (J2–J5)."""

    entity_description: ProbeSensorDescription

    def __init__(self, coordinator: SmartHexCoordinator, port: str, description: ProbeSensorDescription) -> None:
        super().__init__(coordinator, f"{port}_{description.key}")
        self.entity_description = description
        self._port = port
        self._attr_translation_placeholders = {"port": port}

    def _probe(self) -> Data | None:
        for p in self.coordinator.data.get("soil") or []:
            if p.get("port") == self._port:
                return p if p.get("ok") else None
        return None

    @property
    def available(self) -> bool:
        return super().available and self._probe() is not None

    @property
    def native_value(self) -> StateType:
        p = self._probe()
        return self.entity_description.value_fn(p) if p else None


class LastBootSensor(SmartHexEntity, SensorEntity):
    """Letzter Neustart als Zeitpunkt (aus der Laufzeit, stabil gehalten)."""

    _attr_translation_key = "last_boot"
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: SmartHexCoordinator) -> None:
        super().__init__(coordinator, "last_boot")
        self._boot: datetime | None = None

    @property
    def native_value(self) -> datetime | None:
        uptime = self.coordinator.data.get("uptime")
        if uptime is None:
            return self._boot
        boot = (dt_util.utcnow() - timedelta(seconds=uptime)).replace(microsecond=0)
        # Abfrage-Laufzeit schwankt um Sekunden – nur echte Neustarts übernehmen
        if self._boot is None or abs((boot - self._boot).total_seconds()) > 90:
            self._boot = boot
        return self._boot
