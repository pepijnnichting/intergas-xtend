"""Sensor platform for Intergas Xtend integration."""
import logging
from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    EntityCategory,
    PERCENTAGE,
    UnitOfEnergy,
    UnitOfFrequency,
    UnitOfPower,
    UnitOfPressure,
    UnitOfTemperature,
    UnitOfTime,
    UnitOfVolume,
    UnitOfVolumeFlowRate,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import IntergasXtendConfigEntry

from .const import (
    XTEND_UNAVAILABLE,
    FIELD_ROOM_TEMP,
    FIELD_OUTDOOR_TEMP,
    FIELD_HP_SUPPLY_TEMP,
    FIELD_HP_RETURN_TEMP,
    FIELD_BOILER_TEMP,
    FIELD_BOILER_CH_SETPOINT,
    FIELD_BOILER_SUPPLY_TEMP,
    FIELD_BOILER_RETURN_TEMP,
    FIELD_BOILER_DHW_TEMP,
    FIELD_BOILER_DHW_SETPOINT,
    FIELD_XTORE_HOT_TEMP,
    FIELD_SETPOINT,
    FIELD_REQUESTED_TEMP,
    FIELD_SUCTION_LINE_GAS_TEMP,
    FIELD_CONDENSER_GAS_TEMP,
    FIELD_CONDENSER_LIQUID_TEMP,
    FIELD_SUCTION_LINE_OVERHEAT_TEMP,
    FIELD_DISCHARGE_OVERHEAT_TEMP,
    FIELD_SUBCOOLING_TEMP,
    FIELD_COIL_TEMP,
    FIELD_PRESSURE,
    FIELD_FLOW_RATE,
    FIELD_BOILER_DHW_FLOW_RATE,
    FIELD_HP_SUCTION_PRESSURE,
    FIELD_HP_DISCHARGE_PRESSURE,
    FIELD_HP_POWER_THERMAL,
    FIELD_BOILER_POWER_THERMAL,
    FIELD_POWER_ELECTRIC,
    FIELD_COP,
    FIELD_COMPRESSOR_FREQUENCY,
    FIELD_ENERGY_THERMAL_HEATING,
    FIELD_ENERGY_ELECTRIC_HEATING,
    FIELD_ENERGY_THERMAL_BOILER,
    FIELD_ENERGY_THERMAL_DHW,
    FIELD_ENERGY_THERMAL_COOLING,
    FIELD_ENERGY_ELECTRIC_DHW,
    FIELD_DHW_GAS_METER,
    FIELD_DHW_COLD_TEMP,
    FIELD_DHW_PREHEAT_TEMP,
    FIELD_DHW_FLOW_RATE,
    FIELD_DHW_PUMP_SPEED,
    FIELD_DHW_POWER_THERMAL,
    FIELD_MODULATION,
    FIELD_SYSTEM_STATUS,
    FIELD_HEATPUMP_MODE,
    FIELD_ERROR_CODE,
    FIELD_NOTIFICATION_CODE,
    FIELD_LOCKOUT_CODE,
    FIELD_BOILER_FAULT_CODE,
    FIELD_HEATING_HOURS,
    FIELD_COOLING_HOURS,
    FIELD_DHW_HOURS,
    FIELD_DHW_STARTS,
    FIELD_HP_POWERON_HOURS,
    FIELD_HP_POWER_CYCLES,
    FIELD_HP_COMPRESSOR_STARTS,
    FIELD_HP_DEFROST_CYCLES,
    FIELD_BOILER_CH_HOURS,
    FIELD_BOILER_DHW_HOURS,
    FIELD_BOILER_STARTS,
    FIELD_BOILER_FLAME_LOSS,
    FIELD_BOILER_IGNITION_FAILS,
    FIELD_SOFTWARE_VERSION,
    FIELD_REQUESTED_COMPRESSOR_FREQUENCY,
    FIELD_FAN_2_SPEED,
    FIELD_HEATPUMP_BLOCK_REASON,
    FIELD_SYSTEM_SUPPLY_TEMP,
    FIELD_SYSTEM_SUPPLY_SETPOINT,
    FIELD_DHW_AVAILABLE_VOLUME,
    FIELD_DHW_ACTUAL_TEMP,
    FIELD_DHW_AVAILABLE,
    FIELD_DHW_VOLUME,
    FIELD_DHW_STATE,
    FIELD_WATER_PUMP_HOURS,
    FIELD_CRANK_HEATER_HOURS,
    FIELD_BASE_PAN_HEATER_HOURS,
    FIELD_WATER_PUMP_STARTS,
    FIELD_CRANK_HEATER_STARTS,
    FIELD_BASE_PAN_HEATER_STARTS,
)
from .entity import device_info

