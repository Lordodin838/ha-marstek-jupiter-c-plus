"""Pruefung: ohne Werte liefert jede Entitaet None statt eines Fehlers."""
from __future__ import annotations

from custom_components.marstek_jupiter import binary_sensor, const, sensor
from custom_components.marstek_jupiter.coordinator import (
    BlockState,
    JupiterCoordinator,
    JupiterData,
)


def _coordinator(data):
    coordinator = JupiterCoordinator(
        None, None, config_entry=None, fast_interval=10,
        slow_interval=60, status_interval=300, static_interval=3600,
        entry_title="Test",
    )
    coordinator.data = data
    return coordinator


def _entry():
    return type("E", (), {"entry_id": "e1"})()


def test_value_functions_without_registers():
    data = JupiterData(blocks={b.key: BlockState() for b in const.BLOCKS})
    for description in sensor.SENSORS:
        assert description.value_fn(data) is None, description.key


def test_entities_without_coordinator_data():
    coordinator = _coordinator(None)
    entities = [
        sensor.JupiterSensor(coordinator, "e1", d) for d in sensor.SENSORS
    ] + [
        binary_sensor.JupiterBinarySensor(coordinator, "e1", d)
        for d in binary_sensor.BINARY_SENSORS
    ] + [sensor.JupiterErrorTextSensor(coordinator, _entry())]
    for entity in entities:
        assert entity.available is False
        value = entity.is_on if hasattr(entity, "is_on") else entity.native_value
        assert value is None


def test_error_text_without_register():
    data = JupiterData(blocks={b.key: BlockState() for b in const.BLOCKS})
    entity = sensor.JupiterErrorTextSensor(_coordinator(data), _entry())
    assert entity.native_value is None
    assert entity.extra_state_attributes == {"modbus_code": None, "modbus_code_hex": None}


def test_unknown_device_type():
    data = JupiterData(registers={const.ADDR_DEVICE_TYPE: 999})
    [description] = [d for d in sensor.SENSORS if d.key == "device_type_text"]
    assert description.value_fn(data) == "Unbekannt"
