"""API client for Intergas Xtend."""
import logging
import math
import re
import time
from collections.abc import Mapping

import aiohttp

from .const import DEFAULT_TIMEOUT, ALL_FIELDS, V131_EXTRA_FIELDS

_LOGGER = logging.getLogger(__name__)

class IntergasXtendError(Exception):
    """General Intergas Xtend exception."""


class ConnectionFailedError(IntergasXtendError):
    """Exception when connection fails."""


class IntergasXtendApi:
    """API Client for Intergas Xtend."""

    def __init__(
        self,
        host: str,
        port: int = 80,
        session: aiohttp.ClientSession | None = None,
    ) -> None:
        """Initialize the API client."""
        self.host = host
        self.port = port
        self._own_session = session is None
        self.session = session if session is not None else aiohttp.ClientSession()
        # Square brackets are required around an IPv6 literal in a URL.
        url_host = f"[{host}]" if ":" in host else host
        self._stats_url = f"http://{url_host}:{port}/api/stats/values"
        self._timeout = aiohttp.ClientTimeout(total=DEFAULT_TIMEOUT)
        self.last_response_time_ms: float | None = None
        self.skipped_fields: tuple[str, ...] = ()
        self.valid_field_count = 0
        self.disabled_fields: tuple[str, ...] = ()
        self.missing_field_counts: dict[str, int] = {}
        self.missing_fields: tuple[str, ...] = ()
        self.firmware_version: str | None = None
        self.extra_fields_enabled = False
        self.extra_field_failures = 0

    async def login(self) -> bool:
        """Test connection to the Intergas Xtend."""
        try:
            await self.get_data()
            return True
        except Exception as ex:
            _LOGGER.error("Failed to connect to Intergas Xtend: %s", ex)
            raise ConnectionFailedError(
                f"Failed to connect to Intergas Xtend at http://{self.host}:{self.port}"
            ) from ex

    @property
    def active_fields(self) -> str:
        """Return the field list excluding fields consistently absent from responses."""
        disabled = set(self.disabled_fields)
        fields = [
            field
            for field in ALL_FIELDS.split(",")
            if field not in disabled
            and (field not in V131_EXTRA_FIELDS or self.extra_fields_enabled)
        ]
        return ",".join(fields)

    def update_firmware(self, firmware: object) -> None:
        """Enable V1.31 extras after parsing the Xtend firmware string."""
        if not isinstance(firmware, str):
            self.extra_fields_enabled = False
            return
        match = re.search(r"V(\d+)\.(\d+)", firmware, re.IGNORECASE)
        if match is None:
            self.extra_fields_enabled = False
            return
        major, minor = (int(match.group(1)), int(match.group(2)))
        self.firmware_version = firmware
        self.extra_fields_enabled = major > 1 or (major == 1 and minor >= 31)

    def _register_extra_request_failure(self) -> None:
        """Disable V1.31 extras after three consecutive failed extra-field requests."""
        if not self.extra_fields_enabled:
            return
        self.extra_field_failures += 1
        if self.extra_field_failures >= 3:
            self.extra_fields_enabled = False

    async def get_data(self) -> dict[str, int | float | str]:
        """Get current stats from the Intergas Xtend.

        The Xtend API endpoint is:
            GET /api/stats/values?fields=<comma-separated hex codes>

        It returns JSON in the form:
            {"stats": {"<hex_code>": <raw_int>, ...}}

        Raw integer values must be scaled by the field-specific factor (usually 0.01).
        A raw value of 32767 means "not available" for int16 fields.
        """
        started_at = time.monotonic()
        try:
            async with self.session.get(
                self._stats_url,
                params={"fields": self.active_fields},
                timeout=self._timeout,
            ) as response:
                if response.status != 200:
                    self._register_extra_request_failure()
                    raise ConnectionFailedError(
                        f"Failed to get data: HTTP {response.status}"
                    )
                payload = await response.json(content_type=None)
            self.last_response_time_ms = round(
                (time.monotonic() - started_at) * 1000,
                1,
            )
        except TimeoutError as ex:
            self._register_extra_request_failure()
            raise ConnectionFailedError(
                f"Connection to {self._stats_url} timed out"
            ) from ex
        except aiohttp.ClientError as ex:
            self._register_extra_request_failure()
            raise ConnectionFailedError(
                f"Error communicating with Intergas Xtend: {ex}"
            ) from ex
        except ValueError as ex:
            raise ConnectionFailedError("Intergas Xtend returned invalid JSON") from ex

        if not isinstance(payload, Mapping):
            raise ConnectionFailedError("Intergas Xtend returned an invalid response")

        stats = payload.get("stats", {})
        if not isinstance(stats, Mapping):
            raise ConnectionFailedError("Intergas Xtend returned invalid statistics")

        valid_stats: dict[str, int | float | str] = {}
        skipped_fields: list[str] = []
        for key, value in stats.items():
            if not isinstance(key, str):
                _LOGGER.warning("Skipping Xtend statistic with an invalid field code")
                continue
            if isinstance(value, bool):
                skipped_fields.append(key)
                _LOGGER.warning("Skipping Xtend field %s with invalid boolean value", key)
                continue
            if isinstance(value, str):
                if key == "47e0":
                    valid_stats[key] = value
                else:
                    skipped_fields.append(key)
                    _LOGGER.warning(
                        "Skipping Xtend field %s with unsupported string value",
                        key,
                    )
                continue
            if isinstance(value, int):
                valid_stats[key] = value
            elif isinstance(value, float) and math.isfinite(value):
                valid_stats[key] = int(value) if value.is_integer() else value
            else:
                skipped_fields.append(key)
                _LOGGER.warning(
                    "Skipping Xtend field %s with unsupported value type %s",
                    key,
                    type(value).__name__,
                )

        self.update_firmware(valid_stats.get("47e0"))
        if self.extra_fields_enabled:
            self.extra_field_failures = 0

        self.valid_field_count = len(valid_stats)
        self.skipped_fields = tuple(skipped_fields)
        missing_fields: list[str] = []
        for field in ALL_FIELDS.split(","):
            if field in self.disabled_fields:
                continue
            if field not in valid_stats:
                self.missing_field_counts[field] = self.missing_field_counts.get(field, 0) + 1
                missing_fields.append(field)
                if self.missing_field_counts[field] >= 3:
                    disabled = set(self.disabled_fields)
                    disabled.add(field)
                    self.disabled_fields = tuple(sorted(disabled))
            else:
                self.missing_field_counts[field] = 0
        self.missing_fields = tuple(missing_fields)
        return valid_stats

    async def close(self) -> None:
        """Close the session if we own it."""
        if self._own_session and self.session:
            await self.session.close()
