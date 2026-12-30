"""Switch platform for ecoNEXT integration."""

import asyncio
import logging

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .climate import CIRCUITS, is_circuit_enabled
from .const import (
    CIRCUIT_SWITCHES,
    CONF_THERMOSTAT_ENTITY,
    CONTROLLER_SWITCHES,
    DHW_SWITCHES,
    DOMAIN,
    EconextSwitchEntityDescription,
    HEATPUMP_SWITCHES,
    RECIRCULATION_SWITCHES,
)
from .cooling.entity import build_cooling_switches
from .coordinator import EconextCoordinator
from .entity import EconextEntity

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up ecoNEXT switch entities from a config entry."""
    coordinator: EconextCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]

    entities: list[EconextSwitch] = []

    # Add controller switch entities
    for description in CONTROLLER_SWITCHES:
        # Only add if parameter exists in data
        if coordinator.get_param(description.param_id) is not None:
            entities.append(EconextSwitch(coordinator, description))
        else:
            _LOGGER.debug(
                "Skipping switch %s - parameter %s not found",
                description.key,
                description.param_id,
            )

    # Add DHW switch entities if DHW device should be created
    dhw_temp_param = coordinator.get_param("61")
    if dhw_temp_param is not None:
        dhw_temp_value = dhw_temp_param.get("value")
        if dhw_temp_value is not None and dhw_temp_value != 999.0:
            for description in DHW_SWITCHES:
                if coordinator.get_param(description.param_id) is not None:
                    entities.append(EconextSwitch(coordinator, description))
                else:
                    _LOGGER.debug(
                        "Skipping DHW switch %s - parameter %s not found",
                        description.key,
                        description.param_id,
                    )

            settings = coordinator.get_param("431")
            if settings and settings.get("name") == "CirculationSettings" and settings.get("writable"):
                lock = asyncio.Lock()
                entities.extend(RecirculationSwitch(coordinator, desc, lock) for desc in RECIRCULATION_SWITCHES)

    # Add heat pump switch entities if heat pump device should be created
    heatpump_param = coordinator.get_param("1133")
    if heatpump_param is not None:
        for description in HEATPUMP_SWITCHES:
            if coordinator.get_param(description.param_id) is not None:
                entities.append(EconextSwitch(coordinator, description, device_id="heatpump"))
            else:
                _LOGGER.debug(
                    "Skipping heat pump switch %s - parameter %s not found",
                    description.key,
                    description.param_id,
                )

    # Add circuit switch entities for enabled circuits ("Circuit support" bit)
    for circuit_num, circuit in CIRCUITS.items():
        if is_circuit_enabled(coordinator, circuit):
            for description in CIRCUIT_SWITCHES:
                param_id = circuit.settings_param
                if param_id and coordinator.get_param(param_id) is not None:
                    # Create a copy of the description with the actual param_id
                    circuit_desc = EconextSwitchEntityDescription(
                        key=description.key,
                        param_id=param_id,
                        device_type=description.device_type,
                        entity_category=description.entity_category,
                        icon=description.icon,
                        bit_position=description.bit_position,
                        invert_logic=description.invert_logic,
                    )
                    entities.append(EconextSwitch(coordinator, circuit_desc, device_id=f"circuit_{circuit_num}"))
                else:
                    _LOGGER.debug(
                        "Skipping Circuit %s switch %s - parameter %s not found",
                        circuit_num,
                        description.key,
                        param_id,
                    )

    # Thermostat pairing switch
    if entry.options.get(CONF_THERMOSTAT_ENTITY):
        entities.append(ThermostatPairSwitch(coordinator))

    # Cooling controller switches (enable, dry_run)
    entities.extend(build_cooling_switches(coordinator))

    async_add_entities(entities)


class EconextSwitch(EconextEntity, SwitchEntity):
    """Representation of an ecoNEXT switch entity."""

    def __init__(
        self,
        coordinator: EconextCoordinator,
        description: EconextSwitchEntityDescription,
        device_id: str | None = None,
    ) -> None:
        """Initialize the switch entity."""
        # Use provided device_id or determine from device_type
        if device_id is None and description.device_type != "controller":
            device_id = description.device_type

        super().__init__(coordinator, description.param_id, device_id)

        self._description = description
        self._attr_translation_key = description.key

        # Apply description attributes
        if description.entity_category:
            self._attr_entity_category = description.entity_category
        if description.icon:
            self._attr_icon = description.icon

        # Override unique_id for bitmap switches to include the key
        # This ensures each bit position gets a unique ID
        if description.bit_position is not None:
            uid = coordinator.get_device_uid()
            if device_id:
                self._attr_unique_id = f"{uid}_{device_id}_{description.param_id}_{description.key}"
            else:
                self._attr_unique_id = f"{uid}_{description.param_id}_{description.key}"

    @property
    def is_on(self) -> bool | None:
        """Return True if the switch is on."""
        value = self._get_param_value()
        if value is None:
            return None

        # Handle bitmap-based switches
        if self._description.bit_position is not None:
            bit_value = (int(value) >> self._description.bit_position) & 1
            # Apply invert logic if needed
            if self._description.invert_logic:
                return bit_value == 0  # Bit 0 = ON
            return bit_value == 1  # Bit 1 = ON

        # Standard boolean switch: API uses 1 for on, 0 for off
        return bool(int(value))

    async def async_turn_on(self, **kwargs) -> None:
        """Turn the switch on."""
        _LOGGER.debug(
            "Turning on %s (param %s)",
            self._description.key,
            self._description.param_id,
        )

        # Handle bitmap-based switches
        if self._description.bit_position is not None:
            current_value = int(self._get_param_value() or 0)
            bit_pos = self._description.bit_position

            if self._description.invert_logic:
                # Clear the bit (0 = ON)
                new_value = current_value & ~(1 << bit_pos)
            else:
                # Set the bit (1 = ON)
                new_value = current_value | (1 << bit_pos)

            await self.coordinator.async_set_param(self._description.param_id, new_value)
        else:
            # Standard boolean switch
            await self.coordinator.async_set_param(self._description.param_id, 1)

    async def async_turn_off(self, **kwargs) -> None:
        """Turn the switch off."""
        _LOGGER.debug(
            "Turning off %s (param %s)",
            self._description.key,
            self._description.param_id,
        )

        # Handle bitmap-based switches
        if self._description.bit_position is not None:
            current_value = int(self._get_param_value() or 0)
            bit_pos = self._description.bit_position

            if self._description.invert_logic:
                # Set the bit (1 = OFF)
                new_value = current_value | (1 << bit_pos)
            else:
                # Clear the bit (0 = OFF)
                new_value = current_value & ~(1 << bit_pos)

            await self.coordinator.async_set_param(self._description.param_id, new_value)
        else:
            # Standard boolean switch
            await self.coordinator.async_set_param(self._description.param_id, 0)


class RecirculationSwitch(EconextSwitch):
    """Serialize read-modify-write operations on the shared circulation register."""

    def __init__(self, coordinator: EconextCoordinator, description: EconextSwitchEntityDescription, lock: asyncio.Lock):
        super().__init__(coordinator, description)
        self._lock = lock

    def _is_value_valid(self) -> bool:
        param = self._get_param()
        if not param or param.get("name") != "CirculationSettings" or not param.get("writable"):
            return False
        value = param.get("value")
        return type(value) is int and 0 <= value <= 0xFFFFFFFF

    @property
    def is_on(self) -> bool | None:
        return super().is_on if self._is_value_valid() else None

    def _check_settings(self) -> None:
        # Never let a missing register fall back to zero and overwrite other flags.
        if not self.available or not self.coordinator.data_ready:
            raise HomeAssistantError("Recirculation settings unavailable")

    async def async_turn_on(self, **kwargs) -> None:
        async with self._lock:
            self._check_settings()
            await super().async_turn_on(**kwargs)

    async def async_turn_off(self, **kwargs) -> None:
        async with self._lock:
            self._check_settings()
            await super().async_turn_off(**kwargs)


class ThermostatPairSwitch(SwitchEntity):
    """Switch to trigger virtual thermostat bus pairing.

    ON while actively pairing (waiting for panel), OFF otherwise.
    The State sensor shows the actual pairing status (paired/unpaired).
    """

    _attr_has_entity_name = True
    _attr_name = "Pairing"
    _pairing_active = False

    def __init__(self, coordinator: EconextCoordinator) -> None:
        """Initialize the pairing switch."""
        self._coordinator = coordinator
        uid = coordinator.get_device_uid()
        self._attr_unique_id = f"{uid}_virtual_thermostat_pair"

        from .button import thermostat_device_info
        self._attr_device_info = thermostat_device_info(coordinator)

    @property
    def is_on(self) -> bool:
        """Return True only while actively pairing."""
        return self._pairing_active

    @property
    def icon(self) -> str:
        """Return icon based on pairing activity."""
        if self._pairing_active:
            return "mdi:link-variant-plus"
        status = self._coordinator.thermostat_status
        if status and status.get("pairing_state") == "paired":
            return "mdi:link-variant"
        return "mdi:link-variant-off"

    async def async_turn_on(self, **kwargs) -> None:
        """Request thermostat pairing and poll until paired or timeout."""
        import asyncio

        _LOGGER.info("Thermostat pairing requested via switch")
        await self._coordinator.api.async_request_thermostat_pair()
        self._pairing_active = True
        self.async_write_ha_state()

        # Poll status every 3s for up to 90s until paired
        for _ in range(30):
            self._coordinator.thermostat_status = await self._coordinator.api.async_get_thermostat_status()
            status = self._coordinator.thermostat_status
            if status and status.get("pairing_state") == "paired":
                _LOGGER.info("Thermostat pairing confirmed")
                self._pairing_active = False
                self.async_write_ha_state()
                await self._coordinator.async_request_refresh()
                return
            await asyncio.sleep(3)

        _LOGGER.warning("Thermostat pairing timed out after 90s")
        self._pairing_active = False
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs) -> None:
        """Cancel pairing wait."""
        self._pairing_active = False
        self.async_write_ha_state()
