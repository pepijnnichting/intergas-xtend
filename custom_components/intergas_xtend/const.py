"""Constants for the Intergas Xtend integration."""

DOMAIN = "intergas_xtend"
MANUFACTURER = "Intergas"

# Default values
# The Xtend operates as a WiFi Access Point; its IP is always 10.20.30.1
DEFAULT_HOST = "10.20.30.1"
DEFAULT_PORT = 80
DEFAULT_TIMEOUT = 5  # seconds
# Keep <=300 s - the Xtend AP disconnects on inactivity.
# 5 s polling is supported for users who want near-real-time updates.
MIN_SCAN_INTERVAL = 5
MAX_SCAN_INTERVAL = 300
DEFAULT_SCAN_INTERVAL = 60  # seconds

# Config flow keys
CONF_HOST = "host"
CONF_PORT = "port"
CONF_SCAN_INTERVAL = "scan_interval"

# ---------------------------------------------------------------------------
# API field codes — hex keys in the {"stats": {...}} response from:
#   GET /api/stats/values?fields=<comma-separated hex codes>
# Source: https://github.com/DSchoutsen/HA_connection_Xtend
#
# int16 fields return 32767 (0x7FFF) when the reading is unavailable.
# ---------------------------------------------------------------------------
XTEND_UNAVAILABLE = 32767

# Temperatures (int16, °C, ×0.01)
FIELD_ROOM_TEMP        = "79b3"   # room temperature
FIELD_OUTDOOR_TEMP     = "62d1"   # outdoor temperature
FIELD_HP_SUPPLY_TEMP   = "62e7"   # heating circuit water supply
FIELD_HP_RETURN_TEMP   = "6280"   # heating circuit water return
FIELD_BOILER_TEMP      = "7ee6"   # boiler temperature from Xtend screen-aligned code
FIELD_BOILER_CH_SETPOINT = "7e31"   # boiler CH setpoint temperature
FIELD_BOILER_SUPPLY_TEMP = "625b"   # boiler CH supply temperature
FIELD_BOILER_RETURN_TEMP = "7e81"   # boiler CH return temperature
FIELD_BOILER_DHW_TEMP  = "8edb"   # boiler hot water temperature via OpenTherm
FIELD_BOILER_DHW_SETPOINT = "8ecb"   # boiler hot water setpoint via OpenTherm
FIELD_SETPOINT         = "7921"   # room thermostat setpoint
FIELD_REQUESTED_TEMP   = "7767"   # calculated circuit target temperature
FIELD_SUCTION_LINE_GAS_TEMP = "6505"   # suction line gas temperature
FIELD_CONDENSER_GAS_TEMP = "6c26"   # condenser refrigerant gas temperature
FIELD_CONDENSER_LIQUID_TEMP = "6ceb"   # condenser refrigerant liquid temperature
FIELD_SUCTION_LINE_OVERHEAT_TEMP = "6cfb"   # suction line overheat temperature
FIELD_DISCHARGE_OVERHEAT_TEMP = "6c33"   # discharge overheat temperature
FIELD_SUBCOOLING_TEMP = "6c53"   # refrigerant subcooling temperature
FIELD_COIL_TEMP = "65c1"   # coil temperature

# Pressure / flow (int16)
FIELD_PRESSURE         = "7ed3"   # bar, ×0.01
FIELD_FLOW_RATE        = "629c"   # L/min, ×0.01
FIELD_BOILER_DHW_FLOW_RATE = "8e7f"   # boiler DHW flow rate, L/min, ×0.01
FIELD_HP_SUCTION_PRESSURE = "6579"   # heat pump suction pressure, bar, ×0.01
FIELD_HP_DISCHARGE_PRESSURE = "65b0"   # heat pump discharge pressure, bar, ×0.01

# Power (int16)
FIELD_HP_POWER_THERMAL     = "503e"   # heat pump thermal power, kW, ×0.001
FIELD_BOILER_POWER_THERMAL = "5088"   # gas boiler thermal power, kW, ×0.001
FIELD_POWER_ELECTRIC       = "50f2"   # total electric power, W (×1; 0.001 kW/unit = 1 W/unit)
FIELD_COP                  = "5041"   # current COP, uint8, ×0.1
FIELD_COMPRESSOR_FREQUENCY = "65a7"   # compressor frequency, Hz, ×0.01

# Cumulative energy (uint24, kWh, ×1 — no unavailable sentinel)
FIELD_ENERGY_THERMAL_HEATING  = "63f0"
FIELD_ENERGY_ELECTRIC_HEATING = "63b3"
FIELD_ENERGY_THERMAL_BOILER   = "63df"
FIELD_ENERGY_THERMAL_DHW      = "6339"   # domestic hot water energy
FIELD_ENERGY_THERMAL_COOLING  = "63e4"   # cooling energy
FIELD_ENERGY_ELECTRIC_DHW     = "6358"   # Xtore DHW electric energy
FIELD_DHW_GAS_METER           = "71aa"   # DHW gas meter, m³, ×0.0001

