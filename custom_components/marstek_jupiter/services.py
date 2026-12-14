"""Dienste: Registerabzug, Modbus-Registerscan (Vollsuche) und Einzelabfrage.

Beides laeuft ueber denselben Client wie die laufende Abfrage. Damit ist
das alte Problem erledigt, dass ein externes Scan-Skript und Home
Assistant gleichzeitig auf den Umsetzer zugreifen und sich gegenseitig
die Antworten vertauschen: es gibt nur noch eine Verbindung und ein Lock.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
from dataclasses import dataclass
from datetime import datetime
from typing import Any

import voluptuous as vol

from homeassistant.components import persistent_notification
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.util import slugify

from .const import (
    DOMAIN,
    EVENT_FULL_SCAN,
    EVENT_REGISTER_DUMP,
    SERVICE_FULL_SCAN,
    SERVICE_FULL_SCAN_STOP,
    SERVICE_READ_REGISTER,
    SERVICE_REGISTER_DUMP,
    ha_schema,
)
from .coordinator import JupiterConfigEntry
from .fullscan import FullScan, Progress, ScanAborted, summarize
from .modbus import (
    MAX_REGISTERS,
    JupiterModbusClient,
    ModbusError,
    ModbusExceptionResponse,
    to_ascii,
    to_int16,
    to_int32,
    to_uint32,
)

_LOGGER = logging.getLogger(__name__)

# Gruendlich durchsuchte Bereiche. Hier wird bei Fehlschlag halbiert,
# deshalb werden die Raender gueltiger Bereiche genau gefunden.
SCAN_RANGES: tuple[tuple[int, int, str], ...] = (
    (0x0000, 0x03FF, "Datenblock"),
    (0x1000, 0x10FF, "Statusflags"),
    # Bis 2.0.0b5 lief alles ab 0x1000 unter "Statusflags".
    (0x1100, 0x11FF, "MAC-Adresse (ASCII)"),
    (0x1200, 0x13FF, "Kommunikationsmodul (ASCII)"),
    (0x4000, 0x43FF, "Schreibregister (lesend meist leer)"),
)
COARSE_STEP = 0x0100
COARSE_PROBES = (0x00, 0x80)
PASSES = 3

SCHEMA_DUMP = vol.Schema(
    {
        vol.Optional("label", default="abzug"): cv.string,
        vol.Optional("sweep", default=False): cv.boolean,
        vol.Optional("entry_id"): cv.string,
    }
)

SCHEMA_FULL_SCAN = vol.Schema(
    {
        vol.Optional("label", default="registerscan"): cv.string,
        vol.Optional("start", default=0x0000): vol.All(
            vol.Coerce(int), vol.Range(0, 0xFFFF)
        ),
        vol.Optional("end", default=0xFFFF): vol.All(
            vol.Coerce(int), vol.Range(0, 0xFFFF)
        ),
        vol.Optional("restart", default=False): cv.boolean,
        vol.Optional("delay", default=0.1): vol.All(
            vol.Coerce(float), vol.Range(0.0, 5.0)
        ),
        vol.Optional("entry_id"): cv.string,
    }
)

SCHEMA_FULL_SCAN_STOP = vol.Schema({vol.Optional("entry_id"): cv.string})

# Laufende Vollsuchen, je Eintrag hoechstens eine.
DATA_FULL_SCANS = f"{DOMAIN}_full_scans"
NOTIFICATION_ID = f"{DOMAIN}_full_scan"


@dataclass
class _RunningScan:
    task: asyncio.Task[None]
    scan: FullScan
    label: str


SCHEMA_READ = vol.Schema(
    {
        vol.Required("address"): vol.All(vol.Coerce(int), vol.Range(0, 0xFFFF)),
        vol.Optional("count", default=1): vol.All(
            vol.Coerce(int), vol.Range(1, MAX_REGISTERS)
        ),
        vol.Optional("data_type", default="uint16"): vol.In(
            ["uint16", "int16", "uint32", "int32", "string", "raw"]
        ),
        vol.Optional("entry_id"): cv.string,
    }
)


def _client_for_entry(
    hass: HomeAssistant, entry_id: str | None = None
) -> JupiterModbusClient:
    """Gibt den Modbus-Client der angeforderten (oder einzigen) Instanz zurueck."""
    return _entry_for(hass, entry_id).runtime_data.coordinator.client


def _entry_for(hass: HomeAssistant, entry_id: str | None = None) -> JupiterConfigEntry:
    """Gibt den angeforderten (oder einzigen) geladenen Eintrag zurueck.

    Bei mehreren konfigurierten Jupiter-Instanzen muss ``entry_id`` angegeben
    werden. Ist nur eine vorhanden, wird sie ohne Angabe verwendet.
    """
    # Die Dienste stehen seit async_setup bereit, auch ohne geladenen
    # Eintrag. Nach dem Entladen bleibt runtime_data gesetzt, der Client ist
    # dann aber geschlossen - deshalb zaehlt nur der Zustand LOADED.
    entries: list[JupiterConfigEntry] = [
        entry
        for entry in hass.config_entries.async_entries(DOMAIN)
        if entry.state is ConfigEntryState.LOADED
    ]
    if not entries:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="no_loaded_entry"
        )
    if entry_id is not None:
        matched = [e for e in entries if e.entry_id == entry_id]
        if not matched:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="unknown_entry",
                translation_placeholders={"entry_id": entry_id},
            )
        return matched[0]
    if len(entries) > 1:
        titles = ", ".join(e.title for e in entries)
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="multiple_entries",
            translation_placeholders={"titles": titles},
        )
    return entries[0]


def _scans(hass: HomeAssistant) -> dict[str, _RunningScan]:
    scans: dict[str, _RunningScan] = hass.data.setdefault(DATA_FULL_SCANS, {})
    return scans


def _notify(hass: HomeAssistant, title: str, message: str) -> None:
    # Direkt ueber die Hilfsfunktion statt ueber den Dienst: kein eigener
    # Task, dessen Fehler niemand sieht, und dieselbe ID ersetzt die
    # vorige Meldung.
    persistent_notification.async_create(
        hass, message, title=title, notification_id=NOTIFICATION_ID
    )


def _progress_text(progress: Progress) -> str:
    info = progress.as_dict()
    rest = info["rest_minuten"]
    eta = "" if rest is None else f", noch etwa {rest // 60} h {rest % 60} min"
    return (
        f"{info['erledigt']} von {info['gesamt']} Adressen ({info['prozent']} %)"
        f"{eta}.\n\nMit Wert: {info['mit_wert']}, auffaellig: {info['auffaellig']}, "
        f"Aussetzer: {info['aussetzer']}. Aktuell bei {info['aktuell']}."
    )


async def async_stop_full_scan(hass: HomeAssistant, entry_id: str) -> Progress | None:
    """Bricht eine laufende Vollsuche ab; der Stand bleibt gespeichert.

    Wird auch beim Entladen des Eintrags aufgerufen - vor dem Schliessen
    der Verbindung, sonst landen die letzten Adressen als "keine Antwort"
    in der Datei.
    """
    running = _scans(hass).pop(entry_id, None)
    if running is None:
        return None
    running.task.cancel()
    try:
        await running.task
    except asyncio.CancelledError:
        pass
    return running.scan.progress


def async_setup_services(hass: HomeAssistant) -> None:
    if hass.services.has_service(DOMAIN, SERVICE_REGISTER_DUMP):
        return

    async def _handle_read(call: ServiceCall) -> ServiceResponse:
        client = _client_for_entry(hass, call.data.get("entry_id"))
        address = call.data["address"]
        count = call.data["count"]
        data_type = call.data["data_type"]
        try:
            registers = await client.read_holding(address, count)
        except ModbusExceptionResponse as err:
            return {
                "address": f"0x{address:04X}",
                "error": f"Modbus-Exception {err.code}",
                "hint": _EXCEPTION_HINTS.get(
                    err.code, "Das Geraet hat die Anfrage abgelehnt."
                ),
            }
        except ModbusError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="read_failed",
                translation_placeholders={
                    "address": f"{address:04X}",
                    "error": str(err),
                },
            ) from err

        return {
            "address": f"0x{address:04X}",
            "registers": registers,
            "value": _decode(registers, data_type),
        }

    async def _handle_dump(call: ServiceCall) -> ServiceResponse:
        client = _client_for_entry(hass, call.data.get("entry_id"))
        label = call.data["label"]
        sweep = call.data["sweep"]

        _LOGGER.info("Registerabzug gestartet (label=%s, sweep=%s)", label, sweep)
        result = await _scan(client, sweep)
        path = await hass.async_add_executor_job(
            _write_report, hass.config.path("marstek_jupiter"), result, label, sweep
        )
        hass.bus.async_fire(
            EVENT_REGISTER_DUMP,
            {"label": label, "path": path, "registers": len(result["register"])},
        )
        _LOGGER.info("Registerabzug geschrieben: %s", path)
        return {"path": path, "summary": result["summary"]}

    async def _handle_full_scan(call: ServiceCall) -> ServiceResponse:
        entry = _entry_for(hass, call.data.get("entry_id"))
        client = entry.runtime_data.coordinator.client
        start, end = call.data["start"], call.data["end"]
        if start > end:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="full_scan_range",
                translation_placeholders={"start": f"{start:04X}", "end": f"{end:04X}"},
            )
        if entry.entry_id in _scans(hass):
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="full_scan_running",
                translation_placeholders={"label": _scans(hass)[entry.entry_id].label},
            )

        label = call.data["label"]
        directory = hass.config.path("marstek_jupiter")
        path = os.path.join(directory, f"registerscan_{slugify(label) or 'registerscan'}.jsonl")
        if call.data["restart"]:
            await hass.async_add_executor_job(_set_aside, path)

        async def _read(address: int) -> list[int]:
            return await client.read_holding(address, 1)

        def _on_progress(progress: Progress) -> None:
            _notify(hass, f"Jupiter Modbus-Registerscan „{label}“ laeuft", _progress_text(progress))

        scan = FullScan(
            _read,
            hass.async_add_executor_job,
            path,
            start,
            end,
            delay=call.data["delay"],
            on_progress=_on_progress,
        )

        async def _run() -> None:
            try:
                await _scan_and_report()
            finally:
                # Egal wie die Suche endet - auch bei einem unerwarteten
                # Fehler: den Platz freigeben, sonst meldet jeder weitere
                # Aufruf "laeuft bereits" bis zum Neustart.
                _scans(hass).pop(entry.entry_id, None)

        async def _scan_and_report() -> None:
            try:
                done = await scan.run()
            except asyncio.CancelledError:
                _notify(
                    hass,
                    f"Jupiter Modbus-Registerscan „{label}“ angehalten",
                    _progress_text(scan.progress)
                    + "\n\nDerselbe Aufruf mit derselben Bezeichnung setzt fort.",
                )
                raise
            except ScanAborted as err:
                _LOGGER.warning("Modbus-Registerscan '%s' abgebrochen: %s", label, err)
                _notify(
                    hass,
                    f"Jupiter Modbus-Registerscan „{label}“ abgebrochen",
                    f"{err}. {_progress_text(scan.progress)}\n\n"
                    "Derselbe Aufruf mit derselben Bezeichnung setzt fort.",
                )
                return
            except Exception as err:  # noqa: BLE001 - Hintergrundaufgabe
                _LOGGER.warning("Modbus-Registerscan '%s' mit Fehler beendet: %s", label, err)
                _notify(
                    hass,
                    f"Jupiter Modbus-Registerscan „{label}“ mit Fehler beendet",
                    f"{err}. {_progress_text(scan.progress)}\n\n"
                    "Derselbe Aufruf mit derselben Bezeichnung setzt fort.",
                )
                return
            in_range = {a: e for a, e in done.items() if start <= a <= end}
            text, short = summarize(in_range, label)
            report = path.removesuffix(".jsonl") + ".txt"
            await hass.async_add_executor_job(_write_text, report, text)
            hass.bus.async_fire(
                EVENT_FULL_SCAN, {"label": label, "path": report, **short}
            )
            _LOGGER.info("Modbus-Registerscan '%s' fertig: %s", label, report)
            _notify(
                hass,
                f"Jupiter Modbus-Registerscan „{label}“ fertig",
                f"{short['mit_wert']} Register mit Wert in "
                f"{', '.join(short['bereiche']) or 'keinem Bereich'}; "
                f"auffaellig: {', '.join(short['auffaellig']) or 'keine'}; "
                f"Aussetzer: {short['aussetzer']}.\n\nBericht: {report}",
            )

        task = entry.async_create_background_task(
            hass, _run(), f"{DOMAIN} Modbus-Registerscan {label}"
        )
        _scans(hass)[entry.entry_id] = _RunningScan(task=task, scan=scan, label=label)
        _LOGGER.info(
            "Modbus-Registerscan '%s' gestartet: 0x%04X-0x%04X, Datei %s", label, start, end, path
        )
        _notify(
            hass,
            f"Jupiter Modbus-Registerscan „{label}“ gestartet",
            f"0x{start:04X}-0x{end:04X}, {end - start + 1} Adressen. Alle "
            "fuenf Minuten erscheint hier der Stand.",
        )
        return {"status": "gestartet", "path": path, "start": f"0x{start:04X}", "end": f"0x{end:04X}"}

    async def _handle_full_scan_stop(call: ServiceCall) -> ServiceResponse:
        entry = _entry_for(hass, call.data.get("entry_id"))
        progress = await async_stop_full_scan(hass, entry.entry_id)
        if progress is None:
            return {"status": "kein Modbus-Registerscan aktiv"}
        return {"status": "angehalten", **progress.as_dict()}

    hass.services.async_register(
        DOMAIN,
        SERVICE_FULL_SCAN,
        _handle_full_scan,
        schema=ha_schema(SCHEMA_FULL_SCAN),
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_FULL_SCAN_STOP,
        _handle_full_scan_stop,
        schema=ha_schema(SCHEMA_FULL_SCAN_STOP),
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_READ_REGISTER,
        _handle_read,
        schema=ha_schema(SCHEMA_READ),
        supports_response=SupportsResponse.ONLY,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_REGISTER_DUMP,
        _handle_dump,
        schema=ha_schema(SCHEMA_DUMP),
        supports_response=SupportsResponse.OPTIONAL,
    )


# Am echten Geraet gemessen (11.12.2026).
_EXCEPTION_HINTS: dict[int, str] = {
    2: "Exception 2: diese Startadresse gibt es nicht.",
    3: (
        "Exception 3: mehr als 8 Register, oder die Anfrage reicht ueber "
        "das Ende eines gueltigen Bereichs - count verkleinern."
    ),
}


def _decode(registers: list[int], data_type: str) -> Any:
    if data_type == "raw":
        return registers
    if data_type == "string":
        return to_ascii(registers)
    if data_type == "int16":
        return [to_int16(r) for r in registers]
    if data_type == "uint32":
        return [
            to_uint32(registers[i], registers[i + 1])
            for i in range(0, len(registers) - 1, 2)
        ]
    if data_type == "int32":
        return [
            to_int32(registers[i], registers[i + 1])
            for i in range(0, len(registers) - 1, 2)
        ]
    return registers


async def _probe(client: JupiterModbusClient, address: int, count: int) -> list[int] | None:
    try:
        return await client.read_holding(address, count)
    except ModbusError:
        return None


async def _discover(client: JupiterModbusClient, start: int, end: int) -> list[int]:
    """Sucht die tatsaechlichen Grenzen gueltiger Bereiche.

    Eine Anfrage, die auch nur teilweise ins Leere reicht, scheitert
    komplett. Deshalb bei Fehlschlag halbieren, bis auf Einzelregister
    hinunter - ein starres 8er-Raster verliert sonst die Register an den
    Raendern.
    """
    valid: list[int] = []
    todo: list[tuple[int, int]] = []
    address = start
    while address <= end:
        todo.append((address, min(MAX_REGISTERS, end - address + 1)))
        address += MAX_REGISTERS

    while todo:
        addr, count = todo.pop(0)
        if await _probe(client, addr, count) is not None:
            valid.extend(range(addr, addr + count))
            continue
        if count == 1:
            continue
        # Abkuerzung fuer grosse leere Zonen: antworten weder erstes noch
        # letztes Register des Blocks, gilt der ganze Block als leer.
        if count == MAX_REGISTERS:
            first = await _probe(client, addr, 1)
            last = await _probe(client, addr + count - 1, 1)
            if first is None and last is None:
                continue
            if first is not None:
                valid.append(addr)
            if last is not None:
                valid.append(addr + count - 1)
            if count > 2:
                todo.insert(0, (addr + 1, count - 2))
            continue
        half = count // 2
        todo.insert(0, (addr + half, count - half))
        todo.insert(0, (addr, half))

    return sorted(set(valid))


async def _coarse_sweep(client: JupiterModbusClient) -> list[int]:
    """Grobsuche ueber den 16-Bit-Adressraum.

    Zwei Stichproben je 256er-Seite. EHRLICHE GRENZE: findet Bloecke,
    keine Einzelgaenger. Ein gueltiges Register zwischen toten Nachbarn
    laesst jede 8er-Stichprobe scheitern und bleibt unsichtbar.
    """
    covered = {
        page
        for start, end, _ in SCAN_RANGES
        for page in range(start & ~0xFF, end + 1, COARSE_STEP)
    }
    hits: list[int] = []
    for page in range(0x0000, 0x10000, COARSE_STEP):
        if page in covered:
            continue
        for offset in COARSE_PROBES:
            addr = page + offset
            if addr + MAX_REGISTERS - 1 > 0xFFFF:
                continue
            if await _probe(client, addr, MAX_REGISTERS) is not None:
                hits.append(page)
                break
    return hits


def _runs(addresses: list[int]) -> list[list[int]]:
    out: list[list[int]] = []
    for addr in addresses:
        if out and addr == out[-1][-1] + 1 and len(out[-1]) < MAX_REGISTERS:
            out[-1].append(addr)
        else:
            out.append([addr])
    return out


def _majority(values: list[int | None]) -> tuple[int | None, bool]:
    real = [v for v in values if v is not None]
    if not real:
        return None, False
    best, hits = None, 0
    for value in set(real):
        count = real.count(value)
        if count > hits:
            best, hits = value, count
    return best, hits >= 2


async def _scan(client: JupiterModbusClient, sweep: bool) -> dict[str, Any]:
    ranges = list(SCAN_RANGES)
    sweep_hits: list[int] = []
    if sweep:
        sweep_hits = await _coarse_sweep(client)
        ranges.extend(
            (page, page + COARSE_STEP - 1, f"Grobsuche 0x{page:04X}")
            for page in sweep_hits
        )

    blocks: list[tuple[list[int], str]] = []
    area: dict[int, str] = {}
    for start, end, label in ranges:
        valid = await _discover(client, start, end)
        for chunk in _runs(valid):
            blocks.append((chunk, label))
            for addr in chunk:
                area[addr] = label

    samples: dict[int, list[int | None]] = {}
    for _ in range(PASSES):
        for chunk, _label in blocks:
            values = await _probe(client, chunk[0], len(chunk))
            for index, addr in enumerate(chunk):
                samples.setdefault(addr, []).append(
                    values[index] if values else None
                )

    register: dict[str, Any] = {}
    certain = 0
    for addr in sorted(samples):
        value, sure = _majority(samples[addr])
        certain += bool(sure)
        register[f"0x{addr:04X}"] = {
            "adresse": f"0x{addr:04X}",
            "bereich": area.get(addr, "?"),
            "wert": value,
            "sicher": bool(sure),
            "messungen": samples[addr],
        }

    return {
        "register": register,
        "grobsuche": sweep,
        "grobsuche_treffer": [f"0x{p:04X}" for p in sweep_hits],
        "summary": {
            "belegt": len(register),
            "eindeutig": certain,
            "unsicher": len(register) - certain,
        },
    }


def _write_report(
    directory: str, result: dict[str, Any], label: str, sweep: bool
) -> str:
    os.makedirs(directory, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M")
    # Das Label geht in den Dateinamen. Ein "/" oder ".." darin wuerde
    # sonst in ein anderes Verzeichnis zeigen oder das Schreiben scheitern
    # lassen; slugify laesst nur Kleinbuchstaben, Ziffern und "_" uebrig.
    safe_label = slugify(label) or "abzug"
    base = os.path.join(directory, f"regdump_{safe_label}_{stamp}")

    payload = {
        "erzeugt": datetime.now().isoformat(timespec="seconds"),
        "label": label,
        "grobsuche": sweep,
        "grobsuche_treffer": result["grobsuche_treffer"],
        "zusammenfassung": result["summary"],
        "register": result["register"],
    }
    with open(f"{base}.json", "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=1, ensure_ascii=False)

    lines = [
        "Registerabzug Marstek Jupiter C+",
        f"erzeugt: {payload['erzeugt']}",
        f"label:   {label}",
        "",
    ]
    if sweep:
        hits = result["grobsuche_treffer"]
        lines.append(
            "Grobsuche ueber 0x0000-0xFFFF: "
            + (f"Treffer auf {', '.join(hits)}" if hits else "keine weiteren Seiten")
        )
        lines.append("(Findet Bloecke, keine isolierten Einzelregister.)")
        lines.append("")
    lines += [
        "Adresse  Wert    sicher  Bereich",
        "-" * 56,
    ]
    for key in sorted(result["register"], key=lambda k: int(k, 16)):
        entry = result["register"][key]
        lines.append(
            "%-8s %-7s %-7s %s"
            % (
                key,
                entry["wert"],
                "ja" if entry["sicher"] else "NEIN",
                entry["bereich"],
            )
        )
    with open(f"{base}.txt", "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")

    return f"{base}.json"


def _set_aside(path: str) -> None:
    """Neu anfangen: eine vorhandene Datei umbenennen statt loeschen."""
    if os.path.exists(path):
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        os.replace(path, path.removesuffix(".jsonl") + f"_alt_{stamp}.jsonl")


def _write_text(path: str, text: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
