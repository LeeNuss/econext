"""Constants for the ecoNEXT integration."""

from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum

from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfEnergy,
    UnitOfPower,
    UnitOfTemperature,
    UnitOfTime,
)

DOMAIN = "econext"

# Platforms to set up
PLATFORMS: list[str] = [
    "binary_sensor",
    "button",
    "climate",
    "number",
    "select",
    "sensor",
    "switch",
]

# Configuration keys
CONF_HOST = "host"
CONF_PORT = "port"
CONF_THERMOSTAT_ENTITY = "thermostat_temperature_entity"

# Cooling controller option keys
CONF_COOLING_ENABLED = "cooling_enabled"
CONF_DEW_POINT_ENTITY = "cooling_dew_point_entity"
CONF_OEM_FLOW_ENTITY = "cooling_oem_flow_entity"
CONF_COOLING_CIRCUIT = "cooling_circuit"
DEFAULT_COOLING_CIRCUIT = 2

# Default values
DEFAULT_PORT = 8000

# API endpoints
API_ENDPOINT_PARAMETERS = "/api/parameters"
API_ENDPOINT_ALARMS = "/api/alarms"

# Update interval in seconds
UPDATE_INTERVAL = 10

# The gateway flags its data as not ready after a controller restart or while
# the controller does not answer, and keeps serving the last valid values.
# Entities stay available for this many seconds of that, so a single discarded
# poll (about ten seconds) does not make them flicker. It has to stay below the
# five minutes after which the gateway accepts a lasting cause as normal.
DATA_NOT_READY_GRACE = 120

# Writes requested within this window are sent to the gateway as one batch
# (one bus token hold). Long enough to catch service calls fired together,
# e.g. a schedule card copying a day, short enough to be unnoticeable.
WRITE_COALESCE_SECONDS = 0.1

# Device info
MANUFACTURER = "Plum"

# Enum mappings
FLAP_VALVE_STATE_MAPPING: dict[int, str] = {
    0: "ch",  # Central Heating
    3: "dhw",  # Domestic Hot Water
}

FLAP_VALVE_STATE_OPTIONS: list[str] = ["ch", "dhw"]

# Operating mode - API parameter 162 (workState2)
# This parameter is a 3-bit packed bitmap, not a flat enum:
#   bit 0 = currently summer    bit 1 = currently winter    bit 2 = auto mode
# So the four valid readback values are:
#   1 = manual summer, 2 = manual winter,
#   5 = auto resolved to summer, 6 = auto resolved to winter.
# Writes use 1/2/6; the controller decides between 5 and 6 once auto is engaged.
OPERATING_MODE_MAPPING: dict[int, str] = {
    1: "summer",
    2: "winter",
    5: "auto",
    6: "auto",
}

OPERATING_MODE_OPTIONS: list[str] = ["summer", "winter", "auto"]


# Reverse mapping for setting values - 5 and 6 both decode to "auto" but we
# always write 6 to engage auto mode.
OPERATING_MODE_REVERSE: dict[str, int] = {
    "summer": 1,
    "winter": 2,
    "auto": 6,
}

# Current season - decoded from bits 0/1 of API parameter 162 (workState2).
# Always populated regardless of HP run state, unlike HeatingOrCooling (495)
# which drops to "standby" when the HP isn't actively running.
CURRENT_SEASON_OPTIONS: list[str] = ["summer", "winter"]


def decode_current_season(raw: float | int) -> str | None:
    """Decode the season bits of workState2. Bit 0 = summer, bit 1 = winter."""
    value = int(raw)
    if value & 0x1:
        return "summer"
    if value & 0x2:
        return "winter"
    return None

# Current active mode - API parameter 495 HeatingOrCooling (read-only).
# This is a bitfield, not a flat enum:
#   bit 0 (1) = summer season    bit 1 (2) = cooling active    bit 2 (4) = heating active
# Observed: 0 winter-idle, 1 summer-idle, 3 summer-cooling, 4 winter-heating, 5 summer-heating.
# The heating bit does not say whether the heat goes to the tank or the radiators,
# so the flap valve (param 83: 0 = CH, 3 = DHW) is used to flag DHW production.
ACTIVE_MODE_OPTIONS: list[str] = ["standby", "cooling", "heating", "dhw"]


def decode_active_mode(mode_raw: float | int, flap_raw: float | int | None) -> str:
    """Decode HeatingOrCooling (495) + flapValveStates (83) into a mode."""
    mode = int(mode_raw)
    if mode & 0x4:  # heating bit
        if flap_raw is not None and int(flap_raw) == 3:  # flap routed to DHW
            return "dhw"
        return "heating"
    if mode & 0x2:  # cooling bit
        return "cooling"
    return "standby"

# Active preset mode - for circuits in schedule mode (read-only, computed)
ACTIVE_PRESET_MODE_OPTIONS: list[str] = ["eco", "comfort"]

# Silent mode level - API parameter 1385
SILENT_MODE_LEVEL_MAPPING: dict[int, str] = {
    0: "level_1",
    2: "level_2",
}

SILENT_MODE_LEVEL_OPTIONS: list[str] = list(SILENT_MODE_LEVEL_MAPPING.values())

SILENT_MODE_LEVEL_REVERSE: dict[str, int] = {v: k for k, v in SILENT_MODE_LEVEL_MAPPING.items()}

# Silent mode schedule - API parameter 1386
SILENT_MODE_SCHEDULE_MAPPING: dict[int, str] = {
    0: "off",
    2: "schedule",
}

SILENT_MODE_SCHEDULE_OPTIONS: list[str] = list(SILENT_MODE_SCHEDULE_MAPPING.values())

SILENT_MODE_SCHEDULE_REVERSE: dict[str, int] = {v: k for k, v in SILENT_MODE_SCHEDULE_MAPPING.items()}

# Heat pump work mode - API parameter 1133
HEATPUMP_WORK_MODE_MAPPING: dict[int, str] = {
    0: "off",
    1: "on",
    2: "schedule",
}

HEATPUMP_WORK_MODE_OPTIONS: list[str] = list(HEATPUMP_WORK_MODE_MAPPING.values())

HEATPUMP_WORK_MODE_REVERSE: dict[str, int] = {v: k for k, v in HEATPUMP_WORK_MODE_MAPPING.items()}

# HP status work mode - API parameter 1350 (read-only)
HP_STATUS_WORK_MODE_MAPPING: dict[int, str] = {
    0: "standby",
    1: "heating",
    2: "hp_status_mode_2",
    3: "cooling",
    4: "defrost",
}

HP_STATUS_WORK_MODE_OPTIONS: list[str] = list(HP_STATUS_WORK_MODE_MAPPING.values())

# DHW mode - API parameter 119
DHW_MODE_MAPPING: dict[int, str] = {
    0: "off",
    1: "on",
    2: "schedule",
}

DHW_MODE_OPTIONS: list[str] = list(DHW_MODE_MAPPING.values())
DHW_MODE_REVERSE: dict[str, int] = {v: k for k, v in DHW_MODE_MAPPING.items()}

