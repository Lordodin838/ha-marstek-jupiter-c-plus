#!/usr/bin/env python3
"""Erzeugt strings.json und die Uebersetzungen aus einer Quelle.

Damit koennen die Schluessel zwischen den Sprachen nicht auseinanderlaufen.
Das Skript gehoert nicht zur Integration, es ist ein Werkzeug fuer das
Repository.
"""

import json
import os

BASE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    "custom_components", "marstek_jupiter")

# key: (deutsch, englisch)
SENSOR_NAMES = {
    **{f"pv{n}_voltage": (f"PV{n} Spannung", f"PV{n} voltage") for n in range(1, 5)},
    **{f"pv{n}_current": (f"PV{n} Strom", f"PV{n} current") for n in range(1, 5)},
    **{f"pv{n}_power": (f"PV{n} Leistung", f"PV{n} power") for n in range(1, 5)},
    "pv_total_power": ("PV Gesamtleistung", "PV total power"),
    "grid_power": ("Netzleistung", "Grid power"),
    "battery_power": ("Batterieleistung (berechnet)", "Battery power (calculated)"),
    "battery_charge_power": ("Batterie Ladeleistung", "Battery charge power"),
    "battery_discharge_power": ("Batterie Entladeleistung", "Battery discharge power"),
    "pv_energy": ("PV Energie", "PV energy"),
    "battery_charge_energy": ("Batterie geladen", "Battery charged"),
    "battery_discharge_energy": ("Batterie entladen", "Battery discharged"),
    "battery_voltage": ("Batteriespannung", "Battery voltage"),
    "battery_soc": ("Ladezustand", "State of charge"),
    "daily_generation": ("Tagesertrag", "Daily generation"),
    "monthly_generation": ("Monatsertrag", "Monthly generation"),
    "daily_grid": ("Tageseinspeisung", "Daily grid feed-in"),
    "monthly_grid": ("Monatseinspeisung", "Monthly grid feed-in"),
    "cell_voltage_max": ("Zellspannung max", "Cell voltage max"),
    "cell_voltage_min": ("Zellspannung min", "Cell voltage min"),
    "cell_voltage_delta": ("Zellspannungs-Differenz", "Cell voltage delta"),
    "temperature": ("Temperatur", "Temperature"),
    "error_code": ("Fehlercode", "Error code"),
    "error_text": ("Fehlercode Klartext", "Error description"),
    "device_id": ("Geräte-ID", "Device ID"),
    "ems_version": ("EMS-Version", "EMS version"),
    "inv_version": ("INV-Version", "Inverter version"),
    "mppt_version": ("MPPT-Version", "MPPT version"),
    "bms_version": ("BMS-Version", "BMS version"),
    "screen_version": ("Display-Version", "Display version"),
    "device_type": ("Gerätetyp (Code)", "Device type (code)"),
    "device_type_text": ("Gerätetyp", "Device type"),
    "mac_address": ("MAC-Adresse", "MAC address"),
    "comm_firmware": ("Kommunikationsmodul-Firmware", "Communication module firmware"),
}

BINARY_NAMES = {
    **{f"pv{n}_status": (f"PV{n} Status", f"PV{n} status") for n in range(1, 5)},
    "inverter_status": ("Wechselrichter Status", "Inverter status"),
}

