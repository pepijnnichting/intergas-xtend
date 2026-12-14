"""The Intergas Xtend integration."""
import logging
import time
from dataclasses import dataclass
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.const import Platform
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.device_registry import DeviceInfo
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

BACKOFF_START_FAILURES = 3
BACKOFF_MAX_SECONDS = 300

_LOGGER = logging.getLogger(__name__)


@dataclass
class IntergasXtendData:
    """Runtime data for the Intergas Xtend integration."""

    api: IntergasXtendApi
    coordinator: DataUpdateCoordinator


type IntergasXtendConfigEntry = ConfigEntry[IntergasXtendData]


class IntergasXtendCoordinator(DataUpdateCoordinator[dict[str, int | float | str]]):
    """Coordinator that distinguishes scheduled polls from manual refreshes."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: IntergasXtendConfigEntry,
        api: IntergasXtendApi,
        scan_interval: int,
        update_method,
    ) -> None:
        """Initialize polling state and the configured interval."""
        self.api = api
        self.entry = entry
        self.scan_interval = scan_interval
        self.failures = 0
        self.last_success_monotonic: float | None = None
        self.last_response_time_ms: float | None = None
        self._scheduled_poll = False
        super().__init__(
            hass,
            _LOGGER,
            name=f"Intergas Xtend {entry.data[CONF_HOST]}",
            update_method=update_method,
            update_interval=timedelta(seconds=scan_interval),
            always_update=False,
        )

    async def _async_refresh(
        self,
        log_failures: bool = True,
        raise_on_auth_failed: bool = False,
        scheduled: bool = False,
        raise_on_entry_error: bool = False,
    ) -> None:
        """Record whether a refresh came from the scheduler."""
        self._scheduled_poll = scheduled
        await super()._async_refresh(
            log_failures=log_failures,
            raise_on_auth_failed=raise_on_auth_failed,
            scheduled=scheduled,
            raise_on_entry_error=raise_on_entry_error,
        )

    @property
    def device_info(self) -> DeviceInfo:
        """Return registry data including firmware when available."""
        firmware = None
        if isinstance(self.data, dict):
            firmware = self.data.get("47e0")
        return DeviceInfo(
            identifiers={(DOMAIN, self.entry.entry_id)},
            name="Intergas Xtend",
            manufacturer="Intergas",
            model="Xtend",
            sw_version=firmware if isinstance(firmware, str) else None,
            configuration_url=f"http://{self.entry.data[CONF_HOST]}",
        )


async def async_setup_entry(hass: HomeAssistant, entry: IntergasXtendConfigEntry) -> bool:
    """Set up Intergas Xtend from a config entry."""
    api = IntergasXtendApi(
        entry.data[CONF_HOST],
        entry.data.get(CONF_PORT, DEFAULT_PORT),
        session=async_get_clientsession(hass),
    )

    scan_interval = entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)

    async def _async_update_data():
        """Fetch data, converting connection errors to UpdateFailed.

        UpdateFailed tells the coordinator to mark all entities unavailable
        and retry automatically on the next interval. The connection is
        re-established transparently once the Xtend Wi-Fi is back.
        """
        try:
            data = await api.get_data()
        except ConnectionFailedError as ex:
            if not coordinator._scheduled_poll:
                raise UpdateFailed(f"Cannot reach Intergas Xtend: {ex}") from ex
            coordinator.failures += 1
            if coordinator.failures >= BACKOFF_START_FAILURES:
                ir.async_create_issue(
                    hass,
                    DOMAIN,
                    f"{entry.entry_id}_api_unavailable",
                    is_fixable=False,
                    severity=ir.IssueSeverity.WARNING,
                    translation_key="api_unavailable",
                    translation_placeholders={
                        "host": entry.data[CONF_HOST],
                        "error": str(ex),
                    },
                )
                backoff_multiplier = 2 ** (coordinator.failures - 2)
                backoff_interval = min(scan_interval * backoff_multiplier, 300)
                coordinator.update_interval = timedelta(seconds=backoff_interval)
            raise UpdateFailed(f"Cannot reach Intergas Xtend: {ex}") from ex
        else:
            ir.async_delete_issue(hass, DOMAIN, f"{entry.entry_id}_api_unavailable")
            coordinator.failures = 0
            coordinator.last_success_monotonic = time.monotonic()
            coordinator.last_response_time_ms = api.last_response_time_ms
            coordinator.update_interval = timedelta(seconds=scan_interval)
            return data

    coordinator = IntergasXtendCoordinator(
        hass,
        entry,
        api,
        scan_interval,
        update_method=_async_update_data,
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


async def async_remove_entry(hass: HomeAssistant, entry: IntergasXtendConfigEntry) -> None:
    """Remove the reachability repair issue when the entry is deleted."""
    ir.async_delete_issue(hass, DOMAIN, f"{entry.entry_id}_api_unavailable")
