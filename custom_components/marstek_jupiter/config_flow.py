"""Einrichtung ueber die Oberflaeche."""

from __future__ import annotations

import logging
from contextlib import AsyncExitStack
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigEntryState,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import callback

from .const import (
    ADDR_DEVICE_TYPE,
    ADDR_MAC,
    CONF_FAST_INTERVAL,
    CONF_MESSAGE_WAIT,
    CONF_SLOW_INTERVAL,
    CONF_STATUS_INTERVAL,
    CONF_TIMEOUT,
    CONF_UNIT_ID,
    DEFAULT_FAST_INTERVAL,
    DEFAULT_MESSAGE_WAIT,
    DEFAULT_PORT,
    DEFAULT_SLOW_INTERVAL,
    DEFAULT_STATUS_INTERVAL,
    DEFAULT_TIMEOUT,
    DEFAULT_UNIT_ID,
    DEVICE_TYPES,
    DOMAIN,
    ha_schema,
)
from .modbus import JupiterModbusClient, ModbusError, to_ascii

_LOGGER = logging.getLogger(__name__)

STEP_USER = vol.Schema(
    {
        vol.Required(CONF_HOST): str,
        vol.Optional(CONF_PORT, default=DEFAULT_PORT): vol.All(
            vol.Coerce(int), vol.Range(1, 65535)
        ),
        vol.Optional(CONF_UNIT_ID, default=DEFAULT_UNIT_ID): vol.All(
            vol.Coerce(int), vol.Range(0, 247)
        ),
    }
)


async def _probe(host: str, port: int, unit_id: int) -> dict[str, Any]:
    """Verbindung pruefen und Geraet identifizieren."""
    client = JupiterModbusClient(host=host, port=port, unit_id=unit_id)
    try:
        # read_holding verbindet selbst und versucht es bis zu dreimal -
        # nach dem Freigeben einer laufenden Verbindung braucht der
        # Umsetzer manchmal einen zweiten Anlauf.
        # 0x0021-0x0025 endet genau am letzten gueltigen Register. Ein
        # Block darueber hinaus wuerde komplett scheitern.
        tail = await client.read_holding(0x0021, 5)
        device_type = tail[ADDR_DEVICE_TYPE - 0x0021]
        mac = None
        try:
            mac_registers = await client.read_holding(ADDR_MAC, 6)
            text = to_ascii(mac_registers)
            if len(text) == 12:
                mac = ":".join(text[i : i + 2] for i in range(0, 12, 2)).lower()
        except ModbusError:
            # Aeltere Firmware kennt den MAC-Block nicht. Kein Grund,
            # die Einrichtung abzubrechen.
            _LOGGER.debug("MAC-Block 0x1100 nicht lesbar")
        return {"device_type": device_type, "mac": mac}
    finally:
        await client.close()


async def _probe_releasing(
    clients: list[JupiterModbusClient], host: str, port: int, unit_id: int
) -> dict[str, Any]:
    """Wie _probe, aber laufende Verbindungen zum Geraet vorher freigeben.

    Der Elfin nimmt nur eine Verbindung an. Laeuft die Integration schon,
    haelt sie diese eine Verbindung - ohne Freigabe scheitert der Test
    sonst immer mit "Keine Antwort", auch bei richtiger Adresse.
    """
    async with AsyncExitStack() as stack:
        for client in clients:
            await stack.enter_async_context(client.released())
        return await _probe(host, port, unit_id)


def _running_clients(
    entries: list[ConfigEntry], host: str | None = None, port: int | None = None
) -> list[JupiterModbusClient]:
    """Clients geladener Eintraege - alle oder nur die zu host:port."""
    clients: list[JupiterModbusClient] = []
    for entry in entries:
        if getattr(entry, "state", None) is not ConfigEntryState.LOADED:
            continue
        if host is not None and (
            entry.data.get(CONF_HOST) != host
            or entry.data.get(CONF_PORT, DEFAULT_PORT) != port
        ):
            continue
        runtime = getattr(entry, "runtime_data", None)
        if runtime is not None:
            clients.append(runtime.coordinator.client)
    return clients


def _is_mac(value: str | None) -> bool:
    return value is not None and value.count(":") == 5


