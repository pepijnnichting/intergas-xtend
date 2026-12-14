"""The Intergas Xtend integration."""
import logging
from dataclasses import dataclass
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.const import Platform
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    DOMAIN,
    DEFAULT_PORT,
    DEFAULT_SCAN_INTERVAL,
    CONF_HOST,
    CONF_PORT,
    CONF_SCAN_INTERVAL,
)
from .intergas_api import IntergasXtendApi, ConnectionFailedError

PLATFORMS = [
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.CLIMATE,
    Platform.BUTTON,
]

_LOGGER = logging.getLogger(__name__)


@dataclass
class IntergasXtendData:
    """Runtime data for the Intergas Xtend integration."""

    api: IntergasXtendApi
    coordinator: DataUpdateCoordinator


type IntergasXtendConfigEntry = ConfigEntry[IntergasXtendData]


async def async_setup_entry(hass: HomeAssistant, entry: IntergasXtendConfigEntry) -> bool:
    """Set up Intergas Xtend from a config entry."""
    api = IntergasXtendApi(
        entry.data[CONF_HOST],
        entry.data.get(CONF_PORT, DEFAULT_PORT),
        session=async_get_clientsession(hass),
    )

    scan_interval = entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
    consecutive_failures = 0

    async def _async_update_data():
        """Fetch data, converting connection errors to UpdateFailed.

        UpdateFailed tells the coordinator to mark all entities unavailable
        and retry automatically on the next interval. The connection is
        re-established transparently once the Xtend Wi-Fi is back.
        """
        nonlocal consecutive_failures
        try:
            data = await api.get_data()
        except ConnectionFailedError as ex:
            consecutive_failures += 1
            if consecutive_failures >= 3:
                ir.async_create_issue(
                    hass,
                    DOMAIN,
                    f"{entry.entry_id}_api_unavailable",
                    is_fixable=False,
                    severity=ir.IssueSeverity.ERROR,
                    translation_key="api_unavailable",
                    translation_placeholders={
                        "host": entry.data[CONF_HOST],
                        "error": str(ex),
                    },
                )
                backoff_multiplier = 2 ** (consecutive_failures - 2)
                backoff_interval = min(scan_interval * backoff_multiplier, 300)
                coordinator.update_interval = timedelta(seconds=backoff_interval)
            raise UpdateFailed(f"Cannot reach Intergas Xtend: {ex}") from ex
        else:
            if consecutive_failures:
                ir.async_delete_issue(hass, DOMAIN, f"{entry.entry_id}_api_unavailable")
            consecutive_failures = 0
            coordinator.update_interval = timedelta(seconds=scan_interval)
            return data

    coordinator = DataUpdateCoordinator(
        hass,
        _LOGGER,
        name=f"Intergas Xtend {entry.data[CONF_HOST]}",
        update_method=_async_update_data,
        update_interval=timedelta(seconds=scan_interval),
        always_update=False,
    )

    # Fetch initial data — raises ConfigEntryNotReady on failure so HA retries setup
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = IntergasXtendData(api=api, coordinator=coordinator)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    return True


async def async_unload_entry(hass: HomeAssistant, entry: IntergasXtendConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        data: IntergasXtendData | None = getattr(entry, "runtime_data", None)
        if data is not None:
            await data.api.close()
    return unload_ok
