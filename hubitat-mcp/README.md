# Hubitat MCP — Ferguson's connection to the hub

A local [MCP](https://modelcontextprotocol.io) server that gives an AI
assistant ("Ferguson") structured, reliable control of a Hubitat Elevation hub
over the LAN. It replaces guesswork-over-text with real tools: Ferguson can see
every device and its live state, turn things on/off, dim, set color
temperature, run any device command, switch hub modes, arm/disarm Hubitat
Safety Monitor, and get a first read on what's healthy vs. flaky.

This is **v1: device control + monitoring**, built on Hubitat's official
[Maker API](https://docs2.hubitat.com/en/apps/maker-api) over your local
network. It is the foundation for two planned phases (see
[`docs/ROADMAP.md`](docs/ROADMAP.md)): app/driver/automation management, and a
preference-aware ("wife-approved") automation engine described in
[`docs/HOUSEHOLD.md`](docs/HOUSEHOLD.md).

## What Ferguson gets (the tools)

| Tool | Purpose |
| --- | --- |
| `list_devices` | Every authorized device (id, label, name, type) |
| `find_devices(query)` | Search by name/room/type, e.g. `"bathroom"` |
| `get_device(id)` | Full state: attributes, capabilities, commands |
| `get_device_events(id)` | Recent event history — "why did this turn on?" |
| `home_summary` | Grouped at-a-glance view; how many lights are on |
| `device_health` | Low batteries + blank/stale sensors (flaky-device hunt) |
| `list_modes` / `set_mode` | Read and switch hub modes (Day/Night/Away…) |
| `get_hsm_status` / `set_hsm` | Hubitat Safety Monitor status / arming |
| `turn_on` / `turn_off` | Switch a light/outlet |
| `set_level(id, level, transition_seconds?)` | Dim, optionally with a gentle fade |
| `set_color_temperature(id, kelvin)` | Warm/cool white |
| `send_command(id, command, value?)` | Escape hatch for any other capability |

## Setup

### 1. Enable the Maker API on your hub
In the Hubitat UI: **Apps → Add Built-In App → Maker API**. Under *Select
Devices*, authorize the devices Ferguson should control (only authorized
devices are visible). Keep *Allow Access via Local IP Address* enabled.

The app's page shows local URLs like
`http://192.168.1.50/apps/api/1234/devices?access_token=abcd...`. From that:
`HUBITAT_HOST=192.168.1.50`, `HUBITAT_MAKER_APP_ID=1234`,
`HUBITAT_ACCESS_TOKEN=abcd...`.

### 2. Configure
```bash
cp .env.example .env   # then edit .env
```

### 3. Install and run
```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -e .
hubitat-mcp        # serves over stdio
```

### 4. Point Ferguson at it
If Ferguson is a Claude-based agent (Claude Desktop, Claude Code, or the Agent
SDK), register it as an MCP server. Example MCP client config:

```json
{
  "mcpServers": {
    "hubitat": {
      "command": "hubitat-mcp",
      "env": {
        "HUBITAT_HOST": "192.168.1.50",
        "HUBITAT_MAKER_APP_ID": "1234",
        "HUBITAT_ACCESS_TOKEN": "your-token"
      }
    }
  }
}
```

If Ferguson is *not* MCP-capable, the same `HubitatClient`
(`src/hubitat_mcp/client.py`) is a clean async Python wrapper he can call
directly, or wrap behind whatever HTTP/function-tool layer he uses.

## Development

```bash
pip install -e '.[dev]'
PYTHONPATH=src pytest        # 9 tests, no hub required (mocked transport)
```

The Hubitat client is exercised with `httpx.MockTransport`, and the insight
helpers (`home_summary`, `device_health`, `find_devices`) are pure functions
with their own unit tests — so the logic Ferguson relies on is verified without
touching real hardware.

## Security notes

- The access token is sent only as a query parameter to your **local** hub and
  is scrubbed from error messages. Keep `.env` out of git (it's `.gitignore`d).
- Ferguson can only see/control devices you authorize in the Maker API app —
  that is your hard boundary for v1.
