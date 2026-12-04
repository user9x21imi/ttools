# Windows Motion + Player Mode checkpoint

Scope: current Windows-only GOAL, continued from commit `df057a0`.

## Contract

- Preserve the existing TTools/tSpotify layout, transparency, ASCII/Braille artwork and TUI-only interaction.
- Keep Motion time-based, reversible and interruptible; new input retargets from the current frame.
- Preserve dirty rendering, splash invalidation, adaptive pacing and no redraw of static screens.
- Player Mode keeps full-height left artwork, metadata/timeline/next-track content and the real-audio spectrum area.
- Separate UI-only evidence from native Spotify playback and Windows Terminal DWM transparency evidence.

## Current evidence

- Animation, UI and backend scoped tests pass on the current checkout.
- Startup explicitly erases and invalidates the splash frame before handing off to `App`.
- Windows visual QA has an opt-in isolated profile/IPC mode (`-IsolatedProfile`), but this host does not expose a distinct captureable Windows Terminal or conhost HWND.
- PowerShell available for fallback checks: 7.6.10; 7.7.0 is not installed.

## Remaining acceptance

- VT/ConPTY frame capture and deterministic timing for Fastfetch → app → Player Mode, rapid input and resize.
- Installed ConPTY timing after phase instrumentation: Player Mode at 3.65–3.69 s across three runs; CPU tree delta 16.4–17.5%, RAM peak 190.9–193.1 MB.
- Installed ConPTY interaction pass: F1, rapid transport input, resize and F3 enter/exit produced expected VT markers; no Fastfetch residue marker overlapped Player Mode.
- Playback boundary is explicit: login5/AP 503 is a native-session failure and must not trigger OAuth; only login5 401/403 exposes the reversible `A` playback-reauthorization path.
- Isolated Core Audio audit: `spotify_player` process was present, but Windows Audio Session API reported no process-bound session before or after Space; device loopback RMS is therefore not attributable to tSpotify.
- Fresh ordinary `ttools` acceptance with a safe visible test window.
- Windows Terminal transparency/DWM and real native playback remain separate and unverified.

## Active run checklist (continued from bb8b590, 2026-12-04)

- [x] Recheck ttools/tspotify process state without stopping foreign processes.
- [x] Trace the installed update guard and distinguish a held lock from a stale lock.
- [x] Harden isolated window binding with HWND delta and readiness marker.
- [x] Exercise the ordinary installed ttools command in an owned conhost session.
- [ ] Reach and inspect launcher → Fastfetch → tSpotify → Player Mode without OAuth output.
- [ ] Repeat the same flow in Windows Terminal AppX with an unambiguous child session.
- [ ] Verify resize, F1, rapid input, reverse transition, and transparency.
- [ ] Keep real native playback and live spectrum unverified until user OAuth is completed.

Latest evidence: the lock file is not held when tested directly, but the installed
ordinary launch in the isolated conhost reached the playback-login path and emitted an
OAuth URL before the UI. That URL was not retained; the generated test directory was
removed. Do not initiate OAuth or store its URL in future artifacts.

## Latest verified UI evidence

- Installed runtime dependency check passed: tSpotify `0.2.0`, Windows, curses/numpy/Pillow/qrcode available.
- Offline demo was launched in an owned conhost window and inspected from screenshots.
- Win32 F3 input entered and exited Player Mode; F1 help overlay opened cleanly.
- Player Mode screenshot showed full-height left artwork, metadata, timeline, next-track
  area and demo spectrum without Fastfetch residue.
- This remains UI-only evidence: demo audio is explicitly absent and must not be used as
  evidence of native Spotify playback or a live music spectrum.

## Playback error handling update

- Commit `b2d9be0` separates go-librespot transient `503`/rate-limit/service-unavailable
  output from invalid playback credentials. Transient errors now expose reconnect state
  without setting `playback_authorization_required`; invalid/denied credentials retain the
  explicit playback-auth action.
- Scoped backend tests: 37 passed, 1 skipped.
- Full tSpotify test suite after the backend change: 418 passed, 2 skipped.
- Installed Windows suite updated to build `1.1.0-preview.7-abd6ea7bace7`; installed
  `verify-runtime` passed. Native audio remains unverified without user authorization.

