"""Pruefung: Coordinator - Takte, Ausfaelle, Protokoll, Pruefung der
Antworten und Energiezaehler.

Quality Scale "log-when-unavailable": Faellt ein Block aus, steht genau eine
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
from custom_components.marstek_jupiter.coordinator import (
    JupiterCoordinator,
    ENERGY_CHARGE,
    ENERGY_DISCHARGE,
    ENERGY_PV,
    BlockState,
    JupiterData,
)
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
    # Seit 2.0.0b6 ist die ganze Antwort verdaechtig, nicht nur der eine
    # Wert: auch der Ladezustand aus derselben Antwort wird nicht uebernommen.
    assert const.ADDR_BATTERY_SOC not in data.registers
    assert data.blocks["fast_b"].failures == 1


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


# --- Stimmigkeit einer Antwort (2.0.0b6) --------------------------------

# Echte Werte vom 13.12.2026, 07:57-07:58 und 11:2x.
REAL_FAST_A = [444, 4, 21, 449, 5, 25, 442, 3]
REAL_FAST_B = [15, 453, 4, 19, 373, 10, 512, 61]
# Was der Elfin um 07:58:00 fuer 0x0009-0x0010 lieferte: der Inhalt von
# 0x0001-0x0008 (PV-Spannung, -Strom, -Leistung um 8 Register versetzt).
SWAPPED_FAST_B = [481, 0, 0, 407, 0, 3, 488, 0]
REAL_CELLS = {const.ADDR_CELL_VOLTAGE_MAX: 3255, const.ADDR_CELL_VOLTAGE_MIN: 3253}


class FrameClient(FakeClient):
    """Liefert echte Bloecke; einzelne Antworten lassen sich ersetzen."""

    def __init__(self):
        super().__init__()
        self.override: dict[int, list[int]] = {}

    async def read_holding(self, start, count):
        if start in self.override:
            self.calls.append(start)
            return list(self.override[start])
        values = await super().read_holding(start, count)
        if start == FAST_A.start:
            return list(REAL_FAST_A)
        if start == FAST_B.start:
            return list(REAL_FAST_B)
        for offset in range(count):
            if start + offset in REAL_CELLS:
                values[offset] = REAL_CELLS[start + offset]
        return values


def test_real_frames_pass(monkeypatch):
    client = FrameClient()
    coordinator = _make(client)
    _run(coordinator, 1000.0, monkeypatch)
    data = _run(coordinator, 1010.0, monkeypatch)
    assert data.blocks["fast_a"].failures == 0
    assert data.blocks["fast_b"].failures == 0
    assert data.registers[const.ADDR_BATTERY_SOC] == 61
    assert data.rejected == 0


def test_swapped_frame_is_discarded(monkeypatch, caplog):
    """13.12.2026 07:58: Ladezustand 0 %, Batterie 48,8 V, PV4 407 W bei
    0 V - die Antwort des anderen Blocks."""
    caplog.set_level(logging.DEBUG, logger=LOGGER)
    client = FrameClient()
    coordinator = _make(client)
    _run(coordinator, 1000.0, monkeypatch)

    client.override[FAST_B.start] = SWAPPED_FAST_B
    data = _run(coordinator, 1010.0, monkeypatch)
    assert data.registers[const.ADDR_BATTERY_SOC] == 61
    assert data.registers[const.ADDR_BATTERY_VOLTAGE] == 512
    assert data.registers[const.ADDR_PV_POWER[3]] == 19
    assert data.blocks["fast_b"].failures == 1
    assert data.healthy("fast_b")
    assert data.rejected == 1
    assert not _records(caplog, logging.WARNING)
    [debug] = [
        r for r in _records(caplog, logging.DEBUG)
        if "passen nicht zusammen" in r.getMessage()
    ]
    assert "PV4 407 W" in debug.getMessage()

    del client.override[FAST_B.start]
    data = _run(coordinator, 1020.0, monkeypatch)
    assert data.blocks["fast_b"].failures == 0


def test_reverse_swap_is_discarded(monkeypatch):
    """Der umgekehrte Fall: 0x0001-0x0008 bekommt den Inhalt von
    0x0009-0x0010. PV-Strom 45,3 A liegt ausserhalb des Bereichs - damit
    faellt die ganze Antwort, nicht nur dieser Wert."""
    client = FrameClient()
    coordinator = _make(client)
    _run(coordinator, 1000.0, monkeypatch)
    client.override[FAST_A.start] = REAL_FAST_B
    data = _run(coordinator, 1010.0, monkeypatch)
    assert data.blocks["fast_a"].failures == 1
    assert data.registers[const.ADDR_PV_VOLTAGE[0]] == 444


@pytest.mark.parametrize(
    ("frame", "expected"),
    [
        ([0, 0, 400, 449, 5, 25, 442, 3], "PV1 400 W"),
        ([444, 4, 21, 0, 0, 300, 442, 3], "PV2 300 W"),
    ],
)
def test_pv_power_beyond_voltage_times_current(monkeypatch, frame, expected):
    from custom_components.marstek_jupiter.coordinator import _frame_problem

    data = _make()._data
    assert expected in _frame_problem(FAST_A, frame, data)


def test_pv_power_at_the_edge_passes():
    from custom_components.marstek_jupiter.coordinator import _frame_problem

    data = _make()._data
    # 40,0 V x (5,0 + 0,1) A x 1,1 + 5 W = 229,4 W
    assert _frame_problem(FAST_A, [400, 50, 229, 0, 0, 0, 0, 0], data) is None
    assert _frame_problem(FAST_A, [400, 50, 230, 0, 0, 0, 0, 0], data)


def test_battery_voltage_checked_only_with_fresh_cells(monkeypatch):
    from custom_components.marstek_jupiter.coordinator import _frame_problem

    frame = [15, 453, 4, 19, 373, 10, 488, 61]
    coordinator = _make(FrameClient())
    data = coordinator._data
    # Noch keine Zellspannungen: keine Probe moeglich.
    assert _frame_problem(FAST_B, frame, data) is None

    _run(coordinator, 1000.0, monkeypatch)
    problem = _frame_problem(FAST_B, frame, data)
    assert problem == "Batterie 48.8 V, Zellen ergeben 52.1 V"
    # 1,9 V daneben liegt noch im Spielraum.
    assert _frame_problem(FAST_B, frame[:6] + [502, 61], data) is None

    # Zellblock ausgefallen: alte Zellwerte zaehlen nicht.
    data.blocks["slow_b"].failures = const.FAILURES_BEFORE_UNAVAILABLE
    assert _frame_problem(FAST_B, frame, data) is None


def test_energy_skips_round_without_grid_power(monkeypatch):
    """Fehlt die Netzleistung trotz frischer Bloecke (Schutz fuer den Fall,
    dass ein einzelner Wert verworfen wird), setzt der Zaehler neu an."""
    coordinator = _make()
    data = coordinator._data
    now = 1000.0
    for key in ("fast_a", "fast_b"):
        data.blocks[key].last_success = now
    data.registers.update({a: 0 for a in const.ADDR_PV_POWER})
    coordinator._last_power = (990.0, 0.0, 0.0)
    coordinator._integrate_energy(data, now)
    assert coordinator._last_power is None


# --- Energiezaehler und always_update (frueher eigene Datei) ----

def _make_energy():
    coordinator = JupiterCoordinator(
        None, None, config_entry=None, fast_interval=10,
        slow_interval=60, status_interval=300, static_interval=3600,
        entry_title="Test",
    )
    data = JupiterData(blocks={b.key: BlockState() for b in const.BLOCKS})
    return coordinator, data


def _round(coordinator, data, now, pv, grid, fresh=True):
    for n, address in enumerate(const.ADDR_PV_POWER):
        data.registers[address] = pv[n]
    data.registers[const.ADDR_GRID_POWER] = grid & 0xFFFF
    for key in ("fast_a", "fast_b"):
        if fresh:
            data.blocks[key].last_success = now
    coordinator._integrate_energy(data, now)


def test_always_update():
    coordinator, _ = _make_energy()
    assert coordinator.always_update is True


def test_pv_charge_one_hour():
    coordinator, data = _make_energy()
    for step in range(361):
        _round(coordinator, data, step * 10.0, (250, 250, 250, 250), 400)
    assert round(data.energy[ENERGY_PV], 3) == 1.0
    assert round(data.energy[ENERGY_CHARGE], 3) == 0.6
    assert data.energy[ENERGY_DISCHARGE] == 0.0


def test_discharge_one_hour():
    coordinator, data = _make_energy()
    for step in range(361):
        _round(coordinator, data, step * 10.0, (0, 0, 0, 0), 500)
    assert round(data.energy[ENERGY_DISCHARGE], 3) == 0.5
    assert data.energy[ENERGY_CHARGE] == 0.0


def test_grid_import_charges():
    coordinator, data = _make_energy()
    for step in range(361):
        _round(coordinator, data, step * 10.0, (0, 0, 0, 0), -200)
    assert round(data.energy[ENERGY_CHARGE], 3) == 0.2


def test_stale_round_not_counted():
    coordinator, data = _make_energy()
    _round(coordinator, data, 0.0, (250, 250, 250, 250), 0)
    _round(coordinator, data, 10.0, (250, 250, 250, 250), 0, fresh=False)
    assert data.energy[ENERGY_PV] == 0.0


def test_gap_not_bridged():
    coordinator, data = _make_energy()
    _round(coordinator, data, 0.0, (250, 250, 250, 250), 0)
    _round(coordinator, data, 600.0, (250, 250, 250, 250), 0)
    assert data.energy[ENERGY_PV] == 0.0
    _round(coordinator, data, 610.0, (250, 250, 250, 250), 0)
    assert round(data.energy[ENERGY_PV] * 3600, 3) == round(10 / 1000 * 1000, 3)


def test_request_budget():
    per_minute = 0.0
    intervals = {
        const.TIER_FAST: const.DEFAULT_FAST_INTERVAL,
        const.TIER_SLOW: const.DEFAULT_SLOW_INTERVAL,
        const.TIER_STATUS: const.DEFAULT_STATUS_INTERVAL,
        const.TIER_STATIC: const.DEFAULT_STATIC_INTERVAL,
    }
    for block in const.BLOCKS:
        per_minute += 60 / intervals[block.tier]
    assert per_minute < 20, f"Buslast {per_minute:.1f} >= 20 Anfragen/Minute"
