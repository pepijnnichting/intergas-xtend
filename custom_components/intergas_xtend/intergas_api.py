"""API client for Intergas Xtend."""
import logging
import math
import time
from collections.abc import Mapping

import aiohttp

from .const import DEFAULT_TIMEOUT, ALL_FIELDS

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
        return ",".join(field for field in ALL_FIELDS.split(",") if field not in disabled)

    async def get_data(self) -> dict[str, int | float]:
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
                    raise ConnectionFailedError(
                        f"Failed to get data: HTTP {response.status}"
                    )
                payload = await response.json(content_type=None)
            self.last_response_time_ms = round(
                (time.monotonic() - started_at) * 1000,
                1,
            )
        except TimeoutError as ex:
            raise ConnectionFailedError(
                f"Connection to {self._stats_url} timed out"
            ) from ex
        except aiohttp.ClientError as ex:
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

        valid_stats: dict[str, int | float] = {}
        skipped_fields: list[str] = []
        for key, value in stats.items():
            if not isinstance(key, str):
                _LOGGER.warning("Skipping Xtend statistic with an invalid field code")
                continue
            if isinstance(value, bool):
                skipped_fields.append(key)
                _LOGGER.warning("Skipping Xtend field %s with invalid boolean value", key)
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
