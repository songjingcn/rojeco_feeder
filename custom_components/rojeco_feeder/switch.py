"""Switch platform for the ROJECO Feeder integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, DP_LIGHT, DP_SLOW_FEED
from .coordinator import RojecoFeederCoordinator
from .entity import RojecoFeederEntity, communication_error


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the feeder switches."""
    coordinator: RojecoFeederCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            LightSwitch(coordinator),
            SlowFeedSwitch(coordinator),
        ]
    )


class BaseFeederSwitch(RojecoFeederEntity, SwitchEntity):
    """Common switch behaviour: read one boolean DP and write it back."""

    _dp: int = 0

    def __init__(self, coordinator: RojecoFeederCoordinator, key: str) -> None:
        """Create the switch."""
        super().__init__(coordinator, key)

    @property
    def is_on(self) -> bool | None:
        """Return the current DP value as a boolean."""
        value: Any = self.dp_value(self._dp)
        if value is None:
            return None
        if isinstance(value, str):
            return value.strip().lower() in ("true", "1", "on", "yes")
        return bool(value)

    async def _async_write(self, value: bool) -> None:
        """Write the DP and refresh afterwards."""
        try:
            await self.coordinator.async_set_dp(self._dp, value)
        except Exception as err:  # noqa: BLE001 - translated, readable error
            raise communication_error(err) from err
        await self.coordinator.async_request_refresh()

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the switch on."""
        await self._async_write(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the switch off."""
        await self._async_write(False)


class LightSwitch(BaseFeederSwitch):
    """DP 17: front panel indicator light."""

    _attr_translation_key = "light"
    _attr_icon = "mdi:lightbulb"
    _dp = DP_LIGHT

    def __init__(self, coordinator: RojecoFeederCoordinator) -> None:
        """Create the indicator light switch."""
        super().__init__(coordinator, "light")


class SlowFeedSwitch(BaseFeederSwitch):
    """DP 23: slow feed mode."""

    _attr_translation_key = "slow_feed"
    _attr_icon = "mdi:speedometer-slow"
    _dp = DP_SLOW_FEED

    def __init__(self, coordinator: RojecoFeederCoordinator) -> None:
        """Create the slow feed switch."""
        super().__init__(coordinator, "slow_feed")
