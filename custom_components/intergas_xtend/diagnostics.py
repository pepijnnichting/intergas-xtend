"""Diagnostics support for Intergas Xtend."""
from __future__ import annotations

from homeassistant.core import HomeAssistant

from . import IntergasXtendConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,
    entry: IntergasXtendConfigEntry,
) -> dict:
    """Return diagnostics for a config entry.

    No sensitive data to redact — the Xtend has no authentication.
    """
    coordinator = entry.runtime_data.coordinator
    return {
        "entry_data": dict(entry.data),
        "coordinator_last_update_success": coordinator.last_update_success,
        "coordinator_failures": coordinator.failures,
        "coordinator_update_interval_seconds": coordinator.update_interval.total_seconds(),
        "api_last_response_time_ms": coordinator.last_response_time_ms,
        "api_valid_field_count": getattr(coordinator.api, "valid_field_count", 0),
        "api_skipped_fields": list(getattr(coordinator.api, "skipped_fields", ())),
        "api_disabled_fields": list(getattr(coordinator.api, "disabled_fields", ())),
        "api_missing_fields": list(getattr(coordinator.api, "missing_fields", ())),
        "firmware_version": getattr(coordinator.api, "firmware_version", None),
        "v131_extra_fields_enabled": getattr(coordinator.api, "extra_fields_enabled", False),
        "v131_extra_field_failures": getattr(coordinator.api, "extra_field_failures", 0),
        "coordinator_data": coordinator.data,
    }
