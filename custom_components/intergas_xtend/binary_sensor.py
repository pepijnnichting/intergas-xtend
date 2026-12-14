"""Binary sensor platform for Intergas Xtend integration."""
import logging
import time
from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.core import HomeAssistant
from homeassistant.const import EntityCategory
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import IntergasXtendConfigEntry

from .const import (
    FIELD_BURNER_STATUS,
    FIELD_SYSTEM_STATUS,
    FIELD_PUMP_SPEED,
    FIELD_HEATPUMP_MODE,
    SYSTEM_STATUS_HEATING,
    SYSTEM_STATUS_TAPWATER,
    HEATPUMP_MODE_OFF,
    FIELD_SYSTEM_IO_FLAGS,
    FIELD_STATUS_FLAGS,
    FIELD_BIVALENT_FLAGS,
)
from .entity import device_info

_LOGGER = logging.getLogger(__name__)

# Coordinator handles all data updates centrally
PARALLEL_UPDATES = 0


@dataclass(frozen=True)
class IntergasXtendBinarySensorEntityDescription(BinarySensorEntityDescription):
    """Class describing Intergas Xtend binary sensor entities."""

    is_on_fn: Callable[[dict], bool] | None = None
    bit_field: str | None = None
    bit: int | None = None


BINARY_SENSOR_DESCRIPTIONS: tuple[IntergasXtendBinarySensorEntityDescription, ...] = (
    IntergasXtendBinarySensorEntityDescription(
        key="data_watchdog",
        translation_key="data_watchdog",
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    IntergasXtendBinarySensorEntityDescription(
        key=FIELD_BURNER_STATUS,
        translation_key="flame",
        device_class=BinarySensorDeviceClass.HEAT,
        # Burner status is a flag byte; any non-zero value means burner is active
        is_on_fn=lambda data: bool(data.get(FIELD_BURNER_STATUS, 0)),
    ),
    IntergasXtendBinarySensorEntityDescription(
        key=f"{FIELD_SYSTEM_STATUS}_heating",
        translation_key="heating",
        device_class=BinarySensorDeviceClass.RUNNING,
        # System status 5=Roomheating Comfort, 6=Roomheating Eco, 9=Floor heating
        is_on_fn=lambda data: data.get(FIELD_SYSTEM_STATUS) in SYSTEM_STATUS_HEATING,
    ),
    IntergasXtendBinarySensorEntityDescription(
        key=f"{FIELD_SYSTEM_STATUS}_tapwater",
        translation_key="tap_water",
        device_class=BinarySensorDeviceClass.RUNNING,
        # System status 4=DHW, 8=DHW Heatexchanger
        is_on_fn=lambda data: data.get(FIELD_SYSTEM_STATUS) in SYSTEM_STATUS_TAPWATER,
    ),
    IntergasXtendBinarySensorEntityDescription(
        key=FIELD_PUMP_SPEED,
        translation_key="pump",
        device_class=BinarySensorDeviceClass.RUNNING,
        is_on_fn=lambda data: (data.get(FIELD_PUMP_SPEED) or 0) > 0,
    ),
    IntergasXtendBinarySensorEntityDescription(
        key=f"{FIELD_HEATPUMP_MODE}_enabled",
        translation_key="heatpump_active",
        device_class=BinarySensorDeviceClass.POWER,
        # Heatpump mode 254 means Off; any other value means it is active
        is_on_fn=lambda data: data.get(FIELD_HEATPUMP_MODE) not in (HEATPUMP_MODE_OFF, None),
    ),
    IntergasXtendBinarySensorEntityDescription(
        key="compressor_running",
        translation_key="compressor_running",
        device_class=BinarySensorDeviceClass.RUNNING,
        bit_field=FIELD_SYSTEM_IO_FLAGS,
        bit=5,
    ),
    IntergasXtendBinarySensorEntityDescription(
        key="ch_pump",
        translation_key="ch_pump",
        device_class=BinarySensorDeviceClass.RUNNING,
        bit_field=FIELD_SYSTEM_IO_FLAGS,
        bit=1,
    ),
    IntergasXtendBinarySensorEntityDescription(
        key="dhw_pump",
        translation_key="dhw_pump",
        device_class=BinarySensorDeviceClass.RUNNING,
        bit_field=FIELD_SYSTEM_IO_FLAGS,
        bit=0,
    ),
    IntergasXtendBinarySensorEntityDescription(
        key="silent_mode",
        translation_key="silent_mode",
        bit_field=FIELD_STATUS_FLAGS,
        bit=3,
    ),
    IntergasXtendBinarySensorEntityDescription(
        key="heat_demand_heat_pump",
        translation_key="heat_demand_heat_pump",
        device_class=BinarySensorDeviceClass.HEAT,
        bit_field=FIELD_BIVALENT_FLAGS,
        bit=7,
    ),
    IntergasXtendBinarySensorEntityDescription(
        key="heat_demand_boiler",
        translation_key="heat_demand_boiler",
        device_class=BinarySensorDeviceClass.HEAT,
        bit_field=FIELD_BIVALENT_FLAGS,
        bit=8,
    ),
    IntergasXtendBinarySensorEntityDescription(
        key="defrost_active",
        translation_key="defrost_active",
        bit_field=FIELD_BIVALENT_FLAGS,
        bit=14,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: IntergasXtendConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up Intergas Xtend binary sensors."""
    coordinator = entry.runtime_data.coordinator

    async_add_entities(
        IntergasXtendBinarySensor(coordinator, entry.entry_id, description)
        for description in BINARY_SENSOR_DESCRIPTIONS
    )


class IntergasXtendBinarySensor(CoordinatorEntity, BinarySensorEntity):
    """Representation of an Intergas Xtend binary sensor."""

    def __init__(
        self, coordinator, entry_id, description: IntergasXtendBinarySensorEntityDescription
    ):
        """Initialize the binary sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{entry_id}_{description.key}"
        self._entry_id = entry_id
        self._attr_has_entity_name = True

    @property
    def device_info(self) -> DeviceInfo:
        """Return device information."""
        coordinator_info = getattr(self.coordinator, "device_info", None)
        if isinstance(coordinator_info, dict):
            return coordinator_info
        return device_info(self._entry_id)

    @property
    def is_on(self):
        """Return true if the binary sensor is on."""
        if self.entity_description.key == "data_watchdog":
            last_success = getattr(self.coordinator, "last_success_monotonic", None)
            if last_success is None or not self.coordinator.last_update_success:
                return False
            watchdog_seconds = getattr(self.coordinator, "scan_interval", 120) * 3
            return time.monotonic() - last_success <= watchdog_seconds
        if not self.coordinator.data:
            return None
        if self.entity_description.bit_field is not None and self.entity_description.bit is not None:
            raw = self.coordinator.data.get(self.entity_description.bit_field)
            if not isinstance(raw, int) or raw == 32767:
                return None
            return bool((raw >> self.entity_description.bit) & 1)
        is_on_fn = self.entity_description.is_on_fn
        if is_on_fn is not None:
            return is_on_fn(self.coordinator.data)
        return None
