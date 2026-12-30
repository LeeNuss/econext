"""Tests for the econext sensor platform."""

from unittest.mock import MagicMock, patch

import pytest
from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfTemperature

from custom_components.econext.const import (
    CONTROLLER_SENSORS,
    DHW_SCHEDULE_DIAGNOSTIC_SENSORS,
    DeviceType,
    EconextSensorEntityDescription,
)
from custom_components.econext.coordinator import EconextCoordinator
from custom_components.econext.sensor import EconextScheduleDiagnosticSensor, EconextSensor


@pytest.fixture(autouse=True)
def patch_frame_helper():
    """Patch Home Assistant frame helper for all tests."""
    with patch("homeassistant.helpers.frame.report_usage"):
        yield


@pytest.fixture
def mock_hass() -> MagicMock:
    """Create a mock Home Assistant instance."""
    hass = MagicMock()
    return hass


@pytest.fixture
def mock_api() -> MagicMock:
    """Create a mock API."""
    return MagicMock()


@pytest.fixture
def coordinator(mock_hass: MagicMock, mock_api: MagicMock, all_params_parsed: dict) -> EconextCoordinator:
    """Create a coordinator with data."""
    coordinator = EconextCoordinator(mock_hass, mock_api)
    coordinator.data = all_params_parsed
    return coordinator


class TestControllerSensorsDefinition:
    """Test that controller sensor definitions are correct."""

    def test_all_sensors_have_required_fields(self) -> None:
        """Test all sensors have required key and param_id."""
        for sensor in CONTROLLER_SENSORS:
            assert sensor.key, "Sensor must have a key"
            assert sensor.param_id, "Sensor must have a param_id"

    def test_outdoor_temperature_sensor_config(self) -> None:
        """Test outdoor temperature sensor has correct configuration."""
        outdoor_temp = next(s for s in CONTROLLER_SENSORS if s.key == "outdoor_temperature")

        assert outdoor_temp.param_id == "68"
        assert outdoor_temp.device_class == SensorDeviceClass.TEMPERATURE
        assert outdoor_temp.state_class == SensorStateClass.MEASUREMENT
        assert outdoor_temp.native_unit_of_measurement == UnitOfTemperature.CELSIUS
        assert outdoor_temp.precision == 1

    def test_wifi_signal_sensor_config(self) -> None:
        """Test WiFi signal sensor has correct configuration."""
        wifi_signal = next(s for s in CONTROLLER_SENSORS if s.key == "wifi_signal_strength")

        assert wifi_signal.param_id == "380"
        assert wifi_signal.device_class is None  # % is not valid for SIGNAL_STRENGTH
        assert wifi_signal.native_unit_of_measurement == PERCENTAGE
        assert wifi_signal.entity_category == EntityCategory.DIAGNOSTIC

    def test_diagnostic_sensors_have_entity_category(self) -> None:
        """Test diagnostic sensors have correct entity category."""
        diagnostic_keys = [
            "software_version",
            "hardware_version",
            "uid",
            "device_name",
            "compilation_date",
            "reset_counter",
            "wifi_ssid",
            "wifi_signal_strength",
            "wifi_ip_address",
            "lan_ip_address",
        ]

        for key in diagnostic_keys:
            sensor = next(s for s in CONTROLLER_SENSORS if s.key == key)
            assert sensor.entity_category == EntityCategory.DIAGNOSTIC, f"{key} should be diagnostic"


