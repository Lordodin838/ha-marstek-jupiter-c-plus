"""Pruefung: _async_update_data - Takte, Ausfaelle, Protokoll.

Quality Scale "log-when-unavailable": Fällt ein Block aus, steht genau eine
Warnung im Protokoll; kommt er zurueck, genau eine Info-Zeile.
"""
from __future__ import annotations

import asyncio
import logging

import pytest

from homeassistant.helpers.update_coordinator import (
    UpdateFailed,
    UpdateFailedUnreachable,
)

from custom_components.marstek_jupiter import const
from custom_components.marstek_jupiter.coordinator import JupiterCoordinator
from custom_components.marstek_jupiter.modbus import (
    ModbusConnectFailed,
    ModbusError,
    ModbusExceptionResponse,
)

LOGGER = "custom_components.marstek_jupiter.coordinator"


# Werte, die nie 0 sind; alles andere liefert der Fake als 0.
PLAUSIBLE = {
    const.ADDR_BATTERY_VOLTAGE: 520,
    const.ADDR_CELL_VOLTAGE_MAX: 3300,
    const.ADDR_CELL_VOLTAGE_MIN: 3290,
}


class FakeClient:
    """Antwortet mit plausiblen Werten, ausser ein Fehler ist hinterlegt."""

    def __init__(self):
        self.calls: list[int] = []
        # Startadresse -> Exception, die beim Lesen geworfen wird
        self.fail: dict[int, Exception] = {}
        # Startadressen, fuer die das Geraet nur Nullen schickt
        self.zeros: set[int] = set()

    async def read_holding(self, start, count):
        self.calls.append(start)
        if start in self.fail:
            raise self.fail[start]
        if start in self.zeros:
            return [0] * count
        return [PLAUSIBLE.get(start + i, 0) for i in range(count)]


def _make(client=None):
    return JupiterCoordinator(
        None, client or FakeClient(), config_entry=None, fast_interval=10,
        slow_interval=60, status_interval=300, static_interval=3600,
        entry_title="Test",
    )


def _run(coordinator, now, monkeypatch):
    monkeypatch.setattr(
        "custom_components.marstek_jupiter.coordinator.time.monotonic",
        lambda: now,
    )
    return asyncio.run(coordinator._async_update_data())


FAST_A = const.BLOCKS_BY_KEY["fast_a"]
SLOW_A = const.BLOCKS_BY_KEY["slow_a"]
STATIC_MAC = const.BLOCKS_BY_KEY["static_mac"]


def _records(caplog, level):
    return [r for r in caplog.records if r.name == LOGGER and r.levelno == level]


def test_first_round_reads_every_block(monkeypatch):
    client = FakeClient()
    coordinator = _make(client)
    data = _run(coordinator, 1000.0, monkeypatch)
    assert client.calls == [b.start for b in const.BLOCKS]
    assert data.requests == len(const.BLOCKS)
    assert all(data.healthy(b.key) for b in const.BLOCKS)


def test_slower_tiers_wait_for_their_interval(monkeypatch):
    client = FakeClient()
    coordinator = _make(client)
    _run(coordinator, 1000.0, monkeypatch)

    client.calls.clear()
    _run(coordinator, 1010.0, monkeypatch)
    fast = [b.start for b in const.BLOCKS if b.tier == const.TIER_FAST]
    assert client.calls == fast

    client.calls.clear()
    _run(coordinator, 1060.0, monkeypatch)
    slow = [b.start for b in const.BLOCKS if b.tier == const.TIER_SLOW]
    assert client.calls == fast + slow


def test_outage_warns_once_and_recovery_logs_once(monkeypatch, caplog):
    caplog.set_level(logging.DEBUG, logger=LOGGER)
    client = FakeClient()
    coordinator = _make(client)
    _run(coordinator, 1000.0, monkeypatch)

    client.fail[FAST_A.start] = ModbusError("timeout")
    now = 1000.0
    for _ in range(const.FAILURES_BEFORE_UNAVAILABLE + 3):
        now += 10
        data = _run(coordinator, now, monkeypatch)

    warnings = [r for r in _records(caplog, logging.WARNING) if "fast_a" in r.getMessage()]
    assert len(warnings) == 1
    assert not data.healthy("fast_a")
    # Die anderen Bloecke laufen weiter
    assert data.healthy("fast_b")
    assert not _records(caplog, logging.INFO)

    del client.fail[FAST_A.start]
    _run(coordinator, now + 10, monkeypatch)
    _run(coordinator, now + 20, monkeypatch)
    infos = _records(caplog, logging.INFO)
    assert len(infos) == 1
    assert "fast_a" in infos[0].getMessage()
    assert coordinator._data.healthy("fast_a")


