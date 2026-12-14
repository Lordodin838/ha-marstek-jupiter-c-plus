"""Pruefung: Einrichten, Entladen und Entfernen gegen den Simulator.

Laeuft ueber echtes TCP: Einrichtung, erste Abfrage, Plattformen,
Fehlerbeobachter und Aufraeumen entfallener Entitaeten.
"""
from __future__ import annotations

import asyncio
import logging
import socket

import pytest

import simulator
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import issue_registry as ir

import custom_components.marstek_jupiter as integration
from custom_components.marstek_jupiter import binary_sensor, const, sensor
from custom_components.marstek_jupiter.errors import issue_id


class FakeRegistry:
    def __init__(self, existing=()):
        # (domain, platform, unique_id) -> entity_id
        self.entries = {
            ("sensor", const.DOMAIN, unique_id): f"sensor.alt_{n}"
            for n, unique_id in enumerate(existing)
        }
        self.removed: list[str] = []

    def async_get_entity_id(self, domain, platform, unique_id):
        return self.entries.get((domain, platform, unique_id))

    def async_remove(self, entity_id):
        self.removed.append(entity_id)


class FakeConfigEntries:
    def __init__(self, hass):
        self.hass = hass
        self.forwarded: list = []
        self.unloaded: list = []
        self.reloaded: list[str] = []
        self.unload_ok = True

    async def async_forward_entry_setups(self, entry, platforms):
        self.forwarded = list(platforms)
        modules = {
            "sensor": sensor,
            "binary_sensor": binary_sensor,
        }
        for platform in platforms:
            await modules[str(platform.value)].async_setup_entry(
                self.hass, entry, self.hass.entities.extend
            )

    async def async_unload_platforms(self, entry, platforms):
        self.unloaded = list(platforms)
        return self.unload_ok

    async def async_reload(self, entry_id):
        self.reloaded.append(entry_id)


class FakeHass:
    def __init__(self):
        self.data: dict = {}
        self.entities: list = []
        self.config_entries = FakeConfigEntries(self)
        self.fired: list = []
        self.bus = type(
            "Bus", (), {"async_fire": lambda _s, event, data: self.fired.append((event, data))}
        )()


class FakeEntry:
    def __init__(self, port, options=None):
        self.entry_id = "entry1"
        self.title = "Jupiter Test"
        self.data = {CONF_HOST: "127.0.0.1", CONF_PORT: port}
        self.options = options or {const.CONF_TIMEOUT: 2, const.CONF_MESSAGE_WAIT: 0.01}
        self.runtime_data = None
        self._on_unload: list = []
        self.update_listeners: list = []

    def async_on_unload(self, func):
        self._on_unload.append(func)

    def add_update_listener(self, listener):
        self.update_listeners.append(listener)
        return lambda: self.update_listeners.remove(listener)


@pytest.fixture
def registry(monkeypatch):
    reg = FakeRegistry(
        existing=["entry1_temperature_raw", "entry1_diag_0012", "entry1_temperature"]
    )
    monkeypatch.setattr(integration.er, "async_get", lambda _hass: reg)
    return reg


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


async def _setup(port, hass=None, options=None):
    hass = hass or FakeHass()
    entry = FakeEntry(port, options)
    ok = await integration.async_setup_entry(hass, entry)
    return hass, entry, ok


