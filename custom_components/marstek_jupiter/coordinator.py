"""Gestaffelte Abfrage des Jupiter C+.

Ein Coordinator, ein Socket, ein Lock. Der schnelle Takt gibt den Rhythmus
vor; langsamere Bloecke haengen sich ein, wenn sie faellig sind. Dadurch
liegt nie mehr als eine Anfrage auf dem Bus, und die regelungsrelevanten
Werte stammen aus demselben Augenblick.

Zum Vergleich: die urspruengliche YAML-Loesung mit Einzelregistern kam auf
rund 48 Anfragen je Minute, diese hier auf rund 15 - bei feinerer
Aufloesung, weil PV-Spannungen und -Stroeme im schnellen Block ohne
Zusatzkosten mitkommen.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field

from homeassistant.core import HomeAssistant
from homeassistant.config_entries import ConfigEntry
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import update_coordinator
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
)

# Neuere Home-Assistant-Versionen: ein nicht erreichbares Geraet wird nur
# auf Info-Stufe protokolliert, nicht als Fehler. Aeltere kennen die Klasse
# nicht - dann eben UpdateFailed.
_UPDATE_FAILED_UNREACHABLE: type[UpdateFailed] = getattr(
    update_coordinator, "UpdateFailedUnreachable", UpdateFailed
)

from datetime import timedelta

from .const import (
    BLOCKS,
    DOMAIN,
    FAILURES_BEFORE_UNAVAILABLE,
    GRID_POWER_LIMIT,
    TIER_FAST,
    TIER_SLOW,
    TIER_STATIC,
    TIER_STATUS,
    SIGNED_ADDRESSES,
    VALID_RANGES,
    ADDR_BATTERY_VOLTAGE,
    ADDR_CELL_VOLTAGE_MAX,
    ADDR_CELL_VOLTAGE_MIN,
    ADDR_GRID_POWER,
    ADDR_PV_CURRENT,
    ADDR_PV_POWER,
    ADDR_PV_VOLTAGE,
    BATTERY_CELL_TOLERANCE,
    CELL_COUNT,
    ENERGY_MAX_GAP,
    PV_POWER_MARGIN_FACTOR,
    PV_POWER_MARGIN_WATT,
    Block,
    block_for_address,
)
from .modbus import (
    JupiterModbusClient,
    ModbusConnectFailed,
    ModbusError,
    ModbusExceptionResponse,
    ModbusResponseError,
    to_int16,
)

_LOGGER = logging.getLogger(__name__)

ENERGY_PV = "pv_energy"
ENERGY_CHARGE = "battery_charge_energy"
ENERGY_DISCHARGE = "battery_discharge_energy"
ENERGY_KEYS = (ENERGY_PV, ENERGY_CHARGE, ENERGY_DISCHARGE)

# Beide schnellen Bloecke muessen in derselben Runde frisch gelesen sein:
# die PV-Leistungen verteilen sich auf beide, die Netzleistung liegt im
# zweiten.
_ENERGY_BLOCKS = ("fast_a", "fast_b")

# Bloecke mit mindestens einem Register, das nie 0 sein kann (Batterie-
# und Zellspannung). Liefert das Geraet fuer so einen Block nur Nullen,
# ist die ganze Antwort unbrauchbar - nicht nur der eine Wert, den der
# Plausibilitaetsfilter ohnehin verwirft. Beobachtet am 09.12.2026: eine
# Antwort aus Nullen fuer 0x0009-0x0010; die Batteriespannung wurde
# verworfen, Ladezustand 0 % und Temperatur 0,0 Grad kamen durch.
_ZERO_IMPOSSIBLE: frozenset[str] = frozenset(
    block.key
    for block in BLOCKS
    if any(
        not low <= 0 <= high
        for address, (low, high) in VALID_RANGES.items()
        if block.start <= address <= block.end
    )
)


def _out_of_range(address: int, raw: int) -> bool:
    """Liegt ein Rohwert ausserhalb seines gueltigen Bereichs?"""
    if address == ADDR_GRID_POWER:
        return abs(to_int16(raw)) > GRID_POWER_LIMIT
    limits = VALID_RANGES.get(address)
    if limits is None:
        return False
    checked = to_int16(raw) if address in SIGNED_ADDRESSES else raw
    return not limits[0] <= checked <= limits[1]


def _frame_problem(
    block: Block, values: list[int], data: JupiterData
) -> str | None:
    """Prueft, ob die Werte einer Antwort zueinander passen.

    Rueckgabe: Beschreibung des Widerspruchs, sonst None.

    Hintergrund: Der Elfin ordnet eine verspaetete Antwort vom RS485-Bus
    gelegentlich der naechsten Anfrage zu. Gleich lange Bloecke sind dann
    vertauscht, ohne dass Transaktionsnummer oder Laenge es verraten
    (13.12.2026: 0x0009-0x0010 bekam den Inhalt von 0x0001-0x0008 -
    Ladezustand 0 %, Batterie 48,8 V, PV4 407 W bei 0 V). Drei Proben:

    * Ein Wert ausserhalb seines Bereichs macht die ganze Antwort
      verdaechtig, nicht nur den einen Wert. Bis 2.0.0b5 wurde nur dieser
      Wert verworfen und der Rest uebernommen.
    * PV-Leistung hoechstens Spannung mal Strom, fuer jeden Eingang, der
      ganz in diesem Block liegt.
    * Batteriespannung passend zu 16 Zellen, sobald Zellspannungen aus
      einem gesunden langsamen Block vorliegen.
    """
    frame = {block.start + i: raw for i, raw in enumerate(values)}

    for address, raw in frame.items():
        if _out_of_range(address, raw):
            return f"0x{address:04X} = {raw} ausserhalb des gueltigen Bereichs"

    for n, (va, ia, pa) in enumerate(
        zip(ADDR_PV_VOLTAGE, ADDR_PV_CURRENT, ADDR_PV_POWER), start=1
    ):
        if va in frame and ia in frame and pa in frame:
            volts = frame[va] / 10
            amps = (frame[ia] + 1) / 10
            limit = volts * amps * PV_POWER_MARGIN_FACTOR + PV_POWER_MARGIN_WATT
            if frame[pa] > limit:
                return (
                    f"PV{n} {frame[pa]} W bei {volts:.1f} V und "
                    f"{frame[ia] / 10:.1f} A"
                )

    if ADDR_BATTERY_VOLTAGE in frame:
        cmax = data.registers.get(ADDR_CELL_VOLTAGE_MAX)
        cmin = data.registers.get(ADDR_CELL_VOLTAGE_MIN)
        cells_fresh = data.healthy(block_for_address(ADDR_CELL_VOLTAGE_MAX)) and (
            data.healthy(block_for_address(ADDR_CELL_VOLTAGE_MIN))
        )
        if cmax is not None and cmin is not None and cells_fresh:
            battery = frame[ADDR_BATTERY_VOLTAGE] / 10
            expected = (cmax + cmin) / 2 * CELL_COUNT / 1000
            if abs(battery - expected) > BATTERY_CELL_TOLERANCE:
                return (
                    f"Batterie {battery:.1f} V, Zellen ergeben {expected:.1f} V"
                )

    return None


@dataclass
class BlockState:
    """Zustand eines Leseblocks."""

    last_success: float = 0.0
    last_attempt: float = 0.0
    failures: int = 0
    exception_code: int | None = None
    # Ein Ausfall wurde als Warnung gemeldet. Die naechste erfolgreiche
    # Lesung meldet dann einmal, dass der Block wieder da ist.
    reported: bool = False

    @property
    def healthy(self) -> bool:
        return self.failures < FAILURES_BEFORE_UNAVAILABLE and self.last_success > 0


@dataclass
class JupiterData:
    """Was der Coordinator an die Entitaeten weitergibt."""

    registers: dict[int, int] = field(default_factory=dict)
    blocks: dict[str, BlockState] = field(default_factory=dict)
    rejected: int = 0
    requests: int = 0
    # Seit dem Start aufsummierte Energie in kWh, je Zaehler. Die Sensoren
    # addieren das auf ihren zuletzt gespeicherten Stand.
    energy: dict[str, float] = field(
        default_factory=lambda: {key: 0.0 for key in ENERGY_KEYS}
    )

    def healthy(self, block_key: str | None) -> bool:
        if block_key is None:
            return False
        state = self.blocks.get(block_key)
        return bool(state and state.healthy)


class JupiterCoordinator(DataUpdateCoordinator[JupiterData]):
    """Liest den Jupiter blockweise und gestaffelt."""

    def __init__(
        self,
        hass: HomeAssistant,
        client: JupiterModbusClient,
        *,
        config_entry: ConfigEntry | None,
        fast_interval: int,
        slow_interval: int,
        status_interval: int,
        static_interval: int,
        entry_title: str,
    ) -> None:
        self.client = client
        self._intervals = {
            TIER_FAST: fast_interval,
            TIER_SLOW: slow_interval,
            TIER_STATUS: status_interval,
            TIER_STATIC: static_interval,
        }
        self._data = JupiterData(
            blocks={block.key: BlockState() for block in BLOCKS}
        )

        super().__init__(
            hass,
            _LOGGER,
            config_entry=config_entry,
            name=entry_title,
            update_interval=timedelta(seconds=fast_interval),
            # always_update MUSS True bleiben (Standard). Der Coordinator
            # gibt bei jeder Runde dasselbe, veraenderte JupiterData-Objekt
            # zurueck. Mit always_update=False vergleicht Home Assistant
            # alte und neue Daten - das ist dasselbe Objekt, also "gleich",
            # und die Entitaeten werden nie benachrichtigt: sie zeigen nur
            # den Wert vom Start und stehen danach still. So geschehen in
            # 1.0.0. Parallele Durchlaeufe verhindert Home Assistant
            # ohnehin selbst.
            always_update=True,
        )
        self._energy_max_gap = max(ENERGY_MAX_GAP, 3 * fast_interval)
        # (Zeitpunkt, PV-Leistung W, Batterieleistung W) der letzten
        # frischen Messung
        self._last_power: tuple[float, float, float] | None = None

    async def _async_update_data(self) -> JupiterData:
        now = time.monotonic()
        data = self._data
        fatal: Exception | None = None
        # Kam schon keine Verbindung zustande, scheitern alle weiteren
        # Bloecke dieser Runde genauso. Sie zaehlen dann als Fehlversuch,
        # ohne dass jeder einzeln erneut ins Leere verbindet - sonst
        # dauert eine Runde bei ausgeschaltetem Geraet ueber eine Minute.
        unreachable: ModbusConnectFailed | None = None

        for block in BLOCKS:
            state = data.blocks[block.key]
            interval = self._intervals[block.tier]

            # Der schnelle Block laeuft immer mit; die anderen nur, wenn
            # ihr Takt abgelaufen ist. Kleine Toleranz, damit ein Block
            # nicht wegen Millisekunden eine Runde aussetzt.
            if block.tier != TIER_FAST and state.last_attempt:
                if now - state.last_attempt < interval - 0.5:
                    continue

            state.last_attempt = now
            try:
                if unreachable is not None:
                    raise unreachable
                values = await self.client.read_holding(block.start, block.count)
                if block.key in _ZERO_IMPOSSIBLE and not any(values):
                    # Zaehlt wie eine gescheiterte Lesung: die letzten guten
                    # Werte bleiben, und kommt so etwas dauerhaft, wird der
                    # Block nach drei Runden ehrlich "nicht verfuegbar".
                    raise ModbusResponseError("Antwort nur aus Nullen verworfen")
                problem = _frame_problem(block, values, data)
                if problem is not None:
                    # Wie bei den Nullen: die ganze Antwort ist
                    # unbrauchbar, die letzten guten Werte bleiben.
                    data.rejected += 1
                    raise ModbusResponseError(
                        f"Antwort verworfen, Werte passen nicht zusammen: {problem}"
                    )
            except ModbusExceptionResponse as err:
                # Eine Exception ist eine Auskunft des Geraets. Sie
                # bedeutet meist, dass die Registerkarte nicht mehr zur
                # Firmware passt. Einmal warnen - bei jedem weiteren
                # Versuch nur noch auf Debug, sonst stuende dieselbe
                # Zeile jede Runde im Protokoll. Ein anderer Code wird
                # wieder gemeldet.
                state.failures += 1
                changed = err.code != state.exception_code
                state.exception_code = err.code
                if not state.reported or changed:
                    state.reported = True
                    _LOGGER.warning(
                        "Block %s (0x%04X-0x%04X) abgelehnt: Modbus-Exception "
                        "%d. Bei geaenderter Firmware die Registerkarte "
                        "pruefen.",
                        block.key, block.start, block.end, err.code,
                    )
                else:
                    _LOGGER.debug(
                        "Block %s weiter abgelehnt: Modbus-Exception %d "
                        "(%d. Fehlversuch)",
                        block.key, err.code, state.failures,
                    )
                continue
            except ModbusError as err:
                if isinstance(err, ModbusConnectFailed):
                    unreachable = err
                state.failures += 1
                state.exception_code = None
                # Quality Scale "log-when-unavailable": genau eine Warnung,
                # wenn die Entitaeten des Blocks nicht verfuegbar werden,
                # davor und danach nur Debug.
                if (
                    state.failures >= FAILURES_BEFORE_UNAVAILABLE
                    and not state.reported
                ):
                    state.reported = True
                    level = logging.WARNING
                else:
                    level = logging.DEBUG
                _LOGGER.log(
                    level,
                    "Block %s (0x%04X-0x%04X) nicht gelesen (%d. Fehlversuch): %s",
                    block.key, block.start, block.end, state.failures, err,
                )
                if not block.optional:
                    fatal = err
                continue

            if state.reported:
                _LOGGER.info(
                    "Block %s (0x%04X-0x%04X) wieder gelesen, nach %d "
                    "Fehlversuchen",
                    block.key, block.start, block.end, state.failures,
                )
                state.reported = False
            data.requests += 1
            state.failures = 0
            state.exception_code = None
            state.last_success = now
            data.rejected += self._store(data, block.start, values)

        # Nur wenn seit dem Start noch nie ein Pflichtblock ankam, gilt die
        # Aktualisierung als gescheitert. Danach halten die Blockzustaende
        # die Verfuegbarkeit der einzelnen Entitaeten - ein kurzer
        # Aussetzer beim Statusblock soll nicht die SoC-Anzeige umwerfen.
        if fatal is not None and not any(
            s.last_success for s in data.blocks.values()
        ):
            # UpdateFailed, nicht die Modbus-Exception selbst: Home
            # Assistant protokolliert UpdateFailed als eine Zeile, alles
            # andere als "Unexpected error" mit vollem Traceback - bei einem
            # ausgeschalteten Geraet ist das kein Programmfehler.
            raise self._update_failed(fatal) from fatal

        self._integrate_energy(data, now)
        return data

    def _update_failed(self, err: Exception) -> UpdateFailed:
        """Uebersetzbare Fehlermeldung fuer Home Assistant.

        Bis etwa 2025 war UpdateFailed eine schlichte Exception ohne
        Uebersetzung - dort bleibt es beim Text. Mindestversion ist 2024.12.
        """
        unreachable = isinstance(err, ModbusConnectFailed)
        cls = _UPDATE_FAILED_UNREACHABLE if unreachable else UpdateFailed
        if not issubclass(UpdateFailed, HomeAssistantError):  # pragma: no cover
            return cls(str(err))
        if unreachable:
            return cls(
                translation_domain=DOMAIN,
                translation_key="unreachable",
                translation_placeholders={
                    "host": str(getattr(self.client, "host", "?")),
                    "error": str(err),
                },
            )
        return cls(
            translation_domain=DOMAIN,
            translation_key="update_failed",
            translation_placeholders={"error": str(err)},
        )

    def _integrate_energy(self, data: JupiterData, now: float) -> None:
        """Leistung zu Energie aufsummieren (Trapezregel).

        Nur Runden, in denen beide schnellen Bloecke frisch gelesen
        wurden, zaehlen. Nach einem Fehlversuch stehen in ``registers``
        noch die alten Werte - die duerfen nicht weiter aufaddiert werden.

        Die Batterieleistung ist wie beim Sensor "Batterieleistung
        (berechnet)" die Bilanz PV minus Netzleistung. Geladen und
        entladen werden getrennt gezaehlt, jeweils nur der passende
        Anteil. Wandlungsverluste (rund 6 %) stecken damit im Wert
        "geladen" - fuer das Energie-Dashboard gut genug, fuer eine
        genaue Bilanz sind die Geraetezaehler besser.
        """
        if not all(
            data.blocks[key].last_success == now for key in _ENERGY_BLOCKS
        ):
            return

        pv_values = [data.registers.get(a) for a in ADDR_PV_POWER]
        grid_raw = data.registers.get(ADDR_GRID_POWER)
        if any(v is None for v in pv_values) or grid_raw is None:
            self._last_power = None
            return
        pv = float(sum(v for v in pv_values if v is not None))
        battery = pv - to_int16(grid_raw)

        previous = self._last_power
        self._last_power = (now, pv, battery)
        if previous is None:
            return

        seconds = now - previous[0]
        if seconds <= 0 or seconds > self._energy_max_gap:
            # Zu lange Luecke: neu ansetzen statt hochrechnen.
            _LOGGER.debug(
                "Energiezaehler: Luecke von %.0f s nicht ueberbrueckt", seconds
            )
            return

        hours = seconds / 3600
        data.energy[ENERGY_PV] += (previous[1] + pv) / 2 * hours / 1000
        data.energy[ENERGY_CHARGE] += (
            (max(previous[2], 0.0) + max(battery, 0.0)) / 2 * hours / 1000
        )
        data.energy[ENERGY_DISCHARGE] += (
            (max(-previous[2], 0.0) + max(-battery, 0.0)) / 2 * hours / 1000
        )

    def _store(self, data: JupiterData, start: int, values: list[int]) -> int:
        """Uebernimmt Rohwerte und verwirft Unplausibles.

        Rueckgabe: Anzahl verworfener Register.
        """
        rejected = 0
        for offset, raw in enumerate(values):
            address = start + offset
            # Netzleistung ist vorzeichenbehaftet. Die verbreitete
            # Community-Karte fuehrt 0x000D als unsigned - als uint16
            # erschiene ein Netzbezug als rund 65000 W und wuerde jede
            # Hausverbrauchs-Rechnung zerlegen.
            if _out_of_range(address, raw):
                rejected += 1
                _LOGGER.debug(
                    "0x%04X: Rohwert %d ausserhalb des gueltigen Bereichs - "
                    "verworfen, letzter guter Wert bleibt stehen",
                    address, raw,
                )
                continue
            data.registers[address] = raw
        return rejected


@dataclass
class JupiterRuntime:
    """Was die Integration am Konfigurationseintrag ablegt."""

    coordinator: JupiterCoordinator


JupiterConfigEntry = ConfigEntry[JupiterRuntime]
