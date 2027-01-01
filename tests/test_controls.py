"""Exercise real HA entities and python-melcloud codecs with simulated transport."""

import asyncio
from types import MappingProxyType
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from aiohttp import ClientConnectionError
from homeassistant import config_entries, core
from homeassistant.components.climate import HVACMode
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import frame
from pymelcloud import AtaDevice, AtwDevice

from custom_components.melcloud import controls
from custom_components.melcloud.climate import AtaDeviceClimate, AtwDeviceZoneClimate
from custom_components.melcloud.coordinator import MelCloudDeviceUpdateCoordinator
from custom_components.melcloud.number import ATW_ZONE_NUMBERS, AtwZoneNumber
from custom_components.melcloud.select import AtwZoneOperationModeSelect
from custom_components.melcloud.sensor import ManualChangeSensor
from custom_components.melcloud.water_heater import AtwWaterHeater


class Cloud:
    account = None

    def __init__(self, kind):
        self.device_confs = [
            {
                "DeviceName": "Simulated room",
                "DeviceID": 3,
                "BuildingID": 1,
                "SerialNumber": "test",
                "MacAddress": "simulation",
                "Device": {
                    "DeviceType": kind,
                    "CanHeat": True,
                    "CanCool": True,
                    "HasAutomaticFanSpeed": True,
                    "ModelSupportsVaneVertical": True,
                    "ModelSupportsVaneHorizontal": True,
                    "SwingFunction": True,
                    "HasThermostatZone1": True,
                    "HasZone2": True,
                    "HasThermostatZone2": True,
                },
            }
        ]
        self.state = {
            "DeviceType": kind,
            "Power": False,
            "EffectiveFlags": 0,
            "HasPendingCommand": False,
        }
        if kind == 0:
            self.state.update(
                SetTemperature=22,
                RoomTemperature=19,
                OperationMode=3,
                SetFanSpeed=1,
                NumberOfFanSpeeds=4,
                VaneHorizontal=0,
                VaneVertical=0,
            )
        else:
            self.state.update(
                SetTankWaterTemperature=45,
                ForcedHotWaterMode=False,
                OperationMode=0,
                OperationModeZone1=0,
                OperationModeZone2=1,
                SetTemperatureZone1=19,
                SetTemperatureZone2=20,
                SetHeatFlowTemperatureZone2=32,
            )
        self.update_confs = AsyncMock()
        self.fetch_device_units = AsyncMock(return_value=[])
        self.fetch_energy_report = AsyncMock(return_value=None)
        self.set_device_state = AsyncMock(side_effect=lambda payload: payload.copy())

    async def fetch_device_state(self, device):
        return self.state.copy()

    def apply(self):
        self.state.update(self.set_device_state.call_args.args[0])
        self.state["HasPendingCommand"] = False


@pytest.fixture
async def make(tmp_path, monkeypatch):
    monkeypatch.setattr(controls, "BATCH_SECONDS", 0)
    hass = core.HomeAssistant(str(tmp_path))
    frame.async_setup(hass)
    hass.config_entries = MagicMock()
    hass.config_entries.async_get_entry.return_value = None
    coordinators = []

    async def create(kind=0):
        api = Cloud(kind)
        device = (AtwDevice if kind else AtaDevice)(api.device_confs[0], api)
        entry = config_entries.ConfigEntry(
            data={},
            domain="melcloud",
            options={},
            source="user",
            title="test",
            unique_id="test",
            version=1,
            minor_version=1,
            subentries_data=[],
            discovery_keys=MappingProxyType({}),
        )
        c = MelCloudDeviceUpdateCoordinator(hass, device, entry)
        c.async_request_refresh = AsyncMock()
        coordinators.append(c)
        await c.async_refresh()
        assert c.last_update_success
        return api, c

    with patch.object(
        MelCloudDeviceUpdateCoordinator, "zone_device_info", return_value={}
    ):
        yield create
    for c in coordinators:
        c.controls.close()
        await c.async_shutdown()


