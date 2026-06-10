"""Configuration for the Hubitat MCP server.

All settings come from environment variables so secrets (the Maker API access
token) never need to live in the repo. See ``.env.example`` for the full list.
"""

from __future__ import annotations

import os
from dataclasses import dataclass


class ConfigError(RuntimeError):
    """Raised when required configuration is missing or invalid."""


@dataclass(frozen=True)
class HubitatConfig:
    """Connection details for a Hubitat hub's Maker API.

    The Maker API is a built-in Hubitat app. Enable it in the hub UI
    (Apps -> Add Built-In App -> Maker API), authorize the devices you want
    Ferguson to control, then copy the access token and app id from the app's
    page. ``host`` is your hub's LAN address, e.g. ``192.168.1.50``.
    """

    host: str
    app_id: str
    access_token: str
    scheme: str = "http"
    timeout: float = 10.0

    @property
    def base_url(self) -> str:
        """Base URL for Maker API device/mode/hsm endpoints."""
        return f"{self.scheme}://{self.host}/apps/api/{self.app_id}"

    @classmethod
    def from_env(cls, env: dict[str, str] | None = None) -> "HubitatConfig":
        env = env if env is not None else dict(os.environ)
        host = (env.get("HUBITAT_HOST") or "").strip()
        app_id = (env.get("HUBITAT_MAKER_APP_ID") or "").strip()
        token = (env.get("HUBITAT_ACCESS_TOKEN") or "").strip()

        missing = [
            name
            for name, value in (
                ("HUBITAT_HOST", host),
                ("HUBITAT_MAKER_APP_ID", app_id),
                ("HUBITAT_ACCESS_TOKEN", token),
            )
            if not value
        ]
        if missing:
            raise ConfigError(
                "Missing required environment variable(s): "
                + ", ".join(missing)
                + ". See hubitat-mcp/.env.example for setup instructions."
            )

        # Allow HUBITAT_HOST to include a scheme/port; normalize it.
        scheme = "http"
        if "://" in host:
            scheme, host = host.split("://", 1)
        host = host.rstrip("/")

        timeout = float(env.get("HUBITAT_TIMEOUT", "10") or "10")

        return cls(
            host=host,
            app_id=app_id,
            access_token=token,
            scheme=scheme,
            timeout=timeout,
        )