def test_setup_unload_and_remove(registry, caplog):
    caplog.set_level(logging.INFO)

    async def scenario():
        sim = simulator.JupiterSimulator()
        port = await sim.start()
        entry = None
        try:
            hass, entry, ok = await _setup(port)
            assert ok is True
            coordinator = entry.runtime_data.coordinator
            assert coordinator.data.registers

            # Plattformen und Entitaeten
            assert [str(p.value) for p in hass.config_entries.forwarded] == [
                "binary_sensor", "sensor",
            ]
            keys = {e._key for e in hass.entities}
            assert {"battery_soc", "temperature", "error_text", "pv_energy", "inverter_status"} <= keys
            assert all(e.available for e in hass.entities)

            by_key = {e._key: e for e in hass.entities}
            assert by_key["battery_soc"].native_value == 90
            assert by_key["temperature"].native_value == 28.0
            assert by_key["inverter_status"].is_on is True
            assert by_key["pv1_status"].is_on is False
            assert by_key["pv2_status"].is_on is True

            # Geraet mit MAC und Firmware aus den Registern
            info = by_key["battery_soc"].device_info
            assert ("mac", "24:21:5e:e5:67:4d") in info["connections"]
            assert info["hw_version"] == "202512040647"
            assert info["configuration_url"] == "http://127.0.0.1"

            # Entfallene Entitaeten weg, die echte Temperatur bleibt
            assert sorted(registry.removed) == ["sensor.alt_0", "sensor.alt_1"]
            assert any("2 entfallene" in r.getMessage() for r in caplog.records)

            # Optionen geaendert -> Neuladen
            assert len(entry.update_listeners) == 1
            await entry.update_listeners[0](hass, entry)
            assert hass.config_entries.reloaded == ["entry1"]

            # Entladen schliesst die Verbindung
            assert await integration.async_unload_entry(hass, entry) is True
            assert not coordinator.client.connected
            for func in entry._on_unload:
                func()
        finally:
            if entry is not None and entry.runtime_data is not None:
                await entry.runtime_data.coordinator.client.close()
            await sim.stop()

        # Entfernen nimmt eine offene Fehlermeldung mit
        ir.ISSUES[(const.DOMAIN, issue_id("entry1"))] = {}
        await integration.async_remove_entry(hass, entry)
        assert (const.DOMAIN, issue_id("entry1")) not in ir.ISSUES

    asyncio.run(scenario())


def test_failed_unload_keeps_connection(registry):
    async def scenario():
        sim = simulator.JupiterSimulator()
        port = await sim.start()
        try:
            hass, entry, _ = await _setup(port)
            hass.config_entries.unload_ok = False
            assert await integration.async_unload_entry(hass, entry) is False
            assert entry.runtime_data.coordinator.client.connected
            await entry.runtime_data.coordinator.client.close()
        finally:
            await sim.stop()

    asyncio.run(scenario())


def test_unreachable_device_is_not_ready(registry):
    async def scenario():
        with pytest.raises(ConfigEntryNotReady):
            await _setup(_free_port(), options={const.CONF_TIMEOUT: 1})

    asyncio.run(scenario())


def test_no_registers_is_not_ready(registry, monkeypatch):
    """Erste Abfrage ohne Fehler, aber ohne einen einzigen Wert."""
    closed = []

    class EmptyClient:
        host = "127.0.0.1"

        def __init__(self, **_kwargs):
            pass

        async def read_holding(self, start, count):
            return [0xFFFF] * count  # alles ausserhalb der Plausibilitaet

        async def close(self):
            closed.append(True)

    monkeypatch.setattr(integration, "JupiterModbusClient", EmptyClient)
    monkeypatch.setattr(integration.JupiterCoordinator, "_store", lambda *a: 0)

    async def scenario():
        with pytest.raises(ConfigEntryNotReady):
            await _setup(502)

    asyncio.run(scenario())
    assert closed == [True]


def test_wrong_directory_name_warns(monkeypatch, caplog):
    monkeypatch.setattr(integration, "DOMAIN", "anders")
    integration._check_directory_name()
    assert any("custom_components/anders" in r.getMessage() for r in caplog.records)


def test_right_directory_name_is_silent(caplog):
    integration._check_directory_name()
    assert not caplog.records


def test_options_take_precedence_over_data():
    entry = type("E", (), {"options": {"x": 1}, "data": {"x": 2, "y": 3}})()
    assert integration._option(entry, "x", 0) == 1
    assert integration._option(entry, "y", 0) == 3
    assert integration._option(entry, "z", 9) == 9
