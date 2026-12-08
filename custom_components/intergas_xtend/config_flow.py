"""Config flow for Intergas Xtend integration."""
import logging
import ipaddress
import re
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.config_entries import ConfigFlowResult
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    CONF_HOST,
    CONF_PORT,
    CONF_SCAN_INTERVAL,
    DEFAULT_HOST,
    DEFAULT_PORT,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MAX_SCAN_INTERVAL,
    MIN_SCAN_INTERVAL,
)
from .intergas_api import IntergasXtendApi, ConnectionFailedError

_LOGGER = logging.getLogger(__name__)

def is_valid_ip(address):
    """Check if the given address is a valid IP address."""
    try:
        ipaddress.ip_address(address)
        return True
    except ValueError:
        return False


def normalize_host(address: str) -> str:
    """Normalize an IP address or DNS hostname."""
    address = address.strip()
    if is_valid_ip(address):
        return ipaddress.ip_address(address).compressed

    try:
        ascii_address = address.rstrip(".").encode("idna").decode("ascii").lower()
    except UnicodeError as err:
        raise InvalidHost() from err

    if (
        not ascii_address
        or len(ascii_address) > 253
        or any(
            not label
            or len(label) > 63
            or not re.fullmatch(r"[a-z0-9-]+", label)
            or label.startswith("-")
            or label.endswith("-")
            for label in ascii_address.split(".")
        )
    ):
        raise InvalidHost()

    return ascii_address


def host_port_schema(host: str = DEFAULT_HOST, port: int = DEFAULT_PORT) -> vol.Schema:
    """Return the schema shared by setup and reconfiguration forms."""
    return vol.Schema(
        {
            vol.Required(CONF_HOST, default=host): str,
            vol.Required(CONF_PORT, default=port): vol.All(
                vol.Coerce(int), vol.Range(min=1, max=65535)
            ),
        }
    )


STEP_USER_DATA_SCHEMA = host_port_schema()

async def validate_input(hass: HomeAssistant, data: dict[str, Any]) -> dict[str, Any]:
    """Validate the user input allows us to connect."""
    data[CONF_HOST] = normalize_host(data[CONF_HOST])

    api = IntergasXtendApi(data[CONF_HOST], data[CONF_PORT], session=async_get_clientsession(hass))
    
    try:
        await api.login()
    except ConnectionFailedError:
        raise CannotConnect()
    
    # Return info to be stored in the config entry
    return {"title": f"Intergas Xtend ({data[CONF_HOST]})"}

class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Intergas Xtend."""

    VERSION = 1
    
    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}
        
        if user_input is not None:
            try:
                normalized_input = {
                    **user_input,
                    CONF_HOST: normalize_host(user_input[CONF_HOST]),
                }
            except InvalidHost:
                errors["host"] = "invalid_host"
            else:
                await self.async_set_unique_id(normalized_input[CONF_HOST])
                self._abort_if_unique_id_configured()
                try:
                    info = await validate_input(self.hass, normalized_input)
                    return self.async_create_entry(title=info["title"], data=normalized_input)
                except CannotConnect:
                    errors["base"] = "cannot_connect"
                except InvalidHost:
                    errors["host"] = "invalid_host"
                except Exception:  # noqa: BLE001
                    _LOGGER.exception("Unexpected exception")
                    errors["base"] = "unknown"
        
        return self.async_show_form(
            step_id="user", data_schema=STEP_USER_DATA_SCHEMA, errors=errors
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Allow the user to update host/port without removing the entry."""
        errors: dict[str, str] = {}
        reconfigure_entry = self._get_reconfigure_entry()

        if user_input is not None:
            try:
                await validate_input(self.hass, user_input)
                return self.async_update_reload_and_abort(
                    reconfigure_entry,
                    data_updates=user_input,
                )
            except CannotConnect:
                errors["base"] = "cannot_connect"
            except InvalidHost:
                errors["host"] = "invalid_host"
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Unexpected exception during reconfigure")
                errors["base"] = "unknown"

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=host_port_schema(
                reconfigure_entry.data.get(CONF_HOST, DEFAULT_HOST),
                reconfigure_entry.data.get(CONF_PORT, DEFAULT_PORT),
            ),
            errors=errors,
        )

    @staticmethod
    @config_entries.callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry) -> "OptionsFlowHandler":
        """Return the options flow."""
        return OptionsFlowHandler()


class OptionsFlowHandler(config_entries.OptionsFlowWithReload):
    """Handle options flow for Intergas Xtend."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage the options."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        current_interval = self.config_entry.options.get(
            CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL
        )
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_SCAN_INTERVAL, default=current_interval
                    ): vol.All(
                        int,
                        vol.Range(min=MIN_SCAN_INTERVAL, max=MAX_SCAN_INTERVAL),
                    ),
                }
            ),
        )


class CannotConnect(HomeAssistantError):
    """Error to indicate we cannot connect."""

class InvalidHost(HomeAssistantError):
    """Error to indicate the host is invalid."""