def test_short_hiccup_is_not_logged_as_outage(monkeypatch, caplog):
    caplog.set_level(logging.DEBUG, logger=LOGGER)
    client = FakeClient()
    coordinator = _make(client)
    _run(coordinator, 1000.0, monkeypatch)

    client.fail[FAST_A.start] = ModbusError("timeout")
    _run(coordinator, 1010.0, monkeypatch)
    del client.fail[FAST_A.start]
    _run(coordinator, 1020.0, monkeypatch)

    assert not _records(caplog, logging.WARNING)
    assert not _records(caplog, logging.INFO)


def test_exception_response_warns_once_per_code(monkeypatch, caplog):
    caplog.set_level(logging.DEBUG, logger=LOGGER)
    client = FakeClient()
    coordinator = _make(client)
    client.fail[FAST_A.start] = ModbusExceptionResponse(2)

    now = 1000.0
    for _ in range(4):
        _run(coordinator, now, monkeypatch)
        now += 10
    assert len(_records(caplog, logging.WARNING)) == 1
    assert coordinator._data.blocks["fast_a"].exception_code == 2

    # Ein anderer Code ist eine neue Auskunft und wird wieder gemeldet
    client.fail[FAST_A.start] = ModbusExceptionResponse(3)
    _run(coordinator, now, monkeypatch)
    assert len(_records(caplog, logging.WARNING)) == 2

    del client.fail[FAST_A.start]
    _run(coordinator, now + 10, monkeypatch)
    assert len(_records(caplog, logging.INFO)) == 1
    assert coordinator._data.blocks["fast_a"].exception_code is None


def test_required_block_failing_from_start_raises(monkeypatch):
    client = FakeClient()
    client.fail = {b.start: ModbusError("weg") for b in const.BLOCKS}
    coordinator = _make(client)
    with pytest.raises(UpdateFailed) as err:
        _run(coordinator, 1000.0, monkeypatch)
    assert isinstance(err.value.__cause__, ModbusError)
    assert err.value.translation_key == "update_failed"
    assert err.value.translation_placeholders == {"error": "weg"}


def test_unreachable_at_start_raises_unreachable(monkeypatch):
    client = FakeClient()
    client.host = "192.0.2.1"
    client.fail = {b.start: ModbusConnectFailed("aus") for b in const.BLOCKS}
    coordinator = _make(client)
    with pytest.raises(UpdateFailedUnreachable) as err:
        _run(coordinator, 1000.0, monkeypatch)
    assert err.value.translation_key == "unreachable"
    assert err.value.translation_placeholders == {"host": "192.0.2.1", "error": "aus"}


def test_required_block_failing_later_does_not_raise(monkeypatch):
    client = FakeClient()
    coordinator = _make(client)
    _run(coordinator, 1000.0, monkeypatch)
    client.fail = {b.start: ModbusError("weg") for b in const.BLOCKS}
    data = _run(coordinator, 1010.0, monkeypatch)
    assert data is coordinator._data


def test_optional_block_failure_is_not_fatal(monkeypatch):
    client = FakeClient()
    client.fail[STATIC_MAC.start] = ModbusError("gibt es nicht")
    coordinator = _make(client)
    data = _run(coordinator, 1000.0, monkeypatch)
    assert data.healthy("fast_a")
    assert data.blocks["static_mac"].failures == 1


def test_implausible_value_is_rejected(monkeypatch, caplog):
    caplog.set_level(logging.DEBUG, logger=LOGGER)

    class Client(FakeClient):
        async def read_holding(self, start, count):
            values = await super().read_holding(start, count)
            if start == const.BLOCKS_BY_KEY["fast_b"].start:
                index = const.ADDR_GRID_POWER - start
                values[index] = 30000  # weit ueber GRID_POWER_LIMIT
            return values

    coordinator = _make(Client())
    data = _run(coordinator, 1000.0, monkeypatch)
    assert data.rejected >= 1
    assert const.ADDR_GRID_POWER not in data.registers


