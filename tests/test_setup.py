"""Load the custom component over built-in MELCloud in a temporary HA config."""

import asyncio
import shutil
from pathlib import Path
from types import MappingProxyType
from unittest.mock import patch

from homeassistant import bootstrap, config_entries, core, loader
from homeassistant.helpers import entity_registry as er
from pymelcloud import DEVICE_TYPE_ATA, DEVICE_TYPE_ATW, AtaDevice, AtwDevice
from test_controls import Cloud


async def test_custom_setup_services_and_reload(tmp_path):
    await asyncio.to_thread(
        shutil.copytree,
        Path("custom_components/melcloud"),
        tmp_path / "custom_components/melcloud",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    hass = core.HomeAssistant(str(tmp_path))
    loader.async_setup(hass)
    hass.config.skip_pip = True
    config = {
        "homeassistant": {
            "latitude": 0,
            "longitude": 0,
            "elevation": 0,
            "time_zone": "UTC",
            "unit_system": "metric",
            "currency": "EUR",
            "country": "ES",
        },
        "http": {"server_host": "127.0.0.1"},
    }
    try:
        assert await bootstrap.async_from_config_dict(config, hass)
        integration = await loader.async_get_integration(hass, "melcloud")
        assert not integration.is_built_in
        entry = config_entries.ConfigEntry(
            data={"token": "simulated"},
            domain="melcloud",
            options={},
            source="user",
            title="Simulated",
            unique_id="test",
            version=1,
            minor_version=1,
            subentries_data=[],
            discovery_keys=MappingProxyType({}),
        )
        api = Cloud(0)
        atw = Cloud(1)
        atw.device_confs[0].update(
            SerialNumber="second", MacAddress="secondary", DeviceName="Water"
        )

        def devices():
            return {
                DEVICE_TYPE_ATA: [AtaDevice(api.device_confs[0], api)],
                DEVICE_TYPE_ATW: [AtwDevice(atw.device_confs[0], atw)],
            }

        async def get_devices(**kwargs):
            return devices()

        with patch("custom_components.melcloud.get_devices", get_devices):
            await hass.config_entries.async_add(entry)
            await hass.async_block_till_done()
            assert entry.state == config_entries.ConfigEntryState.LOADED
            registry = er.async_get(hass)
            sensor = registry.async_get_entity_id(
                "sensor", "melcloud", "test-simulation-last_manual_change"
            )
            climate = registry.async_get_entity_id(
                "climate", "melcloud", "test-simulation"
            )
            assert hass.states.get(sensor).state == "unknown"
            assert hass.states.get(climate).state == "off"
            assert len(hass.states.async_entity_ids("climate")) == 3
            assert hass.states.async_entity_ids("number")
            assert hass.states.async_entity_ids("select")
            assert hass.states.async_entity_ids("water_heater")
            await hass.services.async_call(
                "climate",
                "set_temperature",
                {"entity_id": climate, "temperature": 24},
                blocking=True,
            )
            assert hass.states.get(climate).attributes["command_pending"]
            assert hass.states.get(climate).attributes["temperature"] == 24
            api.apply()
            c = entry.runtime_data[DEVICE_TYPE_ATA][0]
            await c.async_refresh()
            assert not hass.states.get(climate).attributes["command_pending"]
            assert hass.states.get(sensor).state == "unknown"
            api.state["SetTemperature"] = 23
            await c.async_refresh()
            manual = hass.states.get(sensor).state
            assert manual not in ("unknown", "unavailable")
            assert await hass.config_entries.async_reload(entry.entry_id)
            await hass.async_block_till_done()
            assert hass.states.get(sensor).state == manual
            assert hass.states.get(climate).attributes["last_manual_change"]
            assert await hass.config_entries.async_unload(entry.entry_id)
    finally:
        await hass.async_stop(force=True)
