"""Pruefung: Einrichtungsdialog und Optionen (Quality Scale "config-flow-test-coverage").

Der Verbindungstest laeuft gegen den Simulator, also ueber echtes TCP.
"""
from __future__ import annotations

import socket

import pytest

import simulator
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.data_entry_flow import AbortFlow

from custom_components.marstek_jupiter import config_flow as cf
from custom_components.marstek_jupiter import const
from custom_components.marstek_jupiter.modbus import JupiterModbusClient, ModbusError


class _Entry:
    def __init__(self, unique_id, data=None, options=None):
        self.unique_id = unique_id
        self.data = data or {}
        self.options = options or {}


class _Hass:
    def __init__(self, entries=()):
        entries = list(entries)
        self.config_entries = type(
            "CE", (), {"async_entries": staticmethod(lambda _domain: entries)}
        )()


def _flow(entries=()):
    flow = cf.JupiterConfigFlow()
    flow.hass = _Hass(entries)
    return flow


def _free_port() -> int:
    """Ein Port, auf dem garantiert niemand lauscht."""
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@pytest.fixture
async def sim_port():
    sim = simulator.JupiterSimulator()
    port = await sim.start()
    yield port
    await sim.stop()


def _input(port: int) -> dict:
    return {CONF_HOST: "127.0.0.1", CONF_PORT: port, const.CONF_UNIT_ID: 1}


async def test_form_is_shown_first():
    result = await _flow().async_step_user()
    assert result["type"] == "form"
    assert result["step_id"] == "user"
    assert result["errors"] == {}


async def test_successful_setup_uses_mac_and_model(sim_port):
    flow = _flow()
    result = await flow.async_step_user(_input(sim_port))

    assert result["type"] == "create_entry"
    # 0x0025 = 0 steht fuer den Jupiter C 800 W
    assert result["title"] == f"Marstek {const.DEVICE_TYPES[0]}"
    assert result["data"] == _input(sim_port)
    # Die MAC aus 0x1100-0x1105 wird zur eindeutigen ID
    assert flow.unique_id == "24:21:5e:e5:67:4d"


async def test_no_response_shows_cannot_connect():
    result = await _flow().async_step_user(_input(_free_port()))
    assert result["type"] == "form"
    assert result["errors"] == {"base": "cannot_connect"}


async def test_same_device_twice_is_rejected_and_host_updated(sim_port):
    existing = _Entry("24:21:5e:e5:67:4d", data={CONF_HOST: "192.0.2.1"})
    flow = _flow([existing])

    with pytest.raises(AbortFlow) as err:
        await flow.async_step_user(_input(sim_port))

    assert err.value.reason == "already_configured"
    # Neue IP-Adresse beim selben Geraet wird uebernommen
    assert existing.data[CONF_HOST] == "127.0.0.1"


async def test_without_mac_block_host_becomes_unique_id(sim_port, monkeypatch):
    # Aeltere Firmware kennt 0x1100 nicht - Einrichtung geht trotzdem
    for offset in range(6):
        monkeypatch.delitem(simulator.REGISTERS, const.ADDR_MAC + offset)

    flow = _flow()
    result = await flow.async_step_user(_input(sim_port))

    assert result["type"] == "create_entry"
    assert flow.unique_id == "127.0.0.1"


async def test_unknown_device_type_falls_back_to_generic_title(sim_port, monkeypatch):
    monkeypatch.setitem(simulator.REGISTERS, const.ADDR_DEVICE_TYPE, 99)
    result = await _flow().async_step_user(_input(sim_port))
    assert result["title"] == "Marstek Jupiter C+"


async def test_options_flow_shows_current_values():
    flow = cf.JupiterConfigFlow.async_get_options_flow(None)
    flow.config_entry = _Entry(
        "x",
        data={const.CONF_TIMEOUT: 7.0},
        options={const.CONF_FAST_INTERVAL: 8},
    )

    result = await flow.async_step_init()
    assert result["type"] == "form"
    assert result["step_id"] == "init"

    defaults = result["data_schema"]({})
    assert defaults[const.CONF_FAST_INTERVAL] == 8            # aus options
    assert defaults[const.CONF_TIMEOUT] == 7.0                # aus data
    assert defaults[const.CONF_SLOW_INTERVAL] == const.DEFAULT_SLOW_INTERVAL


async def test_options_flow_saves_input():
    flow = cf.JupiterConfigFlow.async_get_options_flow(None)
    flow.config_entry = _Entry("x")
    new = {const.CONF_FAST_INTERVAL: 15, const.CONF_TIMEOUT: 6.0}

    result = await flow.async_step_init(new)
    assert result["type"] == "create_entry"
    assert result["data"] == new


def test_options_flow_rejects_too_fast_polling():
    import voluptuous as vol

    flow = cf.JupiterConfigFlow.async_get_options_flow(None)
    flow.config_entry = _Entry("x")
    import asyncio
    schema = asyncio.run(flow.async_step_init())["data_schema"]
    with pytest.raises(vol.Invalid):
        schema({const.CONF_FAST_INTERVAL: 1})


# --- Verbindung aendern (Quality Scale "reconfiguration-flow") -----------

MAC = "24:21:5e:e5:67:4d"


def _reconfigure(entry, others=()):
    flow = _flow([entry, *others])
    flow.source = "reconfigure"
    flow.reconfigure_entry = entry
    return flow


async def test_reconfigure_form_shows_current_connection():
    entry = _Entry(MAC, data={CONF_HOST: "10.0.0.5", CONF_PORT: 8899, const.CONF_UNIT_ID: 3})
    result = await _reconfigure(entry).async_step_reconfigure()
    assert result["type"] == "form"
    assert result["step_id"] == "reconfigure"
    defaults = result["data_schema"]({})
    assert defaults == {CONF_HOST: "10.0.0.5", CONF_PORT: 8899, const.CONF_UNIT_ID: 3}