def test_unreachable_device_is_tried_once_per_round(monkeypatch, caplog):
    """Kein Verbindungsaufbau -> die restlichen Bloecke nicht einzeln
    anfragen, aber trotzdem als Fehlversuch zaehlen."""
    caplog.set_level(logging.DEBUG, logger=LOGGER)
    client = FakeClient()
    coordinator = _make(client)
    _run(coordinator, 1000.0, monkeypatch)

    client.fail = {b.start: ModbusConnectFailed("weg") for b in const.BLOCKS}
    now = 1000.0
    for _ in range(const.FAILURES_BEFORE_UNAVAILABLE):
        client.calls.clear()
        now += 10
        data = _run(coordinator, now, monkeypatch)
        assert client.calls == [const.BLOCKS[0].start]

    fast = [b.key for b in const.BLOCKS if b.tier == const.TIER_FAST]
    assert all(not data.healthy(key) for key in fast)
    assert len(_records(caplog, logging.WARNING)) == len(fast)

    client.fail.clear()
    _run(coordinator, now + 10, monkeypatch)
    assert all(data.healthy(key) for key in fast)
    assert len(_records(caplog, logging.INFO)) == len(fast)



FAST_B = const.BLOCKS_BY_KEY["fast_b"]


def test_zero_frame_is_discarded_and_keeps_last_values(monkeypatch, caplog):
    """09.12.2026: eine Antwort nur aus Nullen setzte Ladezustand und
    Temperatur fuer eine Runde auf 0."""
    caplog.set_level(logging.DEBUG, logger=LOGGER)

    class Client(FakeClient):
        async def read_holding(self, start, count):
            values = await super().read_holding(start, count)
            if start == FAST_B.start and start not in self.zeros:
                values[const.ADDR_BATTERY_SOC - start] = 61
                values[const.ADDR_TEMPERATURE - start] = 50
            return values

    client = Client()
    coordinator = _make(client)
    data = _run(coordinator, 1000.0, monkeypatch)
    assert data.registers[const.ADDR_BATTERY_SOC] == 61

    client.zeros.add(FAST_B.start)
    data = _run(coordinator, 1010.0, monkeypatch)
    assert data.registers[const.ADDR_BATTERY_SOC] == 61
    assert data.registers[const.ADDR_TEMPERATURE] == 50
    assert data.blocks["fast_b"].failures == 1
    assert data.healthy("fast_b")
    assert not _records(caplog, logging.WARNING)

    client.zeros.clear()
    data = _run(coordinator, 1020.0, monkeypatch)
    assert data.blocks["fast_b"].failures == 0


def test_lasting_zero_frames_make_block_unavailable(monkeypatch, caplog):
    caplog.set_level(logging.DEBUG, logger=LOGGER)
    client = FakeClient()
    coordinator = _make(client)
    _run(coordinator, 1000.0, monkeypatch)
    client.zeros.add(FAST_B.start)
    now = 1000.0
    for _ in range(const.FAILURES_BEFORE_UNAVAILABLE):
        now += 10
        data = _run(coordinator, now, monkeypatch)
    assert not data.healthy("fast_b")
    [warning] = _records(caplog, logging.WARNING)
    assert "Nullen" in warning.getMessage()


def test_zeros_are_valid_where_every_value_may_be_zero(monkeypatch):
    """Nachts liefert der PV-Block zu Recht nur Nullen."""
    client = FakeClient()
    client.zeros.add(FAST_A.start)
    coordinator = _make(client)
    data = _run(coordinator, 1000.0, monkeypatch)
    assert data.healthy("fast_a")
    assert data.registers[const.ADDR_PV_POWER[0]] == 0


def test_zero_check_covers_the_blocks_with_voltages():
    from custom_components.marstek_jupiter.coordinator import _ZERO_IMPOSSIBLE

    assert _ZERO_IMPOSSIBLE == {"fast_b", "slow_b", "slow_c"}
