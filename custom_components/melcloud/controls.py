"""MELCloud settings, independent from changing telemetry and POST echoes."""

import asyncio
from copy import copy
from dataclasses import dataclass
from datetime import datetime
from time import monotonic
from typing import TYPE_CHECKING, Any

from aiohttp import ClientError, ClientResponseError
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.event import async_call_later
from homeassistant.util import dt as dt_util
from pymelcloud import AtaDevice, Device
from pymelcloud.atw_device import _REVERSE_ZONE_OPERATION_MODE_LOOKUP
from pymelcloud.device import EFFECTIVE_FLAGS, HAS_PENDING_COMMAND, PROPERTY_POWER

if TYPE_CHECKING:
    from .coordinator import MelCloudDeviceUpdateCoordinator

BATCH_SECONDS = 0.4
VERIFY_INTERVAL = 60
VERIFY_TIMEOUT = 150
WRITE_TIMEOUT = 20

ATA = {
    "Power",
    "OperationMode",
    "SetTemperature",
    "SetFanSpeed",
    "VaneHorizontal",
    "VaneVertical",
}
TANK = {"Power", "ForcedHotWaterMode", "SetTankWaterTemperature"}
TRANSITIONS = {"Power", "OperationMode", "OperationModeZone1", "OperationModeZone2"}


def zone_fields(index: int) -> set[str]:
    """Only track settings. In particular OperationMode on ATW is telemetry."""
    return {
        f"{name}Zone{index}"
        for name in (
            "OperationMode",
            "SetTemperature",
            "SetHeatFlowTemperature",
            "SetCoolFlowTemperature",
        )
    }


@dataclass(frozen=True)
class Setting:
    """Keep the origin of each edit through batching and replacement."""

    value: Any
    flags: int
    manual: bool


def encode(
    device: Device, properties: dict[str, Any], *, manual: bool
) -> dict[str, Setting]:
    """Use python-melcloud's validators, rounding and per-field write masks."""
    changes = {}
    for key, value in properties.items():
        if key == PROPERTY_POWER:
            changes["Power"] = Setting(value, 1, manual)
            continue
        if key.startswith("zone_") and key.endswith("_operation_mode"):
            value = _REVERSE_ZONE_OPERATION_MODE_LOOKUP[value]
        patch: dict[str, Any] = {}
        device.apply_write(patch, key, value)
        flags = patch.pop(EFFECTIVE_FLAGS)
        ((field, normalized),) = patch.items()
        changes[field] = Setting(normalized, flags, manual)
    return changes


@dataclass
class Expected:
    """One transmitted setting awaiting independent confirmation."""

    setting: Setting
    deadline: float
    reads: int = 0


