"""Coordinator that polls every DP point of the ROJECO feeder.

The device is reached directly over the local network: Tuya protocol 3.4 on
TCP 6668, AES-128-ECB payloads. All blocking socket work runs inside the
executor; a persistent socket is kept open between polls and dropped as soon
as the device answers with anything unexpected.
"""

from __future__ import annotations

import logging
import threading
import time
from datetime import timedelta
from typing import Any

import tinytuya
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    CONF_DEVICE_ID,
    CONF_LOCAL_KEY,
    CONF_PROTOCOL_VERSION,
    CONF_SCAN_INTERVAL,
    DEFAULT_PORTIONS,
    DEFAULT_PROTOCOL_VERSION,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_SOCKET_TIMEOUT,
    DOMAIN,
    DP_MANUAL_FEED,
    DP_QUICK_FEED,
    MAX_PORTIONS,
    MIN_PORTIONS,
)

_LOGGER = logging.getLogger(__name__)

# One silent retry per poll: the device happily drops the first frame after
# idling for a while and a fresh socket fixes it.
POLL_ATTEMPTS = 2
# Delay between "set portions" and "trigger feed", matching the reference script.
FEED_TRIGGER_DELAY = 0.6


class RojecoFeederError(Exception):
    """Raised when communication with the feeder fails."""


def _normalize_dps(payload: Any) -> dict[int, Any]:
    """Turn a tinytuya status payload into ``{int_dp: value}``."""
    if not isinstance(payload, dict):
        raise RojecoFeederError(f"device returned an unexpected payload: {payload!r}")

    if payload.get("Error"):
        raise RojecoFeederError(str(payload["Error"]))

    dps = payload.get("dps")
    if not isinstance(dps, dict):
        raise RojecoFeederError(f"device returned no DP set: {payload!r}")

    normalized: dict[int, Any] = {}
    for key, value in dps.items():
        try:
            normalized[int(key)] = value
        except (TypeError, ValueError):
            _LOGGER.debug("Ignoring non numeric DP key: %s", key)
    return normalized


class RojecoFeederCoordinator(DataUpdateCoordinator[dict[int, Any]]):
    """Poll all DP values and expose guarded write helpers."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialise the coordinator from a config entry."""
        self.entry = entry
        self.device_id: str = entry.data[CONF_DEVICE_ID]
        self.address: str = entry.data[CONF_ADDRESS]
        self.local_key: str = entry.data[CONF_LOCAL_KEY]
        self.protocol_version: float = float(
            entry.data.get(CONF_PROTOCOL_VERSION, DEFAULT_PROTOCOL_VERSION)
        )

        self._device: tinytuya.Device | None = None
        # tinytuya sockets are not thread safe, the lock keeps poll and write
        # jobs from using the same socket concurrently.
        self._device_lock = threading.Lock()

        scan_interval = int(entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL))

        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}-{self.device_id}",
            update_interval=timedelta(seconds=scan_interval),
        )

    # ------------------------------------------------------------------
    # socket handling - every method below runs in an executor thread
    # ------------------------------------------------------------------
    def _get_device(self) -> tinytuya.Device:
        """Return a persistent tinytuya device, creating it on first use."""
        if self._device is None:
            device = tinytuya.Device(
                self.device_id,
                self.address,
                self.local_key,
                version=self.protocol_version,
            )
            device.set_socketPersistent(True)
            device.set_socketTimeout(DEFAULT_SOCKET_TIMEOUT)
            self._device = device
        return self._device

    def _close_device(self) -> None:
        """Drop the current socket; the next call reconnects."""
        device, self._device = self._device, None
        if device is None:
            return
        try:
            device.close()
        except Exception:  # noqa: BLE001 - closing must never raise
            _LOGGER.debug("Error while closing the feeder socket", exc_info=True)

    def _write(self, device: tinytuya.Device, dp: int, value: Any) -> None:
        """Send one DP write and validate the acknowledgement."""
        response = device.set_value(dp, value)
        if not isinstance(response, dict):
            raise RojecoFeederError(f"unexpected response for DP {dp}: {response!r}")
        error = response.get("Error")
        if error:
            detail = response.get("Err") or response.get("Payload") or ""
            suffix = f" ({detail})" if detail and detail != error else ""
            raise RojecoFeederError(f"DP {dp} rejected: {error}{suffix}")

    def _poll(self) -> dict[int, Any]:
        """Read all DP points, retrying once with a fresh socket."""
        with self._device_lock:
            last_error: Exception | None = None
            for attempt in range(1, POLL_ATTEMPTS + 1):
                device = self._get_device()
                try:
                    return _normalize_dps(device.status())
                except Exception as err:  # noqa: BLE001 - reconnect on any failure
                    self._close_device()
                    last_error = err
                    _LOGGER.debug(
                        "Reading DPs from %s failed (attempt %s/%s): %s",
                        self.address,
                        attempt,
                        POLL_ATTEMPTS,
                        err,
                    )
            raise RojecoFeederError(str(last_error))

    def _set_dp_blocking(self, dp: int, value: Any) -> None:
        """Write a single DP point."""
        with self._device_lock:
            device = self._get_device()
            try:
                self._write(device, dp, value)
            except Exception as err:  # noqa: BLE001 - surface a readable error
                self._close_device()
                raise RojecoFeederError(f"writing DP {dp} failed: {err}") from err

    def _feed_blocking(self, portions: int) -> None:
        """Set the portion count and then trigger one feed cycle."""
        with self._device_lock:
            device = self._get_device()
            try:
                self._write(device, DP_MANUAL_FEED, portions)
                time.sleep(FEED_TRIGGER_DELAY)
                self._write(device, DP_QUICK_FEED, True)
            except Exception as err:  # noqa: BLE001 - surface a readable error
                self._close_device()
                raise RojecoFeederError(
                    f"feeding {portions} portion(s) failed: {err}"
                ) from err

    # ------------------------------------------------------------------
    # async API used by entities
    # ------------------------------------------------------------------
    async def _async_update_data(self) -> dict[int, Any]:
        """Poll the device for a fresh DP snapshot."""
        try:
            return await self.hass.async_add_executor_job(self._poll)
        except Exception as err:  # noqa: BLE001 - all failures mean "unavailable"
            raise UpdateFailed(
                f"cannot reach the feeder at {self.address}: {err}"
            ) from err

    async def async_set_dp(self, dp: int, value: Any) -> None:
        """Write one DP point."""
        await self.hass.async_add_executor_job(self._set_dp_blocking, dp, value)

    async def async_feed(self, portions: int) -> None:
        """Feed ``portions`` portions (set DP 3 first, then pulse DP 2)."""
        safe_portions = max(MIN_PORTIONS, min(MAX_PORTIONS, int(portions)))
        await self.hass.async_add_executor_job(self._feed_blocking, safe_portions)

    async def async_shutdown(self) -> None:
        """Close the socket and stop scheduled refreshes."""
        await self.hass.async_add_executor_job(self._close_device)
        await super().async_shutdown()

    # ------------------------------------------------------------------
    # helpers
    # ------------------------------------------------------------------
    @property
    def portions(self) -> int:
        """Currently configured portion count, clamped to the DP range."""
        try:
            return max(MIN_PORTIONS, min(MAX_PORTIONS, int(self.dp_value(DP_MANUAL_FEED))))
        except (TypeError, ValueError):
            return DEFAULT_PORTIONS

    def dp_value(self, dp: int, default: Any = None) -> Any:
        """Return the latest known value of a DP point."""
        data = self.data or {}
        return data.get(dp, default)
