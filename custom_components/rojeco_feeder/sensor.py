"""Sensor platform for the ROJECO Feeder integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    DOMAIN,
    DP_BATTERY,
    DP_FAULT,
    DP_FEED_REPORT,
    DP_FEED_STATE,
    FAULT_BITS,
    FEED_STATE_DONE,
    FEED_STATE_FEEDING,
    FEED_STATE_STANDBY,
)
from .coordinator import RojecoFeederCoordinator
from .entity import RojecoFeederEntity

FEED_STATE_ICONS = {
    FEED_STATE_STANDBY: "mdi:power-standby",
    FEED_STATE_FEEDING: "mdi:food-drumstick",
    FEED_STATE_DONE: "mdi:check-circle-outline",
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the feeder sensors."""
    coordinator: RojecoFeederCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            FeedStateSensor(coordinator),
            BatterySensor(coordinator),
            FeedReportSensor(coordinator),
            FaultSensor(coordinator),
        ]
    )


class FeedStateSensor(RojecoFeederEntity, SensorEntity):
    """DP 4: standby / feeding / done."""

    _attr_translation_key = "feed_state"
    _attr_icon = "mdi:power-standby"

    def __init__(self, coordinator: RojecoFeederCoordinator) -> None:
        """Create the feed state sensor."""
        super().__init__(coordinator, "feed_state")

    @property
    def native_value(self) -> str | None:
        """Return the current run state reported by the device."""
        value = self.dp_value(DP_FEED_STATE)
        return None if value is None else str(value)

    @property
    def icon(self) -> str:
        """Pick an icon that matches the current run state."""
        return FEED_STATE_ICONS.get(str(self.native_value), "mdi:power-standby")


class BatterySensor(RojecoFeederEntity, SensorEntity):
    """DP 10: battery percentage."""

    _attr_translation_key = "battery"
    _attr_device_class = SensorDeviceClass.BATTERY
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = PERCENTAGE

    def __init__(self, coordinator: RojecoFeederCoordinator) -> None:
        """Create the battery sensor."""
        super().__init__(coordinator, "battery")

    @property
    def native_value(self) -> int | None:
        """Return the battery level, clamped to 0..100."""
        value = self.dp_value(DP_BATTERY)
        try:
            return max(0, min(100, int(float(value))))
        except (TypeError, ValueError):
            return None


class FeedReportSensor(RojecoFeederEntity, SensorEntity):
    """DP 14: number of feed cycles reported by the feeder."""

    _attr_translation_key = "feed_report"
    _attr_icon = "mdi:counter"

    def __init__(self, coordinator: RojecoFeederCoordinator) -> None:
        """Create the feed report sensor."""
        super().__init__(coordinator, "feed_report")

    @property
    def native_value(self) -> int | None:
        """Return the reported counter value."""
        value = self.dp_value(DP_FEED_REPORT)
        try:
            return int(float(value))
        except (TypeError, ValueError):
            return None


class FaultSensor(RojecoFeederEntity, SensorEntity):
    """DP 13: fault bitmap decoded into readable flag names."""

    _attr_translation_key = "fault"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: RojecoFeederCoordinator) -> None:
        """Create the fault sensor."""
        super().__init__(coordinator, "fault")

    def _fault_code(self) -> int | None:
        """Return the raw bitmap, or None when the device sent no number."""
        value = self.dp_value(DP_FAULT)
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    def _fault_bits(self) -> list[str]:
        """Return the active fault flags."""
        code = self._fault_code()
        if code is None:
            return []
        return [name for index, name in enumerate(FAULT_BITS) if code >> index & 1]

    @property
    def native_value(self) -> str | None:
        """Return ``none`` or a comma separated list of active fault flags."""
        if self.dp_value(DP_FAULT) is None:
            return None
        code = self._fault_code()
        if code is None:
            return str(self.dp_value(DP_FAULT))
        bits = self._fault_bits()
        return ", ".join(bits) if bits else "none"

    @property
    def icon(self) -> str:
        """Warn as soon as any fault flag is raised."""
        return "mdi:alert-circle" if self._fault_bits() else "mdi:check-circle-outline"

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Expose the raw bitmap next to the decoded flags."""
        if self.dp_value(DP_FAULT) is None:
            return None
        return {
            "fault_code": self._fault_code(),
            "fault_bits": self._fault_bits(),
        }
