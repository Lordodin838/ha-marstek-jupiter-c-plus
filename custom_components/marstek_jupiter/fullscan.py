"""Modbus-Registerscan (Vollsuche): jede Adresse des 16-Bit-Raums einzeln, fortsetzbar.

Warum einzeln: eine Anfrage, die auch nur eine tote Adresse beruehrt,
scheitert komplett. Ein gueltiges Register zwischen toten Nachbarn findet
deshalb nur die Einzelabfrage - der Registerabzug mit seiner Grobsuche
kann das ausdruecklich nicht.

Kosten am echten Geraet (30.09.2026, Elfin EE11 fest auf 5000 ms): eine
nicht vorhandene Adresse antwortet in rund 0,2 s mit Exception 2, das
ganze Feld dauert als externes Skript gut sechs Stunden, in Home
Assistant rund neun (14.12.2026: etwa 2 Adressen/s, weil die laufende
Abfrage dazwischen drankommt). Beide teilen sich Verbindung und Lock.

Ablauf je Adresse:
  * Wert             -> Register gefunden
  * Exception 2      -> gibt es nicht
  * andere Exception -> auffaellig (das Geraet sagt etwas anderes)
  * keine Antwort    -> nach einer Pause einmal nachgefragt. Kommt dann
                        eine eindeutige Antwort, war es ein Aussetzer.

Jede Adresse landet als Zeile in einer .jsonl-Datei. Ein Neustart von
Home Assistant oder ein Abbruch verliert deshalb nichts: derselbe Aufruf
mit derselben Bezeichnung setzt dort fort.

Dieses Modul kennt Home Assistant nicht. Lesen, Schreiben und Melden
bekommt es als Funktionen hereingereicht; so ist es ohne HA testbar.
"""

from __future__ import annotations

import asyncio
import json
import os
import time
from collections.abc import Awaitable, Callable, Iterable
from dataclasses import dataclass, field
from typing import Any

from .modbus import ModbusError, ModbusExceptionResponse

# Pause nach einer ausgebliebenen Antwort. Das Geraet ist nach einer
# verspaeteten Antwort 2-3 s beschaeftigt (gemessen 29.09.2026).
SILENCE_PAUSE = 3.0
# So viele Adressen hintereinander ohne jede Antwort heissen: Verbindung
# weg, nicht "lauter stumme Adressen". Dann warten statt weiterzaehlen.
OUTAGE_AFTER = 5
OUTAGE_WAIT = 30.0
OUTAGE_GIVE_UP = 600.0
# Zeilen sammeln, bevor sie geschrieben werden.
FLUSH_EVERY = 64


class ScanAborted(Exception):
    """Die Verbindung kam nicht zurueck; der Stand ist gespeichert."""


@dataclass
class Progress:
    """Laufender Stand, fuer Meldungen und die Dienstantwort."""

    start: int
    end: int
    total: int
    done: int = 0
    hits: int = 0
    odd: int = 0
    dropouts: int = 0
    current: int | None = None
    started: float = field(default_factory=time.monotonic)
    resumed_from: int = 0

    @property
    def rate(self) -> float:
        """Adressen pro Sekunde in diesem Lauf."""
        elapsed = time.monotonic() - self.started
        fresh = self.done - self.resumed_from
        return fresh / elapsed if elapsed > 0 and fresh > 0 else 0.0

    @property
    def remaining_seconds(self) -> float | None:
        rate = self.rate
        if rate <= 0:
            return None
        return (self.total - self.done) / rate

    def as_dict(self) -> dict[str, Any]:
        remaining = self.remaining_seconds
        return {
            "bereich": f"0x{self.start:04X}-0x{self.end:04X}",
            "erledigt": self.done,
            "gesamt": self.total,
            "prozent": round(100 * self.done / self.total, 1) if self.total else 100.0,
            "mit_wert": self.hits,
            "auffaellig": self.odd,
            "aussetzer": self.dropouts,
            "aktuell": None if self.current is None else f"0x{self.current:04X}",
            "adressen_pro_sekunde": round(self.rate, 2),
            "rest_minuten": None if remaining is None else round(remaining / 60),
        }


