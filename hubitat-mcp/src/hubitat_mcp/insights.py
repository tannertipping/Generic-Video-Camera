"""Pure helpers that turn raw Maker API payloads into useful insight.

Kept free of any I/O so they are easy to unit test. The Maker API does not
expose a first-class "offline" flag, so health checks here are heuristics over
the data it *does* give us: battery levels and missing/blank attribute values.
"""

from __future__ import annotations

from typing import Any

# Capability-ish keywords used to bucket devices for a readable summary.
_SWITCH_HINTS = ("switch", "light", "bulb", "dimmer", "plug", "outlet")
_SENSOR_HINTS = ("sensor", "contact", "motion", "temperature", "humidity")
_LOCK_HINTS = ("lock",)


def _attr_map(device: dict[str, Any]) -> dict[str, Any]:
    """Normalize a device's attributes into a flat {name: value} dict.

    ``devices/all`` returns attributes either as a list of
    ``{"name": ..., "currentValue": ...}`` or as a flat object depending on
    endpoint; handle both.
    """
    attrs = device.get("attributes")
    if isinstance(attrs, dict):
        return dict(attrs)
    result: dict[str, Any] = {}
    if isinstance(attrs, list):
        for entry in attrs:
            if isinstance(entry, dict) and "name" in entry:
                result[entry["name"]] = entry.get("currentValue")
    return result


def _label(device: dict[str, Any]) -> str:
    return str(device.get("label") or device.get("name") or device.get("id"))


def _bucket(device: dict[str, Any]) -> str:
    haystack = " ".join(
        str(device.get(k, "")).lower() for k in ("type", "name", "label")
    )
    if any(h in haystack for h in _LOCK_HINTS):
        return "locks"
    if any(h in haystack for h in _SWITCH_HINTS):
        return "lights_switches"
    if any(h in haystack for h in _SENSOR_HINTS):
        return "sensors"
    return "other"


def home_summary(devices: list[dict[str, Any]]) -> dict[str, Any]:
    """Group devices and count what is on/active for an at-a-glance view."""
    buckets: dict[str, list[dict[str, Any]]] = {
        "lights_switches": [],
        "sensors": [],
        "locks": [],
        "other": [],
    }
    lights_on = 0
    for device in devices:
        bucket = _bucket(device)
        attrs = _attr_map(device)
        entry = {
            "id": device.get("id"),
            "label": _label(device),
            "switch": attrs.get("switch"),
            "level": attrs.get("level"),
        }
        if attrs.get("switch") == "on":
            lights_on += 1
        buckets[bucket].append(entry)

    return {
        "total_devices": len(devices),
        "lights_or_switches_on": lights_on,
        "counts": {name: len(items) for name, items in buckets.items()},
        "devices_by_group": buckets,
    }


def device_health(
    devices: list[dict[str, Any]],
    low_battery_threshold: int = 20,
) -> dict[str, Any]:
    """Flag likely-trouble devices: low batteries and blank sensor values.

    Returns a structured report Ferguson can summarize to the user. This is the
    foundation for richer monitoring (offline detection, chatty automations)
    once the management endpoints land in a later phase.
    """
    low_battery: list[dict[str, Any]] = []
    missing_values: list[dict[str, Any]] = []

    for device in devices:
        attrs = _attr_map(device)
        label = _label(device)

        battery = attrs.get("battery")
        if battery is not None and str(battery).strip() not in ("", "null"):
            try:
                level = int(float(battery))
                if level <= low_battery_threshold:
                    low_battery.append(
                        {"id": device.get("id"), "label": label, "battery": level}
                    )
            except (TypeError, ValueError):
                pass

        # A blank/None value on a key reporting attribute often means the
        # device has not checked in (dead battery, lost mesh route, etc.).
        for key in ("temperature", "contact", "motion", "humidity", "switch"):
            if key in attrs:
                value = attrs.get(key)
                if value is None or str(value).strip() in ("", "null"):
                    missing_values.append(
                        {"id": device.get("id"), "label": label, "attribute": key}
                    )

    return {
        "low_battery": sorted(low_battery, key=lambda d: d["battery"]),
        "stale_or_blank": missing_values,
        "ok": not low_battery and not missing_values,
        "low_battery_threshold": low_battery_threshold,
    }


def find_devices(
    devices: list[dict[str, Any]],
    query: str,
) -> list[dict[str, Any]]:
    """Case-insensitive search over device label/name/type/room."""
    needle = query.lower().strip()
    hits = []
    for device in devices:
        haystack = " ".join(
            str(device.get(k, "")).lower()
            for k in ("label", "name", "type", "room")
        )
        if needle in haystack:
            hits.append(
                {
                    "id": device.get("id"),
                    "label": _label(device),
                    "type": device.get("type"),
                    "room": device.get("room"),
                }
            )
    return hits