class TestEconextSensor:
    """Test the EconextSensor class."""

    def test_sensor_initialization(self, coordinator: EconextCoordinator) -> None:
        """Test sensor initialization."""
        description = EconextSensorEntityDescription(
            key="test_sensor",
            param_id="68",
            device_class=SensorDeviceClass.TEMPERATURE,
            native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        )

        sensor = EconextSensor(coordinator, description)

        assert sensor._attr_translation_key == "test_sensor"
        assert sensor._attr_device_class == SensorDeviceClass.TEMPERATURE
        assert sensor._attr_native_unit_of_measurement == UnitOfTemperature.CELSIUS

    def test_sensor_unique_id(self, coordinator: EconextCoordinator) -> None:
        """Test sensor unique_id generation."""
        description = EconextSensorEntityDescription(
            key="test_sensor",
            param_id="68",
        )

        sensor = EconextSensor(coordinator, description)

        # UID from fixture is "2L7SDPN6KQ38CIH2401K01U"
        assert sensor._attr_unique_id == "2L7SDPN6KQ38CIH2401K01U_68"

    def test_sensor_native_value(self, coordinator: EconextCoordinator) -> None:
        """Test sensor returns correct native value."""
        description = EconextSensorEntityDescription(
            key="outdoor_temperature",
            param_id="68",
        )

        sensor = EconextSensor(coordinator, description)
        value = sensor.native_value

        # From fixture, param 68 (TempWthr) = 10.0
        assert value == 10.0

    def test_sensor_native_value_with_precision(self, coordinator: EconextCoordinator) -> None:
        """Test sensor applies precision rounding."""
        description = EconextSensorEntityDescription(
            key="outdoor_temperature",
            param_id="68",
            precision=0,
        )

        sensor = EconextSensor(coordinator, description)
        value = sensor.native_value

        # 10.0 rounded to 0 decimal places = 10
        assert value == 10

    def test_sensor_string_value(self, coordinator: EconextCoordinator) -> None:
        """Test sensor handles string values."""
        description = EconextSensorEntityDescription(
            key="software_version",
            param_id="0",
        )

        sensor = EconextSensor(coordinator, description)
        value = sensor.native_value

        # From fixture, param 0 (PS) = "S024.25"
        assert value == "S024.25"

    def test_sensor_device_info_controller(self, coordinator: EconextCoordinator) -> None:
        """Test sensor device info for controller."""
        description = EconextSensorEntityDescription(
            key="test_sensor",
            param_id="68",
            device_type=DeviceType.CONTROLLER,
        )

        sensor = EconextSensor(coordinator, description)
        device_info = sensor.device_info

        assert ("econext", "2L7SDPN6KQ38CIH2401K01U") in device_info["identifiers"]
        assert device_info["name"] == "ecoMAX360i"
        assert device_info["manufacturer"] == "Plum"

    def test_sensor_availability_valid(self, coordinator: EconextCoordinator) -> None:
        """Test sensor is available when data is valid."""
        coordinator.last_update_success = True

        description = EconextSensorEntityDescription(
            key="outdoor_temperature",
            param_id="68",
            device_class=SensorDeviceClass.TEMPERATURE,
        )

        sensor = EconextSensor(coordinator, description)

        assert sensor.available is True

    def test_sensor_availability_missing_param(self, coordinator: EconextCoordinator) -> None:
        """Test sensor is unavailable when param is missing."""
        coordinator.last_update_success = True

        description = EconextSensorEntityDescription(
            key="test_sensor",
            param_id="99999",  # Non-existent param
        )

        sensor = EconextSensor(coordinator, description)

        assert sensor.available is False

    def test_temperature_sensor_invalid_value(self, coordinator: EconextCoordinator) -> None:
        """Test temperature sensor treats 999.0 as invalid."""
        coordinator.last_update_success = True
        # Modify fixture data to have invalid temp
        coordinator.data["68"] = {"value": 999.0, "name": "TempWthr", "info": 23}

        description = EconextSensorEntityDescription(
            key="outdoor_temperature",
            param_id="68",
            device_class=SensorDeviceClass.TEMPERATURE,
        )

        sensor = EconextSensor(coordinator, description)

        assert sensor.available is False


