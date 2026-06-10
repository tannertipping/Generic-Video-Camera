"""Async client for the Hubitat Maker API.

This is a thin, well-typed wrapper over the documented Maker API endpoints:
https://docs2.hubitat.com/en/apps/maker-api

Every request appends the access token as a query parameter. The token is kept
out of error messages and logs so it does not leak into Ferguson's transcript.
"""

from __future__ import annotations

from typing import Any, Optional
from urllib.parse import quote

import httpx

from .config import HubitatConfig


class HubitatError(RuntimeError):
    """Raised when a Maker API request fails or returns an error payload."""


# Maker API returns an object like {"error": true, "type": ...} on failure.
def _check_payload(payload: Any) -> Any:
    if isinstance(payload, dict) and payload.get("error"):
        raise HubitatError(
            f"Hubitat returned an error: {payload.get('type') or payload}"
        )
    return payload


class HubitatClient:
    """Async wrapper over a hub's Maker API.

    Pass an existing ``httpx.AsyncClient`` to reuse a connection pool (and to
    inject a mock transport in tests). Otherwise one is created lazily and
    closed by :meth:`aclose`.
    """

    def __init__(
        self,
        config: HubitatConfig,
        http: Optional[httpx.AsyncClient] = None,
    ) -> None:
        self._config = config
        self._http = http
        self._owns_http = http is None

    # -- lifecycle ---------------------------------------------------------

    def _client(self) -> httpx.AsyncClient:
        if self._http is None:
            self._http = httpx.AsyncClient(timeout=self._config.timeout)
        return self._http

    async def aclose(self) -> None:
        if self._http is not None and self._owns_http:
            await self._http.aclose()
            self._http = None

    async def __aenter__(self) -> "HubitatClient":
        return self

    async def __aexit__(self, *_exc: object) -> None:
        await self.aclose()

    # -- low-level request -------------------------------------------------

    async def _get(self, path: str) -> Any:
        """GET ``<base_url>/<path>`` with the access token attached.

        ``path`` segments must already be URL-encoded by the caller where they
        contain user/device-derived values.
        """
        url = f"{self._config.base_url}/{path}"
        try:
            resp = await self._client().get(
                url, params={"access_token": self._config.access_token}
            )
        except httpx.HTTPError as exc:
            # Scrub the token (never in the URL here, but be defensive about
            # anything httpx may echo back).
            msg = str(exc).replace(self._config.access_token, "***")
            raise HubitatError(f"Could not reach hub at {self._config.host}: {msg}")

        if resp.status_code == 401 or resp.status_code == 403:
            raise HubitatError(
                "Hubitat rejected the access token (HTTP "
                f"{resp.status_code}). Check HUBITAT_ACCESS_TOKEN and that this "
                "device is authorized in the Maker API app."
            )
        if resp.status_code >= 400:
            raise HubitatError(
                f"Hubitat request failed (HTTP {resp.status_code}) for /{path}"
            )

        try:
            payload = resp.json()
        except ValueError:
            raise HubitatError(
                f"Hubitat returned a non-JSON response for /{path}. The Maker "
                "API app id may be wrong."
            )
        return _check_payload(payload)

    # -- devices -----------------------------------------------------------

    async def list_devices(self) -> list[dict[str, Any]]:
        """Minimal list of authorized devices (id, label, name, type)."""
        return await self._get("devices")

    async def list_devices_full(self) -> list[dict[str, Any]]:
        """All authorized devices with attributes, capabilities, commands."""
        return await self._get("devices/all")

    async def get_device(self, device_id: str) -> dict[str, Any]:
        """Full details for a single device, including current attributes."""
        return await self._get(f"devices/{quote(str(device_id))}")

    async def get_device_events(self, device_id: str) -> list[dict[str, Any]]:
        """Recent event history for a device (most recent first)."""
        return await self._get(f"devices/{quote(str(device_id))}/events")

    async def get_device_commands(self, device_id: str) -> list[dict[str, Any]]:
        """Commands a device supports, with their argument signatures."""
        return await self._get(f"devices/{quote(str(device_id))}/commands")

    async def send_command(
        self,
        device_id: str,
        command: str,
        value: Optional[str] = None,
    ) -> dict[str, Any]:
        """Run ``command`` on a device, optionally with a single value.

        Examples: ``send_command(5, "on")``,
        ``send_command(5, "setLevel", "40")``,
        ``send_command(5, "setColorTemperature", "2700")``.
        """
        path = f"devices/{quote(str(device_id))}/{quote(str(command))}"
        if value is not None and value != "":
            path += f"/{quote(str(value))}"
        return await self._get(path)

    # -- hub modes ---------------------------------------------------------

    async def list_modes(self) -> list[dict[str, Any]]:
        """List hub modes (Day/Night/Away/etc.); ``active`` flags the current."""
        return await self._get("modes")

    async def set_mode(self, mode_id: str) -> Any:
        """Activate a mode by its id (from :meth:`list_modes`)."""
        return await self._get(f"modes/{quote(str(mode_id))}")

    # -- Hubitat Safety Monitor -------------------------------------------

    async def get_hsm(self) -> Any:
        """Current Hubitat Safety Monitor arming status."""
        return await self._get("hsm")

    async def set_hsm(self, command: str) -> Any:
        """Set HSM state, e.g. ``armAway``, ``armHome``, ``disarm``."""
        return await self._get(f"hsm/{quote(str(command))}")
