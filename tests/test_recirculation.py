"""Discovery and behaviour of optional DHW circulation parameters."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from custom_components.econext import binary_sensor, number, sensor
from custom_components.econext.const import DOMAIN
from custom_components.econext.coordinator import EconextCoordinator


@pytest.fixture
def coordinator(all_params_parsed):
    """Build a controller with gateway write permissions."""
    with patch("homeassistant.helpers.frame.report_usage"):
        controller = EconextCoordinator(MagicMock(), MagicMock())
        controller.data = all_params_parsed
        for index in ("433", "434", "435", "436"):
            controller.data[index]["writable"] = True
        controller.async_set_param = AsyncMock(return_value=True)
        yield controller


async def discover(coordinator):
    """Run all three platforms with the same controller."""
    entry = MagicMock(options={})
    hass = MagicMock()
    hass.data = {DOMAIN: {entry.entry_id: {"coordinator": coordinator}}}
    entities = []
    for platform in (binary_sensor, number, sensor):
        await platform.async_setup_entry(hass, entry, entities.extend)
    return {e.translation_key: e for e in entities if (e.translation_key or "").startswith("recirculation_")}


async def test_pump_state(coordinator):
    """An unknown state must not be mistaken for a running pump."""
    pump = (await discover(coordinator))["recirculation_pump"]
    for raw, expected in [(0, False), (1, True), (2, None), (None, None)]:
        coordinator.data["432"]["value"] = raw
        assert pump.is_on is expected
        assert pump.extra_state_attributes["raw_state"] == raw


async def test_configuration(coordinator):
    """Check exact destinations and leave undecoded values read-only."""
    entities = await discover(coordinator)
    for key, index, low, high, unit in (
        ("start_temperature", "433", 20, 60, "°C"),
        ("operation_time", "434", 1, 120, "s"),
        ("pause_time", "435", 1, 100, "min"),
        ("hysteresis", "436", 1, 20, "°C"),
    ):
        control = entities[f"recirculation_{key}"]
        assert (control.native_min_value, control.native_max_value) == (low, high)
        assert control.native_unit_of_measurement == unit
        await control.async_set_native_value(high)
        coordinator.async_set_param.assert_awaited_once_with(index, high)
        coordinator.async_set_param.reset_mock()

    for key, index in (("settings", "431"), ("schedule_settings", "439")):
        diagnostic = entities[f"recirculation_{key}_raw"]
        assert isinstance(diagnostic, sensor.EconextSensor)
        assert diagnostic.native_value == coordinator.get_param_value(index)


async def test_missing_or_incompatible_parameters(coordinator):
    """Skip unsupported settings independently of existing schedule support."""
    coordinator.data.pop("432")
    coordinator.data["433"]["writable"] = False
    coordinator.data["436"]["name"] = "Unrelated"
    entities = await discover(coordinator)
    assert "recirculation_pump" not in entities
    assert "recirculation_start_temperature" not in entities
    assert "recirculation_hysteresis" not in entities
    assert "recirculation_schedule_sunday_am" in entities
    coordinator.data["61"]["value"] = 999.0
    assert not await discover(coordinator)