class TestEnumSensor:
    """Test enum sensor functionality."""

    def test_flap_valve_enum_value(self, coordinator: EconextCoordinator) -> None:
        """Test flap valve sensor returns mapped enum value."""
        from custom_components.econext.const import FLAP_VALVE_STATE_MAPPING, FLAP_VALVE_STATE_OPTIONS

        description = EconextSensorEntityDescription(
            key="flap_valve_state",
            param_id="83",
            device_class=SensorDeviceClass.ENUM,
            options=FLAP_VALVE_STATE_OPTIONS,
            value_map=FLAP_VALVE_STATE_MAPPING,
        )

        sensor = EconextSensor(coordinator, description)

        # From fixture, param 83 = 0 which maps to "ch"
        assert sensor.native_value == "ch"
        assert sensor._attr_options == ["ch", "dhw", "unknown"]

    def _active_mode_sensor(self, coordinator: EconextCoordinator, mode: int, flap: int):
        """Build an active_operating_mode sensor with param 495 and flap valve 83 set."""
        from custom_components.econext.const import ACTIVE_MODE_OPTIONS
        from custom_components.econext.sensor import EconextActiveOperatingModeSensor

        coordinator.data["495"]["value"] = mode
        coordinator.data["83"] = {"value": flap, "name": "flapValveStates", "info": 23}

        description = EconextSensorEntityDescription(
            key="active_operating_mode",
            param_id="495",
            device_class=SensorDeviceClass.ENUM,
            options=ACTIVE_MODE_OPTIONS,
        )
        return EconextActiveOperatingModeSensor(coordinator, description)

    def test_active_operating_mode_winter_heating(self, coordinator: EconextCoordinator) -> None:
        """Value 4 (winter + heating bit), flap on CH -> heating."""
        sensor = self._active_mode_sensor(coordinator, mode=4, flap=0)
        assert sensor.native_value == "heating"
        assert "heating" in sensor._attr_options

    def test_active_operating_mode_winter_idle_standby(self, coordinator: EconextCoordinator) -> None:
        """Value 0 (winter idle, no bits) -> standby."""
        sensor = self._active_mode_sensor(coordinator, mode=0, flap=0)
        assert sensor.native_value == "standby"

    def test_active_operating_mode_summer_idle_standby(self, coordinator: EconextCoordinator) -> None:
        """Value 1 (summer season bit only, HP idle) -> standby."""
        sensor = self._active_mode_sensor(coordinator, mode=1, flap=0)
        assert sensor.native_value == "standby"

    def test_active_operating_mode_cooling(self, coordinator: EconextCoordinator) -> None:
        """Value 3 (summer + cooling bit) -> cooling."""
        sensor = self._active_mode_sensor(coordinator, mode=3, flap=0)
        assert sensor.native_value == "cooling"

    def test_active_operating_mode_dhw(self, coordinator: EconextCoordinator) -> None:
        """Value 5 (heating bit) with flap routed to DHW -> dhw."""
        sensor = self._active_mode_sensor(coordinator, mode=5, flap=3)
        assert sensor.native_value == "dhw"
        assert "dhw" in sensor._attr_options

    def test_active_operating_mode_heating_flap_on_ch(self, coordinator: EconextCoordinator) -> None:
        """Heating bit set but flap on CH -> heating, not dhw."""
        sensor = self._active_mode_sensor(coordinator, mode=5, flap=0)
        assert sensor.native_value == "heating"

    def test_enum_sensor_unmapped_value_returns_unknown(self, coordinator: EconextCoordinator) -> None:
        """Test enum sensor returns 'unknown' for unmapped values (e.g., 65336)."""
        from custom_components.econext.const import HP_STATUS_WORK_MODE_MAPPING, HP_STATUS_WORK_MODE_OPTIONS

        coordinator.data["1350"] = {"value": 65336, "name": "HPStatusWorkMode", "info": 23}

        description = EconextSensorEntityDescription(
            key="hp_status_work_mode",
            param_id="1350",
            device_class=SensorDeviceClass.ENUM,
            options=HP_STATUS_WORK_MODE_OPTIONS,
            value_map=HP_STATUS_WORK_MODE_MAPPING,
        )

        sensor = EconextSensor(coordinator, description)
        assert sensor.native_value == "unknown"
        assert "unknown" in sensor._attr_options

    def test_current_season_summer_manual(self, coordinator: EconextCoordinator) -> None:
        """current_season decodes raw 1 (manual summer) to 'summer'."""
        from custom_components.econext.const import CURRENT_SEASON_OPTIONS, decode_current_season

        coordinator.data["162"] = {"id": 162, "value": 1}

        description = EconextSensorEntityDescription(
            key="current_season",
            param_id="162",
            device_class=SensorDeviceClass.ENUM,
            options=CURRENT_SEASON_OPTIONS,
            value_fn=decode_current_season,
        )

        sensor = EconextSensor(coordinator, description)
        assert sensor.native_value == "summer"
        assert sensor._attr_options == ["summer", "winter", "unknown"]

    def test_current_season_winter_manual(self, coordinator: EconextCoordinator) -> None:
        """current_season decodes raw 2 (manual winter) to 'winter'."""
        from custom_components.econext.const import CURRENT_SEASON_OPTIONS, decode_current_season

        coordinator.data["162"] = {"id": 162, "value": 2}

        description = EconextSensorEntityDescription(
            key="current_season",
            param_id="162",
            device_class=SensorDeviceClass.ENUM,
            options=CURRENT_SEASON_OPTIONS,
            value_fn=decode_current_season,
        )

        sensor = EconextSensor(coordinator, description)
        assert sensor.native_value == "winter"

    def test_current_season_summer_auto(self, coordinator: EconextCoordinator) -> None:
        """current_season decodes raw 5 (auto resolved to summer) to 'summer'."""
        from custom_components.econext.const import CURRENT_SEASON_OPTIONS, decode_current_season

        coordinator.data["162"] = {"id": 162, "value": 5}

        description = EconextSensorEntityDescription(
            key="current_season",
            param_id="162",
            device_class=SensorDeviceClass.ENUM,
            options=CURRENT_SEASON_OPTIONS,
            value_fn=decode_current_season,
        )

        sensor = EconextSensor(coordinator, description)
        assert sensor.native_value == "summer"

    def test_current_season_winter_auto(self, coordinator: EconextCoordinator) -> None:
        """current_season decodes raw 6 (auto resolved to winter) to 'winter'."""
        from custom_components.econext.const import CURRENT_SEASON_OPTIONS, decode_current_season

        coordinator.data["162"] = {"id": 162, "value": 6}

        description = EconextSensorEntityDescription(
            key="current_season",
            param_id="162",
            device_class=SensorDeviceClass.ENUM,
            options=CURRENT_SEASON_OPTIONS,
            value_fn=decode_current_season,
        )

        sensor = EconextSensor(coordinator, description)
        assert sensor.native_value == "winter"

    def test_current_season_neither_bit_set(self, coordinator: EconextCoordinator) -> None:
        """current_season returns None when neither season bit is set."""
        from custom_components.econext.const import CURRENT_SEASON_OPTIONS, decode_current_season

        coordinator.data["162"] = {"id": 162, "value": 0}

        description = EconextSensorEntityDescription(
            key="current_season",
            param_id="162",
            device_class=SensorDeviceClass.ENUM,
            options=CURRENT_SEASON_OPTIONS,
            value_fn=decode_current_season,
        )

        sensor = EconextSensor(coordinator, description)
        assert sensor.native_value is None

    def test_decode_current_season_helper(self) -> None:
        """decode_current_season covers all four valid bitmap values."""
        from custom_components.econext.const import decode_current_season

        assert decode_current_season(1) == "summer"
        assert decode_current_season(2) == "winter"
        assert decode_current_season(5) == "summer"
        assert decode_current_season(6) == "winter"
        assert decode_current_season(0) is None
        # Bit 0 wins if both season bits are somehow set
        assert decode_current_season(3) == "summer"

    def test_enum_sensor_unmapped_value_logs_warning(self, coordinator: EconextCoordinator, caplog: pytest.LogCaptureFixture) -> None:
        """Test enum sensor logs a warning with the raw value for unmapped values."""
        from custom_components.econext.const import HP_STATUS_WORK_MODE_MAPPING, HP_STATUS_WORK_MODE_OPTIONS

        coordinator.data["1350"] = {"value": 99, "name": "HPStatusWorkMode", "info": 23}

        description = EconextSensorEntityDescription(
            key="hp_status_work_mode",
            param_id="1350",
            device_class=SensorDeviceClass.ENUM,
            options=HP_STATUS_WORK_MODE_OPTIONS,
            value_map=HP_STATUS_WORK_MODE_MAPPING,
        )

        sensor = EconextSensor(coordinator, description)

        with caplog.at_level("WARNING"):
            result = sensor.native_value

        assert result == "unknown"
        assert "Unmapped value 99" in caplog.text
        assert "hp_status_work_mode" in caplog.text