## Zeroconf fallback

- The Windows go-librespot profile now enables `zeroconf_enabled: true` with an
  ephemeral port while retaining `credentials.type: interactive`.
- This prepares a native-audio pairing fallback without initiating pairing or reading
  credentials; the user must explicitly select the advertised device in Spotify.
- Scoped tests: 5 passed. Installed profile generation was checked in the new suite;
  the generated temporary profile was deleted afterward.
- Installed daemon probe with the product's runtime DLL path confirmed the native
  process stays alive, exposes its local API, and starts a built-in Zeroconf responder
  on an ephemeral port. The emitted OAuth link was neither opened nor saved; the
  temporary profile/process were deleted. Audio remains unverified until pairing.

## Latest native-profile compatibility fix

- Commit `4d846bc` updates existing go-librespot profiles in place by appending only
  missing Zeroconf/WASAPI/server defaults; stored credentials, comments and existing
  configuration text are preserved. New regression test covers an existing
  `spotify_token` profile.
- Full tSpotify suite after the change: 420 passed, 2 skipped.
- Windows suite installed as `1.1.0-preview.7-5829b5a51a88`; installed runtime check passed.
- Native audio is still not claimed: explicit Spotify pairing or playback OAuth remains
  the required external step.

## Latest Windows entry-point fix

- Commit `b78be46` wires the Windows go-librespot authorization callback into the
  normal `ttools` → tSpotify path. Playback authorization URLs are now held by the
  TUI and opened only after the explicit `A` action; startup does not open a browser.
- CLI/backend regression tests: 12 passed. Installed suite is
  `1.1.0-preview.7-499dff56d888`; `verify-runtime` passed.
- Full tSpotify suite remains green after the entry-point wiring: 420 passed, 2 skipped.

## Native pairing readiness UX

- Commit `68d1b2f` exposes a readiness flag after the local native daemon API is
  reachable and shows a concise in-app pairing hint. It does not open Spotify,
  initiate pairing, or claim that audio is playing.
- Focused UI/backend tests: 197 passed. Installed suite:
  `1.1.0-preview.7-bc505376df97`; runtime verification passed.

## Callback regression guard

- Commit `3de92e5` extracts and tests the normal-entry-point playback authorization
  callback. It only queues the URL in the active backend; opening it remains an
  explicit user action.
- CLI/backend tests: 14 passed. Installed suite:
  `1.1.0-preview.7-c6144c529f72`; runtime verification passed.
- Full tSpotify regression suite after the callback guard: 422 passed, 2 skipped.

## Native API hang diagnosis and fix

- Isolated go-librespot probe on a separate profile/port showed the process alive,
  API listener and Zeroconf listener bound, but `/` and `/status` remained pending
  while login5/auth bootstrap waited. `/auth/code` returned `204` immediately.
- Commit `7939aa5` changes startup/readiness to use the documented non-blocking
  `/auth/code` probe. Playback state still uses `/status` with the existing short
  timeout, so authentication cannot freeze startup/UI.
- Full tSpotify suite after the fix: 423 passed, 2 skipped.
- Build was created, but the normal installer was correctly blocked because the
  currently running user suite holds the update guard. Do not stop that process;
  install the saved build after the suite exits.

## Browser callback diagnosis and fix

- Installed build `1.1.0-preview.7-3e823777f361` reproduced the split failure:
  `/auth/code` returned `204`, API/Zeroconf listeners were alive, while `/` and
  `/status` remained pending during auth bootstrap.
- The interactive playback profile previously used a random callback port
  (`callback_port: 0`). Commit `ec663f5` adds a dedicated fixed playback callback
  port `8988`; Web API login remains on `8989`. Existing non-interactive credentials
  are not modified.
- Full tSpotify suite: 424 passed, 2 skipped. New installed suite:
  `1.1.0-preview.7-601d28bc2518`; runtime verification passed.
- Installed daemon probe: `/auth/code=204`, API listener present, callback listener
  on `8988` present, process alive. A synthetic local redirect received HTTP 200;
  no real Spotify authorization or token exchange was performed.
