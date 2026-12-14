"""Pruefung: die Dienste register_dump und read_register als Ganzes.

Die Handler werden ueber async_setup_services registriert und gegen den
Simulator aufgerufen - so wie Home Assistant es bei einem Dienstaufruf
tut, inklusive Schema mit Standardwerten.
"""
from __future__ import annotations

import asyncio
import json
import os

import pytest

import simulator
from homeassistant.config_entries import ConfigEntryState
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError

from custom_components.marstek_jupiter import services
from custom_components.marstek_jupiter.const import (
    DOMAIN,
    EVENT_FULL_SCAN,
    EVENT_REGISTER_DUMP,
    SERVICE_FULL_SCAN,
    SERVICE_FULL_SCAN_STOP,
    SERVICE_READ_REGISTER,
    SERVICE_REGISTER_DUMP,
)
from custom_components.marstek_jupiter.modbus import (
    JupiterModbusClient,
    ModbusConnectionError,
)


class FakeServices:
    def __init__(self):
        self.handlers: dict[str, tuple] = {}
        self.calls: list = []

    async def async_call(self, domain, service, data):
        self.calls.append((domain, service, data))

    def has_service(self, domain, service):
        return (domain, service) in {(DOMAIN, s) for s in self.handlers}

    def async_register(self, domain, service, handler, *, schema, supports_response):
        self.handlers[service] = (handler, schema, supports_response)


class FakeHass:
    def __init__(self, client, config_dir):
        self.data: dict = {}
        self.tasks: list = []
        self.services = FakeServices()
        self.fired: list = []
        self.bus = type(
            "Bus", (), {"async_fire": lambda _s, event, data: self.fired.append((event, data))}
        )()
        self.config = type(
            "Cfg", (), {"path": lambda _s, *parts: os.path.join(config_dir, *parts)}
        )()
        entry = type("Entry", (), {})()
        entry.entry_id = "e1"
        entry.title = "Jupiter"
        entry.state = ConfigEntryState.LOADED
        coordinator = type("C", (), {"client": client})()
        entry.runtime_data = type("RT", (), {"coordinator": coordinator})()
        entry.async_create_background_task = (
            lambda _hass, coro, _name: asyncio.get_running_loop().create_task(coro)
        )
        self.entry = entry
        self.config_entries = type(
            "CE", (), {"async_entries": staticmethod(lambda _domain: [entry])}
        )()

    async def async_add_executor_job(self, func, *args):
        return func(*args)

    def async_create_task(self, coro):
        task = asyncio.get_running_loop().create_task(coro)
        self.tasks.append(task)
        return task


class Call:
    def __init__(self, schema, data):
        self.data = schema(data)


async def _call(hass, service, data):
    handler, schema, _ = hass.services.handlers[service]
    return await handler(Call(schema, data))


def _with_simulator(tmp_path, scenario):
    async def run():
        sim = simulator.JupiterSimulator()
        port = await sim.start()
        client = JupiterModbusClient("127.0.0.1", port, timeout=2, message_wait=0)
        hass = FakeHass(client, str(tmp_path))
        services.async_setup_services(hass)
        try:
            await scenario(hass)
        finally:
            await client.close()
            await sim.stop()

    asyncio.run(run())


def test_both_services_registered_once(tmp_path):
    hass = FakeHass(None, str(tmp_path))
    services.async_setup_services(hass)
    first = dict(hass.services.handlers)
    services.async_setup_services(hass)
    assert hass.services.handlers == first
    assert set(first) == {
        SERVICE_READ_REGISTER,
        SERVICE_REGISTER_DUMP,
        SERVICE_FULL_SCAN,
        SERVICE_FULL_SCAN_STOP,
    }


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        ({"address": 0x0010}, [90]),
        ({"address": 0x0013, "count": 2, "data_type": "uint32"}, [575]),
        ({"address": 0x1100, "count": 6, "data_type": "string"}, "24215ee5674d"),
    ],
)
def test_read_register(tmp_path, data, expected):
    async def scenario(hass):
        result = await _call(hass, SERVICE_READ_REGISTER, data)
        assert result["address"] == f"0x{data['address']:04X}"
        assert result["value"] == expected

    _with_simulator(tmp_path, scenario)


def test_read_register_unknown_address_is_an_answer(tmp_path):
    async def scenario(hass):
        result = await _call(hass, SERVICE_READ_REGISTER, {"address": 0x0500})
        assert result["error"] == "Modbus-Exception 2"
        assert "hint" in result

    _with_simulator(tmp_path, scenario)