class TestSensorEntityCategory:
    """Test sensor entity categories."""

    def test_diagnostic_sensor_has_category(self, coordinator: EconextCoordinator) -> None:
        """Test diagnostic sensor has correct entity category."""
        description = EconextSensorEntityDescription(
            key="software_version",
            param_id="0",
            entity_category=EntityCategory.DIAGNOSTIC,
        )

        sensor = EconextSensor(coordinator, description)

        assert sensor._attr_entity_category == EntityCategory.DIAGNOSTIC

    def test_measurement_sensor_no_category(self, coordinator: EconextCoordinator) -> None:
        """Test measurement sensor has no entity category."""
        description = EconextSensorEntityDescription(
            key="outdoor_temperature",
            param_id="68",
        )

        sensor = EconextSensor(coordinator, description)

        assert not hasattr(sensor, "_attr_entity_category") or sensor._attr_entity_category is None


class TestCircuitSensors:
    """Test circuit sensor functionality."""

    def test_circuit_sensor_definitions(self) -> None:
        """Test circuit sensor definitions are correct."""
        from custom_components.econext.const import CIRCUIT_SENSORS

        assert len(CIRCUIT_SENSORS) == 6
        keys = {s.key for s in CIRCUIT_SENSORS}
        assert keys == {
            "thermostat_temp",
            "calc_temp",
            "flow_temp",
            "room_temp_setpoint",
            "active_preset_mode",
            "boost_time_remaining",
        }

        # Temperature sensors should have correct attributes
        temp_sensors = [s for s in CIRCUIT_SENSORS if s.device_class == SensorDeviceClass.TEMPERATURE]
        assert len(temp_sensors) == 4
        for sensor in temp_sensors:
            assert sensor.state_class == SensorStateClass.MEASUREMENT
            assert sensor.native_unit_of_measurement == UnitOfTemperature.CELSIUS
            assert sensor.precision == 1
            assert sensor.device_type == DeviceType.CIRCUIT

    def test_circuit_thermostat_temp_sensor(self, coordinator: EconextCoordinator) -> None:
        """Test circuit thermostat temperature sensor."""
        description = EconextSensorEntityDescription(
            key="thermostat_temp",
            param_id="327",  # Circuit2thermostatTemp
            device_type=DeviceType.CIRCUIT,
            device_class=SensorDeviceClass.TEMPERATURE,
            state_class=SensorStateClass.MEASUREMENT,
            native_unit_of_measurement=UnitOfTemperature.CELSIUS,
            icon="mdi:thermometer",
            precision=1,
        )

        sensor = EconextSensor(coordinator, description, device_id="circuit_2")

        # From fixture, param 327 = 19.93, rounded to 19.9 with precision=1
        assert sensor.native_value == 19.9
        assert sensor._attr_device_class == SensorDeviceClass.TEMPERATURE
        assert sensor._attr_native_unit_of_measurement == UnitOfTemperature.CELSIUS
        assert sensor._device_id == "circuit_2"

    def test_circuit_calc_temp_sensor(self, coordinator: EconextCoordinator) -> None:
        """Test circuit calculated temperature sensor."""
        description = EconextSensorEntityDescription(
            key="calc_temp",
            param_id="287",  # Circuit2CalcTemp
            device_type=DeviceType.CIRCUIT,
            device_class=SensorDeviceClass.TEMPERATURE,
            state_class=SensorStateClass.MEASUREMENT,
            native_unit_of_measurement=UnitOfTemperature.CELSIUS,
            icon="mdi:thermometer-auto",
            precision=1,
        )

        sensor = EconextSensor(coordinator, description, device_id="circuit_2")

        # From fixture, param 287 = 35.92, rounded to 35.9 with precision=1
        assert sensor.native_value == 35.9
        assert sensor._attr_icon == "mdi:thermometer-auto"

    def test_circuit_flow_temp_param_mapping(self) -> None:
        """Circuits 2-7 read their own flow sensor, circuit 1 has none."""
        from custom_components.econext.climate import CIRCUITS
        from custom_components.econext.sensor import _get_circuit_param_id

        assert _get_circuit_param_id(CIRCUITS[1], "flow_temp") is None
        assert _get_circuit_param_id(CIRCUITS[2], "flow_temp") == "66"
        assert _get_circuit_param_id(CIRCUITS[3], "flow_temp") == "67"

    def test_circuit_flow_temp_sensor(self, coordinator: EconextCoordinator) -> None:
        """Test circuit flow temperature sensor."""
        description = EconextSensorEntityDescription(
            key="flow_temp",
            param_id="66",  # TempCircuit2
            device_type=DeviceType.CIRCUIT,
            device_class=SensorDeviceClass.TEMPERATURE,
            state_class=SensorStateClass.MEASUREMENT,
            native_unit_of_measurement=UnitOfTemperature.CELSIUS,
            icon="mdi:thermometer-water",
            precision=1,
        )

        sensor = EconextSensor(coordinator, description, device_id="circuit_2")

        # From fixture, param 66 = 31.2
        assert sensor.native_value == 31.2

    def test_circuit_room_temp_setpoint_sensor(self, coordinator: EconextCoordinator) -> None:
        """Test circuit room temperature setpoint sensor."""
        description = EconextSensorEntityDescription(
            key="room_temp_setpoint",
            param_id="92",  # Circuit2_romTempSet
            device_type=DeviceType.CIRCUIT,
            device_class=SensorDeviceClass.TEMPERATURE,
            state_class=SensorStateClass.MEASUREMENT,
            native_unit_of_measurement=UnitOfTemperature.CELSIUS,
            icon="mdi:target",
            precision=1,
        )

        sensor = EconextSensor(coordinator, description, device_id="circuit_2")

        # From fixture, param 92 = 21.0
        assert sensor.native_value == 21.0
        assert sensor._attr_icon == "mdi:target"

    def test_circuit_sensor_invalid_temp(self, coordinator: EconextCoordinator) -> None:
        """Test circuit sensor handles invalid temperature (999.0)."""
        coordinator.last_update_success = True
        coordinator.data["327"] = {"value": 999.0, "name": "Circuit2thermostatTemp", "info": 23}

        description = EconextSensorEntityDescription(
            key="thermostat_temp",
            param_id="327",
            device_type=DeviceType.CIRCUIT,
            device_class=SensorDeviceClass.TEMPERATURE,
        )

        sensor = EconextSensor(coordinator, description, device_id="circuit_2")

        # 999.0 should be treated as unavailable
        assert sensor.available is False

    def test_circuit_sensor_with_device_id(self, coordinator: EconextCoordinator) -> None:
        """Test circuit sensor is associated with correct device."""
        description = EconextSensorEntityDescription(
            key="thermostat_temp",
            param_id="327",
            device_type=DeviceType.CIRCUIT,
        )

        # Create sensor for circuit 2
        sensor = EconextSensor(coordinator, description, device_id="circuit_2")

        assert sensor._device_id == "circuit_2"
        assert sensor._param_id == "327"

        # Unique ID should include circuit device_id
        assert "circuit_2" in sensor.unique_id