# Xtore domestic hot water tank (optional accessory — fields return 32767 when not connected)
FIELD_XTORE_HOT_TEMP     = "6269"   # hot water outlet of Xtore tank, °C, ×0.01
FIELD_DHW_COLD_TEMP      = "6256"   # cold water inlet to tank, °C, ×0.01
FIELD_DHW_PREHEAT_TEMP   = "628d"   # preheat / heat exchanger temp, °C, ×0.01
FIELD_DHW_FLOW_RATE      = "6290"   # DHW circuit flow rate, L/min, ×0.01
FIELD_DHW_PUMP_SPEED     = "622b"   # DHW pump modulation, %, ×0.01
FIELD_DHW_POWER_THERMAL  = "5092"   # DHW thermal power, kW, ×0.001

# Boiler OpenTherm modulation
FIELD_MODULATION = "84d1"   # int16, %, ×0.01

# Status / mode enums
FIELD_SYSTEM_STATUS  = "77dd"   # uint8
FIELD_HEATPUMP_MODE  = "777d"   # uint8
FIELD_BURNER_STATUS  = "7e7a"   # uint8, flag byte (non-zero = burner active)
FIELD_PUMP_SPEED     = "701b"   # uint16, rpm

# Diagnostics
FIELD_ERROR_CODE        = "4133"   # uint16
FIELD_NOTIFICATION_CODE = "7940"   # uint8
FIELD_LOCKOUT_CODE      = "7e2c"   # uint8
FIELD_BOILER_FAULT_CODE = "8439"   # OpenTherm boiler fault code
FIELD_DHW_ACTUAL_TEMP   = "610b"   # Xtore/heatpump DHW actual, °C ×0.01
FIELD_DHW_AVAILABLE     = "6115"   # DHW availability, % ×0.01
FIELD_DHW_VOLUME        = "61ba"   # tank volume, liters
FIELD_DHW_STATE         = "6117"   # DHW state enum
FIELD_SYSTEM_IO_FLAGS   = "77d2"   # system I/O bit field
FIELD_STATUS_FLAGS      = "77c3"   # status bit field
FIELD_BIVALENT_FLAGS    = "f9f2"   # bivalent/heat-demand bit field
FIELD_HEATING_HOURS     = "6ac5"   # uint24, hours
FIELD_COOLING_HOURS     = "6a78"   # uint24, hours
FIELD_DHW_HOURS         = "6a6c"   # uint24, hours
FIELD_DHW_STARTS        = "6a8d"   # uint24, starts
FIELD_HP_POWERON_HOURS  = "71a7"   # uint16, hours
FIELD_HP_POWER_CYCLES   = "7160"   # uint16
FIELD_HP_COMPRESSOR_STARTS = "6a8e"   # uint24, starts
FIELD_HP_DEFROST_CYCLES = "6a53"   # uint24, starts
FIELD_BOILER_CH_HOURS   = "8ef9"   # uint16, hours
FIELD_BOILER_DHW_HOURS  = "8e37"   # uint16, hours
FIELD_BOILER_STARTS     = "8e00"   # uint16, starts
FIELD_BOILER_FLAME_LOSS = "8e18"   # uint16, count
FIELD_BOILER_IGNITION_FAILS = "712c"   # uint16, count
FIELD_SOFTWARE_VERSION  = "47e0"   # bytes, version string
FIELD_REQUESTED_COMPRESSOR_FREQUENCY = "658a"  # requested compressor frequency, Hz ×0.01
FIELD_FAN_2_SPEED = "6c61"  # fan 2 speed, rpm
FIELD_HEATPUMP_BLOCK_REASON = "7fec"  # heat pump block reason enum
FIELD_SYSTEM_SUPPLY_TEMP = "621d"  # system CH supply temperature, °C ×0.01
FIELD_SYSTEM_SUPPLY_SETPOINT = "62ed"  # system CH supply setpoint, °C ×0.01
FIELD_DHW_AVAILABLE_VOLUME = "6101"  # available DHW volume, liters ×0.01
FIELD_WATER_PUMP_HOURS = "4e13"   # hours
FIELD_CRANK_HEATER_HOURS = "4eeb" # hours
FIELD_BASE_PAN_HEATER_HOURS = "4e3a" # hours
FIELD_WATER_PUMP_STARTS = "4a22"  # starts
FIELD_CRANK_HEATER_STARTS = "4a3c" # starts
FIELD_BASE_PAN_HEATER_STARTS = "4aeb" # starts