# Legionella day - API parameter 137
LEGIONELLA_DAY_MAPPING: dict[int, str] = {
    0: "sunday",
    1: "monday",
    2: "tuesday",
    3: "wednesday",
    4: "thursday",
    5: "friday",
    6: "saturday",
}

LEGIONELLA_DAY_OPTIONS: list[str] = list(LEGIONELLA_DAY_MAPPING.values())
LEGIONELLA_DAY_REVERSE: dict[str, int] = {v: k for k, v in LEGIONELLA_DAY_MAPPING.items()}

# Alarm code to description mapping
ALARM_CODE_NAMES: dict[int, str] = {
    8: "Circuit 2 temperature sensor error",
    10: "Antifreeze",
    20: "No communication with heat pump module",
    148: "Water flow failure",
}


def get_alarm_name(code: int) -> str:
    """Get human-readable alarm name, falling back to code number."""
    return ALARM_CODE_NAMES.get(code, f"Alarm code {code} (UNKNOWN)")


def _signed_div10(v: int | float) -> float:
    """Interpret uint16 as signed int16, then divide by 10."""
    v = int(v)
    if v >= 32768:
        v -= 65536
    return v / 10


class DeviceType(StrEnum):
    """Device types in the integration."""

    CONTROLLER = "controller"
    DHW = "dhw"
    BUFFER = "buffer"
    CIRCUIT = "circuit"
    HEATPUMP = "heatpump"


@dataclass(frozen=True)
class EconextSensorEntityDescription:
    """Describes an Econext sensor entity."""

    key: str  # Translation key
    param_id: str  # Parameter ID from API
    device_type: DeviceType = DeviceType.CONTROLLER
    device_class: SensorDeviceClass | None = None
    state_class: SensorStateClass | None = None
    native_unit_of_measurement: str | None = None
    entity_category: EntityCategory | None = None
    icon: str | None = None
    precision: int | None = None
    options: list[str] | None = None  # For enum sensors
    value_map: dict[int, str] | None = None  # Map raw values to enum strings
    value_fn: Callable[[float | int], float | str | None] | None = None  # Transform raw value
    param_id_am: str | None = None  # For schedule diagnostic sensors - AM param
    param_id_pm: str | None = None  # For schedule diagnostic sensors - PM param


@dataclass(frozen=True)
class EconextNumberEntityDescription:
    """Describes an Econext number entity."""

    key: str  # Translation key
    param_id: str  # Parameter ID from API
    device_type: DeviceType = DeviceType.CONTROLLER
    native_unit_of_measurement: str | None = None
    entity_category: EntityCategory | None = None
    icon: str | None = None
    native_min_value: float | None = None  # Static min value
    native_max_value: float | None = None  # Static max value
    native_step: float = 1.0
    min_value_param_id: str | None = None  # Dynamic min from another param's value
    max_value_param_id: str | None = None  # Dynamic max from another param's value
    # When set, the entity's unique_id uses this stable key instead of the
    # param_id. Use for entities whose underlying register varies with circuit
    # config (e.g. heating_curve switches between radiator/floor/fan_coil
    # registers); a stable unique_id keeps the same entity_id across changes.
    unique_id_key: str | None = None


@dataclass(frozen=True)
class EconextSelectEntityDescription:
    """Describes an Econext select entity."""

    key: str  # Translation key
    param_id: str  # Parameter ID from API
    device_type: DeviceType = DeviceType.CONTROLLER
    entity_category: EntityCategory | None = None
    icon: str | None = None
    options: list[str] = None  # Available options
    value_map: dict[int, str] = None  # Map API values to option strings
    reverse_map: dict[str, int] = None  # Map option strings to API values
    bit_position: int | None = None  # For bitmap-based selects


@dataclass(frozen=True)
class EconextSwitchEntityDescription:
    """Describes an Econext switch entity."""

    key: str  # Translation key
    param_id: str  # Parameter ID from API
    device_type: DeviceType = DeviceType.CONTROLLER
    entity_category: EntityCategory | None = None
    icon: str | None = None
    bit_position: int | None = None  # For bitmap-based switches
    invert_logic: bool = False  # If True, bit=0 means ON, bit=1 means OFF


@dataclass(frozen=True)
class EconextButtonEntityDescription:
    """Describes an Econext button entity."""

    key: str  # Translation key
    param_id: str  # Parameter ID from API
    device_type: DeviceType = DeviceType.CONTROLLER
    entity_category: EntityCategory | None = None
    icon: str | None = None


# Controller sensors - read only
CONTROLLER_SENSORS: tuple[EconextSensorEntityDescription, ...] = (
    # System information (diagnostic)
    EconextSensorEntityDescription(
        key="software_version",
        param_id="0",
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:information-outline",
    ),
    EconextSensorEntityDescription(
        key="hardware_version",
        param_id="1",
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:information-outline",
    ),
    EconextSensorEntityDescription(
        key="uid",
        param_id="10",
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:identifier",
    ),
    EconextSensorEntityDescription(
        key="device_name",
        param_id="374",
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:label-outline",
    ),
    EconextSensorEntityDescription(
        key="compilation_date",
        param_id="13",
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:calendar",
    ),
    EconextSensorEntityDescription(
        key="reset_counter",
        param_id="14",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:counter",
    ),
    # System state sensors
    EconextSensorEntityDescription(
        key="outdoor_temperature",
        param_id="68",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        precision=1,
    ),
    EconextSensorEntityDescription(
        key="flap_valve_state",
        param_id="83",
        device_class=SensorDeviceClass.ENUM,
        icon="mdi:valve",
        options=FLAP_VALVE_STATE_OPTIONS,
        value_map=FLAP_VALVE_STATE_MAPPING,
    ),
    # Network info (diagnostic)
    EconextSensorEntityDescription(
        key="wifi_ssid",
        param_id="377",
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:wifi",
    ),
    EconextSensorEntityDescription(
        key="wifi_signal_strength",
        param_id="380",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:wifi-strength-3",
    ),
    EconextSensorEntityDescription(
        key="wifi_ip_address",
        param_id="860",
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:ip-network",
    ),
    EconextSensorEntityDescription(
        key="lan_ip_address",
        param_id="863",
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:ip-network",
    ),
    # I/O state sensors (diagnostic)
    EconextSensorEntityDescription(
        key="outputs",
        param_id="81",
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:export",
    ),
    EconextSensorEntityDescription(
        key="inputs",
        param_id="82",
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:import",
    ),
    # Work state sensors (diagnostic)
    # Note: work_state_2 (param 162) is exposed as operating_mode select entity
    EconextSensorEntityDescription(
        key="active_operating_mode",
        param_id="495",
        device_class=SensorDeviceClass.ENUM,
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:sun-snowflake",
        options=ACTIVE_MODE_OPTIONS,
    ),
    # Decoded from workState2 (param 162); reflects the controller's current
    # season disposition even when the heat pump is idle - what the panel icon shows.
    EconextSensorEntityDescription(
        key="current_season",
        param_id="162",
        device_class=SensorDeviceClass.ENUM,
        icon="mdi:sun-snowflake-variant",
        options=CURRENT_SEASON_OPTIONS,
        value_fn=decode_current_season,
    ),
    EconextSensorEntityDescription(
        key="work_state_3",
        param_id="163",
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:state-machine",
    ),
    EconextSensorEntityDescription(
        key="work_state_4",
        param_id="164",
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:state-machine",
    ),
)