class TestScheduleBitfieldDecoder:
    """Test the decode_schedule_bitfield function."""

    def test_decode_empty_schedule(self) -> None:
        """Test decoding a schedule with no active periods."""
        from custom_components.econext.sensor import decode_schedule_bitfield

        result = decode_schedule_bitfield(0, is_am=True)
        assert result == "No active periods"

        result = decode_schedule_bitfield(0, is_am=False)
        assert result == "No active periods"

    def test_decode_am_single_slot(self) -> None:
        """Test decoding a single 30-minute slot in AM period."""
        from custom_components.econext.sensor import decode_schedule_bitfield

        # Bit 0 = 00:00-00:30
        result = decode_schedule_bitfield(1, is_am=True)
        assert result == "00:00-00:30"

        # Bit 1 = 00:30-01:00
        result = decode_schedule_bitfield(2, is_am=True)
        assert result == "00:30-01:00"

        # Bit 8 = 04:00-04:30
        result = decode_schedule_bitfield(256, is_am=True)
        assert result == "04:00-04:30"

    def test_decode_pm_single_slot(self) -> None:
        """Test decoding a single 30-minute slot in PM period."""
        from custom_components.econext.sensor import decode_schedule_bitfield

        # Bit 0 in PM = 12:00-12:30
        result = decode_schedule_bitfield(1, is_am=False)
        assert result == "12:00-12:30"

        # Bit 1 in PM = 12:30-13:00
        result = decode_schedule_bitfield(2, is_am=False)
        assert result == "12:30-13:00"

        # Bit 8 in PM = 16:00-16:30
        result = decode_schedule_bitfield(256, is_am=False)
        assert result == "16:00-16:30"

    def test_decode_am_continuous_range(self) -> None:
        """Test decoding a continuous time range in AM period."""
        from custom_components.econext.sensor import decode_schedule_bitfield

        # Bits 8-10 set (256 + 512 + 1024 = 1792) = 04:00-05:30
        result = decode_schedule_bitfield(1792, is_am=True)
        assert result == "04:00-05:30"

        # Bits 0-3 set (1 + 2 + 4 + 8 = 15) = 00:00-02:00
        result = decode_schedule_bitfield(15, is_am=True)
        assert result == "00:00-02:00"

    def test_decode_pm_continuous_range(self) -> None:
        """Test decoding a continuous time range in PM period."""
        from custom_components.econext.sensor import decode_schedule_bitfield

        # Bits 8-10 set (1792) in PM = 16:00-17:30
        result = decode_schedule_bitfield(1792, is_am=False)
        assert result == "16:00-17:30"

        # Bits 10-15 set (64512) in PM = 17:00-20:00
        result = decode_schedule_bitfield(64512, is_am=False)
        assert result == "17:00-20:00"

    def test_decode_multiple_ranges(self) -> None:
        """Test decoding multiple separate time ranges."""
        from custom_components.econext.sensor import decode_schedule_bitfield

        # Bits 0-1 and 4-5 set (3 + 48 = 51) = 00:00-01:00, 02:00-03:00
        result = decode_schedule_bitfield(51, is_am=True)
        assert result == "00:00-01:00, 02:00-03:00"

        # Bits 2-3 and 8-9 set (12 + 768 = 780) = 01:00-02:00, 04:00-05:00
        result = decode_schedule_bitfield(780, is_am=True)
        assert result == "01:00-02:00, 04:00-05:00"

    def test_decode_all_slots_am(self) -> None:
        """Test decoding all 24 slots in AM period."""
        from custom_components.econext.sensor import decode_schedule_bitfield

        # All 24 bits set (2^24 - 1 = 16777215) = 00:00-12:00
        result = decode_schedule_bitfield(16777215, is_am=True)
        assert result == "00:00-12:00"

    def test_decode_all_slots_pm(self) -> None:
        """Test decoding all 24 slots in PM period."""
        from custom_components.econext.sensor import decode_schedule_bitfield

        # All 24 bits set (16777215) in PM = 12:00-24:00
        result = decode_schedule_bitfield(16777215, is_am=False)
        assert result == "12:00-24:00"

    def test_decode_last_slot_am(self) -> None:
        """Test decoding the last slot in AM period."""
        from custom_components.econext.sensor import decode_schedule_bitfield

        # Bit 23 (last slot) = 11:30-12:00
        result = decode_schedule_bitfield(8388608, is_am=True)
        assert result == "11:30-12:00"

    def test_decode_last_slot_pm(self) -> None:
        """Test decoding the last slot in PM period."""
        from custom_components.econext.sensor import decode_schedule_bitfield

        # Bit 23 in PM = 23:30-24:00
        result = decode_schedule_bitfield(8388608, is_am=False)
        assert result == "23:30-24:00"

    def test_decode_complex_pattern(self) -> None:
        """Test decoding a complex realistic pattern."""
        from custom_components.econext.sensor import decode_schedule_bitfield

        # Morning: 06:00-09:00 (bits 12-17 = 258048)
        # Evening: 17:00-22:00 (bits 34-43 would be in PM, but we only have 24 bits)
        # For AM: bits 12-17 = 06:00-09:00
        result = decode_schedule_bitfield(258048, is_am=True)
        assert result == "06:00-09:00"

        # For PM: bits 10-19 = 17:00-22:00
        result = decode_schedule_bitfield(1047552, is_am=False)
        assert result == "17:00-22:00"


