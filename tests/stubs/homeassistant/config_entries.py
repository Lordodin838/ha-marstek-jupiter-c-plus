from enum import Enum
from typing import Any

from homeassistant.data_entry_flow import AbortFlow


class ConfigEntryState(Enum):
    LOADED = "loaded"
    NOT_LOADED = "not_loaded"
    SETUP_RETRY = "setup_retry"


class ConfigEntry:
    data: dict = {}
    options: dict = {}
    entry_id = "stub"
    title = "stub"
    unique_id = None
    state = ConfigEntryState.LOADED
    runtime_data: Any = None

    def __class_getitem__(cls, item):
        return cls


class ConfigFlowResult(dict):
    pass


class _FlowHelpers:
    """Die Ergebnis-Helfer, die echte Flows von FlowHandler erben."""

    def async_show_form(self, *, step_id, data_schema=None, errors=None, **kwargs):
        return ConfigFlowResult(
            type="form", step_id=step_id, data_schema=data_schema,
            errors=errors or {},
        )

    def async_create_entry(self, *, title=None, data, **kwargs):
        return ConfigFlowResult(type="create_entry", title=title, data=data)

    def async_abort(self, *, reason, **kwargs):
        return ConfigFlowResult(type="abort", reason=reason)


SOURCE_USER = "user"
SOURCE_RECONFIGURE = "reconfigure"


class ConfigFlow(_FlowHelpers):
    """Ersatz fuer ConfigFlow.

    ``hass`` braucht nur ``config_entries.async_entries(domain)``. Wie im
    echten Home Assistant bricht _abort_if_unique_id_configured mit
    AbortFlow ab; der Flow-Manager macht daraus ein abort-Ergebnis.
    """

    hass: Any = None
    unique_id: str | None = None
    source: str = SOURCE_USER
    # Bei einem Reconfigure-Flow der Eintrag, den der Flow bearbeitet.
    reconfigure_entry: Any = None

    def __init_subclass__(cls, domain=None, **kwargs):
        super().__init_subclass__(**kwargs)
        cls.domain = domain

    async def async_set_unique_id(self, unique_id=None, **kwargs):
        self.unique_id = unique_id
        for entry in self.hass.config_entries.async_entries(self.domain):
            if entry.unique_id == unique_id:
                return entry
        return None

    def _abort_if_unique_id_configured(self, updates=None, **kwargs):
        for entry in self.hass.config_entries.async_entries(self.domain):
            if entry.unique_id == self.unique_id:
                if updates:
                    entry.data = {**entry.data, **updates}
                raise AbortFlow("already_configured")


    def _async_current_entries(self, include_ignore=None):
        return list(self.hass.config_entries.async_entries(self.domain))

    def _get_reconfigure_entry(self):
        assert self.source == SOURCE_RECONFIGURE
        return self.reconfigure_entry

    def _abort_if_unique_id_mismatch(self, *, reason="unique_id_mismatch", **kwargs):
        if self.source == SOURCE_RECONFIGURE and (
            self.reconfigure_entry.unique_id != self.unique_id
        ):
            raise AbortFlow(reason)

    def async_update_reload_and_abort(self, entry, *, data_updates=None, **kwargs):
        if data_updates:
            entry.data = {**entry.data, **data_updates}
        entry.reloaded = True
        return ConfigFlowResult(type="abort", reason="reconfigure_successful")


class OptionsFlow(_FlowHelpers):
    config_entry: Any = None