CONFIG = {
    "de": {
        "step": {
            "user": {
                "title": "Marstek Jupiter C+",
                "description": (
                    "IP-Adresse des RS485-WLAN-Umsetzers (Elfin EW11/EE11). "
                    "Der Umsetzer muss stehen auf 115200 Bd, 8/None/1, "
                    "Protokoll Modbus, Half Duplex, TCP-Server, Port 502."
                ),
                "data": {
                    "host": "IP-Adresse",
                    "port": "Port",
                    "unit_id": "Modbus-Adresse des Geräts",
                },
            },
            "reconfigure": {
                "title": "Verbindung ändern",
                "description": (
                    "Neue Adresse des Umsetzers, etwa nach einem Router-Wechsel. "
                    "Die Verbindung wird vor dem Speichern geprüft; Entitäten, "
                    "Verlauf und Einstellungen bleiben erhalten."
                ),
                "data": {
                    "host": "IP-Adresse",
                    "port": "Port",
                    "unit_id": "Modbus-Adresse des Geräts",
                },
            },
        },
        "error": {
            "cannot_connect": (
                "Keine Antwort. IP-Adresse, Port und die Einstellungen des "
                "Umsetzers prüfen - und ob noch ein anderes Programm auf dem "
                "Umsetzer hängt; er verträgt nur eine Verbindung."
            )
        },
        "abort": {
            "already_configured": "Dieses Gerät ist bereits eingerichtet.",
            "reconfigure_successful": "Die Verbindung wurde geändert.",
            "wrong_device": (
                "Unter dieser Adresse antwortet ein anderer Jupiter. Für ein "
                "zweites Gerät bitte die Integration ein weiteres Mal "
                "hinzufügen."
            ),
        },
    },
    "en": {
        "step": {
            "user": {
                "title": "Marstek Jupiter C+",
                "description": (
                    "IP address of the RS485-to-WiFi bridge (Elfin EW11/EE11). "
                    "The bridge must be set to 115200 baud, 8/None/1, Modbus "
                    "protocol, half duplex, TCP server, port 502."
                ),
                "data": {
                    "host": "IP address",
                    "port": "Port",
                    "unit_id": "Modbus unit ID",
                },
            },
            "reconfigure": {
                "title": "Change connection",
                "description": (
                    "New address of the bridge, for example after changing the "
                    "router. The connection is checked before saving; entities, "
                    "history and options are kept."
                ),
                "data": {
                    "host": "IP address",
                    "port": "Port",
                    "unit_id": "Modbus unit ID",
                },
            },
        },
        "error": {
            "cannot_connect": (
                "No response. Check the IP address, port and bridge settings - "
                "and whether another program is still connected; the bridge "
                "accepts only one connection."
            )
        },
        "abort": {
            "already_configured": "This device is already configured.",
            "reconfigure_successful": "The connection was changed.",
            "wrong_device": (
                "A different Jupiter answers at this address. To add a second "
                "device, add the integration once more."
            ),
        },
    },
}

OPTIONS = {
    "de": {
        "step": {
            "init": {
                "title": "Abfragetakt",
                "description": (
                    "Der Umsetzer bearbeitet immer nur eine Anfrage. Lieber "
                    "wenige Sensoren langsam als viele schnell."
                ),
                "data": {
                    "fast_interval": "Schneller Takt (Leistungen, Ladezustand)",
                    "slow_interval": "Langsamer Takt (Zähler, Versionen)",
                    "status_interval": "Statusflags",
                    "timeout": "Zeitüberschreitung in Sekunden",
                    "message_wait": "Pause zwischen zwei Anfragen in Sekunden",
                },
                "data_description": {
                    "timeout": (
                        "Unter 5 Sekunden wird es kritisch: gibt Home Assistant "
                        "zu früh auf, trifft die Antwort trotzdem ein und wird "
                        "der nächsten Anfrage zugeordnet."
                    ),
                },
            }
        }
    },
    "en": {
        "step": {
            "init": {
                "title": "Polling intervals",
                "description": (
                    "The bridge handles one request at a time. Few sensors "
                    "polled slowly beats many polled fast."
                ),
                "data": {
                    "fast_interval": "Fast interval (power, state of charge)",
                    "slow_interval": "Slow interval (counters, versions)",
                    "status_interval": "Status flags",
                    "timeout": "Timeout in seconds",
                    "message_wait": "Pause between requests in seconds",
                },
                "data_description": {
                    "timeout": (
                        "Below 5 seconds this gets risky: if Home Assistant "
                        "gives up too early, the answer still arrives and gets "
                        "attributed to the next request."
                    ),
                },
            }
        }
    },
}