_LOGGER = logging.getLogger(__name__)

# Coordinator handles all data updates centrally
PARALLEL_UPDATES = 0

# ---------------------------------------------------------------------------
# Enum → human-readable string mappings
# ---------------------------------------------------------------------------

_SYSTEM_STATUS: dict[int, str] = {
    0: "monitor_lockout",  1: "pump_venting",    2: "service",
    3: "defrost",          4: "hot_water",        5: "heating_comfort",
    6: "heating_eco",      7: "cooling",          8: "hot_water_hx",
    9: "floor_heating",   12: "anti_freeze",     13: "pump_maintenance",
    14: "idle",          255: "standby",
}

_HEATPUMP_MODE: dict[int, str] = {
    0: "hot_water", 1: "heating", 2: "cooling",
    253: "pumpdown", 254: "off", 255: "undefined",
}

_DHW_STATE: dict[int, str] = {
    0: "idle",
    1: "starting",
    3: "active",
    7: "suspended",
    8: "reclaim",
    9: "post_run",
}

_ERROR_CODES: dict[int, str] = {
    0: "None", 255: "No Error", 65535: "Unconnected",
    1: "Defrost Failed",                2: "Low Pressure",
    3: "High Pressure",                 4: "Compressor Outside Range",
    5: "Exhaust Temp Too High",         6: "Condenser Temp Too High",
    7: "Outdoor Unit Auto Restart",     8: "Outdoor Unit Locked",
    9: "Outdoor Unit Control Guard",   10: "Water Flow Too Low",
    11: "Water Flow Too Low (Defrost)", 12: "Condenser Gas Too Low",
    13: "No Outdoor Sensor",           14: "Pumpdown Failed",
    15: "DSH Too Low",                 16: "SSH Too Low",
    17: "SSH Too High",                18: "Cooling Mode Temps",
    19: "Condenser Liquid Sensor",     20: "Water Inlet Sensor",
    21: "Water Outlet Sensor",         22: "Refrigerant Liquid Sensor",
    23: "Refrigerant Gas Sensor",     128: "AC Bus Voltage High",
    129: "AC Bus Voltage Low",        130: "DC Bus Overvoltage",
    131: "Compressor Overcurrent (HW)", 132: "Compressor Overcurrent (FW)",
    133: "AC Input Overcurrent (HW)",  134: "AC Input Overcurrent (FW)",
    135: "Compressor Current Overload", 136: "Phase Loss",
    137: "IPM Temp Protection",        138: "Outdoor DC Fan Fault",
    139: "Suction Temp Sensor",        140: "Discharge Temp Sensor",
    141: "Coil Temp Sensor",           142: "Ambient Temp Sensor",
    143: "Discharge Temp High",        144: "Condensing Temp High",
    145: "Outdoor-Indoor Comms Error", 146: "DC Bus Undervoltage",
}

