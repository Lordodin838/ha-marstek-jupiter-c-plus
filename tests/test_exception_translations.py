"""Pruefung: jede Fehlermeldung im Code hat einen Text in jeder Sprache.

Quality Scale "exception-translations": Meldungen werden ueber
translation_key ausgeliefert. Fehlt der Schluessel in den Uebersetzungen,
zeigt Home Assistant nur den nackten Schluessel an.
"""
from __future__ import annotations

import json
import pathlib
import re
import string

BASE = pathlib.Path(__file__).parent.parent / "custom_components" / "marstek_jupiter"
FILES = ["strings.json", "translations/en.json", "translations/de.json"]


def _used_keys() -> dict[str, set[str]]:
    """translation_key -> verwendete Platzhalter, aus dem Quelltext."""
    used: dict[str, set[str]] = {}
    for path in BASE.glob("*.py"):
        source = path.read_text(encoding="utf-8")
        pattern = r'translation_domain=DOMAIN,\s*translation_key="([a-z_]+)"'
        for match in re.finditer(pattern, source):
            # Aufruf bis zur schliessenden Klammer auf eigener Zeile
            call = re.match(r"(.*?)\n\s*\)", source[match.end():], re.S)
            placeholders = set(re.findall(r'"([a-z_]+)":', call.group(1)))
            used.setdefault(match.group(1), set()).update(placeholders)
    return used


def test_every_used_key_is_translated():
    used = _used_keys()
    assert {"no_loaded_entry", "unknown_entry", "multiple_entries", "read_failed",
            "no_registers", "unreachable", "update_failed"} <= set(used)
    for name in FILES:
        exceptions = json.loads((BASE / name).read_text(encoding="utf-8"))["exceptions"]
        for key, placeholders in used.items():
            assert key in exceptions, f"{name}: {key} fehlt"
            message = exceptions[key]["message"]
            fields = {f for _, f, _, _ in string.Formatter().parse(message) if f}
            assert fields == placeholders, f"{name}: {key} {fields} != {placeholders}"


def test_no_unused_exception_texts():
    used = set(_used_keys())
    for name in FILES:
        exceptions = json.loads((BASE / name).read_text(encoding="utf-8"))["exceptions"]
        assert set(exceptions) == used, name


def test_icons_cover_translated_entities_and_services():
    """Quality Scale "icon-translations": Symbole stehen in icons.json."""
    icons = json.loads((BASE / "icons.json").read_text(encoding="utf-8"))
    strings = json.loads((BASE / "strings.json").read_text(encoding="utf-8"))
    for platform, entities in icons["entity"].items():
        for key, icon in entities.items():
            assert key in strings["entity"][platform]
            assert icon["default"].startswith("mdi:")
    assert set(icons["services"]) == set(strings["services"])
    for path in BASE.glob("*.py"):
        assert "_attr_icon" not in path.read_text(encoding="utf-8"), path.name
