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
