"""Button platform for the ROJECO Feeder integration."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import RojecoFeederCoordinator
from .entity import RojecoFeederEntity, communication_error


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the feeder buttons."""
    coordinator: RojecoFeederCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([QuickFeedButton(coordinator)])


class QuickFeedButton(RojecoFeederEntity, ButtonEntity):
    """Fire one feed cycle with the currently configured portion count."""

    _attr_translation_key = "quick_feed"
    _attr_icon = "mdi:food-drumstick"

    def __init__(self, coordinator: RojecoFeederCoordinator) -> None:
        """Create the button."""
        super().__init__(coordinator, "quick_feed")

    async def async_press(self) -> None:
        """Write the portion count and pulse the quick feed DP."""
        portions = self.coordinator.portions
        try:
            await self.coordinator.async_feed(portions)
        except Exception as err:  # noqa: BLE001 - translated, readable error
            raise communication_error(err, "feed_failed") from err
        await self.coordinator.async_request_refresh()
