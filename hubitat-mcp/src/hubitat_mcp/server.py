"""Hubitat MCP server.

Exposes Ferguson a set of tools to control and monitor a Hubitat hub over the
LAN via the Maker API. Run with ``python -m hubitat_mcp`` once the
``HUBITAT_*`` environment variables are set (see ``.env.example``).

Design notes
------------
* Tools return plain Python dicts/lists so the MCP layer serializes clean JSON.
* The Hubitat client is created lazily and cached, so importing this module
  (e.g. for tests) does not require a configured hub.
* Control tools are intentionally explicit. There is no "do everything" tool;
  Ferguson composes ``find_devices`` -> ``get_device`` -> ``send_command`` so
  its actions stay legible to the user.
"""

from __future__ import annotations

from typing import Any, Optional

from mcp.server.fastmcp import FastMCP

from .client import HubitatClient
from .config import HubitatConfig
from . import insights

mcp = FastMCP("hubitat")

_client: Optional[HubitatClient] = None


def get_client() -> HubitatClient:
    """Lazily build and cache the Hubitat client from the environment."""
    global _client
    if _client is None:
        _client = HubitatClient(HubitatConfig.from_env())
    return _client


# ---------------------------------------------------------------------------
# Monitoring / read-only tools
# ---------------------------------------------------------------------------


@mcp.tool()
async def list_devices() -> list[dict[str, Any]]:
    """List every device Ferguson is authorized to see (id, label, name, type).

    Start here to discover what is on the hub. Use ``find_devices`` to narrow
    by name/room and ``get_device`` for full state.
    """
    return await get_client().list_devices()


@mcp.tool()
async def find_devices(query: str) -> list[dict[str, Any]]:
    """Search devices by label, name, type, or room (case-insensitive).

    Example: ``find_devices("bathroom")`` to locate the bathroom lights before
    acting on them.
    """
    devices = await get_client().list_devices_full()
    return insights.find_devices(devices, query)


@mcp.tool()
async def get_device(device_id: str) -> dict[str, Any]:
    """Get full details and current attribute values for one device.

    Use the ``id`` from ``list_devices``/``find_devices``. Returns capabilities,
    supported commands, and current attribute values (switch, level, etc.).
    """
    return await get_client().get_device(device_id)


@mcp.tool()
async def get_device_events(device_id: str) -> list[dict[str, Any]]:
    """Recent event history for a device (most recent first).

    Useful for answering "did the motion sensor fire?" or "why did this light
    turn on?" and for spotting devices that are reporting erratically.
    """
    return await get_client().get_device_events(device_id)


@mcp.tool()
async def home_summary() -> dict[str, Any]:
    """A grouped, at-a-glance picture of the home.

    Buckets devices into lights/switches, sensors, locks, and other, and counts
    how many lights/switches are currently on. Good for "what's on right now?".
    """
    devices = await get_client().list_devices_full()
    return insights.home_summary(devices)


@mcp.tool()
async def device_health(low_battery_threshold: int = 20) -> dict[str, Any]:
    """Flag likely-trouble devices: low batteries and blank/stale sensor values.

    A first pass at "what's working and what isn't". Surface this proactively
    when the user asks why an automation feels flaky -- a dead battery sensor is
    a common culprit behind janky motion lights.
    """
    devices = await get_client().list_devices_full()
    return insights.device_health(devices, low_battery_threshold)


@mcp.tool()
async def list_modes() -> list[dict[str, Any]]:
    """List hub modes (e.g. Day/Evening/Night/Away); the active one is flagged."""
    return await get_client().list_modes()


@mcp.tool()
async def get_hsm_status() -> Any:
    """Get the current Hubitat Safety Monitor (security) arming status."""
    return await get_client().get_hsm()


# ---------------------------------------------------------------------------
# Control tools (state-changing)
# ---------------------------------------------------------------------------


@mcp.tool()
async def turn_on(device_id: str) -> dict[str, Any]:
    """Turn a switch/light on."""
    return await get_client().send_command(device_id, "on")


@mcp.tool()
async def turn_off(device_id: str) -> dict[str, Any]:
    """Turn a switch/light off."""
    return await get_client().send_command(device_id, "off")


@mcp.tool()
async def set_level(device_id: str, level: int, transition_seconds: Optional[int] = None) -> dict[str, Any]:
    """Set a dimmer's brightness to ``level`` (0-100).

    Pass ``transition_seconds`` to fade gradually. Per the household
    preferences, prefer a gentle fade (e.g. 2-3s) over instant jumps, and avoid
    rapid repeated level changes -- they read as "jarring".
    """
    level = max(0, min(100, int(level)))
    value = str(level)
    if transition_seconds is not None:
        value = f"{level},{int(transition_seconds)}"
    return await get_client().send_command(device_id, "setLevel", value)


@mcp.tool()
async def set_color_temperature(device_id: str, kelvin: int) -> dict[str, Any]:
    """Set a bulb's white color temperature in Kelvin (e.g. 2700 warm, 5000 cool)."""
    return await get_client().send_command(device_id, "setColorTemperature", str(int(kelvin)))


@mcp.tool()
async def send_command(device_id: str, command: str, value: Optional[str] = None) -> dict[str, Any]:
    """Run any command a device supports, with an optional single value.

    Escape hatch for capabilities without a dedicated tool (locks, fans, shades,
    etc.). Check ``get_device`` first to see the exact command names and args.
    """
    return await get_client().send_command(device_id, command, value)


@mcp.tool()
async def set_mode(mode_id: str) -> Any:
    """Activate a hub mode by id (get ids from ``list_modes``)."""
    return await get_client().set_mode(mode_id)


@mcp.tool()
async def set_hsm(command: str) -> Any:
    """Set Hubitat Safety Monitor state: ``armAway``, ``armHome``, ``armNight``, or ``disarm``."""
    return await get_client().set_hsm(command)


def main() -> None:
    """Entry point: run the MCP server over stdio."""
    mcp.run()


if __name__ == "__main__":
    main()
