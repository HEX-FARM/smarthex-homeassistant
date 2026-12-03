"""Sensoren aus dem echten Status-JSON."""

from datetime import timedelta

from homeassistant.const import CONF_HOST, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.smarthex.const import DOMAIN

from .conftest import HOST, URL


async def _setup(hass, aioclient_mock, status):
    aioclient_mock.get(URL, json=status)
    entry = MockConfigEntry(domain=DOMAIN, unique_id=status["id"], data={CONF_HOST: HOST}, title="SmartHex A1B2C3")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _eid(hass, key):
    return er.async_get(hass).async_get_entity_id("sensor", DOMAIN, f"A1B2C3_{key}")


async def _refresh(hass, aioclient_mock, status):
    aioclient_mock.clear_requests()
    if status is None:
        aioclient_mock.get(URL, exc=TimeoutError)
    else:
        aioclient_mock.get(URL, json=status)
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=31))
    await hass.async_block_till_done()


async def test_sensors(hass: HomeAssistant, aioclient_mock, status) -> None:
    await _setup(hass, aioclient_mock, status)
    s = lambda key: hass.states.get(_eid(hass, key))  # noqa: E731
    assert float(s("temperature").state) == status["climate"]["t"]
    assert float(s("humidity").state) == status["climate"]["rh"]
    assert float(s("vpd").state) == status["climate"]["vpd"]
    assert s("vpd").attributes["unit_of_measurement"] == "kPa"
    assert s("plant_state").state == status["state"]
    z = status["soil"][0]["z"]
    for i in range(3):
        st = s(f"J4_z{i + 1}_moisture")
        assert float(st.state) == z[i]["pct"]
        assert st.attributes["device_class"] == "moisture"
    assert s("J4_calibration").state == "wet"
    assert float(s("J4_wet_duration").state) == status["soil"][0]["wetH"]
    assert int(s("rssi").state) == status["rssi"]
    assert s("last_crash").state == "–"
    # Kapazität und Heap sind standardmäßig aus
    reg = er.async_get(hass)
    assert reg.async_get(_eid(hass, "J4_z1_capacitance")).disabled_by is er.RegistryEntryDisabler.INTEGRATION
    assert reg.async_get(_eid(hass, "heap_free")).disabled_by is er.RegistryEntryDisabler.INTEGRATION
    # Namen kommen aus den Übersetzungen (Platzhalter = Port)
    assert s("J4_z1_moisture").name == "SmartHex A1B2C3 Soil J4 top"
    assert s("J4_z3_moisture").name == "SmartHex A1B2C3 Soil J4 bottom"
    dev = dr.async_get(hass).async_get_device(identifiers={(DOMAIN, "A1B2C3")})
    assert dev.manufacturer == "HEX-GROW"
    assert dev.model == "SmartHex Hub Rev 1"
    assert dev.sw_version == f"{status['fw']} (Build {status['build']})"


async def test_new_probe_and_firmware(hass: HomeAssistant, aioclient_mock, status) -> None:
    await _setup(hass, aioclient_mock, status)
    assert _eid(hass, "J5_z1_moisture") is None
    probe = dict(status["soil"][0], port="J5")
    status["soil"].append(probe)
    status["build"] = "1800000000"
    await _refresh(hass, aioclient_mock, status)
    assert _eid(hass, "J5_z1_moisture") is not None
    assert float(hass.states.get(_eid(hass, "J5_z2_moisture")).state) == probe["z"][1]["pct"]
    dev = dr.async_get(hass).async_get_device(identifiers={(DOMAIN, "A1B2C3")})
    assert dev.sw_version.endswith("(Build 1800000000)")


async def test_probe_removed_and_hub_offline(hass: HomeAssistant, aioclient_mock, status) -> None:
    await _setup(hass, aioclient_mock, status)
    gone = dict(status, soil=[], climate={"ok": False})
    await _refresh(hass, aioclient_mock, gone)
    assert hass.states.get(_eid(hass, "J4_z1_moisture")).state == STATE_UNAVAILABLE
    assert hass.states.get(_eid(hass, "temperature")).state == STATE_UNAVAILABLE
    assert hass.states.get(_eid(hass, "plant_state")).state == status["state"]
    await _refresh(hass, aioclient_mock, None)
    assert hass.states.get(_eid(hass, "plant_state")).state == STATE_UNAVAILABLE
    await _refresh(hass, aioclient_mock, status)
    assert float(hass.states.get(_eid(hass, "J4_z1_moisture")).state) == status["soil"][0]["z"][0]["pct"]


async def test_old_firmware_without_crash_fields(hass: HomeAssistant, aioclient_mock, status) -> None:
    status.pop("crash")
    status.pop("heap")
    await _setup(hass, aioclient_mock, status)
    assert _eid(hass, "last_crash") is None
    assert hass.states.get(_eid(hass, "temperature")) is not None


async def test_unload(hass: HomeAssistant, aioclient_mock, status) -> None:
    entry = await _setup(hass, aioclient_mock, status)
    assert await hass.config_entries.async_unload(entry.entry_id)