_NOTIFICATION_CODES: dict[int, str] = {
    255: "None",              0: "Parameter Out of Bounds",
    1: "Low Pressure",        2: "No Pressure",
    8: "Heatpump Fault",      9: "Heatpump Phase Select",
    10: "Heatpump Remote Off", 11: "Heatpump Failed",
    12: "kWh Meter",          13: "Condenser Overheat",
    14: "Room Thermostat Failed", 15: "Crank Heater",
    16: "Water Temp Sensors", 18: "EEPROM Broken",
    19: "BMM Broken",         20: "No Flow DHW Circuit",
    21: "No Flow CH Circuit", 22: "Flow Control Disabled",
    23: "Commissioning Low Flow", 26: "RTC Time Invalid",
    27: "RTC Clock",          31: "Unknown",
    32: "Defrost Timeout",    33: "Defrost Monitor Timeout",
    37: "HP Return Sensor",   38: "HP Supply Sensor",
    39: "System Supply Sensor", 40: "Outdoor Sensor",
    41: "Condenser Liquid Sensor", 42: "Condenser Gas Sensor",
    46: "Boiler Return Sensor", 47: "Boiler Supply Sensor",
    48: "Boiler Flow Too High", 49: "Boiler Flow Too Low",
    50: "Boiler Flow Reversed", 51: "Boiler Fault",
    52: "Boiler OpenTherm Fault", 53: "Boiler Max Setting",
    54: "Boiler No CH Response", 60: "Thermostat Version",
    73: "Refrigerant Low",
}

# ---------------------------------------------------------------------------
# Value helper functions
# ---------------------------------------------------------------------------

def _temp(data: dict, key: str) -> float | None:
    """Temperature in °C (int16 ×0.01); None when unavailable (32767)."""
    raw = data.get(key)
    if raw is None or raw == XTEND_UNAVAILABLE:
        return None
    if not isinstance(raw, int | float) or not -4000 <= raw <= 15000:
        return None
    return round(raw * 0.01, 2)


def _int16(data: dict, key: str, factor: float) -> float | None:
    """Scaled int16 value; None when unavailable (32767)."""
    raw = data.get(key)
    if raw is None or raw == XTEND_UNAVAILABLE:
        return None
    if not isinstance(raw, int | float) or not -100000 <= raw <= 1000000:
        return None
    return round(raw * factor, 2)


def _scale(data: dict, key: str, factor: float, precision: int = 2) -> float | None:
    """Scale a raw value without applying the int16 unavailable sentinel logic."""
    raw = data.get(key)
    if raw is None:
        return None
    if not isinstance(raw, int | float) or not -100000000 <= raw <= 100000000:
        return None
    return round(raw * factor, precision)


def _decode(data: dict, key: str, mapping: dict) -> str | None:
    """Decode an integer enum field to a human-readable string."""
    raw = data.get(key)
    if raw is None:
        return None
    return mapping.get(raw, f"Unknown ({raw})")


def _decode_enum(data: dict, key: str, mapping: dict) -> str | None:
    """Decode an integer enum field to a translation-key slug; None for unknown values."""
    raw = data.get(key)
    if raw is None:
        return None
    return mapping.get(raw)


def _total_cop(data: dict, generated_key: str, used_key: str) -> float | None:
    """Calculate COP from cumulative generated and electric-energy totals."""
    generated = data.get(generated_key)
    used = data.get(used_key)
    if not isinstance(generated, int) or not isinstance(used, int):
        return None
    if XTEND_UNAVAILABLE in (generated, used) or used <= 0:
        return None
    return round(generated / used, 1)


def _delta_t(data: dict) -> float | None:
    """Supply minus return temperature in °C; None when either is unavailable."""
    supply = _temp(data, FIELD_HP_SUPPLY_TEMP)
    ret = _temp(data, FIELD_HP_RETURN_TEMP)
    if supply is None or ret is None:
        return None
    return round(supply - ret, 2)


# ---------------------------------------------------------------------------
# Entity descriptions
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class IntergasXtendSensorEntityDescription(SensorEntityDescription):
    """Sensor description with a value extraction function."""

    value_fn: Callable[[dict], object] | None = None