SERVICES = {
    "de": {
        "register_dump": {
            "name": "Registerabzug",
            "description": (
                "Legt einen vollständigen Abzug des lesbaren Registerraums an. "
                "Vor und nach einem Firmware-Update laufen lassen und "
                "vergleichen - Marstek veröffentlicht keine Changelogs."
            ),
            "fields": {
                "label": {
                    "name": "Bezeichnung",
                    "description": "Namensteil der Ausgabedatei, z. B. vor-update.",
                },
                "sweep": {
                    "name": "Grobsuche",
                    "description": (
                        "Tastet zusätzlich den gesamten Adressraum ab. Dauert "
                        "deutlich länger und findet Blöcke, keine einzelnen "
                        "Register zwischen toten Nachbarn."
                    ),
                },
            },
        },
        "full_scan": {
            "name": "Modbus-Registerscan",
            "description": (
                "Durchsucht den Modbus-Adressraum des Jupiter und zeigt, auf "
                "welchen Holding-Registern das Gerät antwortet. Fragt jede "
                "Adresse einzeln ab und findet so auch einzelne Register "
                "zwischen unbenutzten Adressen - nützlich nach einem "
                "Firmware-Update. Der ganze Adressraum dauert rund neun Stunden "
                "und läuft im Hintergrund; der Stand erscheint alle fünf Minuten "
                "als Benachrichtigung. Derselbe Aufruf mit derselben Bezeichnung "
                "setzt einen angehaltenen Scan fort. Für 0x0026-0x0029 muss der "
                "Modbus-Timeout des Gateways fest auf mindestens 4500 ms stehen."
            ),
            "fields": {
                "label": {
                    "name": "Bezeichnung",
                    "description": "Namensteil der Ausgabedatei; gleiche Bezeichnung setzt fort.",
                },
                "start": {"name": "Startadresse", "description": "Erste Adresse, Standard 0."},
                "end": {"name": "Endadresse", "description": "Letzte Adresse, Standard 65535."},
                "restart": {
                    "name": "Neu beginnen",
                    "description": "Eine vorhandene Datei dieser Bezeichnung beiseitelegen und von vorn anfangen.",
                },
                "delay": {
                    "name": "Pause",
                    "description": "Sekunden zwischen zwei Adressen. Lässt der laufenden Abfrage Luft.",
                },
            },
        },
        "full_scan_stop": {
            "name": "Modbus-Registerscan anhalten",
            "description": (
                "Hält einen laufenden Modbus-Registerscan an. Der Stand bleibt "
                "gespeichert; derselbe Scan mit derselben Bezeichnung setzt dort fort."
            ),
        },
        "read_register": {
            "name": "Register lesen",
            "description": (
                "Liest bis zu 8 Holding-Register. Läuft über dieselbe "
                "Verbindung wie die laufende Abfrage, kann sich also nicht mit "
                "ihr überschneiden."
            ),
            "fields": {
                "address": {"name": "Adresse", "description": "Dezimal oder 0x-Notation."},
                "count": {"name": "Anzahl", "description": "1 bis 8. Mehr lehnt das Gerät ab."},
                "data_type": {"name": "Datentyp", "description": "Wie die Rohwerte gedeutet werden."},
            },
        },
    },
    "en": {
        "register_dump": {
            "name": "Register dump",
            "description": (
                "Creates a full snapshot of the readable register space. Run it "
                "before and after a firmware update and compare - Marstek does "
                "not publish changelogs."
            ),
            "fields": {
                "label": {"name": "Label", "description": "Part of the output file name."},
                "sweep": {
                    "name": "Coarse sweep",
                    "description": (
                        "Also probes the whole address space. Takes much longer "
                        "and finds blocks, not single registers between dead "
                        "neighbours."
                    ),
                },
            },
        },
        "full_scan": {
            "name": "Modbus register scan",
            "description": (
                "Scans the Modbus address space of the Jupiter and shows which "
                "holding registers the device answers. Asks every address on its "
                "own, so it also finds single registers between unused "
                "addresses - useful after a firmware update. The whole address "
                "space takes about nine hours and runs in the background; "
                "progress is posted as a notification every five minutes. The "
                "same call with the same label resumes a stopped scan. For "
                "0x0026-0x0029 the gateway's Modbus timeout must be fixed at "
                "4500 ms or more."
            ),
            "fields": {
                "label": {
                    "name": "Label",
                    "description": "Part of the output file name; the same label resumes.",
                },
                "start": {"name": "Start address", "description": "First address, default 0."},
                "end": {"name": "End address", "description": "Last address, default 65535."},
                "restart": {
                    "name": "Start over",
                    "description": "Set an existing file with this label aside and begin from scratch.",
                },
                "delay": {
                    "name": "Pause",
                    "description": "Seconds between two addresses. Leaves room for the running poll.",
                },
            },
        },
        "full_scan_stop": {
            "name": "Stop Modbus register scan",
            "description": (
                "Stops a running Modbus register scan. Progress is kept; the scan with "
                "the same label resumes from there."
            ),
        },
        "read_register": {
            "name": "Read register",
            "description": (
                "Reads up to 8 holding registers over the same connection as "
                "the running poll, so the two cannot collide."
            ),
            "fields": {
                "address": {"name": "Address", "description": "Decimal or 0x notation."},
                "count": {"name": "Count", "description": "1 to 8. The device rejects more."},
                "data_type": {"name": "Data type", "description": "How to interpret the raw words."},
            },
        },
    },
}