class TestScheduleDiagnosticSensor:
    """Test the EconextScheduleDiagnosticSensor class (combines AM+PM)."""

    def test_diagnostic_sensor_combined_schedule(self, coordinator: EconextCoordinator) -> None:
        """Test diagnostic sensor combining AM and PM schedules."""
        from custom_components.econext.sensor import EconextScheduleDiagnosticSensor

        # Set DHW Sunday AM schedule: bits 8-10 set (1792) = 04:00-05:30
        coordinator.data["120"] = {"id": 120, "value": 1792}
        # Set DHW Sunday PM schedule: bits 10-15 (64512) = 17:00-20:00
        coordinator.data["121"] = {"id": 121, "value": 64512}

        description = EconextSensorEntityDescription(
            key="hdw_schedule_sunday_decoded",
            param_id="120",
            param_id_am="120",
            param_id_pm="121",
            device_type=DeviceType.CONTROLLER,
            entity_category=EntityCategory.DIAGNOSTIC,
        )

        sensor = EconextScheduleDiagnosticSensor(coordinator, description)
        assert sensor.native_value == "04:00-05:30, 17:00-20:00"

    def test_diagnostic_sensor_only_am_active(self, coordinator: EconextCoordinator) -> None:
        """Test diagnostic sensor with only AM schedule active."""
        from custom_components.econext.sensor import EconextScheduleDiagnosticSensor

        # AM schedule active
        coordinator.data["120"] = {"id": 120, "value": 1792}
        # PM schedule empty
        coordinator.data["121"] = {"id": 121, "value": 0}

        description = EconextSensorEntityDescription(
            key="hdw_schedule_sunday_decoded",
            param_id="120",
            param_id_am="120",
            param_id_pm="121",
            device_type=DeviceType.CONTROLLER,
            entity_category=EntityCategory.DIAGNOSTIC,
        )

        sensor = EconextScheduleDiagnosticSensor(coordinator, description)
        assert sensor.native_value == "04:00-05:30"

    def test_diagnostic_sensor_only_pm_active(self, coordinator: EconextCoordinator) -> None:
        """Test diagnostic sensor with only PM schedule active."""
        from custom_components.econext.sensor import EconextScheduleDiagnosticSensor

        # AM schedule empty
        coordinator.data["120"] = {"id": 120, "value": 0}
        # PM schedule active
        coordinator.data["121"] = {"id": 121, "value": 64512}

        description = EconextSensorEntityDescription(
            key="hdw_schedule_sunday_decoded",
            param_id="120",
            param_id_am="120",
            param_id_pm="121",
            device_type=DeviceType.CONTROLLER,
            entity_category=EntityCategory.DIAGNOSTIC,
        )

        sensor = EconextScheduleDiagnosticSensor(coordinator, description)
        assert sensor.native_value == "17:00-20:00"

    def test_diagnostic_sensor_no_active_periods(self, coordinator: EconextCoordinator) -> None:
        """Test diagnostic sensor with no active periods in either AM or PM."""
        from custom_components.econext.sensor import EconextScheduleDiagnosticSensor

        # Both schedules empty
        coordinator.data["120"] = {"id": 120, "value": 0}
        coordinator.data["121"] = {"id": 121, "value": 0}

        description = EconextSensorEntityDescription(
            key="hdw_schedule_sunday_decoded",
            param_id="120",
            param_id_am="120",
            param_id_pm="121",
            device_type=DeviceType.CONTROLLER,
            entity_category=EntityCategory.DIAGNOSTIC,
        )

        sensor = EconextScheduleDiagnosticSensor(coordinator, description)
        assert sensor.native_value == "No active periods"

    def test_diagnostic_sensor_none_value(self, coordinator: EconextCoordinator) -> None:
        """Test diagnostic sensor returns None when param value is None."""
        from custom_components.econext.sensor import EconextScheduleDiagnosticSensor

        # Set AM value to None
        coordinator.data["120"] = {"id": 120, "value": None}
        coordinator.data["121"] = {"id": 121, "value": 0}

        description = EconextSensorEntityDescription(
            key="hdw_schedule_sunday_decoded",
            param_id="120",
            param_id_am="120",
            param_id_pm="121",
            device_type=DeviceType.CONTROLLER,
            entity_category=EntityCategory.DIAGNOSTIC,
        )

        sensor = EconextScheduleDiagnosticSensor(coordinator, description)
        assert sensor.native_value is None

    def test_diagnostic_sensor_missing_am_param(self, coordinator: EconextCoordinator) -> None:
        """Test diagnostic sensor returns None when AM param is missing."""
        from custom_components.econext.sensor import EconextScheduleDiagnosticSensor

        # Remove AM param from data
        if "120" in coordinator.data:
            del coordinator.data["120"]
        coordinator.data["121"] = {"id": 121, "value": 0}

        description = EconextSensorEntityDescription(
            key="hdw_schedule_sunday_decoded",
            param_id="120",
            param_id_am="120",
            param_id_pm="121",
            device_type=DeviceType.CONTROLLER,
            entity_category=EntityCategory.DIAGNOSTIC,
        )

        sensor = EconextScheduleDiagnosticSensor(coordinator, description)
        assert sensor.native_value is None

    def test_diagnostic_sensor_missing_pm_param(self, coordinator: EconextCoordinator) -> None:
        """Test diagnostic sensor returns None when PM param is missing."""
        from custom_components.econext.sensor import EconextScheduleDiagnosticSensor

        # Remove PM param from data
        coordinator.data["120"] = {"id": 120, "value": 0}
        if "121" in coordinator.data:
            del coordinator.data["121"]

        description = EconextSensorEntityDescription(
            key="hdw_schedule_sunday_decoded",
            param_id="120",
            param_id_am="120",
            param_id_pm="121",
            device_type=DeviceType.CONTROLLER,
            entity_category=EntityCategory.DIAGNOSTIC,
        )

        sensor = EconextScheduleDiagnosticSensor(coordinator, description)
        assert sensor.native_value is None

    def test_diagnostic_sensor_all_day(self, coordinator: EconextCoordinator) -> None:
        """Test diagnostic sensor with all slots active (full day)."""
        from custom_components.econext.sensor import EconextScheduleDiagnosticSensor

        # All 24 bits set for both AM and PM (16777215)
        coordinator.data["120"] = {"id": 120, "value": 16777215}
        coordinator.data["121"] = {"id": 121, "value": 16777215}

        description = EconextSensorEntityDescription(
            key="hdw_schedule_sunday_decoded",
            param_id="120",
            param_id_am="120",
            param_id_pm="121",
            device_type=DeviceType.CONTROLLER,
            entity_category=EntityCategory.DIAGNOSTIC,
        )

        sensor = EconextScheduleDiagnosticSensor(coordinator, description)
        assert sensor.native_value == "00:00-12:00, 12:00-24:00"