# Controller number entities - editable global settings
CONTROLLER_NUMBERS: tuple[EconextNumberEntityDescription, ...] = (
    # Summer mode settings - limits are automatically read from allParams (minv/maxv/minvDP/maxvDP)
    EconextNumberEntityDescription(
        key="summer_mode_on",
        param_id="702",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:weather-sunny",
        native_min_value=22,  # Fallback only
        native_max_value=30,  # Fallback only
    ),
    EconextNumberEntityDescription(
        key="summer_mode_off",
        param_id="703",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:weather-sunny-off",
        native_min_value=0,  # Fallback only
        native_max_value=24,  # Fallback only
    ),
    # Anti-cycling timers - prevent compressor short-cycling
    EconextNumberEntityDescription(
        key="min_work_time",
        param_id="498",
        native_unit_of_measurement="min",
        icon="mdi:timer-play",
        native_min_value=0,
        native_max_value=120,
        native_step=1,
    ),
    EconextNumberEntityDescription(
        key="min_break_time",
        param_id="499",
        native_unit_of_measurement="min",
        icon="mdi:timer-pause",
        native_min_value=0,
        native_max_value=120,
        native_step=1,
    ),
    EconextNumberEntityDescription(
        key="compressor_min_starts",
        param_id="503",
        icon="mdi:counter",
        native_min_value=0,
        native_max_value=100,
        native_step=1,
    ),
    # Heat-source cooling hysteresis. Must be 0 for the cooling controller's
    # dip-and-recover start trick (factory default 5 reintroduces the
    # firmware start-margin we bypass).
    EconextNumberEntityDescription(
        key="heat_source_cooling_hyst",
        param_id="473",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:snowflake-thermometer",
        native_min_value=0,
        native_max_value=10,
        native_step=1,
    ),
    # Added on top of the calculated circuit temperature to give the heat
    # source flow target while heating ("Circuit temperature correction" on
    # the panel). The DHW counterpart is HeatSourceTempInc (481).
    EconextNumberEntityDescription(
        key="circuit_temperature_correction",
        param_id="1309",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:thermometer-plus",
        native_min_value=0,
        native_max_value=20,
        native_step=1,
    ),
)


# Controller select entities - editable mode settings
CONTROLLER_SELECTS: tuple[EconextSelectEntityDescription, ...] = (
    EconextSelectEntityDescription(
        key="operating_mode",
        param_id="162",
        icon="mdi:sun-snowflake-variant",
        options=OPERATING_MODE_OPTIONS,
        value_map=OPERATING_MODE_MAPPING,
        reverse_map=OPERATING_MODE_REVERSE,
    ),
)


# Controller switch entities - boolean settings
CONTROLLER_SWITCHES: tuple[EconextSwitchEntityDescription, ...] = (
    # Cooling support toggle - enables cooling mode in addition to heating
    EconextSwitchEntityDescription(
        key="cooling_support",
        param_id="485",
        icon="mdi:snowflake",
    ),
)


# ============================================================================
# Heat Pump Device
# ============================================================================