async def test_batch_preview_and_readback(make):
    api, c = await make()
    ac = AtaDeviceClimate(c, c.device)
    assert ac.hvac_mode == HVACMode.OFF
    entered, finish = asyncio.Event(), asyncio.Event()

    async def send(payload):
        entered.set()
        await finish.wait()
        return payload

    api.set_device_state.side_effect = send
    command = asyncio.gather(
        ac.async_set_temperature(temperature=23.5, hvac_mode=HVACMode.HEAT),
        ac.async_set_fan_mode("3"),
        ac.async_set_swing_mode("swing"),
        ac.async_set_swing_horizontal_mode("1_left"),
    )
    await asyncio.wait_for(entered.wait(), 2)
    assert ac.assumed_state and ac.extra_state_attributes["command_pending"]
    assert ac.hvac_mode == HVACMode.HEAT and ac.native_target_temperature == 23.5
    assert (
        ac.fan_mode == "3"
        and ac.swing_mode == "swing"
        and ac.swing_horizontal_mode == "1_left"
    )
    assert c.device.power is False and c.device.target_temperature == 22
    finish.set()
    await command
    assert api.set_device_state.await_count == 1
    assert api.set_device_state.call_args.args[0]["EffectiveFlags"] == 0x11F
    assert ac.assumed_state
    api.apply()
    api.state["HasPendingCommand"] = True
    await c.async_refresh()
    assert ac.assumed_state and c.device.power is False
    api.state["HasPendingCommand"] = False
    await c.async_refresh()
    assert not ac.assumed_state and c.device.power is True
    assert (
        ac.native_target_temperature == 23.5 and c.controls.last_manual_control is None
    )


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("Power", True),
        ("OperationMode", 1),
        ("SetTemperature", 24),
        ("SetFanSpeed", 0),
        ("VaneVertical", 2),
        ("VaneHorizontal", 4),
    ],
)
async def test_external_changes(make, key, value):
    api, c = await make()
    ac = AtaDeviceClimate(c, c.device)
    sensor = ManualChangeSensor(c)
    api.state["RoomTemperature"] += 1
    await c.async_refresh()
    assert sensor.native_value is None
    previous = api.state[key]
    api.state[key] = value
    api.fetch_energy_report.side_effect = ClientConnectionError()
    await c.async_refresh()
    assert sensor.native_value is None and c.device.get_state_prop(key) == previous
    api.fetch_energy_report.side_effect = None
    await c.async_refresh()
    first = sensor.native_value
    assert (
        first
        and first.tzinfo
        and ac.extra_state_attributes["last_manual_control"] == first
        and ac.extra_state_attributes["last_external_manual_control"] == first
    )
    await c.async_refresh()
    assert sensor.native_value == first
    api.state[key] = previous
    await c.async_refresh()
    assert sensor.native_value > first
    await ac.async_turn_on()
    api.apply()
    before = sensor.native_value
    await c.async_refresh()
    assert sensor.native_value == before
    assert c.controls.last_external_manual_control == before


async def test_manual_origin_per_batched_setting(make):
    """Only a confirmed change to a user-edited field advances the manual time."""
    api, c = await make()
    user = AtaDeviceClimate(c, c.device)
    automation = AtaDeviceClimate(c, c.device)
    user.async_set_context(core.Context(user_id="user"))
    automation.async_set_context(core.Context(user_id="user", parent_id="automation"))
    await asyncio.gather(
        user.async_set_temperature(temperature=25),
        automation.async_set_temperature(temperature=24),
        user.async_set_fan_mode("1"),
    )
    api.apply()
    await c.async_refresh()
    assert api.set_device_state.await_count == 1
    assert c.controls.last_manual_control is None
    assert c.controls.last_external_manual_control is None
    await asyncio.gather(
        user.async_set_swing_mode("swing"),
        automation.async_set_fan_mode("2"),
    )
    assert c.controls.last_manual_control is None
    api.apply()
    api.state["HasPendingCommand"] = True
    await c.async_refresh()
    assert c.controls.last_manual_control is None
    api.state["HasPendingCommand"] = False
    await c.async_refresh()
    assert c.controls.last_manual_control is not None
    assert c.controls.last_external_manual_control is None


@pytest.mark.parametrize("target", ["zone", "flow", "select", "tank"])
async def test_manual_air_to_water_commands(make, target):
    api, c = await make(1)
    z1, z2 = c.device.zones
    zone = AtwDeviceZoneClimate(c, c.device, z1)
    flow = AtwZoneNumber(c, z2, ATW_ZONE_NUMBERS[0])
    select = AtwZoneOperationModeSelect(c, z1)
    tank = AtwWaterHeater(c, c.device)
    entity, action = {
        "zone": (zone, lambda: zone.async_set_temperature(temperature=21)),
        "flow": (flow, lambda: flow.async_set_native_value(36)),
        "select": (select, lambda: select.async_select_option("flow")),
        "tank": (tank, lambda: tank.async_set_temperature(temperature=50)),
    }[target]
    entity.async_set_context(core.Context(user_id="user"))
    await action()
    api.apply()
    await c.async_refresh()
    manual = c.controls.last_manual_control
    assert manual is not None
    for control in (zone, flow, select, tank):
        assert control.extra_state_attributes["last_manual_control"] == manual
        assert control.extra_state_attributes["last_external_manual_control"] is None
    api.state["SetTankWaterTemperature"] = 48
    await c.async_refresh()
    assert c.controls.last_manual_control == c.controls.last_external_manual_control > manual


