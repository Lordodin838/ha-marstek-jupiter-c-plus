"""Pruefung: Sensoren - Energie-Sensor mit Restore, Werte gegen echte
Messwerte."""

from __future__ import annotations

import pytest
from custom_components.marstek_jupiter import sensor as sn
from custom_components.marstek_jupiter.coordinator import (
    ENERGY_PV,
    JupiterData,
)
from simulator import REGISTERS


class _Last:
    native_value = "43.419"


class _Coordinator:
    last_update_success = True
    data = None


@pytest.mark.asyncio
async def test_energy_restore():
    coordinator = _Coordinator()
    coordinator.data = JupiterData()
    coordinator.data.energy[ENERGY_PV] = 0.25

    description = next(d for d in sn.ENERGY_SENSORS if d.key == ENERGY_PV)
    sensor = sn.JupiterEnergySensor(coordinator, "entry", description)
    sensor._last_sensor_data = _Last()
    await sensor.async_added_to_hass()

    assert sensor.native_value == 43.419
    coordinator.data.energy[ENERGY_PV] += 0.1
    assert sensor.native_value == 43.519


def test_energy_sensor_metadata():
    description = next(d for d in sn.ENERGY_SENSORS if d.key == ENERGY_PV)
    assert description.state_class == "total_increasing"
    assert description.native_unit_of_measurement == "kWh"
    assert description.device_class == "energy"


# ---------------------------------------------------------------------------
# Fehlercode-Klartext: nur noch Modbus, keine zweite Quelle
# ---------------------------------------------------------------------------

class _Entry:
    entry_id = "entry"
    options: dict = {}
    data: dict = {}


def _error_sensor(register_value):
    coordinator = _Coordinator()
    coordinator.data = JupiterData()
    if register_value is not None:
        coordinator.data.registers[0x0011] = register_value
    return sn.JupiterErrorTextSensor(coordinator, _Entry())


def test_error_text_from_register():
    # 1062 dezimal = 0x426, der im Handbuch fehlende Code.
    sensor = _error_sensor(1062)
    assert "0x426" in sensor.native_value


def test_error_text_zero_means_no_error():
    sensor = _error_sensor(0)
    assert sensor.native_value == "kein Fehler"


def test_error_text_has_no_second_source():
    """Der MQTT-Fallback ist seit 1.2.0b2 entfernt.

    Weder darf ein hinterlegter Eintrag noch ausgewertet werden, noch
    darf das Attribut fallback_entity zurueckkommen - sonst stimmt die
    Zusage "ausschliesslich ueber Modbus" nicht.
    """
    entry = _Entry()
    entry.options = {"error_fallback": "sensor.irgendwas"}
    coordinator = _Coordinator()
    coordinator.data = JupiterData()
    coordinator.data.registers[0x0011] = 0
    sensor = sn.JupiterErrorTextSensor(coordinator, entry)

    assert sensor.native_value == "kein Fehler"
    assert "fallback_entity" not in sensor.extra_state_attributes
    assert not hasattr(sensor, "_fallback_entity")


# ---------------------------------------------------------------------------
# Geraeteinfo: MAC als Verbindung, ohne nachtraegliches Setzen
# ---------------------------------------------------------------------------

def _device_info_for(registers):
    from custom_components.marstek_jupiter.const import ADDR_MAC

    class _Client:
        host = "192.0.2.10"

    coordinator = _Coordinator()
    coordinator.client = _Client()
    coordinator.data = JupiterData()
    for addr, value in registers.items():
        coordinator.data.registers[addr] = value
    description = next(d for d in sn.ENERGY_SENSORS if d.key == ENERGY_PV)
    sensor = sn.JupiterEnergySensor(coordinator, "entry", description)
    return sensor.device_info, ADDR_MAC


def test_device_info_includes_mac_connection():
    from custom_components.marstek_jupiter.const import ADDR_MAC

    # "24215ee5674d" als ASCII-Paare, wie es das Geraet liefert
    text = "24215ee5674d"
    regs = {ADDR_MAC + i: (ord(text[2 * i]) << 8) | ord(text[2 * i + 1]) for i in range(6)}
    info, _ = _device_info_for(regs)
    assert info["connections"] == {("mac", "24:21:5e:e5:67:4d")}
    assert info["identifiers"] == {("marstek_jupiter", "entry")}


def test_device_info_without_mac_has_no_connections():
    info, _ = _device_info_for({})
    assert "connections" not in info


# --- Sensorwerte gegen echte Messwerte (frueher eigene Datei) -

def test_sensor_values():
    data = JupiterData(registers=dict(REGISTERS))
    values = {d.key: d.value_fn(data) for d in sn.SENSORS}

    assert values["pv1_voltage"] == 36.3
    assert values["pv2_power"] == 3
    assert values["pv_total_power"] == 3
    assert values["grid_power"] == 162
    assert values["battery_voltage"] == 53.0
    assert values["battery_soc"] == 90
    assert values["daily_generation"] == 5.75
    assert values["monthly_generation"] == 31.67
    assert values["daily_grid"] == 3.94
    assert values["monthly_grid"] == 29.46
    assert values["cell_voltage_max"] == 3.317
    assert values["cell_voltage_delta"] == 2
    assert values["temperature"] == 28.0
    assert values["device_type_text"] == "Jupiter C 800 W"
    assert values["ems_version"] == 142
    assert values["mac_address"] == "24215ee5674d"
    # PV 3 W, Netz 162 W Abgabe -> 159 W aus der Batterie
    assert values["battery_power"] == -159
    assert values["battery_charge_power"] == 0
    assert values["battery_discharge_power"] == 159


def test_temperature_below_zero():
    """0x000E zaehlt unter null als int16 weiter (65516 = -2,0 Grad)."""
    data = JupiterData(registers={**REGISTERS, 0x000E: 65516})
    values = {d.key: d.value_fn(data) for d in sn.SENSORS}
    assert values["temperature"] == -2.0