# Heat pump sensors - read only
HEATPUMP_SENSORS: tuple[EconextSensorEntityDescription, ...] = (
    EconextSensorEntityDescription(
        key="system_pressure",
        param_id="1208",
        device_type=DeviceType.HEATPUMP,
        device_class=SensorDeviceClass.PRESSURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement="bar",
        icon="mdi:gauge",
        precision=1,
    ),
    EconextSensorEntityDescription(
        key="pump_speed",
        param_id="1209",
        device_type=DeviceType.HEATPUMP,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        icon="mdi:pump",
        precision=0,
    ),
    EconextSensorEntityDescription(
        key="compressor_frequency",
        param_id="1365",
        device_type=DeviceType.HEATPUMP,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement="Hz",
        icon="mdi:sine-wave",
        precision=0,
    ),
    EconextSensorEntityDescription(
        key="water_flow_rate",
        param_id="612",
        device_type=DeviceType.HEATPUMP,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement="L/min",
        icon="mdi:water-pump",
        precision=1,
    ),
    EconextSensorEntityDescription(
        key="fan_speed",
        param_id="1366",
        device_type=DeviceType.HEATPUMP,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement="rpm",
        icon="mdi:fan",
        precision=1,
    ),
    EconextSensorEntityDescription(
        key="target_temperature",
        param_id="479",
        device_type=DeviceType.HEATPUMP,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:thermometer-auto",
        precision=0,
    ),
    EconextSensorEntityDescription(
        key="hp_status_work_mode",
        param_id="1350",
        device_type=DeviceType.HEATPUMP,
        device_class=SensorDeviceClass.ENUM,
        icon="mdi:heat-pump-outline",
        options=HP_STATUS_WORK_MODE_OPTIONS,
        value_map=HP_STATUS_WORK_MODE_MAPPING,
    ),
    EconextSensorEntityDescription(
        key="flow_temperature",
        param_id="1134",
        device_type=DeviceType.HEATPUMP,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:thermometer-water",
        precision=1,
    ),
    EconextSensorEntityDescription(
        key="return_temperature",
        param_id="1135",
        device_type=DeviceType.HEATPUMP,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:thermometer-water",
        precision=1,
    ),
    EconextSensorEntityDescription(
        key="discharge_temperature",
        param_id="1137",
        device_type=DeviceType.HEATPUMP,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:thermometer-high",
        precision=1,
    ),
    EconextSensorEntityDescription(
        key="suction_temperature",
        param_id="1139",
        device_type=DeviceType.HEATPUMP,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:thermometer-low",
        precision=1,
    ),
    EconextSensorEntityDescription(
        key="defrost_temperature",
        param_id="1142",
        device_type=DeviceType.HEATPUMP,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:thermometer",
        precision=1,
    ),
    EconextSensorEntityDescription(
        key="outdoor_unit_temperature",
        param_id="1143",
        device_type=DeviceType.HEATPUMP,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:thermometer",
        precision=1,
    ),
    EconextSensorEntityDescription(
        key="electrical_power",
        param_id="1047",
        device_type=DeviceType.HEATPUMP,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPower.KILO_WATT,
        icon="mdi:flash",
        precision=2,
    ),
    EconextSensorEntityDescription(
        key="heating_power",
        param_id="1048",
        device_type=DeviceType.HEATPUMP,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPower.KILO_WATT,
        icon="mdi:fire",
        precision=2,
    ),
    EconextSensorEntityDescription(
        key="cooling_power",
        param_id="1049",
        device_type=DeviceType.HEATPUMP,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPower.KILO_WATT,
        icon="mdi:snowflake",
        precision=2,
    ),
    EconextSensorEntityDescription(
        key="heating_cop",
        param_id="1050",
        device_type=DeviceType.HEATPUMP,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:gauge",
        precision=2,
    ),
    EconextSensorEntityDescription(
        key="heating_cop_average",
        param_id="1051",
        device_type=DeviceType.HEATPUMP,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:gauge",
        precision=2,
    ),
    EconextSensorEntityDescription(
        key="cooling_cop",
        param_id="1052",
        device_type=DeviceType.HEATPUMP,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:gauge",
        precision=2,
    ),
    EconextSensorEntityDescription(
        key="cooling_cop_average",
        param_id="1053",
        device_type=DeviceType.HEATPUMP,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:gauge",
        precision=2,
    ),
    EconextSensorEntityDescription(
        key="coil_temperature",
        param_id="1196",
        device_type=DeviceType.HEATPUMP,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:thermometer",
        precision=1,
        value_fn=_signed_div10,
    ),
    EconextSensorEntityDescription(
        key="exv_valve_outlet_temperature",
        param_id="1198",
        device_type=DeviceType.HEATPUMP,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:thermometer",
        precision=1,
        value_fn=_signed_div10,
    ),
    EconextSensorEntityDescription(
        key="eev_position",
        param_id="1217",
        device_type=DeviceType.HEATPUMP,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:valve",
        precision=0,
    ),
    EconextSensorEntityDescription(
        key="dc_bus_voltage",
        param_id="1223",
        device_type=DeviceType.HEATPUMP,
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement="V",
        icon="mdi:flash",
        precision=0,
    ),
    EconextSensorEntityDescription(
        key="high_pressure",
        param_id="1233",
        device_type=DeviceType.HEATPUMP,
        device_class=SensorDeviceClass.PRESSURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement="kPa",
        icon="mdi:gauge-full",
        precision=0,
    ),
    EconextSensorEntityDescription(
        key="low_pressure",
        param_id="1234",
        device_type=DeviceType.HEATPUMP,
        device_class=SensorDeviceClass.PRESSURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement="kPa",
        icon="mdi:gauge-low",
        precision=0,
    ),
    # Electrical energy consumed - AXEN 32-bit registers, raw value / 100 = kWh
    EconextSensorEntityDescription(
        key="energy_consumed_total",
        param_id="1285",
        device_type=DeviceType.HEATPUMP,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        icon="mdi:lightning-bolt-circle",
        precision=2,
        value_fn=lambda v: v / 100,
    ),
    EconextSensorEntityDescription(
        key="energy_consumed_heating",
        param_id="1287",
        device_type=DeviceType.HEATPUMP,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        icon="mdi:lightning-bolt",
        precision=2,
        value_fn=lambda v: v / 100,
    ),
    EconextSensorEntityDescription(
        key="energy_consumed_cooling",
        param_id="1286",
        device_type=DeviceType.HEATPUMP,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        icon="mdi:lightning-bolt",
        precision=2,
        value_fn=lambda v: v / 100,
    ),
    EconextSensorEntityDescription(
        key="energy_consumed_water_heating",
        param_id="1288",
        device_type=DeviceType.HEATPUMP,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        icon="mdi:lightning-bolt",
        precision=2,
        value_fn=lambda v: v / 100,
    ),
    # Thermal energy produced - AXEN 32-bit registers, raw value / 100 = kWh
    EconextSensorEntityDescription(
        key="energy_produced_heating",
        param_id="1290",
        device_type=DeviceType.HEATPUMP,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        icon="mdi:heat-wave",
        precision=2,
        value_fn=lambda v: v / 100,
    ),
    EconextSensorEntityDescription(
        key="energy_produced_cooling",
        param_id="1289",
        device_type=DeviceType.HEATPUMP,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        icon="mdi:snowflake",
        precision=2,
        value_fn=lambda v: v / 100,
    ),
    EconextSensorEntityDescription(
        key="energy_produced_water_heating",
        param_id="1291",
        device_type=DeviceType.HEATPUMP,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        icon="mdi:water-boiler",
        precision=2,
        value_fn=lambda v: v / 100,
    ),
)


# Heat pump number entities - adjustable values
HEATPUMP_NUMBERS: tuple[EconextNumberEntityDescription, ...] = (
    EconextNumberEntityDescription(
        key="purge_pwm_speed",
        param_id="1370",
        device_type=DeviceType.HEATPUMP,
        native_unit_of_measurement=PERCENTAGE,
        icon="mdi:pump",
        native_min_value=1,
        native_max_value=100,
        native_step=1,
    ),
    EconextNumberEntityDescription(
        key="standby_pump_speed",
        param_id="1439",
        device_type=DeviceType.HEATPUMP,
        native_unit_of_measurement=PERCENTAGE,
        icon="mdi:pump",
        native_min_value=0,
        native_max_value=100,
        native_step=1,
    ),
    EconextNumberEntityDescription(
        key="min_pump_speed",
        param_id="1440",
        device_type=DeviceType.HEATPUMP,
        native_unit_of_measurement=PERCENTAGE,
        icon="mdi:pump",
        native_min_value=31,
        native_max_value=100,
        native_step=1,
    ),
    EconextNumberEntityDescription(
        key="max_pump_speed",
        param_id="1441",
        device_type=DeviceType.HEATPUMP,
        native_unit_of_measurement=PERCENTAGE,
        icon="mdi:pump",
        native_min_value=50,
        native_max_value=100,
        native_step=1,
    ),
    EconextNumberEntityDescription(
        key="fan_speed_0",
        param_id="1443",
        device_type=DeviceType.HEATPUMP,
        native_unit_of_measurement="RPM",
        icon="mdi:fan",
        native_min_value=0,
        native_max_value=1000,
        native_step=10,
    ),
    EconextNumberEntityDescription(
        key="fan_speed_1",
        param_id="1444",
        device_type=DeviceType.HEATPUMP,
        native_unit_of_measurement="RPM",
        icon="mdi:fan",
        native_min_value=0,
        native_max_value=1000,
        native_step=10,
    ),
    EconextNumberEntityDescription(
        key="fan_speed_2",
        param_id="1445",
        device_type=DeviceType.HEATPUMP,
        native_unit_of_measurement="RPM",
        icon="mdi:fan",
        native_min_value=0,
        native_max_value=1000,
        native_step=10,
    ),
    EconextNumberEntityDescription(
        key="fan_speed_3",
        param_id="1446",
        device_type=DeviceType.HEATPUMP,
        native_unit_of_measurement="RPM",
        icon="mdi:fan",
        native_min_value=0,
        native_max_value=1000,
        native_step=10,
    ),
)