async def test_error_timeout_and_late_delivery(make):
    api, c = await make()
    ac = AtaDeviceClimate(c, c.device)
    ac.async_set_context(core.Context(user_id="user"))
    api.set_device_state.side_effect = ClientConnectionError()
    with pytest.raises(HomeAssistantError):
        await ac.async_turn_on()
    assert not ac.assumed_state and ac.hvac_mode == HVACMode.OFF
    assert ac.extra_state_attributes["command_error"] == "send_failed"
    api.set_device_state.side_effect = lambda payload: payload
    await ac.async_set_temperature(temperature=26)
    api.state["HasPendingCommand"] = True
    await c.async_refresh()
    assert ac.assumed_state
    for item in c.controls._sent.values():
        item.deadline = 0
    c.controls._timer()
    await c.controls._check(None)
    assert not ac.assumed_state and ac.native_target_temperature == 22
    assert c.controls.error == "not_confirmed"
    api.apply()
    await c.async_refresh()
    assert c.controls.last_manual_control is None
    assert c.controls.last_external_manual_control is None
    assert ac.native_target_temperature == 26 and api.set_device_state.await_count == 2


async def test_ignored_and_other_field_changed(make):
    api, c = await make()
    ac = AtaDeviceClimate(c, c.device)
    await ac.async_set_temperature(temperature=25)
    await c.async_refresh()
    assert ac.assumed_state
    api.state["VaneVertical"] = 4
    await c.async_refresh()
    assert ac.native_target_temperature == 22 and c.controls.error == "not_confirmed"
    assert c.controls.last_manual_control is not None
    assert not ac.assumed_state
    detected = c.controls.last_external_manual_control
    api.state["SetTemperature"] = 25
    await c.async_refresh()
    assert c.controls.last_manual_control == c.controls.last_external_manual_control == detected


async def test_last_edit_wins(make):
    api, c = await make()
    ac = AtaDeviceClimate(c, c.device)
    await asyncio.gather(
        *(ac.async_set_temperature(temperature=v) for v in [23, 24, 25])
    )
    assert api.set_device_state.await_count == 1
    assert ac.native_target_temperature == 25
    api.apply()
    await c.async_refresh()
    assert not ac.assumed_state and c.controls.last_manual_control is None


async def test_zones_and_water_heater(make):
    api, c = await make(1)
    z1, z2 = c.device.zones
    zone1 = AtwDeviceZoneClimate(c, c.device, z1)
    zone2 = AtwDeviceZoneClimate(c, c.device, z2)
    select = AtwZoneOperationModeSelect(c, z1)
    flow = AtwZoneNumber(c, z2, ATW_ZONE_NUMBERS[0])
    tank = AtwWaterHeater(c, c.device)
    await select.async_select_option("flow")
    assert (
        select.current_option == "flow"
        and not zone2.assumed_state
        and not tank.assumed_state
    )
    api.apply()
    await c.async_refresh()
    await asyncio.gather(
        zone1.async_set_temperature(temperature=21, hvac_mode=HVACMode.COOL),
        flow.async_set_native_value(36),
        tank.async_set_temperature(temperature=50),
        tank.async_set_operation_mode("force_hot_water"),
    )
    assert zone1.hvac_mode == HVACMode.COOL and zone1.native_target_temperature == 21
    assert flow.native_value == 36 and tank.native_target_temperature == 50
    assert tank.current_operation == "force_hot_water" and tank.assumed_state
    api.apply()
    await c.async_refresh()
    assert not tank.assumed_state and not select.assumed_state
    api.state["OperationMode"] = 2
    await c.async_refresh()
    assert c.controls.last_manual_control is None
    api.state["SetTemperatureZone2"] = 22
    await c.async_refresh()
    assert c.controls.last_manual_control


async def test_two_posts_stale_response_and_automatic_fan_change(make):
    api, c = await make()
    ac = AtaDeviceClimate(c, c.device)
    await ac.async_set_hvac_mode(HVACMode.HEAT)
    api.apply()
    api.state["SetFanSpeed"] = 3
    await c.async_refresh()
    assert c.controls.last_manual_control is None
    await ac.async_set_temperature(temperature=20)
    api.apply()
    await ac.async_set_temperature(temperature=21)
    await c.async_refresh()
    assert ac.assumed_state and ac.native_target_temperature == 21
    api.apply()
    await c.async_refresh()
    assert not ac.assumed_state and c.controls.last_manual_control is None


async def test_pending_one_device_does_not_affect_another(make):
    a, first = await make()
    b, second = await make()
    await first.async_set({"power": True})
    b.state["Power"] = True
    await second.async_refresh()
    assert first.controls.pending == {"Power": True}
    assert second.controls.pending == {} and second.controls.last_manual_control
    first.controls.close()
    assert first.controls._timer is None
    assert a.set_device_state.await_count == 1
    assert b.set_device_state.await_count == 0
