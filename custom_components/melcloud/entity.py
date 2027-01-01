"""Base entity for MELCloud integration."""
# Modified by OMendozaG for pending controls and external change detection.

from typing import Any, override

from homeassistant.helpers.entity import EntityDescription
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from pymelcloud.atw_device import Zone

from .controls import zone_fields
from .coordinator import MelCloudDeviceUpdateCoordinator


class MelCloudEntity(CoordinatorEntity[MelCloudDeviceUpdateCoordinator]):
    """Base class for MELCloud entities."""

    _attr_has_entity_name = True

    @property
    @override
    def available(self) -> bool:
        """Return True if entity is available."""
        return super().available and self.coordinator.device_available


class MelCloudDescriptionEntity(MelCloudEntity):
    """Base class for description-driven MELCloud device entities."""

    def __init__(
        self,
        coordinator: MelCloudDeviceUpdateCoordinator,
        description: EntityDescription,
    ) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = (
            f"{coordinator.device.serial}-{coordinator.device.mac}-{description.key}"
        )
        self._attr_device_info = coordinator.device_info


class MelCloudControlEntity(MelCloudEntity):
    """Common preview and confirmation attributes for writable entities."""

    async def _async_set(self, properties: dict[str, Any]) -> None:
        """Capture direct user actions before other service calls join the batch."""
        context = self._context
        manual = bool(context and context.user_id and context.parent_id is None)
        await self.coordinator.async_set(properties, manual=manual)

    @property
    def _device(self):
        return self.coordinator.controls.view

    @property
    def _zone(self) -> Zone:
        return next(
            (z for z in self._device.zones if z.zone_index == self._zone_index),
            self._original_zone,
        )

    @property
    def _pending_fields(self) -> list[str]:
        fields = self.coordinator.controls.pending.keys()
        if hasattr(self, "_zone_index"):
            fields = fields & (zone_fields(self._zone_index) | {"Power"})
        elif hasattr(self, "_control_fields"):
            fields = fields & self._control_fields
        return sorted(fields)

    @property
    def assumed_state(self) -> bool:
        return bool(self._pending_fields)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        controls = self.coordinator.controls
        return {
            "command_pending": self.assumed_state,
            "pending_fields": self._pending_fields,
            "command_error": controls.error,
            "last_manual_control": controls.last_manual_control,
            "last_external_manual_control": controls.last_external_manual_control,
            "melcloud_power": self._device.power,
        }


class AtwZoneEntity(MelCloudControlEntity):
    """Base class for Air-to-Water zone entities."""

    def __init__(
        self, coordinator: MelCloudDeviceUpdateCoordinator, zone: Zone
    ) -> None:
        """Initialize the zone entity."""
        super().__init__(coordinator)
        self._original_zone = zone
        self._zone_index = zone.zone_index
        self._attr_device_info = coordinator.zone_device_info(zone)
