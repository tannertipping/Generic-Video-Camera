# Roadmap

The end goal: Ferguson is a genuine smart-home collaborator who can control
devices, manage automations/apps/drivers, monitor the system, and explain
what's working — all while respecting the household rules in
[`HOUSEHOLD.md`](HOUSEHOLD.md).

## Phase 1 — Device control + monitoring  ✅ (this release)

Built on the official Maker API over the LAN. See the README for the tool list.
Covers: discover/inspect devices and live state, event history, on/off, dim
(with fades), color temperature, arbitrary device commands, hub modes, HSM, and
a first-pass `device_health` (low battery, blank/stale sensors).

Why this first: it's the reliable, officially-supported core. Everything else
builds on being able to see and drive devices trustworthily.

## Phase 2 — Apps, drivers & automation management

Let Ferguson inspect and edit installed apps, Rule Machine rules, and drivers —
so he can actually *fix* the janky automations, not just toggle lights.

The Maker API does **not** expose these, so this phase uses Hubitat's local
admin endpoints (the hub's web UI, driven with an authenticated session). That
surface is unofficial and version-sensitive, so it needs care:

- A separate, clearly-labeled client module (don't mix with the stable Maker
  API client).
- Read-only inspection first (list apps/rules/drivers, dump a rule's logic).
- Writes behind explicit confirmation, with a captured "before" for undo.
- Graceful version-detection so a hub update can't make Ferguson act blindly.

## Phase 3 — Preference-aware automation engine

Encode [`HOUSEHOLD.md`](HOUSEHOLD.md) as machine-checkable guardrails Ferguson
reasons over before proposing or changing automations:

- Night-movement → dim/warm only; never full brightness.
- Bathroom → occupancy-aware (humidity + generous timeout), shower-safe.
- All level changes faded; no oscillation.
- Manual-override-wins windows; quiet-by-default notifications.

The engine's job is to turn "make a motion light" into "make a motion light
*that follows the rules*", and to flag existing automations that violate them.

## Cross-cutting, as we grow

- **Insight/health:** offline-device and "chatty automation" detection
  (requires event-rate analysis and, ideally, Phase 2 visibility into rules).
- **Auth hardening:** move toward least-privilege tokens / per-room scopes.
- **Optional cloud fallback:** local-first today; add Hubitat cloud endpoints
  if remote access is ever wanted (see the original setup discussion).