SENSOR_DESCRIPTIONS: tuple[IntergasXtendSensorEntityDescription, ...] = (
    # --- Temperatures -------------------------------------------------------
    IntergasXtendSensorEntityDescription(
        key=FIELD_ROOM_TEMP,
        translation_key="room_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: _temp(data, FIELD_ROOM_TEMP),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_OUTDOOR_TEMP,
        translation_key="outdoor_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: _temp(data, FIELD_OUTDOOR_TEMP),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_HP_SUPPLY_TEMP,
        translation_key="heating_supply_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: _temp(data, FIELD_HP_SUPPLY_TEMP),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_HP_RETURN_TEMP,
        translation_key="heating_return_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: _temp(data, FIELD_HP_RETURN_TEMP),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_BOILER_TEMP,
        translation_key="boiler_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: _temp(data, FIELD_BOILER_TEMP),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_BOILER_CH_SETPOINT,
        translation_key="boiler_ch_setpoint_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: _temp(data, FIELD_BOILER_CH_SETPOINT),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_BOILER_SUPPLY_TEMP,
        translation_key="boiler_supply_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: _temp(data, FIELD_BOILER_SUPPLY_TEMP),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_BOILER_RETURN_TEMP,
        translation_key="boiler_return_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: _temp(data, FIELD_BOILER_RETURN_TEMP),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_BOILER_DHW_TEMP,
        translation_key="hot_water_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: _temp(data, FIELD_BOILER_DHW_TEMP),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_BOILER_DHW_SETPOINT,
        translation_key="hot_water_setpoint",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: _temp(data, FIELD_BOILER_DHW_SETPOINT),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_SETPOINT,
        translation_key="temperature_setpoint",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: _temp(data, FIELD_SETPOINT),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_REQUESTED_TEMP,
        translation_key="requested_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: _temp(data, FIELD_REQUESTED_TEMP),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_SUCTION_LINE_GAS_TEMP,
        translation_key="suction_line_gas_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        entity_registry_enabled_default=False,
        value_fn=lambda data: _temp(data, FIELD_SUCTION_LINE_GAS_TEMP),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_CONDENSER_GAS_TEMP,
        translation_key="condenser_gas_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        entity_registry_enabled_default=False,
        value_fn=lambda data: _temp(data, FIELD_CONDENSER_GAS_TEMP),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_CONDENSER_LIQUID_TEMP,
        translation_key="condenser_liquid_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        entity_registry_enabled_default=False,
        value_fn=lambda data: _temp(data, FIELD_CONDENSER_LIQUID_TEMP),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_SUCTION_LINE_OVERHEAT_TEMP,
        translation_key="suction_line_overheat_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        entity_registry_enabled_default=False,
        value_fn=lambda data: _temp(data, FIELD_SUCTION_LINE_OVERHEAT_TEMP),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_DISCHARGE_OVERHEAT_TEMP,
        translation_key="discharge_overheat_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        entity_registry_enabled_default=False,
        value_fn=lambda data: _temp(data, FIELD_DISCHARGE_OVERHEAT_TEMP),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_SUBCOOLING_TEMP,
        translation_key="subcooling_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        entity_registry_enabled_default=False,
        value_fn=lambda data: _temp(data, FIELD_SUBCOOLING_TEMP),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_COIL_TEMP,
        translation_key="coil_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        entity_registry_enabled_default=False,
        value_fn=lambda data: _temp(data, FIELD_COIL_TEMP),
    ),
    IntergasXtendSensorEntityDescription(
        key="delta_t",
        translation_key="delta_t",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=_delta_t,
    ),
    # --- Pressure / Flow ----------------------------------------------------
    IntergasXtendSensorEntityDescription(
        key=FIELD_PRESSURE,
        translation_key="water_pressure",
        native_unit_of_measurement=UnitOfPressure.BAR,
        device_class=SensorDeviceClass.PRESSURE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda data: _int16(data, FIELD_PRESSURE, 0.01),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_FLOW_RATE,
        translation_key="flow_rate",
        native_unit_of_measurement=UnitOfVolumeFlowRate.LITERS_PER_MINUTE,
        device_class=SensorDeviceClass.VOLUME_FLOW_RATE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: _int16(data, FIELD_FLOW_RATE, 0.01),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_BOILER_DHW_FLOW_RATE,
        translation_key="boiler_hot_water_flow_rate",
        native_unit_of_measurement=UnitOfVolumeFlowRate.LITERS_PER_MINUTE,
        device_class=SensorDeviceClass.VOLUME_FLOW_RATE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: _int16(data, FIELD_BOILER_DHW_FLOW_RATE, 0.01),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_HP_SUCTION_PRESSURE,
        translation_key="heatpump_suction_pressure",
        native_unit_of_measurement=UnitOfPressure.BAR,
        device_class=SensorDeviceClass.PRESSURE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        entity_registry_enabled_default=False,
        value_fn=lambda data: _int16(data, FIELD_HP_SUCTION_PRESSURE, 0.01),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_HP_DISCHARGE_PRESSURE,
        translation_key="heatpump_discharge_pressure",
        native_unit_of_measurement=UnitOfPressure.BAR,
        device_class=SensorDeviceClass.PRESSURE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        entity_registry_enabled_default=False,
        value_fn=lambda data: _int16(data, FIELD_HP_DISCHARGE_PRESSURE, 0.01),
    ),
    # --- Power --------------------------------------------------------------
    IntergasXtendSensorEntityDescription(
        key=FIELD_HP_POWER_THERMAL,
        translation_key="hp_thermal_power",
        native_unit_of_measurement=UnitOfPower.KILO_WATT,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda data: _int16(data, FIELD_HP_POWER_THERMAL, 0.001),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_BOILER_POWER_THERMAL,
        translation_key="boiler_thermal_power",
        native_unit_of_measurement=UnitOfPower.KILO_WATT,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda data: _int16(data, FIELD_BOILER_POWER_THERMAL, 0.001),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_POWER_ELECTRIC,
        translation_key="electric_power",
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda data: _int16(data, FIELD_POWER_ELECTRIC, 1.0),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_COP,
        translation_key="cop",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: round(data[FIELD_COP] * 0.1, 1)
        if data.get(FIELD_COP) is not None
        else None,
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_COMPRESSOR_FREQUENCY,
        translation_key="compressor_frequency",
        native_unit_of_measurement=UnitOfFrequency.HERTZ,
        device_class=SensorDeviceClass.FREQUENCY,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        entity_registry_enabled_default=False,
        value_fn=lambda data: _int16(data, FIELD_COMPRESSOR_FREQUENCY, 0.01),
    ),
    # --- Energy totals ------------------------------------------------------
    IntergasXtendSensorEntityDescription(
        key=FIELD_ENERGY_THERMAL_HEATING,
        translation_key="thermal_energy_heating",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda data: data.get(FIELD_ENERGY_THERMAL_HEATING),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_ENERGY_ELECTRIC_HEATING,
        translation_key="electric_energy_heating",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda data: data.get(FIELD_ENERGY_ELECTRIC_HEATING),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_ENERGY_THERMAL_BOILER,
        translation_key="thermal_energy_boiler",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda data: data.get(FIELD_ENERGY_THERMAL_BOILER),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_ENERGY_THERMAL_DHW,
        translation_key="thermal_energy_dhw",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda data: data.get(FIELD_ENERGY_THERMAL_DHW),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_ENERGY_THERMAL_COOLING,
        translation_key="thermal_energy_cooling",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda data: data.get(FIELD_ENERGY_THERMAL_COOLING),
    ),
    IntergasXtendSensorEntityDescription(
        key="cop_total_heating",
        translation_key="cop_total_heating",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda data: _total_cop(
            data,
            FIELD_ENERGY_THERMAL_HEATING,
            FIELD_ENERGY_ELECTRIC_HEATING,
        ),
    ),
    IntergasXtendSensorEntityDescription(
        key="cop_total_dhw",
        translation_key="cop_total_dhw",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda data: _total_cop(
            data,
            FIELD_ENERGY_THERMAL_DHW,
            FIELD_ENERGY_ELECTRIC_DHW,
        ),
    ),
    # --- Xtore domestic hot water tank (optional — disabled by default) -----
    # All fields return 32767 (unavailable) when the Xtore is not connected.
    IntergasXtendSensorEntityDescription(
        key=FIELD_XTORE_HOT_TEMP,
        translation_key="tank_hot_water_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: _temp(data, FIELD_XTORE_HOT_TEMP),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_DHW_PREHEAT_TEMP,
        translation_key="dhw_preheat_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: _temp(data, FIELD_DHW_PREHEAT_TEMP),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_DHW_COLD_TEMP,
        translation_key="cold_water_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: _temp(data, FIELD_DHW_COLD_TEMP),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_DHW_FLOW_RATE,
        translation_key="dhw_flow_rate",
        native_unit_of_measurement=UnitOfVolumeFlowRate.LITERS_PER_MINUTE,
        device_class=SensorDeviceClass.VOLUME_FLOW_RATE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: _int16(data, FIELD_DHW_FLOW_RATE, 0.01),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_DHW_PUMP_SPEED,
        translation_key="dhw_pump_speed",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda data: _int16(data, FIELD_DHW_PUMP_SPEED, 0.01),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_DHW_POWER_THERMAL,
        translation_key="dhw_thermal_power",
        native_unit_of_measurement=UnitOfPower.KILO_WATT,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda data: _int16(data, FIELD_DHW_POWER_THERMAL, 0.001),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_DHW_ACTUAL_TEMP,
        translation_key="dhw_actual_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        entity_registry_enabled_default=False,
        value_fn=lambda data: _temp(data, FIELD_DHW_ACTUAL_TEMP),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_DHW_AVAILABLE,
        translation_key="dhw_available",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        entity_registry_enabled_default=False,
        value_fn=lambda data: _int16(data, FIELD_DHW_AVAILABLE, 0.01),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_DHW_VOLUME,
        translation_key="dhw_volume",
        native_unit_of_measurement=UnitOfVolume.LITERS,
        device_class=SensorDeviceClass.VOLUME_STORAGE,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.get(FIELD_DHW_VOLUME),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_DHW_STATE,
        translation_key="dhw_state",
        device_class=SensorDeviceClass.ENUM,
        options=list(_DHW_STATE.values()),
        entity_registry_enabled_default=False,
        value_fn=lambda data: _decode_enum(data, FIELD_DHW_STATE, _DHW_STATE),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_ENERGY_ELECTRIC_DHW,
        translation_key="electric_energy_dhw",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.get(FIELD_ENERGY_ELECTRIC_DHW),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_DHW_GAS_METER,
        translation_key="hot_water_gas_meter",
        native_unit_of_measurement=UnitOfVolume.CUBIC_METERS,
        device_class=SensorDeviceClass.GAS,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=4,
        value_fn=lambda data: _scale(data, FIELD_DHW_GAS_METER, 0.0001, 4),
    ),
    # --- Status / mode enums ------------------------------------------------
    IntergasXtendSensorEntityDescription(
        key=FIELD_SYSTEM_STATUS,
        translation_key="system_status",
        device_class=SensorDeviceClass.ENUM,
        options=list(_SYSTEM_STATUS.values()),
        value_fn=lambda data: _decode_enum(data, FIELD_SYSTEM_STATUS, _SYSTEM_STATUS),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_HEATPUMP_MODE,
        translation_key="heatpump_mode",
        device_class=SensorDeviceClass.ENUM,
        options=list(_HEATPUMP_MODE.values()),
        value_fn=lambda data: _decode_enum(data, FIELD_HEATPUMP_MODE, _HEATPUMP_MODE),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_MODULATION,
        translation_key="boiler_modulation",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda data: _int16(data, FIELD_MODULATION, 0.01),
    ),
    # --- Diagnostics (disabled by default) ----------------------------------
    IntergasXtendSensorEntityDescription(
        key=FIELD_ERROR_CODE,
        translation_key="error_code",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: _decode(data, FIELD_ERROR_CODE, _ERROR_CODES),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_NOTIFICATION_CODE,
        translation_key="notification_code",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: _decode(data, FIELD_NOTIFICATION_CODE, _NOTIFICATION_CODES),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_LOCKOUT_CODE,
        translation_key="lockout_code",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: (
            None
            if data.get(FIELD_LOCKOUT_CODE) in (None, 255, XTEND_UNAVAILABLE)
            else f"F{int(data[FIELD_LOCKOUT_CODE]):03d}"
        ),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_BOILER_FAULT_CODE,
        translation_key="boiler_fault_code",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: (
            None
            if data.get(FIELD_BOILER_FAULT_CODE) in (None, 0, XTEND_UNAVAILABLE)
            else str(data[FIELD_BOILER_FAULT_CODE])
        ),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_HEATING_HOURS,
        translation_key="heating_hours",
        native_unit_of_measurement=UnitOfTime.HOURS,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.get(FIELD_HEATING_HOURS),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_HP_POWERON_HOURS,
        translation_key="power_on_hours",
        native_unit_of_measurement=UnitOfTime.HOURS,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.get(FIELD_HP_POWERON_HOURS),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_COOLING_HOURS,
        translation_key="cooling_hours",
        native_unit_of_measurement=UnitOfTime.HOURS,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.get(FIELD_COOLING_HOURS),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_DHW_HOURS,
        translation_key="dhw_hours",
        native_unit_of_measurement=UnitOfTime.HOURS,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.get(FIELD_DHW_HOURS),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_DHW_STARTS,
        translation_key="hot_water_starts",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.get(FIELD_DHW_STARTS),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_HP_POWER_CYCLES,
        translation_key="power_cycles",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.get(FIELD_HP_POWER_CYCLES),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_HP_COMPRESSOR_STARTS,
        translation_key="compressor_starts",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.get(FIELD_HP_COMPRESSOR_STARTS),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_HP_DEFROST_CYCLES,
        translation_key="defrost_cycles",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.get(FIELD_HP_DEFROST_CYCLES),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_BOILER_CH_HOURS,
        translation_key="boiler_heating_hours",
        native_unit_of_measurement=UnitOfTime.HOURS,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.get(FIELD_BOILER_CH_HOURS),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_BOILER_DHW_HOURS,
        translation_key="boiler_hot_water_hours",
        native_unit_of_measurement=UnitOfTime.HOURS,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.get(FIELD_BOILER_DHW_HOURS),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_BOILER_STARTS,
        translation_key="boiler_starts",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.get(FIELD_BOILER_STARTS),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_BOILER_FLAME_LOSS,
        translation_key="boiler_flame_loss_count",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.get(FIELD_BOILER_FLAME_LOSS),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_BOILER_IGNITION_FAILS,
        translation_key="boiler_ignition_fail_count",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.get(FIELD_BOILER_IGNITION_FAILS),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_SOFTWARE_VERSION,
        translation_key="software_version",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.get(FIELD_SOFTWARE_VERSION),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_REQUESTED_COMPRESSOR_FREQUENCY,
        translation_key="requested_compressor_frequency",
        native_unit_of_measurement=UnitOfFrequency.HERTZ,
        device_class=SensorDeviceClass.FREQUENCY,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: _int16(data, FIELD_REQUESTED_COMPRESSOR_FREQUENCY, 0.01),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_FAN_2_SPEED,
        translation_key="fan_2_speed",
        native_unit_of_measurement="rpm",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.get(FIELD_FAN_2_SPEED),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_HEATPUMP_BLOCK_REASON,
        translation_key="heatpump_block_reason",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: (
            None
            if data.get(FIELD_HEATPUMP_BLOCK_REASON) in (None, 0, XTEND_UNAVAILABLE)
            else str(data[FIELD_HEATPUMP_BLOCK_REASON])
        ),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_SYSTEM_SUPPLY_TEMP,
        translation_key="system_supply_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: _temp(data, FIELD_SYSTEM_SUPPLY_TEMP),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_SYSTEM_SUPPLY_SETPOINT,
        translation_key="system_supply_setpoint",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: _temp(data, FIELD_SYSTEM_SUPPLY_SETPOINT),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_DHW_AVAILABLE_VOLUME,
        translation_key="dhw_available_volume",
        native_unit_of_measurement=UnitOfVolume.LITERS,
        device_class=SensorDeviceClass.VOLUME_STORAGE,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: _scale(data, FIELD_DHW_AVAILABLE_VOLUME, 0.01, 2),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_WATER_PUMP_HOURS,
        translation_key="water_pump_hours",
        native_unit_of_measurement=UnitOfTime.HOURS,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.get(FIELD_WATER_PUMP_HOURS),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_CRANK_HEATER_HOURS,
        translation_key="crank_heater_hours",
        native_unit_of_measurement=UnitOfTime.HOURS,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.get(FIELD_CRANK_HEATER_HOURS),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_BASE_PAN_HEATER_HOURS,
        translation_key="base_pan_heater_hours",
        native_unit_of_measurement=UnitOfTime.HOURS,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.get(FIELD_BASE_PAN_HEATER_HOURS),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_WATER_PUMP_STARTS,
        translation_key="water_pump_starts",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.get(FIELD_WATER_PUMP_STARTS),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_CRANK_HEATER_STARTS,
        translation_key="crank_heater_starts",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.get(FIELD_CRANK_HEATER_STARTS),
    ),
    IntergasXtendSensorEntityDescription(
        key=FIELD_BASE_PAN_HEATER_STARTS,
        translation_key="base_pan_heater_starts",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.get(FIELD_BASE_PAN_HEATER_STARTS),
    ),
    IntergasXtendSensorEntityDescription(
        key="api_response_time",
        translation_key="api_response_time",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        device_class=SensorDeviceClass.DURATION,
        suggested_display_precision=1,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: None,
    ),
    IntergasXtendSensorEntityDescription(
        key="valid_field_count",
        translation_key="valid_field_count",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: None,
    ),
    IntergasXtendSensorEntityDescription(
        key="skipped_field_count",
        translation_key="skipped_field_count",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: None,
    ),
    IntergasXtendSensorEntityDescription(
        key="consecutive_failures",
        translation_key="consecutive_failures",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: None,
    ),
)