# Heat pump select entities - editable mode settings
HEATPUMP_SELECTS: tuple[EconextSelectEntityDescription, ...] = (
    EconextSelectEntityDescription(
        key="work_mode",
        param_id="1133",
        device_type=DeviceType.HEATPUMP,
        icon="mdi:power",
        options=HEATPUMP_WORK_MODE_OPTIONS,
        value_map=HEATPUMP_WORK_MODE_MAPPING,
        reverse_map=HEATPUMP_WORK_MODE_REVERSE,
    ),
    EconextSelectEntityDescription(
        key="silent_mode_level",
        param_id="1385",
        device_type=DeviceType.HEATPUMP,
        icon="mdi:volume-low",
        options=SILENT_MODE_LEVEL_OPTIONS,
        value_map=SILENT_MODE_LEVEL_MAPPING,
        reverse_map=SILENT_MODE_LEVEL_REVERSE,
    ),
    EconextSelectEntityDescription(
        key="silent_mode_schedule",
        param_id="1386",
        device_type=DeviceType.HEATPUMP,
        icon="mdi:calendar-clock",
        options=SILENT_MODE_SCHEDULE_OPTIONS,
        value_map=SILENT_MODE_SCHEDULE_MAPPING,
        reverse_map=SILENT_MODE_SCHEDULE_REVERSE,
    ),
)


# Heat pump button entities - actions
HEATPUMP_BUTTONS: tuple[EconextButtonEntityDescription, ...] = (
    EconextButtonEntityDescription(
        key="reboot",
        param_id="1369",
        device_type=DeviceType.HEATPUMP,
        entity_category=EntityCategory.CONFIG,
        icon="mdi:restart",
    ),
)


# Heat pump switch entities
HEATPUMP_SWITCHES: tuple[EconextSwitchEntityDescription, ...] = (
    # Manual defrost - bit 0 of AXEN_REGISTER_2103_RW
    EconextSwitchEntityDescription(
        key="manual_defrost",
        param_id="1271",
        device_type=DeviceType.HEATPUMP,
        entity_category=EntityCategory.CONFIG,
        icon="mdi:snowflake-melt",
        bit_position=0,
        invert_logic=False,  # 1 = enabled, 0 = disabled
    ),
    # Purge function - bit 14 of AXEN_REGISTER_2103_RW
    EconextSwitchEntityDescription(
        key="purge_enable",
        param_id="1271",
        device_type=DeviceType.HEATPUMP,
        entity_category=EntityCategory.CONFIG,
        icon="mdi:air-purifier",
        bit_position=14,
        invert_logic=False,  # 1 = enabled, 0 = disabled
    ),
)


# Silent mode schedule entities - bitfield for 30-minute time slots
# Generated programmatically to reduce repetition
_SILENT_MODE_SCHEDULE_DAYS = [
    ("sunday", 1387, 1388),
    ("monday", 1389, 1390),
    ("tuesday", 1391, 1392),
    ("wednesday", 1393, 1394),
    ("thursday", 1395, 1396),
    ("friday", 1397, 1398),
    ("saturday", 1399, 1400),
]

SILENT_MODE_SCHEDULE_NUMBERS: tuple[EconextNumberEntityDescription, ...] = tuple(
    EconextNumberEntityDescription(
        key=f"silent_mode_schedule_{day}_{period}",
        param_id=str(param_id),
        device_type=DeviceType.HEATPUMP,
        icon="mdi:calendar-clock",
        entity_category=EntityCategory.CONFIG,
        native_min_value=0,
        native_max_value=4294967295,
        native_step=1,
    )
    for day, am_id, pm_id in _SILENT_MODE_SCHEDULE_DAYS
    for period, param_id in [("am", am_id), ("pm", pm_id)]
)


# Silent mode schedule diagnostic sensors - decoded time ranges (one per day, combines AM/PM)
SILENT_MODE_SCHEDULE_DIAGNOSTIC_SENSORS: tuple[EconextSensorEntityDescription, ...] = tuple(
    EconextSensorEntityDescription(
        key=f"silent_mode_schedule_{day}_decoded",
        param_id=str(am_id),  # Use AM param as primary param_id
        param_id_am=str(am_id),
        param_id_pm=str(pm_id),
        device_type=DeviceType.HEATPUMP,
        icon="mdi:clock-outline",
        entity_category=EntityCategory.DIAGNOSTIC,
    )
    for day, am_id, pm_id in _SILENT_MODE_SCHEDULE_DAYS
)


# Heat pump schedule entities - bitfield for 30-minute time slots
# Generated programmatically to reduce repetition
_HEATPUMP_SCHEDULE_DAYS = [
    ("sunday", 926, 927),
    ("monday", 928, 929),
    ("tuesday", 930, 931),
    ("wednesday", 932, 933),
    ("thursday", 934, 935),
    ("friday", 936, 937),
    ("saturday", 938, 939),
]

HEATPUMP_SCHEDULE_NUMBERS: tuple[EconextNumberEntityDescription, ...] = tuple(
    EconextNumberEntityDescription(
        key=f"heatpump_schedule_{day}_{period}",
        param_id=str(param_id),
        device_type=DeviceType.HEATPUMP,
        icon="mdi:calendar-clock",
        entity_category=EntityCategory.CONFIG,
        native_min_value=0,
        native_max_value=4294967295,
        native_step=1,
    )
    for day, am_id, pm_id in _HEATPUMP_SCHEDULE_DAYS
    for period, param_id in [("am", am_id), ("pm", pm_id)]
)


# Heat pump schedule diagnostic sensors - decoded time ranges (one per day, combines AM/PM)
HEATPUMP_SCHEDULE_DIAGNOSTIC_SENSORS: tuple[EconextSensorEntityDescription, ...] = tuple(
    EconextSensorEntityDescription(
        key=f"heatpump_schedule_{day}_decoded",
        param_id=str(am_id),  # Use AM param as primary param_id
        param_id_am=str(am_id),
        param_id_pm=str(pm_id),
        device_type=DeviceType.HEATPUMP,
        icon="mdi:clock-outline",
        entity_category=EntityCategory.DIAGNOSTIC,
    )
    for day, am_id, pm_id in _HEATPUMP_SCHEDULE_DAYS
)


# ============================================================================
# DHW (Domestic Hot Water) Device
# ============================================================================

# DHW sensors - read only
DHW_SENSORS: tuple[EconextSensorEntityDescription, ...] = (
    # Temperature sensors
    EconextSensorEntityDescription(
        key="temperature",
        param_id="61",
        device_type=DeviceType.DHW,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:thermometer",
        precision=1,
    ),
    EconextSensorEntityDescription(
        key="setpoint_calculated",
        param_id="134",
        device_type=DeviceType.DHW,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:thermometer-auto",
        precision=0,
    ),
    # Boost time remaining
    EconextSensorEntityDescription(
        key="boost_time_remaining",
        param_id="1431",
        device_type=DeviceType.DHW,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement="min",
        icon="mdi:timer-sand",
        precision=0,
    ),
)


