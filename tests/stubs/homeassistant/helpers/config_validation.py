string = str
boolean = bool


def config_entry_only_config_schema(domain):
    def _schema(config):
        return config
    return _schema