# Alle Dienste haben das Feld entry_id (services.yaml). Bis 2.0.0b7 fehlte
# es in den Uebersetzungen, in der Oberflaeche stand es dann englisch.
ENTRY_ID_FIELD = {
    "de": {
        "name": "Eintrag",
        "description": (
            "Nur nötig, wenn mehrere Jupiter C+ eingerichtet sind. Leer lassen, "
            "dann wird die einzige Instanz verwendet."
        ),
    },
    "en": {
        "name": "Entry ID",
        "description": (
            "Only needed when multiple Jupiter C+ instances are configured. "
            "Leave empty to use the single instance automatically."
        ),
    },
}
for _lang, _services in SERVICES.items():
    for _service in _services.values():
        _service.setdefault("fields", {})["entry_id"] = ENTRY_ID_FIELD[_lang]


ISSUES = {
    "de": {
        "device_error": {
            "title": "Marstek Jupiter C+ meldet Fehler {code_hex}",
            "description": (
                "Das Gerät meldet den Fehlercode **{code_hex}** "
                "(Registerwert {code}): {text}.\n\n"
                "Die Meldung verschwindet von selbst, sobald das Gerät "
                "wieder 0 meldet. Fehlertabelle: Benutzerhandbuch, "
                "Abschnitt 5.1."
            ),
        }
    },
    "en": {
        "device_error": {
            "title": "Marstek Jupiter C+ reports error {code_hex}",
            "description": (
                "The device reports error code **{code_hex}** "
                "(register value {code}): {text}.\n\n"
                "This notice disappears by itself as soon as the device "
                "reports 0 again. Error table: user manual, section 5.1."
            ),
        }
    },
}


EXCEPTIONS = {
    "de": {
        "no_loaded_entry": {"message": "Keine geladene Jupiter-Integration gefunden."},
        "unknown_entry": {
            "message": "Keine Jupiter-Instanz mit entry_id '{entry_id}' gefunden."
        },
        "multiple_entries": {
            "message": (
                "Mehrere Jupiter-Instanzen vorhanden ({titles}). Bitte "
                "'entry_id' im Aufruf angeben."
            )
        },
        "read_failed": {
            "message": "Register 0x{address} nicht gelesen: {error}"
        },
        "no_registers": {
            "message": "Das Gerät hat geantwortet, aber keinen gültigen Wert geliefert."
        },
        "unreachable": {
            "message": "{host} ist nicht erreichbar: {error}"
        },
        "update_failed": {
            "message": "Noch kein Wert gelesen: {error}"
        },
        "full_scan_running": {
            "message": "Der Modbus-Registerscan '{label}' läuft bereits. Erst anhalten."
        },
        "full_scan_range": {
            "message": "Startadresse 0x{start} liegt hinter der Endadresse 0x{end}."
        },
    },
    "en": {
        "no_loaded_entry": {"message": "No loaded Jupiter integration found."},
        "unknown_entry": {
            "message": "No Jupiter instance with entry_id '{entry_id}' found."
        },
        "multiple_entries": {
            "message": (
                "More than one Jupiter instance is set up ({titles}). Please "
                "add 'entry_id' to the call."
            )
        },
        "read_failed": {
            "message": "Register 0x{address} not read: {error}"
        },
        "no_registers": {
            "message": "The device answered but returned no valid value."
        },
        "unreachable": {
            "message": "{host} is not reachable: {error}"
        },
        "update_failed": {
            "message": "No value read yet: {error}"
        },
        "full_scan_running": {
            "message": "The Modbus register scan '{label}' is already running. Stop it first."
        },
        "full_scan_range": {
            "message": "Start address 0x{start} lies after end address 0x{end}."
        },
    },
}


def build(lang: str) -> dict:
    index = 0 if lang == "de" else 1
    return {
        "config": CONFIG[lang],
        "options": OPTIONS[lang],
        "services": SERVICES[lang],
        "issues": ISSUES[lang],
        "exceptions": EXCEPTIONS[lang],
        "entity": {
            "sensor": {
                key: {"name": names[index]} for key, names in SENSOR_NAMES.items()
            },
            "binary_sensor": {
                key: {"name": names[index]} for key, names in BINARY_NAMES.items()
            },
        },
    }


def main() -> None:
    os.makedirs(os.path.join(BASE, "translations"), exist_ok=True)
    english = build("en")
    german = build("de")
    targets = {
        os.path.join(BASE, "strings.json"): english,
        os.path.join(BASE, "translations", "en.json"): english,
        os.path.join(BASE, "translations", "de.json"): german,
    }
    for path, payload in targets.items():
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
        print("geschrieben:", path)


if __name__ == "__main__":
    main()