# DHW number entities - editable settings
DHW_NUMBERS: tuple[EconextNumberEntityDescription, ...] = (
    # DHW target temperature
    EconextNumberEntityDescription(
        key="target_temperature",
        param_id="103",
        device_type=DeviceType.DHW,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:thermometer",
        native_min_value=35,
        native_max_value=65,
    ),
    # DHW hysteresis
    EconextNumberEntityDescription(
        key="hysteresis",
        param_id="104",
        device_type=DeviceType.DHW,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:thermometer-lines",
        native_min_value=5,
        native_max_value=18,
    ),
    # DHW max temperature
    EconextNumberEntityDescription(
        key="max_temperature",
        param_id="108",
        device_type=DeviceType.DHW,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:thermometer-high",
        native_min_value=0,
        native_max_value=75,
    ),
    # DHW max temp hysteresis
    EconextNumberEntityDescription(
        key="max_temp_hysteresis",
        param_id="112",
        device_type=DeviceType.DHW,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:thermometer-lines",
        native_min_value=0,
        native_max_value=10,
    ),
    # DHW load time
    EconextNumberEntityDescription(
        key="load_time",
        param_id="113",
        device_type=DeviceType.DHW,
        icon="mdi:timer",
        native_min_value=0,
        native_max_value=50,
    ),
    # Legionella settings
    EconextNumberEntityDescription(
        key="legionella_temperature",
        param_id="136",
        device_type=DeviceType.DHW,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:bacteria",
        native_min_value=60,
        native_max_value=80,
    ),
    EconextNumberEntityDescription(
        key="legionella_hour",
        param_id="138",
        device_type=DeviceType.DHW,
        icon="mdi:clock",
        native_min_value=0,
        native_max_value=23,
    ),
    # DHW temperature correction
    EconextNumberEntityDescription(
        key="temperature_correction",
        param_id="481",
        device_type=DeviceType.DHW,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:thermometer-plus",
        native_min_value=0,
        native_max_value=20,
    ),
)


# Match both index and gateway name before exposing controller-specific settings.
RECIRCULATION_NUMBERS = (
    (
        "CirculationTemp.Start",
        EconextNumberEntityDescription(
            key="recirculation_start_temperature",
            param_id="433",
            device_type=DeviceType.DHW,
            entity_category=EntityCategory.CONFIG,
            native_unit_of_measurement=UnitOfTemperature.CELSIUS,
            icon="mdi:thermometer",
            native_min_value=20,
            native_max_value=60,
        ),
    ),
    (
        "CirculationTimework",
        EconextNumberEntityDescription(
            key="recirculation_operation_time",
            param_id="434",
            device_type=DeviceType.DHW,
            entity_category=EntityCategory.CONFIG,
            native_unit_of_measurement=UnitOfTime.SECONDS,
            icon="mdi:timer-outline",
            native_min_value=1,
            native_max_value=120,
        ),
    ),
    (
        "CirculationTimestop",
        EconextNumberEntityDescription(
            key="recirculation_pause_time",
            param_id="435",
            device_type=DeviceType.DHW,
            entity_category=EntityCategory.CONFIG,
            native_unit_of_measurement=UnitOfTime.MINUTES,
            icon="mdi:timer-outline",
            native_min_value=1,
            native_max_value=100,
        ),
    ),
    (
        "CirculationHist.Temp.",
        EconextNumberEntityDescription(
            key="recirculation_hysteresis",
            param_id="436",
            device_type=DeviceType.DHW,
            entity_category=EntityCategory.CONFIG,
            native_unit_of_measurement=UnitOfTemperature.CELSIUS,
            icon="mdi:thermometer-lines",
            native_min_value=1,
            native_max_value=20,
        ),
    ),
)

# Preserve undocumented bitfields without guessing which flags can be written.
RECIRCULATION_DIAGNOSTICS = (
    ("CirculationSettings", "431", "recirculation_settings_raw"),
    ("CirculationHarmonogramSettings", "439", "recirculation_schedule_settings_raw"),
)


# Both DHW schedules use consecutive AM/PM pairs starting on Sunday.
# Keep the original "hdw" translation keys for the hot water schedule.
_DHW_SCHEDULE_DAYS = [
    (prefix, day, start + 2 * offset, start + 2 * offset + 1)
    for prefix, start in (("hdw", 120), ("recirculation", 440))
    for offset, day in enumerate(("sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday"))
]

DHW_SCHEDULE_NUMBERS: tuple[EconextNumberEntityDescription, ...] = tuple(
    EconextNumberEntityDescription(
        key=f"{prefix}_schedule_{day}_{period}",
        param_id=str(param_id),
        device_type=DeviceType.DHW,
        icon="mdi:calendar-clock",
        entity_category=EntityCategory.CONFIG,
        native_min_value=0,
        native_max_value=4294967295,
        native_step=1,
    )
    for prefix, day, am_id, pm_id in _DHW_SCHEDULE_DAYS
    for period, param_id in [("am", am_id), ("pm", pm_id)]
)


# DHW schedule diagnostic sensors - decoded time ranges (one per day, combines AM/PM)
DHW_SCHEDULE_DIAGNOSTIC_SENSORS: tuple[EconextSensorEntityDescription, ...] = tuple(
    EconextSensorEntityDescription(
        key=f"{prefix}_schedule_{day}_decoded",
        param_id=str(am_id),  # Use AM param as primary param_id
        param_id_am=str(am_id),
        param_id_pm=str(pm_id),
        device_type=DeviceType.DHW,
        icon="mdi:clock-outline",
        entity_category=EntityCategory.DIAGNOSTIC,
    )
    for prefix, day, am_id, pm_id in _DHW_SCHEDULE_DAYS
)


# CirculationSettings (431): only masks 0x01 and 0x02 have known meanings.
RECIRCULATION_SWITCHES = (
    EconextSwitchEntityDescription(
        key="recirculation_support",
        param_id="431",
        device_type=DeviceType.DHW,
        entity_category=EntityCategory.CONFIG,
        icon="mdi:pump",
        bit_position=0,
    ),
    EconextSwitchEntityDescription(
        key="recirculation_start_from_temperature",
        param_id="431",
        device_type=DeviceType.DHW,
        entity_category=EntityCategory.CONFIG,
        icon="mdi:thermometer",
        bit_position=1,
    ),
)


# DHW switch entities
DHW_SWITCHES: tuple[EconextSwitchEntityDescription, ...] = (
    # Boost - start/stop immediate DHW heating
    EconextSwitchEntityDescription(
        key="boost",
        param_id="115",
        device_type=DeviceType.DHW,
        icon="mdi:rocket-launch",
    ),
    # Legionella protection
    EconextSwitchEntityDescription(
        key="legionella_start",
        param_id="135",
        device_type=DeviceType.DHW,
        icon="mdi:bacteria",
    ),
)


# DHW select entities
DHW_SELECTS: tuple[EconextSelectEntityDescription, ...] = (
    # DHW mode (off/on/schedule)
    EconextSelectEntityDescription(
        key="mode",
        param_id="119",
        device_type=DeviceType.DHW,
        icon="mdi:water-boiler",
        options=DHW_MODE_OPTIONS,
        value_map=DHW_MODE_MAPPING,
        reverse_map=DHW_MODE_REVERSE,
    ),
    # Legionella protection day
    EconextSelectEntityDescription(
        key="legionella_day",
        param_id="137",
        device_type=DeviceType.DHW,
        icon="mdi:calendar",
        options=LEGIONELLA_DAY_OPTIONS,
        value_map=LEGIONELLA_DAY_MAPPING,
        reverse_map=LEGIONELLA_DAY_REVERSE,
    ),
)