def test_read_register_connection_error_raises(tmp_path):
    class Broken:
        async def read_holding(self, address, count):
            raise ModbusConnectionError("weg")

    async def scenario():
        hass = FakeHass(Broken(), str(tmp_path))
        services.async_setup_services(hass)
        with pytest.raises(HomeAssistantError) as err:
            await _call(hass, SERVICE_READ_REGISTER, {"address": 1})
        assert err.value.translation_key == "read_failed"
        assert err.value.translation_placeholders == {
            "address": "0001", "error": "weg",
        }

    asyncio.run(scenario())


def test_read_register_int32():
    assert services._decode([0xFFFF, 0xFFFE], "int32") == [-2]


@pytest.mark.parametrize("sweep", [False, True])
def test_register_dump_writes_report(tmp_path, monkeypatch, sweep):
    # Der Abzug findet jedes Register, auch 0x0026-0x002A am Ende des
    # Datenblocks.
    expected = len(simulator.REGISTERS)
    # Die Grobsuche ueber den ganzen Adressraum auf ein paar Seiten
    # beschraenken - das Verhalten ist dasselbe, der Test bleibt schnell.
    monkeypatch.setattr(services, "COARSE_STEP", 0x4000)

    async def scenario(hass):
        result = await _call(
            hass, SERVICE_REGISTER_DUMP, {"label": "vorher", "sweep": sweep}
        )
        path = result["path"]
        assert os.path.dirname(path) == os.path.join(str(tmp_path), "marstek_jupiter")
        assert result["summary"]["belegt"] == expected
        assert result["summary"]["unsicher"] == 0

        with open(path, encoding="utf-8") as handle:
            payload = json.load(handle)
        assert payload["register"]["0x0010"]["wert"] == 90
        assert payload["register"]["0x0025"]["bereich"] == "Datenblock"
        assert payload["register"]["0x1008"]["bereich"] == "Statusflags"
        assert payload["register"]["0x1100"]["bereich"] == "MAC-Adresse (ASCII)"
        assert payload["register"]["0x1205"]["bereich"] == "Kommunikationsmodul (ASCII)"
        assert payload["register"]["0x002A"]["wert"] == 1
        assert payload["grobsuche"] is sweep

        with open(path[:-5] + ".txt", encoding="utf-8") as handle:
            text = handle.read()
        assert "0x1205" in text
        assert ("Grobsuche" in text) is sweep

        assert hass.fired == [
            (EVENT_REGISTER_DUMP,
             {"label": "vorher", "path": path, "registers": expected}),
        ]

    _with_simulator(tmp_path, scenario)


def test_coarse_sweep_reports_hits():
    """Die Grobsuche meldet Seiten ausserhalb der Suchbereiche."""

    class Client:
        async def read_holding(self, address, count):
            if 0x8000 <= address < 0x8100:
                return [7] * count
            raise ModbusConnectionError("leer")

    hits = asyncio.run(services._coarse_sweep(Client()))
    assert hits == [0x8000]


def test_scan_marks_unstable_values_as_uncertain():
    class Flaky:
        def __init__(self):
            self.n = 0

        async def read_holding(self, address, count):
            if address != 0x0000 or count not in (1, 8):
                raise ModbusConnectionError("leer")
            if count == 8:
                raise ModbusConnectionError("leer")
            self.n += 1
            return [self.n]

    result = asyncio.run(services._scan(Flaky(), False))
    entry = result["register"]["0x0000"]
    assert entry["sicher"] is False
    assert result["summary"]["unsicher"] == 1


def test_read_register_past_range_end_explains_code_3(tmp_path):
    """Am Geraet gemessen: gueltiger Anfang, Ende ueber den Bereich -> 3."""
    async def scenario(hass):
        result = await _call(hass, SERVICE_READ_REGISTER, {"address": 0x1008, "count": 4})
        assert result["error"] == "Modbus-Exception 3"
        assert result["hint"].startswith("Exception 3")

    _with_simulator(tmp_path, scenario)


def test_read_register_unknown_start_explains_code_2(tmp_path):
    async def scenario(hass):
        result = await _call(hass, SERVICE_READ_REGISTER, {"address": 0x002B})
        assert result["hint"].startswith("Exception 2")

    _with_simulator(tmp_path, scenario)


# ---------------------------------------------------------------------------
# Vollsuche
# ---------------------------------------------------------------------------

