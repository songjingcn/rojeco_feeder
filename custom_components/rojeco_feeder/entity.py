"""Shared base entity for the ROJECO Feeder integration."""

from __future__ import annotations

from typing import Any

from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOCUMENTATION_URL, DOMAIN, MANUFACTURER, MODEL
from .coordinator import RojecoFeederCoordinator


def communication_error(
    err: Exception, translation_key: str = "communication_failed"
) -> HomeAssistantError:
    """Build a translatable, user readable error for a failed write."""
    return HomeAssistantError(
        translation_domain=DOMAIN,
        translation_key=translation_key,
        translation_placeholders={"error": str(err)},
    )


class RojecoFeederEntity(CoordinatorEntity[RojecoFeederCoordinator]):
    """Base class wiring entity naming, unique ids and device info."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: RojecoFeederCoordinator, key: str) -> None:
        """Attach the entity to the feeder device."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.device_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.device_id)},
            name=coordinator.entry.title,
            manufacturer=MANUFACTURER,
            model=MODEL,
            sw_version=f"Tuya {coordinator.protocol_version:g}",
            hw_version=f"IP {coordinator.address}",
            serial_number=coordinator.device_id,
            configuration_url=DOCUMENTATION_URL,
        )

    def dp_value(self, dp: int, default: Any = None) -> Any:
        """Return the latest value of a DP point."""
        return self.coordinator.dp_value(dp, default)
