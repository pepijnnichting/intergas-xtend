"""Button platform for Intergas Xtend."""
from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import IntergasXtendConfigEntry
from .entity import device_info

PARALLEL_UPDATES = 0


POLL_NOW_DESCRIPTION = ButtonEntityDescription(
    key="poll_now",
    translation_key="poll_now",
    entity_category=None,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: IntergasXtendConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Intergas Xtend buttons."""
    async_add_entities([IntergasXtendPollNowButton(entry)])


class IntergasXtendPollNowButton(CoordinatorEntity, ButtonEntity):
    """Request an immediate Xtend data refresh."""

    def __init__(self, entry: IntergasXtendConfigEntry) -> None:
        """Initialize the poll-now button."""
        super().__init__(entry.runtime_data.coordinator)
        self.entity_description = POLL_NOW_DESCRIPTION
        self._attr_unique_id = f"{entry.entry_id}_poll_now"
        self._attr_has_entity_name = True
        self._entry_id = entry.entry_id

    @property
    def device_info(self) -> DeviceInfo:
        """Return device information."""
        coordinator_info = getattr(self.coordinator, "device_info", None)
        if isinstance(coordinator_info, dict):
            return coordinator_info
        return device_info(self._entry_id)

    @property
    def available(self) -> bool:
        """Keep polling available so recovery can be attempted manually."""
        return True

    async def async_press(self) -> None:
        """Request an immediate coordinator refresh."""
        await self.coordinator.async_request_refresh()