def load_done(path: str) -> dict[int, dict[str, Any]]:
    """Liest eine angefangene Datei. Eine halbe letzte Zeile wird ignoriert."""
    done: dict[int, dict[str, Any]] = {}
    if not os.path.exists(path):
        return done
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
                done[int(entry["a"], 16)] = entry
            except (ValueError, KeyError, TypeError):
                continue
    return done


def append_lines(path: str, lines: Iterable[str]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as handle:
        for line in lines:
            handle.write(line + "\n")


def verdict(entry: dict[str, Any]) -> str:
    """Was die Adresse am Ende gesagt hat - die Nachfrage zaehlt.

    "wert", "exception 2" (gibt es nicht) oder "auffaellig".
    """
    if "w" in entry:
        return "wert"
    second = entry.get("zweit") or {}
    if entry.get("n") == "exception 2" or second.get("n") == "exception 2":
        return "exception 2"
    return "auffaellig"


def _ranges(addresses: list[int]) -> list[tuple[int, int]]:
    out: list[tuple[int, int]] = []
    for addr in addresses:
        if out and addr == out[-1][1] + 1:
            out[-1] = (out[-1][0], addr)
        else:
            out.append((addr, addr))
    return out


def summarize(done: dict[int, dict[str, Any]], label: str) -> tuple[str, dict[str, Any]]:
    """Textbericht und Kurzfassung aus allen Zeilen einer Datei."""
    values = sorted(a for a, e in done.items() if verdict(e) == "wert")
    odd = sorted(a for a, e in done.items() if verdict(e) == "auffaellig")
    dropouts = sorted(
        a for a, e in done.items() if "zweit" in e and verdict(e) != "auffaellig"
    )
    slow = [a for a in values if float(done[a].get("s", 0)) > 1.0]

    lines = [
        "Modbus-Registerscan Marstek Jupiter C+",
        f"label: {label}",
        f"{len(done)} Adressen geprueft, {len(values)} mit Wert, "
        f"{len(odd)} auffaellig, {len(dropouts)} Aussetzer",
        "",
        "Bereiche mit Wert:",
    ]
    lines += [
        f"  0x{s:04X}-0x{e:04X}  ({e - s + 1})" for s, e in _ranges(values)
    ] or ["  keine"]
    lines += ["", "Auffaellig (auch beim Nachfragen weder Wert noch Exception 2):"]
    lines += [
        f"  0x{a:04X}  {done[a].get('n')} / nachgefragt: "
        f"{(done[a].get('zweit') or {}).get('n', '-')}"
        for a in odd
    ] or ["  keine"]
    lines += ["", "Aussetzer (erst ohne Antwort, beim Nachfragen eindeutig):"]
    lines += [
        f"  0x{a:04X}  {done[a].get('n')} -> "
        + (f"Wert {done[a]['w']}" if "w" in done[a] else str(done[a]["zweit"].get("n")))
        for a in dropouts
    ] or ["  keine"]
    lines += ["", "Langsame Antworten (> 1 s) mit Wert:"]
    lines += [f"  0x{a:04X}  {float(done[a]['s']):.1f} s" for a in slow] or ["  keine"]

    short = {
        "geprueft": len(done),
        "mit_wert": len(values),
        "bereiche": [f"0x{s:04X}-0x{e:04X}" for s, e in _ranges(values)],
        "auffaellig": [f"0x{a:04X}" for a in odd],
        "aussetzer": len(dropouts),
    }
    return "\n".join(lines) + "\n", short


ReadFn = Callable[[int], Awaitable[list[int]]]
FileJob = Callable[..., Awaitable[Any]]


class FullScan:
    """Ein Lauf ueber ``start``..``end``; setzt eine vorhandene Datei fort."""

    def __init__(
        self,
        read: ReadFn,
        run_in_executor: FileJob,
        path: str,
        start: int,
        end: int,
        delay: float = 0.1,
        on_progress: Callable[[Progress], None] | None = None,
        progress_every: float = 300.0,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        self._read = read
        self._executor = run_in_executor
        self.path = path
        self.start = start
        self.end = end
        self._delay = delay
        self._on_progress = on_progress
        self._progress_every = progress_every
        self._sleep = sleep
        self.progress = Progress(start=start, end=end, total=end - start + 1)
        self._buffer: list[str] = []

    async def _ask(self, address: int) -> tuple[list[int] | None, str | None, float]:
        began = time.monotonic()
        try:
            values = await self._read(address)
        except ModbusExceptionResponse as err:
            return None, f"exception {err.code}", time.monotonic() - began
        except ModbusError as err:
            return None, f"keine Antwort: {err}", time.monotonic() - began
        return values, None, time.monotonic() - began

    async def _flush(self) -> None:
        if self._buffer:
            lines, self._buffer = self._buffer, []
            await self._executor(append_lines, self.path, lines)

    async def run(self) -> dict[int, dict[str, Any]]:
        done: dict[int, dict[str, Any]] = await self._executor(load_done, self.path)
        todo = [a for a in range(self.start, self.end + 1) if a not in done]
        progress = self.progress
        progress.done = progress.total - len(todo)
        progress.resumed_from = progress.done
        for earlier in done.values():
            kind = verdict(earlier)
            progress.hits += kind == "wert"
            progress.odd += kind == "auffaellig"
            progress.dropouts += "zweit" in earlier and kind != "auffaellig"

        silent_in_a_row = 0
        last_report = time.monotonic()
        try:
            for address in todo:
                progress.current = address
                values, note, seconds = await self._ask(address)
                entry: dict[str, Any] = {"a": f"0x{address:04X}", "s": round(seconds, 2)}

                if values is None and note is not None and not note.startswith("exception"):
                    silent_in_a_row += 1
                    if silent_in_a_row >= OUTAGE_AFTER:
                        await self._wait_for_connection()
                        silent_in_a_row = 0
                    await self._sleep(SILENCE_PAUSE)
                    values2, note2, seconds2 = await self._ask(address)
                    entry["zweit"] = {"n": note2, "s": round(seconds2, 2)}
                    if values2 is not None:
                        values, seconds = values2, seconds2
                        entry["s"] = round(seconds2, 2)
                else:
                    silent_in_a_row = 0

                if values is not None:
                    entry["w"] = values[0]
                else:
                    entry["n"] = note

                kind = verdict(entry)
                progress.hits += kind == "wert"
                progress.odd += kind == "auffaellig"
                progress.dropouts += "zweit" in entry and kind != "auffaellig"
                progress.done += 1
                done[address] = entry
                self._buffer.append(json.dumps(entry))
                if len(self._buffer) >= FLUSH_EVERY:
                    await self._flush()

                if (
                    self._on_progress is not None
                    and time.monotonic() - last_report >= self._progress_every
                ):
                    last_report = time.monotonic()
                    self._on_progress(progress)
                if self._delay:
                    await self._sleep(self._delay)
        finally:
            # Auch bei Abbruch oder Fehler: alles Gelesene sichern.
            await self._flush()
        progress.current = None
        return done

    async def _wait_for_connection(self) -> None:
        """Mehrere stumme Adressen am Stueck: auf ein bekanntes Register warten."""
        waited = 0.0
        while waited < OUTAGE_GIVE_UP:
            values, _note, _s = await self._ask(0x0010)
            if values is not None:
                return
            await self._sleep(OUTAGE_WAIT)
            waited += OUTAGE_WAIT
        raise ScanAborted("Geraet seit 10 Minuten nicht erreichbar")