class Controls:
    """One queue per physical device, shared by its zones and water heater."""

    def __init__(self, coordinator: "MelCloudDeviceUpdateCoordinator") -> None:
        self.coordinator = coordinator
        self.device = coordinator.device
        self.lock = asyncio.Lock()
        self.fields = (
            ATA
            if isinstance(self.device, AtaDevice)
            else (TANK | zone_fields(1) | zone_fields(2))
        )
        self.baseline: dict[str, Any] = {}
        self.last_manual_control: datetime | None = None
        self.last_external_manual_control: datetime | None = None
        self.error: str | None = None
        self._queued: dict[str, Setting] = {}
        self._sending: dict[str, Setting] = {}
        self._sent: dict[str, Expected] = {}
        self._uncertain: dict[str, Any] = {}
        self._batch: asyncio.Task | None = None
        self._timer = None
        self._closed = False

    @property
    def pending(self) -> dict[str, Any]:
        """Last input wins independently for each setting."""
        return {k: item.setting.value for k, item in self._sent.items()} | {
            k: v.value for k, v in (self._sending | self._queued).items()
        }

    @property
    def view(self) -> Device:
        """Decode previews using the same library as normal readings."""
        if not (changes := self.pending):
            return self.device
        preview = copy(self.device)
        preview._state = self.device._state | changes
        return preview

    async def set(self, properties: dict[str, Any], *, manual: bool) -> None:
        """Publish the preview before the first await, including queued edits."""
        if (
            self._closed
            or not self.device._state
            or not self.coordinator.device_available
        ):
            raise HomeAssistantError("MELCloud has no current device data")
        try:
            changes = encode(self.device, properties, manual=manual)
        except (ValueError, KeyError, TypeError) as err:
            raise ServiceValidationError("Invalid MELCloud setting") from err
        if not changes:
            return
        self._queued.update(changes)
        self.error = None
        c = self.coordinator
        if self._batch is None:
            self._batch = c.config_entry.async_create_background_task(
                c.hass, self._flush(), "MELCloud send settings"
            )
        task = self._batch
        c.async_update_listeners()
        await asyncio.shield(task)

    async def _flush(self) -> None:
        """Send a single validated patch. Never publish a setter response.

        In python-melcloud 0.1.3 Device.set replaces _state with the POST
        response and its separate writer can leave callers waiting on error.
        Reuse the client's authenticated transport with a detached payload.
        """
        await asyncio.sleep(BATCH_SECONDS)
        c = self.coordinator
        async with self.lock:
            self._batch = None
            if self._closed:
                return
            self._sending, self._queued = self._queued, {}
            payload = self.device._state.copy()
            payload[EFFECTIVE_FLAGS] = 0
            payload[HAS_PENDING_COMMAND] = True
            for key, setting in self._sending.items():
                payload[key] = setting.value
                payload[EFFECTIVE_FLAGS] |= setting.flags
            try:
                async with asyncio.timeout(WRITE_TIMEOUT):
                    reply = await self.device._client.set_device_state(payload)
                if not isinstance(reply, dict) or not reply:
                    raise ValueError("Empty MELCloud response")
            except (ClientError, TimeoutError, ValueError) as err:
                self.error = "send_failed"
                if isinstance(err, ClientResponseError) and err.status in (401, 403):
                    c.config_entry.async_start_reauth(c.hass)
                elif not isinstance(err, ClientResponseError):
                    self._uncertain.update(
                        {k: v.value for k, v in self._sending.items()}
                    )
                raise HomeAssistantError(
                    "MELCloud could not confirm submission"
                ) from err
            else:
                for key, setting in self._sending.items():
                    self._sent[key] = Expected(setting, monotonic() + VERIFY_TIMEOUT)
                    self._uncertain.pop(key, None)
                self._schedule()
            finally:
                self._sending = {}
                if not self._closed:
                    c.async_update_listeners()
        if not self._closed:
            await c.async_request_refresh()

    async def refresh(self) -> None:
        """Stage a GET so a later report failure cannot leak a partial reading."""
        fresh = copy(self.device)
        async with asyncio.timeout(30):
            await fresh.update()
        if not isinstance(fresh._state, dict) or fresh.power is None:
            raise TimeoutError("Incomplete MELCloud state")
        self.device._device_conf = fresh._device_conf
        self.device._device_units = fresh._device_units
        self.device._energy_report = fresh._energy_report
        if not fresh._state.get(HAS_PENDING_COMMAND) or not self.device._state:
            self.device._state = fresh._state
            self.observe()

    def observe(self) -> None:
        """Compare only successful independent reads, never telemetry or echoes."""
        state = self.device._state
        if not state or state.get(HAS_PENDING_COMMAND):
            return
        # A mode or power change may reset fan or vane settings on the unit.
        local_transition = external = manual = False
        self.error = None
        for key in self.fields:
            if (value := state.get(key)) is None:
                continue
            old = self.baseline.get(key)
            changed = old is not None and value != old
            if expected := self._sent.get(key):
                expected.reads += 1
                if value != expected.setting.value:
                    # An immediate read may still return the previous status.
                    if expected.reads == 1:
                        continue
                    self.error = "not_confirmed"
                    # The next poll can still receive a delayed cloud echo.
                    if not changed:
                        self._uncertain[key] = expected.setting.value
                elif changed:
                    manual |= expected.setting.manual
                    local_transition |= key in TRANSITIONS
                del self._sent[key]
            elif value == self._uncertain.pop(key, None):
                local_transition |= changed and key in TRANSITIONS
            elif changed:
                external = True
            self.baseline[key] = value
        if external and not local_transition:
            self.last_external_manual_control = dt_util.utcnow()
            self.last_manual_control = self.last_external_manual_control
        elif manual:
            self.last_manual_control = dt_util.utcnow()
        self._schedule()

    def _schedule(self) -> None:
        """Bound pending time even if the cloud stops answering."""
        if self._timer is not None:
            self._timer()
            self._timer = None
        if self._closed or not self._sent:
            return
        remaining = min(item.deadline for item in self._sent.values()) - monotonic()
        self._timer = async_call_later(
            self.coordinator.hass, max(0, min(VERIFY_INTERVAL, remaining)), self._check
        )

    async def _check(self, _now: datetime) -> None:
        self._timer = None
        if self._closed:
            return
        expired = [
            key for key, cmd in self._sent.items() if cmd.deadline <= monotonic()
        ]
        for key in expired:
            self._uncertain[key] = self._sent.pop(key).setting.value
        if expired:
            self.error = "not_confirmed"
            self.coordinator.async_update_listeners()
        self._schedule()
        if self._sent and not expired and self.coordinator.device_available:
            await self.coordinator.async_request_refresh()

    @callback
    def close(self) -> None:
        """The config entry owns the batch tasks and cancels them at unload."""
        self._closed = True
        self._queued.clear()
        self._sent.clear()
        self._schedule()
