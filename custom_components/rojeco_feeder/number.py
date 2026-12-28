"""Number platform for the ROJECO Feeder integration (portions per feed)."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, DP_MANUAL_FEED, MAX_PORTIONS, MIN_PORTIONS
from .coordinator import RojecoFeederCoordinator
from .entity import RojecoFeederEntity, communication_error


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the portion number entity."""
    coordinator: RojecoFeederCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([PortionsNumber(coordinator)])


class PortionsNumber(RojecoFeederEntity, NumberEntity):
    """DP 3: how many portions the next feed cycle dispenses."""

    _attr_translation_key = "portions"
    _attr_icon = "mdi:cup"
    _attr_mode = NumberMode.BOX
    _attr_native_min_value = MIN_PORTIONS
    _attr_native_max_value = MAX_PORTIONS
    _attr_native_step = 1

    def __init__(self, coordinator: RojecoFeederCoordinator) -> None:
        """Create the number entity."""
        super().__init__(coordinator, "portions")

    @property
    def native_value(self) -> float | None:
        """Return the portion count reported by the device."""
        value = self.dp_value(DP_MANUAL_FEED)
        try:
            return float(int(value))
        except (TypeError, ValueError):
            return None

    async def async_set_native_value(self, value: float) -> None:
        """Write DP 3 with the new portion count."""
        portions = max(MIN_PORTIONS, min(MAX_PORTIONS, int(round(value))))
        try:
            await self.coordinator.async_set_dp(DP_MANUAL_FEED, portions)
        except Exception as err:  # noqa: BLE001 - translated, readable error
            raise communication_error(err) from err
        await self.coordinator.async_request_refresh()