# ============================================================================
# Circuit (Heating Zones) Devices - Circuits 1-7
# ============================================================================

# Circuit type mapping (CircuitXTypeSettings parameter)
CIRCUIT_TYPE_MAPPING = {
    1: "radiator",
    2: "ufh",  # Underfloor heating
    3: "fan_coil",
}

CIRCUIT_TYPE_OPTIONS = list(CIRCUIT_TYPE_MAPPING.values())

CIRCUIT_TYPE_REVERSE = {value: key for key, value in CIRCUIT_TYPE_MAPPING.items()}

# Circuit regulation type is bit 11 of CircuitXSettings.
# Tested controller behavior: fixed regulation has the bit clear and weather
# regulation has it set.
CIRCUIT_REGULATION_METHOD_MAPPING = {
    0: "fixed",
    1: "weather",
}

CIRCUIT_REGULATION_METHOD_OPTIONS = list(CIRCUIT_REGULATION_METHOD_MAPPING.values())

CIRCUIT_REGULATION_METHOD_REVERSE = {
    value: key for key, value in CIRCUIT_REGULATION_METHOD_MAPPING.items()
}

# Circuit sensors - read only temperature sensors
# Note: These use a function-based approach since each circuit has the same pattern
# Circuit-specific param IDs are defined in climate.py CIRCUITS dict

# Circuit temperature sensors (per circuit)
CIRCUIT_SENSORS: tuple[EconextSensorEntityDescription, ...] = (
    # Room thermostat temperature
    EconextSensorEntityDescription(
        key="thermostat_temp",
        param_id="",  # Set dynamically per circuit
        device_type=DeviceType.CIRCUIT,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:thermometer",
        precision=1,
    ),
    # Calculated target temperature
    EconextSensorEntityDescription(
        key="calc_temp",
        param_id="",  # Set dynamically per circuit
        device_type=DeviceType.CIRCUIT,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:thermometer-auto",
        precision=1,
    ),
    # Circuit flow sensor (H2-S, H3-S, ...), not present on circuit 1
    EconextSensorEntityDescription(
        key="flow_temp",
        param_id="",  # Set dynamically per circuit
        device_type=DeviceType.CIRCUIT,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:thermometer-water",
        precision=1,
    ),
    # Room temperature setpoint
    EconextSensorEntityDescription(
        key="room_temp_setpoint",
        param_id="",  # Set dynamically per circuit
        device_type=DeviceType.CIRCUIT,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:target",
        precision=1,
    ),
    # Active preset mode (eco/comfort) - computed by comparing setpoint to eco/comfort temps
    EconextSensorEntityDescription(
        key="active_preset_mode",
        param_id="",  # Set dynamically - uses room_temp_setpoint as primary param
        device_type=DeviceType.CIRCUIT,
        device_class=SensorDeviceClass.ENUM,
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:calendar-clock",
        options=ACTIVE_PRESET_MODE_OPTIONS,
    ),
    # Boost time remaining
    EconextSensorEntityDescription(
        key="boost_time_remaining",
        param_id="",  # Set dynamically per circuit
        device_type=DeviceType.CIRCUIT,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement="min",
        icon="mdi:timer-sand",
        precision=0,
    ),
)


# Circuit number entities - editable settings
CIRCUIT_NUMBERS: tuple[EconextNumberEntityDescription, ...] = (
    # Comfort temperature
    EconextNumberEntityDescription(
        key="comfort_temp",
        param_id="",  # Set dynamically per circuit
        device_type=DeviceType.CIRCUIT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:sun-thermometer",
        native_min_value=10.0,
        native_max_value=35.0,
        native_step=0.5,
    ),
    # Eco temperature
    EconextNumberEntityDescription(
        key="eco_temp",
        param_id="",  # Set dynamically per circuit
        device_type=DeviceType.CIRCUIT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:leaf",
        native_min_value=10.0,
        native_max_value=35.0,
        native_step=0.5,
    ),
    # Temperature hysteresis
    EconextNumberEntityDescription(
        key="hysteresis",
        param_id="",  # Set dynamically per circuit
        device_type=DeviceType.CIRCUIT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:thermometer-lines",
        native_min_value=0.0,
        native_max_value=5.0,
        native_step=0.5,
    ),
    # Limits of the flow setpoint. The register follows the circuit type:
    # CircuitNMin/MaxSetTempFloor on UFH circuits, CircuitNMin/MaxSetTempRad
    # on radiator and fan coil circuits.
    EconextNumberEntityDescription(
        key="min_setpoint_heating",
        param_id="",  # Set dynamically per circuit type
        device_type=DeviceType.CIRCUIT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:thermometer-low",
        native_min_value=24,
        native_max_value=75,
        unique_id_key="min_setpoint_heating",
    ),
    EconextNumberEntityDescription(
        key="max_setpoint_heating",
        param_id="",  # Set dynamically per circuit type
        device_type=DeviceType.CIRCUIT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:thermometer-high",
        native_min_value=24,
        native_max_value=75,
        unique_id_key="max_setpoint_heating",
    ),
    # Max heating temperature
    EconextNumberEntityDescription(
        key="max_temp_heat",
        param_id="",  # Set dynamically per circuit
        device_type=DeviceType.CIRCUIT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:thermometer-high",
        native_min_value=30,
        native_max_value=55,
    ),
    # Hysteresis of the max heating temperature (CircuitNMaxTempHeatHist)
    EconextNumberEntityDescription(
        key="max_temp_heat_hysteresis",
        param_id="",  # Set dynamically per circuit
        device_type=DeviceType.CIRCUIT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:thermometer-lines",
        native_min_value=0,
        native_max_value=10,
    ),
    # Fixed temperature
    EconextNumberEntityDescription(
        key="fixed_temp",
        param_id="",  # Set dynamically per circuit
        device_type=DeviceType.CIRCUIT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:thermometer",
        native_min_value=24,
        native_max_value=75,
    ),
    # Temperature reduction
    EconextNumberEntityDescription(
        key="temp_reduction",
        param_id="",  # Set dynamically per circuit
        device_type=DeviceType.CIRCUIT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:thermometer-minus",
        native_min_value=0,
        native_max_value=20,
    ),
    # Heating curve - dynamically uses radiator, floor, or fan coil param based on circuit type
    EconextNumberEntityDescription(
        key="heating_curve",
        param_id="",  # Set dynamically per circuit type
        device_type=DeviceType.CIRCUIT,
        icon="mdi:chart-line",
        native_min_value=0.0,
        native_max_value=4.0,
        native_step=0.1,
        # Stable unique_id so changing the circuit type (radiator/ufh/fan_coil)
        # — and therefore the underlying curve register — keeps the same entity.
        unique_id_key="heating_curve",
    ),
    # Curve shift
    EconextNumberEntityDescription(
        key="curve_shift",
        param_id="",  # Set dynamically per circuit
        device_type=DeviceType.CIRCUIT,
        icon="mdi:arrow-up-down",
        native_min_value=-20,
        native_max_value=20,
    ),
    # Curve multiplier
    EconextNumberEntityDescription(
        key="curve_multiplier",
        param_id="",  # Set dynamically per circuit
        device_type=DeviceType.CIRCUIT,
        icon="mdi:arrow-left-right",
        native_min_value=-20,
        native_max_value=20,
    ),
    # Room temperature correction
    EconextNumberEntityDescription(
        key="room_temp_correction",
        param_id="",  # Set dynamically per circuit
        device_type=DeviceType.CIRCUIT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:tune",
        native_min_value=-10,
        native_max_value=10,
    ),
    # Cooling min setpoint temperature
    EconextNumberEntityDescription(
        key="min_setpoint_cooling",
        param_id="",  # Set dynamically per circuit
        device_type=DeviceType.CIRCUIT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:snowflake-thermometer",
        native_min_value=0,
        native_max_value=30,
    ),
    # Lowest value the controller accepts for the min cooling setpoint
    # (CircuitNinSetTempCoolingDownRange). The allowed minimum of
    # CircuitNMinSetPointCooling follows this value on every circuit: 7 on
    # fan coil and radiator circuits, 18 was read on a UFH circuit.
    EconextNumberEntityDescription(
        key="min_setpoint_cooling_limit",
        param_id="",  # Set dynamically per circuit
        device_type=DeviceType.CIRCUIT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:snowflake-thermometer",
        native_min_value=0,
        native_max_value=30,
        native_step=1,
    ),
    # Cooling max setpoint temperature
    EconextNumberEntityDescription(
        key="max_setpoint_cooling",
        param_id="",  # Set dynamically per circuit
        device_type=DeviceType.CIRCUIT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:snowflake-thermometer",
        native_min_value=0,
        native_max_value=30,
    ),
    # Cooling fixed temperature
    EconextNumberEntityDescription(
        key="cooling_fixed_temp",
        param_id="",  # Set dynamically per circuit
        device_type=DeviceType.CIRCUIT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:snowflake",
        native_min_value=0,
        native_max_value=30,
    ),
)


