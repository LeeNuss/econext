"""Discovery and behaviour of optional DHW circulation parameters."""

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant.exceptions import HomeAssistantError

from custom_components.econext import binary_sensor, number, sensor, switch
from custom_components.econext.const import DOMAIN
from custom_components.econext.coordinator import EconextCoordinator


@pytest.fixture
def coordinator(all_params_parsed):
    """Build a controller with gateway write permissions."""
    with patch("homeassistant.helpers.frame.report_usage"):
        controller = EconextCoordinator(MagicMock(), MagicMock())
        controller.data = all_params_parsed
        for index in ("431", "433", "434", "435", "436"):
            controller.data[index]["writable"] = True
        controller.async_set_param = AsyncMock(return_value=True)
        yield controller


async def discover(coordinator):
    """Run all circulation platforms with the same controller."""
    entry = MagicMock(options={})
    hass = MagicMock()
    hass.data = {DOMAIN: {entry.entry_id: {"coordinator": coordinator}}}
    entities = []
    for platform in (binary_sensor, number, sensor, switch):
        await platform.async_setup_entry(hass, entry, entities.extend)
    return {e.translation_key: e for e in entities if (e.translation_key or "").startswith("recirculation_")}


async def test_pump_state(coordinator):
    """Follow a scheduled cycle and retain simple and unknown state handling."""
    pump = (await discover(coordinator))["recirculation_pump"]
    for raw, expected in (
        (0, False),
        (3, True),
        (2, False),
        (3, True),
        (2, False),
        (0, False),
        (1, True),
        (4, None),
        (5, None),
        (None, None),
    ):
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


async def test_only_raw_recirculation_settings_are_disabled_by_default(coordinator):
    """Keep the pump, controls and decoded daily schedules enabled."""
    entities = await discover(coordinator)
    assert len(entities) == 30
    assert {key for key, entity in entities.items() if not entity.entity_registry_enabled_default} == {
        "recirculation_settings_raw",
        "recirculation_schedule_settings_raw",
    }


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


async def test_circulation_switches(coordinator):
    """Concurrent writes preserve unknown flags and each other's changes."""
    register = coordinator.data["431"]
    register["value"] = 0x80000007
    entities = await discover(coordinator)
    support = entities["recirculation_support"]
    temperature = entities["recirculation_start_from_temperature"]
    assert support.unique_id != temperature.unique_id
    assert support.is_on and temperature.is_on

    async def write(index, value):
        assert index == "431"
        await asyncio.sleep(0)
        register["value"] = value
        return True

    coordinator.async_set_param.side_effect = write
    await asyncio.gather(support.async_turn_off(), temperature.async_turn_off())
    assert register["value"] == 0x80000004
    assert not support.is_on and not temperature.is_on
    await temperature.async_turn_on()
    assert register["value"] == 0x80000006
    await support.async_turn_on()
    assert register["value"] == 0x80000007


@pytest.mark.parametrize("override", [{"name": "Other"}, {"writable": False}])
async def test_circulation_switch_discovery(coordinator, override):
    """Skip unsupported controllers."""
    coordinator.data["431"].update(override)
    entities = await discover(coordinator)
    assert "recirculation_support" not in entities
    assert "recirculation_start_from_temperature" not in entities


async def test_circulation_switch_invalid_data(coordinator):
    """Do not overwrite flags when current settings are no longer available."""
    control = (await discover(coordinator))["recirculation_support"]
    coordinator.data_ready = False
    with pytest.raises(HomeAssistantError):
        await control.async_turn_off()
    coordinator.data_ready = True
    for value in (None, -1, 2**32, "invalid"):
        coordinator.data["431"]["value"] = value
        assert control.is_on is None
        with pytest.raises(HomeAssistantError):
            await control.async_turn_on()
    coordinator.async_set_param.assert_not_awaited()
