"""Minimaler Ersatz fuer homeassistant.components.persistent_notification."""

from __future__ import annotations

from typing import Any


def async_create(
    hass: Any,
    message: str,
    title: str | None = None,
    notification_id: str | None = None,
) -> None:
    hass.notifications.append(
        {"message": message, "title": title, "notification_id": notification_id}
    )
