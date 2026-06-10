"""Tests for the Hubitat client using a mocked HTTP transport.

No real hub is required: ``httpx.MockTransport`` answers requests in-process and
lets us assert that the client builds the right URLs and attaches the token.
"""

from __future__ import annotations

import httpx
import pytest

from hubitat_mcp.client import HubitatClient, HubitatError
from hubitat_mcp.config import HubitatConfig

CONFIG = HubitatConfig(host="hub.local", app_id="42", access_token="secret-token")


def make_client(handler) -> HubitatClient:
    transport = httpx.MockTransport(handler)
    http = httpx.AsyncClient(transport=transport)
    return HubitatClient(CONFIG, http=http)


async def test_list_devices_builds_url_and_sends_token():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        return httpx.Response(200, json=[{"id": "1", "label": "Lamp"}])

    client = make_client(handler)
    devices = await client.list_devices()

    assert devices == [{"id": "1", "label": "Lamp"}]
    assert "http://hub.local/apps/api/42/devices" in seen["url"]
    assert "access_token=secret-token" in seen["url"]
    await client.aclose()


async def test_send_command_with_value():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        return httpx.Response(200, json={"id": "5"})

    client = make_client(handler)
    await client.send_command("5", "setLevel", "40")

    assert seen["path"] == "/apps/api/42/devices/5/setLevel/40"
    await client.aclose()


async def test_error_payload_raises():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"error": True, "type": "nope"})

    client = make_client(handler)
    with pytest.raises(HubitatError):
        await client.list_devices()
    await client.aclose()


async def test_unauthorized_raises_helpful_error():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(403, text="forbidden")

    client = make_client(handler)
    with pytest.raises(HubitatError) as exc:
        await client.list_devices()
    assert "token" in str(exc.value).lower()
    await client.aclose()


async def test_token_scrubbed_from_connection_errors():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("boom secret-token leaked", request=request)

    client = make_client(handler)
    with pytest.raises(HubitatError) as exc:
        await client.list_devices()
    assert "secret-token" not in str(exc.value)
    await client.aclose()
