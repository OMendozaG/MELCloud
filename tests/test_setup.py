"""Load the custom component over built-in MELCloud in a temporary HA config."""

import asyncio
import shutil
from pathlib import Path
from types import MappingProxyType
from unittest.mock import patch

import pytest
from homeassistant import bootstrap, config_entries, core, loader
from homeassistant.auth.const import GROUP_ID_ADMIN
from homeassistant.helpers import entity_registry as er
from pymelcloud import DEVICE_TYPE_ATA, DEVICE_TYPE_ATW, AtaDevice, AtwDevice
from test_controls import Cloud


@pytest.mark.parametrize("language", ["en", "es"])
async def test_custom_setup_services_and_reload(tmp_path, language):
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
            "language": language,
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
                "sensor", "melcloud", "test-simulation-last_manual_control"
            )
            external = registry.async_get_entity_id(
                "sensor", "melcloud", "test-simulation-last_external_manual_control"
            )
            if language == "es":
                assert sensor == "sensor.simulated_room_ultimo_control_manual"
                assert external == "sensor.simulated_room_ultimo_control_manual_externo"
            else:
                assert sensor == "sensor.simulated_room_last_manual_control"
                assert external == "sensor.simulated_room_last_external_manual_control"
            assert hass.states.get(sensor).name.endswith(
                "Último control manual" if language == "es" else "Last manual control"
            )
            assert hass.states.get(external).name.endswith(
                "Último control manual externo" if language == "es" else "Last external manual control"
            )
            climate = registry.async_get_entity_id(
                "climate", "melcloud", "test-simulation"
            )
            assert hass.states.get(sensor).state == "unknown"
            assert hass.states.get(external).state == "unknown"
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
            detected = c.controls.last_external_manual_control
            assert detected is not None and detected == c.controls.last_manual_control
            user = await hass.auth.async_create_user("User", group_ids=[GROUP_ID_ADMIN])
            await hass.services.async_call(
                "climate",
                "set_temperature",
                {"entity_id": climate, "temperature": 25},
                blocking=True,
                context=core.Context(user_id=user.id),
            )
            assert c.controls.last_manual_control == detected
            api.apply()
            await c.async_refresh()
            manual = c.controls.last_manual_control
            assert manual > detected == c.controls.last_external_manual_control
            assert await hass.config_entries.async_reload(entry.entry_id)
            await hass.async_block_till_done()
            assert hass.states.get(sensor).state == manual.isoformat(timespec="seconds")
            assert hass.states.get(external).state == detected.isoformat(timespec="seconds")
            attrs = hass.states.get(climate).attributes
            assert attrs["last_manual_control"] == manual
            assert attrs["last_external_manual_control"] == detected
            assert await hass.config_entries.async_unload(entry.entry_id)
    finally:
        await hass.async_stop(force=True)