class TestSubDeviceViaDevice:
    """Test how sub-devices link to the main controller device."""

    def _dhw_sensor(self, coordinator: EconextCoordinator) -> EconextSensor:
        description = EconextSensorEntityDescription(
            key="test_dhw_sensor",
            param_id="68",
            device_type=DeviceType.DHW,
        )
        return EconextSensor(coordinator, description, device_id="dhw")

    def test_uses_via_device_id_when_main_device_registered(self, coordinator: EconextCoordinator) -> None:
        """Sub-devices reference the main device by registry id, not the deprecated via_device."""
        coordinator.main_device_id = "main-device-registry-id"

        with patch("custom_components.econext.entity._HAS_VIA_DEVICE_ID", True):
            device_info = self._dhw_sensor(coordinator).device_info

        assert device_info["via_device_id"] == "main-device-registry-id"
        assert "via_device" not in device_info

    def test_falls_back_to_via_device_without_main_device_id(self, coordinator: EconextCoordinator) -> None:
        """Without a registered main device id, the identifier-based via_device is used."""
        device_info = self._dhw_sensor(coordinator).device_info

        assert device_info["via_device"] == ("econext", "2L7SDPN6KQ38CIH2401K01U")
        assert "via_device_id" not in device_info

    def test_falls_back_to_via_device_on_older_home_assistant(self, coordinator: EconextCoordinator) -> None:
        """On HA versions without DeviceInfo['via_device_id'], keep using via_device."""
        coordinator.main_device_id = "main-device-registry-id"

        with patch("custom_components.econext.entity._HAS_VIA_DEVICE_ID", False):
            device_info = self._dhw_sensor(coordinator).device_info

        assert device_info["via_device"] == ("econext", "2L7SDPN6KQ38CIH2401K01U")
        assert "via_device_id" not in device_info


def test_recirculation_schedule_decoding(coordinator):
    """Decode each day's circulation pair independently of the hot water schedule."""
    descriptions = {desc.key: desc for desc in DHW_SCHEDULE_DIAGNOSTIC_SENSORS}
    for day in ("Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"):
        desc = descriptions[f"recirculation_schedule_{day.lower()}_decoded"]
        am = coordinator.get_param(desc.param_id_am)
        pm = coordinator.get_param(desc.param_id_pm)
        assert am["name"] == f"Circulation{day}AM"
        assert pm["name"] == f"Circulation{day}PM"
        am["value"] = 1
        pm["value"] = 2
        sensor = EconextScheduleDiagnosticSensor(coordinator, desc)
        assert sensor.native_value == "00:00-00:30, 12:30-13:00"