XTORE_FIELDS = {
    FIELD_XTORE_HOT_TEMP,
    FIELD_DHW_PREHEAT_TEMP,
    FIELD_DHW_COLD_TEMP,
    FIELD_DHW_FLOW_RATE,
    FIELD_DHW_PUMP_SPEED,
    FIELD_DHW_POWER_THERMAL,
}


def sensor_descriptions_for_data(data: dict) -> tuple[IntergasXtendSensorEntityDescription, ...]:
    """Create standard sensors and only available Xtore sensors."""
    return tuple(
        description
        for description in SENSOR_DESCRIPTIONS
        if description.key not in XTORE_FIELDS
        or (
            data.get(description.key) is not None
            and data.get(description.key) != XTEND_UNAVAILABLE
        )
    )


async def async_setup_entry(
    hass: HomeAssistant, entry: IntergasXtendConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up the Intergas Xtend sensors."""
    coordinator = entry.runtime_data.coordinator
    descriptions = sensor_descriptions_for_data(coordinator.data or {})
    async_add_entities(
        IntergasXtendSensor(coordinator, entry.entry_id, description)
        for description in descriptions
    )



class IntergasXtendSensor(CoordinatorEntity, SensorEntity):
    """Representation of an Intergas Xtend sensor."""

    def __init__(
        self,
        coordinator,
        entry_id: str,
        description: IntergasXtendSensorEntityDescription,
    ) -> None:
        """Initialize the sensor."""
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
    def native_value(self):
        """Return the sensor value."""
        key = self.entity_description.key
        if key == "api_response_time":
            return getattr(self.coordinator, "last_response_time_ms", None)
        if key == "valid_field_count":
            api = getattr(self.coordinator, "api", None)
            return getattr(api, "valid_field_count", None)
        if key == "skipped_field_count":
            api = getattr(self.coordinator, "api", None)
            return len(getattr(api, "skipped_fields", ()))
        if key == "consecutive_failures":
            return getattr(self.coordinator, "failures", 0)
        if not self.coordinator.data:
            return None
        value_fn = self.entity_description.value_fn
        if value_fn is not None:
            return value_fn(self.coordinator.data)
        return None
