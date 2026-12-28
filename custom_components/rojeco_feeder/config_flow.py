"""Config and options flow for the ROJECO Feeder integration."""

from __future__ import annotations

import logging
from typing import Any

import tinytuya
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.config_entries import ConfigFlowResult
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError

from .const import (
    CONF_DEVICE_ID,
    CONF_LOCAL_KEY,
    CONF_PROTOCOL_VERSION,
    CONF_SCAN_INTERVAL,
    DEFAULT_DEVICE_ID,
    DEFAULT_IP,
    DEFAULT_LOCAL_KEY,
    DEFAULT_PROTOCOL_VERSION,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_SOCKET_TIMEOUT,
    DOMAIN,
    MAX_SCAN_INTERVAL,
    MIN_SCAN_INTERVAL,
    SUPPORTED_PROTOCOL_VERSIONS,
)

_LOGGER = logging.getLogger(__name__)

DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_ADDRESS, default=DEFAULT_IP): str,
        vol.Required(CONF_DEVICE_ID, default=DEFAULT_DEVICE_ID): str,
        vol.Required(CONF_LOCAL_KEY, default=DEFAULT_LOCAL_KEY): str,
        vol.Required(CONF_PROTOCOL_VERSION, default=DEFAULT_PROTOCOL_VERSION): vol.All(
            vol.Coerce(float), vol.In(SUPPORTED_PROTOCOL_VERSIONS)
        ),
    }
)

OPTIONS_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_SCAN_INTERVAL, default=DEFAULT_SCAN_INTERVAL): vol.All(
            vol.Coerce(int), vol.Range(min=MIN_SCAN_INTERVAL, max=MAX_SCAN_INTERVAL)
        ),
    }
)


class CannotConnect(HomeAssistantError):
    """Error to indicate the feeder cannot be reached."""


class InvalidAuth(HomeAssistantError):
    """Error to indicate the local key is rejected by the device."""


def _probe_device(user_input: dict[str, Any]) -> int:
    """Open a one shot connection and count the DP points returned."""
    device = tinytuya.Device(
        user_input[CONF_DEVICE_ID],
        user_input[CONF_ADDRESS],
        user_input[CONF_LOCAL_KEY],
        version=float(user_input.get(CONF_PROTOCOL_VERSION, DEFAULT_PROTOCOL_VERSION)),
    )
    device.set_socketPersistent(False)
    device.set_socketTimeout(DEFAULT_SOCKET_TIMEOUT)

    try:
        status = device.status()
    except Exception as err:  # noqa: BLE001 - network level failure
        raise CannotConnect(str(err)) from err
    finally:
        try:
            device.close()
        except Exception:  # noqa: BLE001 - closing must never raise
            pass

    if not isinstance(status, dict):
        raise CannotConnect(f"unexpected payload: {status!r}")

    error = status.get("Error")
    if error:
        # 904 / "payload" / "decrypt" all mean the localKey does not match.
        # Anything else (901/905 device busy, bad DP ids, ...) is not an auth
        # problem and must not be reported as a wrong key.
        text = str(error).lower()
        if "decrypt" in text or "payload" in text or "904" in text:
            raise InvalidAuth(str(error))
        raise CannotConnect(str(error))

    dps = status.get("dps")
    if not isinstance(dps, dict):
        raise CannotConnect(f"device returned no DP set: {status!r}")

    return len(dps)


async def _async_validate(hass: HomeAssistant, user_input: dict[str, Any]) -> int:
    """Validate the connection settings in the executor, return the DP count."""
    return await hass.async_add_executor_job(_probe_device, user_input)


class RojecoFeederConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle the UI setup of one feeder."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the local network details of the feeder."""
        errors: dict[str, str] = {}

        if user_input is not None:
            user_input[CONF_ADDRESS] = user_input[CONF_ADDRESS].strip()
            user_input[CONF_DEVICE_ID] = user_input[CONF_DEVICE_ID].strip()
            user_input[CONF_LOCAL_KEY] = user_input[CONF_LOCAL_KEY].strip()

            await self.async_set_unique_id(user_input[CONF_DEVICE_ID])
            self._abort_if_unique_id_configured()

            try:
                dp_count = await _async_validate(self.hass, user_input)
            except InvalidAuth:
                errors["base"] = "invalid_auth"
            except CannotConnect:
                errors["base"] = "cannot_connect"
            except Exception:  # noqa: BLE001 - never leak a traceback to the UI
                _LOGGER.exception("Unexpected error while probing the feeder")
                errors["base"] = "unknown"
            else:
                _LOGGER.debug(
                    "Feeder %s answered with %s DP points",
                    user_input[CONF_DEVICE_ID],
                    dp_count,
                )
                return self.async_create_entry(
                    title=f"ROJECO Feeder ({user_input[CONF_ADDRESS]})",
                    data={
                        CONF_ADDRESS: user_input[CONF_ADDRESS],
                        CONF_DEVICE_ID: user_input[CONF_DEVICE_ID],
                        CONF_LOCAL_KEY: user_input[CONF_LOCAL_KEY],
                        CONF_PROTOCOL_VERSION: float(
                            user_input.get(CONF_PROTOCOL_VERSION, DEFAULT_PROTOCOL_VERSION)
                        ),
                    },
                )

        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(DATA_SCHEMA, user_input),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> config_entries.OptionsFlow:
        """Return the options flow."""
        return RojecoFeederOptionsFlow()


class RojecoFeederOptionsFlow(config_entries.OptionsFlow):
    """Allow the polling interval to be tuned from the UI."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage the options of one feeder."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        current = self.config_entry.options.get(
            CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL
        )
        schema = self.add_suggested_values_to_schema(
            OPTIONS_SCHEMA, {CONF_SCAN_INTERVAL: current}
        )
        return self.async_show_form(step_id="init", data_schema=schema)
