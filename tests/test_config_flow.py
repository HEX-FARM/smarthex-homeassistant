"""Einrichtung von Hand und per Zeroconf."""

from ipaddress import ip_address

from homeassistant import config_entries
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smarthex.const import DOMAIN

from .conftest import HOST, URL


def _zc(host=HOST, hub_id="A1B2C3"):
    return ZeroconfServiceInfo(
        ip_address=ip_address(host),
        ip_addresses=[ip_address(host)],
        hostname="hex.local.",
        name=f"SmartHex {hub_id}._smarthex._tcp.local.",
        port=80,
        type="_smarthex._tcp.local.",
        properties={"id": hub_id, "model": "hub-rev1", "fw": "0.2.0-dev-rs"} if hub_id else {},
    )


async def test_user_flow(hass: HomeAssistant, aioclient_mock, status) -> None:
    aioclient_mock.get(URL, json=status)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_HOST: f"http://{HOST}/"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "SmartHex A1B2C3"
    assert result["data"] == {CONF_HOST: HOST}
    assert result["result"].unique_id == "A1B2C3"


async def test_user_flow_cannot_connect(hass: HomeAssistant, aioclient_mock) -> None:
    aioclient_mock.get(URL, exc=TimeoutError)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_HOST: HOST})
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}


async def test_user_flow_not_smarthex(hass: HomeAssistant, aioclient_mock) -> None:
    aioclient_mock.get(URL, json={"hello": "world"})
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_HOST: HOST})
    assert result["errors"] == {"base": "cannot_connect"}


async def test_zeroconf_flow(hass: HomeAssistant, aioclient_mock, status) -> None:
    aioclient_mock.get(URL, json=status)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_ZEROCONF}, data=_zc()
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "zeroconf_confirm"
    assert result["description_placeholders"] == {"name": "SmartHex A1B2C3", "host": HOST}
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "SmartHex A1B2C3"
    assert result["data"] == {CONF_HOST: HOST}


async def test_zeroconf_updates_host(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain=DOMAIN, unique_id="A1B2C3", data={CONF_HOST: "192.0.2.99"})
    entry.add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_ZEROCONF}, data=_zc()
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert entry.data[CONF_HOST] == HOST


async def test_zeroconf_without_id(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_ZEROCONF}, data=_zc(hub_id=None)
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "not_smarthex"