# Circuit select entities - editable mode selections
CIRCUIT_SELECTS: tuple[EconextSelectEntityDescription, ...] = (
    # Circuit type (radiator, UFH, or fan coil)
    EconextSelectEntityDescription(
        key="circuit_type",
        param_id="",  # Set dynamically per circuit (CircuitXTypeSettings)
        device_type=DeviceType.CIRCUIT,
        icon="mdi:heating-coil",
        options=CIRCUIT_TYPE_OPTIONS,
        value_map=CIRCUIT_TYPE_MAPPING,
        reverse_map=CIRCUIT_TYPE_REVERSE,
    ),
    # Circuit regulation type (bit 11 of CircuitXSettings)
    EconextSelectEntityDescription(
        key="regulation_method",
        param_id="",  # Set dynamically per circuit (CircuitXSettings)
        device_type=DeviceType.CIRCUIT,
        icon="mdi:thermometer-auto",
        options=CIRCUIT_REGULATION_METHOD_OPTIONS,
        value_map=CIRCUIT_REGULATION_METHOD_MAPPING,
        reverse_map=CIRCUIT_REGULATION_METHOD_REVERSE,
        bit_position=11,
    ),
)


# Circuit switch entities - bitmap-based settings
CIRCUIT_SWITCHES: tuple[EconextSwitchEntityDescription, ...] = (
    # Heating enable (bit 20, inverted: 0=on, 1=off)
    EconextSwitchEntityDescription(
        key="heating_enable",
        param_id="",  # Set dynamically per circuit (CircuitXSettings)
        device_type=DeviceType.CIRCUIT,
        entity_category=EntityCategory.CONFIG,
        icon="mdi:radiator",
        bit_position=20,
        invert_logic=True,  # Bit 0 = heating ON
    ),
    # Cooling enable (bit 17)
    EconextSwitchEntityDescription(
        key="cooling_enable",
        param_id="",  # Set dynamically per circuit (CircuitXSettings)
        device_type=DeviceType.CIRCUIT,
        entity_category=EntityCategory.CONFIG,
        icon="mdi:snowflake",
        bit_position=17,
        invert_logic=False,  # Bit 1 = cooling ON
    ),
    # Pump only mode (bit 13)
    EconextSwitchEntityDescription(
        key="pump_only_mode",
        param_id="",  # Set dynamically per circuit (CircuitXSettings)
        device_type=DeviceType.CIRCUIT,
        entity_category=EntityCategory.CONFIG,
        icon="mdi:pump",
        bit_position=13,
        invert_logic=False,  # Bit 1 = pump only ON
    ),
    # Pump blockage (bit 10)
    EconextSwitchEntityDescription(
        key="pump_blockage",
        param_id="",  # Set dynamically per circuit (CircuitXSettings)
        device_type=DeviceType.CIRCUIT,
        entity_category=EntityCategory.CONFIG,
        icon="mdi:pump-off",
        bit_position=10,
        invert_logic=False,  # Bit 1 = blockage ON
    ),
)


# Circuit schedule entities - bitfield for 30-minute time slots
# These are template descriptions - param_id is set dynamically per circuit
_CIRCUIT_SCHEDULE_DAYS = [
    ("sunday", "am", "pm"),
    ("monday", "am", "pm"),
    ("tuesday", "am", "pm"),
    ("wednesday", "am", "pm"),
    ("thursday", "am", "pm"),
    ("friday", "am", "pm"),
    ("saturday", "am", "pm"),
]

CIRCUIT_SCHEDULE_NUMBERS: tuple[EconextNumberEntityDescription, ...] = tuple(
    EconextNumberEntityDescription(
        key=f"schedule_{day}_{period}",
        param_id="",  # Set dynamically per circuit
        device_type=DeviceType.CIRCUIT,
        icon="mdi:calendar-clock",
        entity_category=EntityCategory.CONFIG,
        native_min_value=0,
        native_max_value=4294967295,
        native_step=1,
    )
    for day, am_period, pm_period in _CIRCUIT_SCHEDULE_DAYS
    for period in [am_period, pm_period]
)


# Circuit schedule diagnostic sensors - decoded time ranges (one per day, combines AM/PM)
# These are template descriptions - param_id_am and param_id_pm are set dynamically per circuit
CIRCUIT_SCHEDULE_DIAGNOSTIC_SENSORS: tuple[EconextSensorEntityDescription, ...] = tuple(
    EconextSensorEntityDescription(
        key=f"schedule_{day}_decoded",
        param_id="",  # Set dynamically per circuit
        param_id_am="",  # Set dynamically per circuit
        param_id_pm="",  # Set dynamically per circuit
        device_type=DeviceType.CIRCUIT,
        icon="mdi:clock-outline",
        entity_category=EntityCategory.DIAGNOSTIC,
    )
    for day, _, _ in _CIRCUIT_SCHEDULE_DAYS
)