async def test_reconfigure_same_device_updates_and_reloads(sim_port):
    entry = _Entry(MAC, data={CONF_HOST: "10.0.0.5", CONF_PORT: 502, const.CONF_UNIT_ID: 1})
    result = await _reconfigure(entry).async_step_reconfigure(_input(sim_port))
    assert result == {"type": "abort", "reason": "reconfigure_successful"}
    assert entry.data == _input(sim_port)
    assert entry.reloaded is True


async def test_reconfigure_other_device_is_rejected(sim_port):
    entry = _Entry("aa:bb:cc:dd:ee:ff", data={CONF_HOST: "10.0.0.5"})
    flow = _reconfigure(entry)
    with pytest.raises(AbortFlow, match="wrong_device"):
        await flow.async_step_reconfigure(_input(sim_port))
    assert entry.data == {CONF_HOST: "10.0.0.5"}


async def test_reconfigure_device_without_mac_cannot_replace_mac_entry(sim_port, monkeypatch):
    for offset in range(6):
        monkeypatch.delitem(simulator.REGISTERS, const.ADDR_MAC + offset)
    entry = _Entry(MAC, data={CONF_HOST: "10.0.0.5"})
    with pytest.raises(AbortFlow, match="wrong_device"):
        await _reconfigure(entry).async_step_reconfigure(_input(sim_port))


async def test_reconfigure_no_response_keeps_form():
    entry = _Entry(MAC, data={CONF_HOST: "10.0.0.5"})
    result = await _reconfigure(entry).async_step_reconfigure(_input(_free_port()))
    assert result["type"] == "form"
    assert result["errors"] == {"base": "cannot_connect"}
    # Die Eingabe bleibt im Formular stehen
    assert result["data_schema"]({})[CONF_HOST] == "127.0.0.1"
    assert entry.data == {CONF_HOST: "10.0.0.5"}


async def test_reconfigure_legacy_entry_moves_to_new_host(sim_port, monkeypatch):
    """Eintrag ohne MAC (an die IP gebunden): neue IP wird neue Kennung."""
    for offset in range(6):
        monkeypatch.delitem(simulator.REGISTERS, const.ADDR_MAC + offset)
    entry = _Entry("10.0.0.5", data={CONF_HOST: "10.0.0.5"})
    flow = _reconfigure(entry)
    result = await flow.async_step_reconfigure(_input(sim_port))
    assert result["reason"] == "reconfigure_successful"
    assert entry.data[CONF_HOST] == "127.0.0.1"


async def test_reconfigure_legacy_entry_onto_other_entry_is_rejected(sim_port, monkeypatch):
    for offset in range(6):
        monkeypatch.delitem(simulator.REGISTERS, const.ADDR_MAC + offset)
    entry = _Entry("10.0.0.5", data={CONF_HOST: "10.0.0.5"})
    other = _Entry("127.0.0.1", data={CONF_HOST: "127.0.0.1"})
    with pytest.raises(AbortFlow, match="already_configured"):
        await _reconfigure(entry, [other]).async_step_reconfigure(_input(sim_port))


# --- Der Elfin nimmt nur eine Verbindung an --------------------------------
# Gefunden beim Test von 1.4.0b3 am echten Geraet: "Neu konfigurieren" mit
# unveraenderter Adresse scheiterte mit "Keine Antwort", weil die laufende
# Integration die einzige Verbindung hielt.


class _LoadedEntry(_Entry):
    def __init__(self, unique_id, client, data):
        super().__init__(unique_id, data=data)
        self.state = ConfigEntryState.LOADED
        coordinator = type("C", (), {"client": client})()
        self.runtime_data = type("RT", (), {"coordinator": coordinator})()


@pytest.fixture
async def single_sim(monkeypatch):
    monkeypatch.setattr(
        "custom_components.marstek_jupiter.modbus.RELEASE_PAUSE", 0.01
    )
    sim = simulator.JupiterSimulator(single_connection=True)
    port = await sim.start()
    running = JupiterModbusClient("127.0.0.1", port, timeout=1, message_wait=0)
    assert await running.read_holding(0x0010, 1) == [90]
    yield port, running
    await running.close()
    await sim.stop()


async def test_second_connection_is_refused_by_the_simulator(single_sim):
    port, _running = single_sim
    with pytest.raises(ModbusError):
        await cf._probe("127.0.0.1", port, 1)


async def test_reconfigure_releases_the_running_connection(single_sim):
    port, running = single_sim
    entry = _LoadedEntry(MAC, running, _input(port))
    result = await _reconfigure(entry).async_step_reconfigure(_input(port))
    assert result["reason"] == "reconfigure_successful"
    # Die laufende Abfrage verbindet danach von selbst wieder
    assert await running.read_holding(0x0010, 1) == [90]


async def test_adding_same_device_again_releases_and_aborts(single_sim):
    port, running = single_sim
    entry = _LoadedEntry(MAC, running, _input(port))
    flow = _flow([entry])
    with pytest.raises(AbortFlow, match="already_configured"):
        await flow.async_step_user(_input(port))
    assert await running.read_holding(0x0010, 1) == [90]


async def test_unrelated_running_entries_are_left_alone(single_sim, sim_port):
    port, running = single_sim
    other = _LoadedEntry("aa:bb:cc:dd:ee:ff", running, _input(port))
    # Neues Geraet auf einem anderen Port: die laufende Verbindung bleibt
    result = await _flow([other]).async_step_user(_input(sim_port))
    assert result["type"] == "create_entry"
    assert running.connected
