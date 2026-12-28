"""Constants for the ROJECO Feeder integration.

All values in this module come from the verified local control script
(``tuya_feed_ctl.py``): the feeder speaks the Tuya 3.4 protocol on TCP 6668
and exposes the DP points listed below.
"""

from __future__ import annotations

from typing import Final

from homeassistant.const import CONF_ADDRESS

DOMAIN: Final = "rojeco_feeder"
MANUFACTURER: Final = "ROJECO"
MODEL: Final = "2L Pet Feeder"
DOCUMENTATION_URL: Final = "https://github.com/songjingcn/rojeco_feeder"
ISSUE_TRACKER_URL: Final = "https://github.com/songjingcn/rojeco_feeder/issues"

# --- connection ---------------------------------------------------------
CONF_DEVICE_ID: Final = "device_id"
CONF_LOCAL_KEY: Final = "local_key"
CONF_PROTOCOL_VERSION: Final = "protocol_version"
CONF_SCAN_INTERVAL: Final = "scan_interval"

PORT: Final = 6668

# No secret or per-site values are shipped in this repository.
# The device id, local key and address must be supplied by the user in the
# config flow and are stored in the Home Assistant config entry only.
DEFAULT_DEVICE_ID: Final = ""
DEFAULT_IP: Final = ""
DEFAULT_LOCAL_KEY: Final = ""
DEFAULT_PROTOCOL_VERSION: Final = 3.4
SUPPORTED_PROTOCOL_VERSIONS: Final = [3.1, 3.2, 3.3, 3.4, 3.5]

DEFAULT_SCAN_INTERVAL: Final = 30
MIN_SCAN_INTERVAL: Final = 5
MAX_SCAN_INTERVAL: Final = 600
DEFAULT_SOCKET_TIMEOUT: Final = 6.0

# --- DP points ----------------------------------------------------------
DP_MEAL_PLAN: Final = 1  # raw string, max length 128
DP_QUICK_FEED: Final = 2  # bool, rising edge triggers a feed
DP_MANUAL_FEED: Final = 3  # value, portions 1..20 step 1
DP_FEED_STATE: Final = 4  # ro, standby / feeding / done
DP_BATTERY: Final = 10  # ro, 0..100 %
DP_CHARGE_STATE: Final = 11  # ro, bool
DP_FAULT: Final = 13  # ro, fault bitmap
DP_FEED_REPORT: Final = 14  # ro, feed report counter 0..100
DP_LIGHT: Final = 17  # bool
DP_SLOW_FEED: Final = 23  # bool
DP_FACTORY_RESET: Final = 24  # bool

DP_NAMES: Final = {
    DP_MEAL_PLAN: "meal_plan",
    DP_QUICK_FEED: "quick_feed",
    DP_MANUAL_FEED: "manual_feed",
    DP_FEED_STATE: "feed_state",
    DP_BATTERY: "battery_percentage",
    DP_CHARGE_STATE: "charge_state",
    DP_FAULT: "fault",
    DP_FEED_REPORT: "feed_report",
    DP_LIGHT: "light",
    DP_SLOW_FEED: "slow_feed",
    DP_FACTORY_RESET: "factory_reset",
}

FEED_STATE_STANDBY: Final = "standby"
FEED_STATE_FEEDING: Final = "feeding"
FEED_STATE_DONE: Final = "done"
FEED_STATES: Final = [FEED_STATE_STANDBY, FEED_STATE_FEEDING, FEED_STATE_DONE]

# Bit order of DP 13, taken from the product schema.
FAULT_BITS: Final = [
    "food_jam",
    "food_shortages",
    "food_run_out",
    "desiccant",
    "battery_low",
    "device_stuck",
    "bat_powered",
]

# --- portions -----------------------------------------------------------
MIN_PORTIONS: Final = 1
MAX_PORTIONS: Final = 20
DEFAULT_PORTIONS: Final = 1