# All fields fetched in a single API call
ALL_FIELDS = ",".join([
    FIELD_ROOM_TEMP, FIELD_OUTDOOR_TEMP, FIELD_HP_SUPPLY_TEMP, FIELD_HP_RETURN_TEMP,
    FIELD_BOILER_TEMP, FIELD_BOILER_CH_SETPOINT, FIELD_BOILER_SUPPLY_TEMP, FIELD_BOILER_RETURN_TEMP,
    FIELD_BOILER_DHW_TEMP, FIELD_BOILER_DHW_SETPOINT, FIELD_SETPOINT, FIELD_REQUESTED_TEMP,
    FIELD_SUCTION_LINE_GAS_TEMP, FIELD_CONDENSER_GAS_TEMP, FIELD_CONDENSER_LIQUID_TEMP,
    FIELD_SUCTION_LINE_OVERHEAT_TEMP, FIELD_DISCHARGE_OVERHEAT_TEMP, FIELD_SUBCOOLING_TEMP, FIELD_COIL_TEMP,
    FIELD_PRESSURE, FIELD_FLOW_RATE,
    FIELD_BOILER_DHW_FLOW_RATE, FIELD_HP_SUCTION_PRESSURE, FIELD_HP_DISCHARGE_PRESSURE,
    FIELD_HP_POWER_THERMAL, FIELD_BOILER_POWER_THERMAL, FIELD_POWER_ELECTRIC, FIELD_COP,
    FIELD_COMPRESSOR_FREQUENCY,
    FIELD_ENERGY_THERMAL_HEATING, FIELD_ENERGY_ELECTRIC_HEATING, FIELD_ENERGY_THERMAL_BOILER,
    FIELD_ENERGY_THERMAL_DHW, FIELD_ENERGY_THERMAL_COOLING, FIELD_ENERGY_ELECTRIC_DHW, FIELD_DHW_GAS_METER,
    FIELD_XTORE_HOT_TEMP, FIELD_DHW_COLD_TEMP, FIELD_DHW_PREHEAT_TEMP, FIELD_DHW_FLOW_RATE,
    FIELD_DHW_PUMP_SPEED, FIELD_DHW_POWER_THERMAL,
    FIELD_DHW_ACTUAL_TEMP, FIELD_DHW_AVAILABLE, FIELD_DHW_VOLUME, FIELD_DHW_STATE,
    FIELD_REQUESTED_COMPRESSOR_FREQUENCY, FIELD_FAN_2_SPEED, FIELD_HEATPUMP_BLOCK_REASON,
    FIELD_SYSTEM_SUPPLY_TEMP, FIELD_SYSTEM_SUPPLY_SETPOINT, FIELD_DHW_AVAILABLE_VOLUME,
    FIELD_MODULATION,
    FIELD_SYSTEM_STATUS, FIELD_HEATPUMP_MODE, FIELD_BURNER_STATUS, FIELD_PUMP_SPEED,
    FIELD_ERROR_CODE, FIELD_NOTIFICATION_CODE,
    FIELD_LOCKOUT_CODE, FIELD_BOILER_FAULT_CODE,
    FIELD_SYSTEM_IO_FLAGS, FIELD_STATUS_FLAGS, FIELD_BIVALENT_FLAGS,
    FIELD_HEATING_HOURS, FIELD_COOLING_HOURS, FIELD_DHW_HOURS, FIELD_DHW_STARTS,
    FIELD_HP_POWERON_HOURS, FIELD_HP_POWER_CYCLES, FIELD_HP_COMPRESSOR_STARTS, FIELD_HP_DEFROST_CYCLES,
    FIELD_BOILER_CH_HOURS, FIELD_BOILER_DHW_HOURS, FIELD_BOILER_STARTS, FIELD_BOILER_FLAME_LOSS, FIELD_BOILER_IGNITION_FAILS,
    FIELD_WATER_PUMP_HOURS, FIELD_CRANK_HEATER_HOURS, FIELD_BASE_PAN_HEATER_HOURS,
    FIELD_WATER_PUMP_STARTS, FIELD_CRANK_HEATER_STARTS, FIELD_BASE_PAN_HEATER_STARTS,
    FIELD_SOFTWARE_VERSION,
])

# Extra fields introduced with Xtend firmware V1.31.
V131_EXTRA_FIELDS = (
    FIELD_REQUESTED_COMPRESSOR_FREQUENCY,
    FIELD_FAN_2_SPEED,
    FIELD_WATER_PUMP_STARTS,
    FIELD_CRANK_HEATER_STARTS,
    FIELD_BASE_PAN_HEATER_STARTS,
    FIELD_WATER_PUMP_HOURS,
    FIELD_CRANK_HEATER_HOURS,
    FIELD_BASE_PAN_HEATER_HOURS,
    FIELD_HEATPUMP_BLOCK_REASON,
    FIELD_SYSTEM_SUPPLY_TEMP,
    FIELD_SYSTEM_SUPPLY_SETPOINT,
    FIELD_BOILER_DHW_SETPOINT,
    FIELD_DHW_ACTUAL_TEMP,
    FIELD_DHW_AVAILABLE,
    FIELD_DHW_VOLUME,
    FIELD_DHW_AVAILABLE_VOLUME,
    FIELD_DHW_STATE,
)

# System status enum values (FIELD_SYSTEM_STATUS = "77dd")
# Used for HVAC action determination and binary sensor logic
SYSTEM_STATUS_HEATING  = {5, 6, 9}   # Heating Comfort, Eco, Floor Heating
SYSTEM_STATUS_TAPWATER = {4, 8}      # DHW, DHW via heat exchanger
SYSTEM_STATUS_COOLING  = {7}

# Heatpump mode enum (FIELD_HEATPUMP_MODE = "777d")
HEATPUMP_MODE_OFF = 254

