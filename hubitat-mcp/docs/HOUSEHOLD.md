# Household preferences — the "wife-approved" rulebook

This is the human context Ferguson should load before touching automations. The
goal isn't more automation; it's automation that nobody notices because it just
feels right. The single biggest failure mode so far has been **lights doing
something startling or inconvenient at the wrong moment**. When in doubt, do
less, do it gently, and fail toward "leave things as they are."

These are living notes. Update them whenever a new "please don't do that" or
"that was nice" surfaces. Ferguson: when you learn a new preference, propose
appending it here rather than silently remembering it.

## Hard rules (do not violate without explicit, in-the-moment confirmation)

1. **Night movement ≠ bright lights.** When someone is up and moving around at
   night, do **not** snap lights to full brightness. If light is needed at all,
   use a very low, warm level (think 1–5%, ~2200–2700K). Better yet, prefer the
   dimmest useful light over none. This is the #1 complaint.
2. **Never kill the bathroom lights while someone's in the shower.** Motion
   sensors don't see a still person behind a curtain. Bathroom lighting must
   not turn off on a motion timeout when the room is plausibly occupied. Use
   generous timeouts, humidity as an occupancy signal, and/or a manual override
   that defeats the auto-off entirely.
3. **No jarring brightness changes.** Avoid instant jumps and avoid rapid
   repeated level changes (no "pumping" / oscillation). Any change should fade.
   See "Fades" below.

## Preferences (strong defaults; bend only with good reason)

- **Fades.** Transitions on, not instant. ~2–3s for normal changes; slower
  (5–10s) late at night. Use `set_level(id, level, transition_seconds=...)`.
- **Warmth follows time of day.** Warmer/dimmer in the evening and overnight;
  cooler/brighter is only OK during daytime and only where it's wanted.
- **Manual control always wins.** If a human set a light, an automation should
  not override it for a while. Respect a manual override window.
- **Quiet by default.** No announcements, beeps, or notifications for routine
  events. Save interruptions for things that matter (door left unlocked, leak,
  smoke).
- **Predictability beats cleverness.** A simple rule that behaves the same way
  every time is preferred over a smart one that's occasionally surprising.

## How Ferguson should work with these

- **Before changing any automation,** restate in plain language what will
  change and how it interacts with the rules above, and get a thumbs-up.
- **Prefer the smallest change** that addresses the request. Don't rebuild a
  working automation to fix one edge case.
- **Diagnose before automating.** A "janky" automation is often a hardware
  problem (dead-battery motion sensor, a node dropping off the mesh). Run
  `device_health` and check `get_device_events` first — see
  [`ROADMAP.md`](ROADMAP.md).
- **Make it reversible.** Note what changed so it can be undone if it doesn't
  land well.

## Known trouble spots / wishlist (fill in over time)

- _Motion lights that wake people at night_ — top priority to fix gently.
- _Bathroom auto-off during showers_ — needs an occupancy-aware approach.
- _Brightness that visibly steps or pulses_ — track down which rule/driver.
- _(add rooms, devices, and specific gripes here as you learn them)_