class JupiterConfigFlow(ConfigFlow, domain=DOMAIN):
    """Einrichtungsdialog."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            host = user_input[CONF_HOST]
            port = user_input[CONF_PORT]
            running = _running_clients(
                self._async_current_entries(), host, port
            )
            try:
                info = await _probe_releasing(
                    running, host, port, user_input[CONF_UNIT_ID]
                )
            except ModbusError as err:
                _LOGGER.debug("Verbindungstest fehlgeschlagen: %s", err)
                errors["base"] = "cannot_connect"
            else:
                existing = await self.async_set_unique_id(info["mac"] or host)
                # Ein geladener Eintrag laedt ueber seinen Update-Listener
                # selbst neu; Home Assistant soll das nicht ein zweites Mal
                # tun (und warnt sonst im Protokoll).
                self._abort_if_unique_id_configured(
                    updates={CONF_HOST: host},
                    reload_on_update=(
                        existing is None
                        or existing.state is not ConfigEntryState.LOADED
                    ),
                )
                model = DEVICE_TYPES.get(info["device_type"], "Jupiter C+")
                return self.async_create_entry(
                    title=f"Marstek {model}", data=user_input
                )

        return self.async_show_form(
            step_id="user", data_schema=ha_schema(STEP_USER), errors=errors
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """IP-Adresse, Port oder Modbus-Adresse aendern, ohne neu einzurichten.

        Entitaeten, Verlauf und Optionen bleiben. Es muss derselbe Jupiter
        antworten - erkannt an der MAC-Adresse. Aeltere Eintraege ohne MAC
        (Firmware ohne Block 0x1100) sind an die IP-Adresse gebunden; dort
        laesst sich die Identitaet nicht pruefen, die neue Adresse wird
        dann die neue Kennung.
        """
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}

        if user_input is not None:
            host = user_input[CONF_HOST]
            port = user_input[CONF_PORT]
            # Die eigene Verbindung immer freigeben (es ist ja vermutlich
            # dasselbe Geraet), dazu jede andere zu genau dieser Adresse.
            own = _running_clients([entry])
            running = own + [
                client
                for client in _running_clients(
                    self._async_current_entries(), host, port
                )
                if client not in own
            ]
            try:
                info = await _probe_releasing(
                    running, host, port, user_input[CONF_UNIT_ID]
                )
            except ModbusError as err:
                _LOGGER.debug("Verbindungstest fehlgeschlagen: %s", err)
                errors["base"] = "cannot_connect"
            else:
                if info["mac"] is not None or _is_mac(entry.unique_id):
                    # Ein Eintrag mit MAC verlangt dieselbe MAC. Liefert das
                    # Geraet keine, ist es nicht dasselbe - wrong_device.
                    await self.async_set_unique_id(info["mac"])
                    self._abort_if_unique_id_mismatch(reason="wrong_device")
                    return self._finish_reconfigure(entry, user_input)
                await self.async_set_unique_id(host)
                if host != entry.unique_id:
                    self._abort_if_unique_id_configured()
                return self._finish_reconfigure(entry, user_input, unique_id=host)

        current = {**entry.data, **(user_input or {})}
        schema = vol.Schema(
            {
                vol.Required(CONF_HOST, default=current.get(CONF_HOST, "")): str,
                vol.Optional(
                    CONF_PORT, default=current.get(CONF_PORT, DEFAULT_PORT)
                ): vol.All(vol.Coerce(int), vol.Range(1, 65535)),
                vol.Optional(
                    CONF_UNIT_ID,
                    default=current.get(CONF_UNIT_ID, DEFAULT_UNIT_ID),
                ): vol.All(vol.Coerce(int), vol.Range(0, 247)),
            }
        )
        return self.async_show_form(
            step_id="reconfigure", data_schema=ha_schema(schema), errors=errors
        )

    def _finish_reconfigure(
        self,
        entry: ConfigEntry,
        user_input: dict[str, Any],
        unique_id: str | None = None,
    ) -> ConfigFlowResult:
        """Neue Verbindung speichern und neu laden.

        Nicht ueber async_update_reload_and_abort: das laedt selbst neu,
        und der Update-Listener der Integration taete es ein zweites Mal -
        Home Assistant warnt dann im Protokoll. Ein geladener Eintrag laedt
        ueber den Listener neu, sobald sich die Daten aendern. Ein Eintrag,
        der gerade auf einen neuen Versuch wartet (typisch: das Geraet hat
        eine neue IP-Adresse bekommen), hat keinen Listener - den laedt
        dieser Flow selbst neu.
        """
        changed = self.hass.config_entries.async_update_entry(
            entry,
            data={**entry.data, **user_input},
            unique_id=unique_id if unique_id is not None else entry.unique_id,
        )
        if entry.state is not ConfigEntryState.LOADED:
            self.hass.config_entries.async_schedule_reload(entry.entry_id)
        elif not changed:
            _LOGGER.debug("Verbindung unveraendert, kein Neuladen noetig")
        return self.async_abort(reason="reconfigure_successful")

    @staticmethod
    @callback
    def async_get_options_flow(entry: ConfigEntry) -> OptionsFlow:
        return JupiterOptionsFlow()


class JupiterOptionsFlow(OptionsFlow):
    """Abfragetakt und Feinheiten nachtraeglich aendern."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)

        options = self.config_entry.options
        data = self.config_entry.data

        def current(key: str, default: Any) -> Any:
            return options.get(key, data.get(key, default))

        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_FAST_INTERVAL,
                    default=current(CONF_FAST_INTERVAL, DEFAULT_FAST_INTERVAL),
                ): vol.All(vol.Coerce(int), vol.Range(5, 300)),
                vol.Optional(
                    CONF_SLOW_INTERVAL,
                    default=current(CONF_SLOW_INTERVAL, DEFAULT_SLOW_INTERVAL),
                ): vol.All(vol.Coerce(int), vol.Range(30, 3600)),
                vol.Optional(
                    CONF_STATUS_INTERVAL,
                    default=current(CONF_STATUS_INTERVAL, DEFAULT_STATUS_INTERVAL),
                ): vol.All(vol.Coerce(int), vol.Range(30, 3600)),
                vol.Optional(
                    CONF_TIMEOUT,
                    default=current(CONF_TIMEOUT, DEFAULT_TIMEOUT),
                ): vol.All(vol.Coerce(float), vol.Range(1, 30)),
                vol.Optional(
                    CONF_MESSAGE_WAIT,
                    default=current(CONF_MESSAGE_WAIT, DEFAULT_MESSAGE_WAIT),
                ): vol.All(vol.Coerce(float), vol.Range(0, 2)),
            }
        )
        return self.async_show_form(step_id="init", data_schema=ha_schema(schema))
