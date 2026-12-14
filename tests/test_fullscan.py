"""Tests fuer die Vollsuche (fullscan.py)."""
from __future__ import annotations

import json
import os

from custom_components.marstek_jupiter import fullscan
from custom_components.marstek_jupiter.fullscan import (
    FullScan,
    ScanAborted,
    load_done,
    summarize,
    verdict,
)
from custom_components.marstek_jupiter.modbus import (
    JupiterModbusClient,
    ModbusConnectionError,
    ModbusExceptionResponse,
)
from simulator import REGISTERS, JupiterSimulator


async def _executor(func, *args):
    return func(*args)


async def _no_sleep(_seconds: float) -> None:
    return None


def _lines(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


# ---------------------------------------------------------------------------
# gegen den Simulator
# ---------------------------------------------------------------------------

async def test_finds_every_register_in_range(tmp_path):
    sim = JupiterSimulator()
    port = await sim.start()
    client = JupiterModbusClient("127.0.0.1", port, timeout=2, message_wait=0.0)
    path = str(tmp_path / "registerscan_test.jsonl")
    try:
        scan = FullScan(
            lambda a: client.read_holding(a, 1), _executor, path, 0x0000, 0x0030,
            delay=0, sleep=_no_sleep,
        )
        done = await scan.run()
    finally:
        await client.close()
        await sim.stop()

    found = sorted(a for a, e in done.items() if verdict(e) == "wert")
    assert found == [a for a in range(0x0000, 0x0031) if a in REGISTERS]
    assert all(done[a]["w"] == REGISTERS[a] for a in found)
    # 0x0000 und 0x002B-0x0030 gibt es nicht
    assert done[0x0000]["n"] == "exception 2"
    assert done[0x002B]["n"] == "exception 2"
    assert scan.progress.done == 0x31
    assert len(_lines(path)) == 0x31


async def test_resumes_without_asking_again(tmp_path):
    path = str(tmp_path / "registerscan_resume.jsonl")
    with open(path, "w", encoding="utf-8") as handle:
        for address in range(0x10):
            handle.write(json.dumps({"a": f"0x{address:04X}", "s": 0.2, "w": 7}) + "\n")
        handle.write('{"a": "0x0010", "s"')  # halbe Zeile nach Abbruch

    asked: list[int] = []

    async def read(address: int) -> list[int]:
        asked.append(address)
        return [address]

    scan = FullScan(read, _executor, path, 0x0000, 0x001F, delay=0, sleep=_no_sleep)
    done = await scan.run()

    assert asked == list(range(0x10, 0x20))
    assert len(done) == 0x20
    assert scan.progress.resumed_from == 0x10
    assert scan.progress.hits == 0x20


# ---------------------------------------------------------------------------
# Stille, Aussetzer, Abbruch
# ---------------------------------------------------------------------------

async def test_silence_then_answer_is_a_dropout(tmp_path):
    calls: dict[int, int] = {}

    async def read(address: int) -> list[int]:
        calls[address] = calls.get(address, 0) + 1
        if address == 5 and calls[address] == 1:
            raise ModbusConnectionError("timed out")
        if address == 5:
            raise ModbusExceptionResponse(2)
        return [1]

    path = str(tmp_path / "v.jsonl")
    done = await FullScan(read, _executor, path, 0, 9, delay=0, sleep=_no_sleep).run()

    assert calls[5] == 2
    assert done[5]["zweit"]["n"] == "exception 2"
    assert verdict(done[5]) == "exception 2"
    text, short = summarize(done, "t")
    assert short["aussetzer"] == 1
    assert short["auffaellig"] == []
    assert "0x0005" in text


async def test_slow_register_answering_on_retry_counts_as_value(tmp_path):
    calls = {"n": 0}

    async def read(address: int) -> list[int]:
        calls["n"] += 1
        if calls["n"] == 1:
            raise ModbusConnectionError("timed out")
        return [42]

    done = await FullScan(
        read, _executor, str(tmp_path / "v.jsonl"), 0x26, 0x26, delay=0, sleep=_no_sleep
    ).run()
    assert done[0x26]["w"] == 42
    assert verdict(done[0x26]) == "wert"


async def test_always_silent_is_odd(tmp_path):
    async def read(address: int) -> list[int]:
        if address == 3:
            raise ModbusConnectionError("timed out")
        raise ModbusExceptionResponse(2)

    done = await FullScan(
        read, _executor, str(tmp_path / "v.jsonl"), 0, 5, delay=0, sleep=_no_sleep
    ).run()
    assert verdict(done[3]) == "auffaellig"
    _text, short = summarize(done, "t")
    assert short["auffaellig"] == ["0x0003"]


async def test_other_exception_is_odd(tmp_path):
    async def read(address: int) -> list[int]:
        raise ModbusExceptionResponse(4 if address == 1 else 2)

    done = await FullScan(
        read, _executor, str(tmp_path / "v.jsonl"), 0, 2, delay=0, sleep=_no_sleep
    ).run()
    assert verdict(done[1]) == "auffaellig"
    assert verdict(done[0]) == "exception 2"


async def test_outage_waits_for_control_register(tmp_path, monkeypatch):
    monkeypatch.setattr(fullscan, "OUTAGE_AFTER", 2)
    state = {"down": True, "control_tries": 0}

    async def read(address: int) -> list[int]:
        if address == 0x0010 and state["down"]:
            state["control_tries"] += 1
            if state["control_tries"] >= 3:
                state["down"] = False
            raise ModbusConnectionError("unreachable")
        if state["down"]:
            raise ModbusConnectionError("unreachable")
        if address == 0x0010:
            return [90]
        raise ModbusExceptionResponse(2)

    done = await FullScan(
        read, _executor, str(tmp_path / "v.jsonl"), 0x100, 0x104, delay=0, sleep=_no_sleep
    ).run()
    # Die erste Adresse bleibt stumm, ab der zweiten ist das Geraet zurueck.
    assert state["control_tries"] == 3
    assert all(verdict(done[a]) == "exception 2" for a in range(0x101, 0x105))


async def test_gives_up_after_long_outage_and_keeps_progress(tmp_path, monkeypatch):
    monkeypatch.setattr(fullscan, "OUTAGE_AFTER", 1)

    async def read(address: int) -> list[int]:
        if address < 3:
            raise ModbusExceptionResponse(2)
        raise ModbusConnectionError("unreachable")

    path = str(tmp_path / "v.jsonl")
    scan = FullScan(read, _executor, path, 0, 9, delay=0, sleep=_no_sleep)
    try:
        await scan.run()
    except ScanAborted:
        pass
    else:
        raise AssertionError("ScanAborted erwartet")
    # Die drei beantworteten Adressen stehen in der Datei
    assert sorted(load_done(path)) == [0, 1, 2]


async def test_progress_callback(tmp_path):
    seen = []

    async def read(address: int) -> list[int]:
        raise ModbusExceptionResponse(2)

    await FullScan(
        read, _executor, str(tmp_path / "v.jsonl"), 0, 3, delay=0,
        on_progress=seen.append, progress_every=0, sleep=_no_sleep,
    ).run()
    assert len(seen) == 4
    info = seen[-1].as_dict()
    assert info["erledigt"] == 4 and info["gesamt"] == 4 and info["prozent"] == 100.0


def test_summary_ranges_and_slow():
    done = {
        1: {"a": "0x0001", "s": 0.2, "w": 1},
        2: {"a": "0x0002", "s": 0.2, "w": 1},
        3: {"a": "0x0003", "s": 3.6, "w": 0},
        5: {"a": "0x0005", "s": 0.2, "w": 9},
        4: {"a": "0x0004", "s": 0.2, "n": "exception 2"},
    }
    text, short = summarize(done, "x")
    assert short["bereiche"] == ["0x0001-0x0003", "0x0005-0x0005"]
    assert short["mit_wert"] == 4
    assert "0x0003  3.6 s" in text


def test_load_done_missing_file(tmp_path):
    assert load_done(os.path.join(str(tmp_path), "fehlt.jsonl")) == {}
