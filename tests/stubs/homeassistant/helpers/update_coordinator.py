from homeassistant.exceptions import ConfigEntryNotReady, HomeAssistantError


class UpdateFailed(HomeAssistantError):
    pass


class UpdateFailedUnreachable(UpdateFailed):
    pass


class DataUpdateCoordinator:
    def __init__(self, hass, logger, config_entry=None, name=None,
                 update_interval=None, always_update=True):
        self.hass = hass
        self.logger = logger
        self.config_entry = config_entry
        self.name = name
        self.update_interval = update_interval
        self.always_update = always_update
        self.data = None
        self.last_update_success = True
        self._listeners = []

    def __class_getitem__(cls, item):
        return cls

    async def async_config_entry_first_refresh(self):
        # Wie Home Assistant: ein Fehler beim ersten Abruf wird zu
        # ConfigEntryNotReady, der Eintrag wird spaeter erneut versucht.
        try:
            self.data = await self._async_update_data()
        except Exception as err:
            self.last_update_success = False
            raise ConfigEntryNotReady(str(err)) from err
        self.last_update_success = True

    async def async_refresh(self):
        try:
            self.data = await self._async_update_data()
            self.last_update_success = True
        except Exception:
            self.last_update_success = False
        for listener in list(self._listeners):
            listener()

    def async_add_listener(self, update_callback, context=None):
        self._listeners.append(update_callback)

        def remove():
            self._listeners.remove(update_callback)

        return remove


class CoordinatorEntity:
    def __init__(self, coordinator):
        self.coordinator = coordinator

    def __class_getitem__(cls, item):
        return cls