def test_full_scan_runs_in_background_and_reports(tmp_path):
    async def scenario(hass):
        reply = await _call(
            hass, SERVICE_FULL_SCAN,
            {"label": "Test Lauf", "start": 0x0020, "end": 0x002C, "delay": 0},
        )
        assert reply["status"] == "gestartet"
        assert reply["path"].endswith("vollsuche_test_lauf.jsonl")
        running = hass.data[services.DATA_FULL_SCANS]["e1"]
        await running.task
        assert "e1" not in hass.data[services.DATA_FULL_SCANS]

        report = reply["path"].removesuffix(".jsonl") + ".txt"
        text = open(report, encoding="utf-8").read()
        assert "0x0020-0x002A  (11)" in text
        event, data = hass.fired[-1]
        assert event == EVENT_FULL_SCAN
        assert data["mit_wert"] == 11 and data["auffaellig"] == []
        await asyncio.gather(*hass.tasks)
        titles = [c[2]["title"] for c in hass.services.calls]
        assert any("gestartet" in t for t in titles)
        assert any("fertig" in t for t in titles)

    _with_simulator(tmp_path, scenario)


def test_full_scan_refuses_second_run_and_stops(tmp_path):
    async def scenario(hass):
        await _call(
            hass, SERVICE_FULL_SCAN,
            {"label": "lang", "start": 0x2000, "end": 0x2FFF, "delay": 0.05},
        )
        with pytest.raises(ServiceValidationError):
            await _call(hass, SERVICE_FULL_SCAN, {"label": "zweiter"})
        await asyncio.sleep(0.3)
        stopped = await _call(hass, SERVICE_FULL_SCAN_STOP, {})
        assert stopped["status"] == "angehalten"
        assert stopped["erledigt"] >= 1
        again = await _call(hass, SERVICE_FULL_SCAN_STOP, {})
        assert again["status"] == "keine Vollsuche aktiv"

        # Fortsetzen: dieselbe Bezeichnung fragt Erledigtes nicht erneut.
        path = os.path.join(str(tmp_path), "marstek_jupiter", "vollsuche_lang.jsonl")
        before = len(open(path, encoding="utf-8").read().splitlines())
        assert before == stopped["erledigt"]
        await _call(
            hass, SERVICE_FULL_SCAN,
            {"label": "lang", "start": 0x2000, "end": 0x2FFF, "delay": 0.05},
        )
        await asyncio.sleep(0.2)
        await services.async_stop_full_scan(hass, "e1")
        lines = open(path, encoding="utf-8").read().splitlines()
        addresses = [json.loads(line)["a"] for line in lines]
        assert len(addresses) == len(set(addresses)) > before

        # Neu beginnen legt die alte Datei beiseite.
        await _call(
            hass, SERVICE_FULL_SCAN,
            {"label": "lang", "start": 0x2000, "end": 0x2001, "restart": True, "delay": 0},
        )
        await hass.data[services.DATA_FULL_SCANS]["e1"].task
        assert len(open(path, encoding="utf-8").read().splitlines()) == 2
        aside = [f for f in os.listdir(os.path.dirname(path)) if "_alt_" in f]
        assert len(aside) == 1

    _with_simulator(tmp_path, scenario)


def test_full_scan_rejects_reversed_range(tmp_path):
    async def scenario(hass):
        with pytest.raises(ServiceValidationError):
            await _call(hass, SERVICE_FULL_SCAN, {"start": 10, "end": 5})

    _with_simulator(tmp_path, scenario)


@pytest.mark.parametrize(
    ("error", "title"),
    [
        (OSError("Platte voll"), "mit Fehler beendet"),
        (services.ScanAborted("Geraet seit 10 Minuten nicht erreichbar"), "abgebrochen"),
    ],
)
def test_full_scan_failure_frees_the_slot(tmp_path, monkeypatch, error, title):
    """Endet die Suche mit einem Fehler, darf sie keinen Platz blockieren -
    sonst hiesse jeder weitere Aufruf "laeuft bereits" bis zum Neustart."""

    async def broken_run(self):
        raise error

    monkeypatch.setattr(services.FullScan, "run", broken_run)

    async def scenario(hass):
        await _call(hass, SERVICE_FULL_SCAN, {"label": "x", "start": 0, "end": 1})
        await hass.data[services.DATA_FULL_SCANS]["e1"].task
        assert "e1" not in hass.data[services.DATA_FULL_SCANS]
        await asyncio.gather(*hass.tasks)
        titles = [c[2]["title"] for c in hass.services.calls]
        assert any(title in t for t in titles)
        # Ein neuer Aufruf wird angenommen.
        reply = await _call(hass, SERVICE_FULL_SCAN, {"label": "x", "start": 0, "end": 1})
        assert reply["status"] == "gestartet"
        await hass.data[services.DATA_FULL_SCANS]["e1"].task

    _with_simulator(tmp_path, scenario)
