"""Binary sensor platform for the ROJECO Feeder integration."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, DP_CHARGE_STATE
from .coordinator import RojecoFeederCoordinator
from .entity import RojecoFeederEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the feeder binary sensors."""
    coordinator: RojecoFeederCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([ChargingBinarySensor(coordinator)])


class ChargingBinarySensor(RojecoFeederEntity, BinarySensorEntity):
    """DP 11: charging state of the internal battery."""

    _attr_translation_key = "charging"
    _attr_device_class = BinarySensorDeviceClass.BATTERY_CHARGING

    def __init__(self, coordinator: RojecoFeederCoordinator) -> None:
        """Create the charging binary sensor."""
        super().__init__(coordinator, "charging")

    @property
    def is_on(self) -> bool | None:
        """Return True while the feeder is charging."""
        value = self.dp_value(DP_CHARGE_STATE)
        if value is None:
            return None
        if isinstance(value, str):
            return value.strip().lower() in ("true", "1", "on", "yes")
        return bool(value)
