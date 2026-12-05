# Agent change log

This is the project handoff journal. Every agent that changes TTools must add an
entry before handing the work onward. Entries must name the source tree, files,
commit (or explicitly say `uncommitted`), artifact provenance, checks run, and
known gaps. A claim of “current” is not valid without a reproducible build and
verification evidence.

## 2026-12-05 — Codex

- Source: `C:\Users\user\orca\workspaces\ttools\TTools-Master`, branch
  `TTools-Master`, baseline HEAD `e5a777db56c55efaa1ee4334ed9ce86fafba5887`.
- Changes: corrected Windows Telegram payload discovery in
  `tools/build_release.py` and `ttools/suite.py`; restored the missing Telegram
  Windows bootstrap/wheels from local `integration-build9`; reconciled vendor
  patch hashes and regenerated `files.json`; added `PROJECT_STATE.md`.
- Build: `dist-local/ttools-windows-x86_64.zip`, SHA-256 recorded in
  `PROJECT_STATE.md`; installed test prefix is
  `C:\Users\user\AppData\Local\ttools-master7`.
- Checks: tSpotify `verify-runtime` passed; tThings `--version` passed;
  tTelegram manager reports `2026.11.18.7-win1`; launcher catalog contains
  tSpotify, tTelegram, tVPN and tThings.
- Known gaps: this work is uncommitted; Telegram's installed manager layout does
  not contain a runtime `files.json`, so `manage.py verify` is source-payload
  verification only; TVPN install uses deferred system setup; visual checks for
  transparency, resize redraw, artwork and spectrum remain required. The
  `integration-build9` payload is not yet proven to be a cloud/CI artifact.
- Cleanup: old local staging prefixes `ttools-master` through `ttools-master6`
  and every inactive release under `AppData\Local\ttools\releases` were moved
  to `C:\Users\user\AppData\Local\ttools-quarantine-20261205` after process
  reference checks. The active release remains under `ttools-master7`.

## 2026-12-05 — Codex, VPN promotion

- Promoted the newer Windows VPN payload from the local acceptance candidate:
  bundled OpenVPN Community `2.7.9-I002`, runtime manifest, signature/checksum
  validation, Windows backend and bundled-runtime test.
- Rebuilt the Windows bundle and installed build
  `1.1.0-preview.7-73310801030b` under `C:\Users\user\AppData\Local\ttools-master8`.
- Switched the normal `ttools.cmd` shim and shared state to that release. The
  bundle now includes the VPN runtime; system service/driver setup remains
  deferred until an elevated installer run.
- This promotion is still uncommitted and its candidate artifact provenance must
  be reviewed before a public GitHub release.

## Rules

1. Read `PROJECT_STATE.md`, this file, component handoffs and `git status` first.
2. Never use `AppData\Local\ttools\releases` as source truth.
3. Rebuild and test the user-facing release after every product change.
4. If a check fails, fix it and rerun it; record failures and the final result.
5. Do not delete unknown data. Quarantine old releases only after proving the
   active release and process references, and record the paths here.

## 2026-12-05 — renderer regression and active release

- Corrected renderer defaults/palette values and wide-frame placement in
  `ttools/__main__.py` and `ttools/backgrounds.py`; root tests (`37 passed,
  8 skipped, 6 subtests`) and tSpotify tests (`425 passed, 2 skipped`) pass.
- Removed the VPN wrapper's WinGet prerequisite so the bundled OpenVPN runtime
  is used directly. Rebuilt/installed the complete five-app suite in
  `ttools-master12` and switched the ordinary shim to it.
- Verified `ttools --list`, `ttools --status`, tSpotify `verify-runtime`, and
  absence of an editable tSpotify redirect in the active venv.

## 2026-12-05 — VPN install verification

- Found that the bundle contained the pinned OpenVPN runtime but the installer
  copied only `components/tvpn/source`; fixed `ttools/suite.py` to copy the
  sibling `components/tvpn/runtime` into `apps/tvpn/runtime`.
- Clean install `ttools-master9` contains the MSI and matches the pinned SHA-256.
- Published source fix on GitHub as `e402395`, followed by ledger update
  `1cef622`.
- tSpotify source suite: `425 passed, 2 skipped`; VPN runtime tests: `4 passed`.
- A real screenshot-capable Computer Use window inventory was unavailable on
  this desktop session, so terminal screenshot acceptance remains explicitly
  unclaimed.
- The installed Windows VPN prerequisites were subsequently verified with
  `install.ps1 -CheckOnly` (exit code 0); the shared launcher state was updated
  from stale `complete=false` to `complete=true`.

## 2026-12-05 — tSoundCloud promotion

- Promoted `components/tsoundcloud` from the historical preview branch only
  after inspecting its Windows launcher and test suite; updated the app metadata,
  component versions and current launcher registry.
- Published the runtime wheel and SHA manifest, then installed a clean
  five-component Windows release in `ttools-master10`.
- Verified `tsound 0.1.0`, `ttools --list` with all five apps, and 18 SoundCloud
  tests (`18 passed, 3 skipped`).
- The component remains preview-level for live browser authentication; its demo,
  installation and version smoke checks are the verified scope.
- Installed Windows demo smoke also stayed alive for three seconds in
  `--demo --no-splash` mode before being closed by the harness; no startup
  exception occurred. Live OAuth and terminal screenshot acceptance remain
  unclaimed because they require the external browser/window state.

## 2026-12-05 — library freshness

- tSpotify now preserves Spotify's `added_at` field for saved tracks, orders
  «Любимые» newest-first, supports forced `F5` refresh, and bypasses stale
  library cache data for that action. Playlist order remains API order.
- Tests: `280 passed` for the tSpotify API/UI suites.
- Rebuilt and installed build `1.1.0-preview.7-5e955382b962` in
  `C:\Users\user\AppData\Local\ttools-master14`; normal shim switched to it.
# 2026-12-05 — native PCM / fullscreen QA checkpoint

## 2026-12-05 — verified native PCM and release reconciliation

- Source checkpoint: `e571175`; the active installed release remains complete with
  all five launcher entries (`tspotify`, `tsoundcloud`, `ttelegram`, `tvpn`, `tthings`).
- Native PCM FFT is VERIFIED from the per-process tSpotify named pipe: the opt-in
  diagnostics file contains sequential, non-zero and differing RMS/bars while
  `Blast Pit 2 (Mesa Remix)` was actually playing (`paused: false`, 44.1 kHz).
- The visual F3 gate is still open. Existing screenshots are rejected because a
  stale `go-librespot.exe` DLL-error dialog overlays the target window and the
  lower-right cleanup cannot be judged from them. No stale glyph claim is made.
- Source tests: `426 passed, 2 skipped`; launcher status/list and tSpotify runtime
  verification pass. Rebuilding the same content hash correctly produced no install
  mutation, so the installed runtime remains the previously verified content.

## 2026-12-05 — F3 transition cleanup verified

- Fixed the transition renderer to repaint the complete composed grid after the
  physical clear instead of diffing against the previous logical frame.
- Rebuilt and installed build `1.1.0-preview.7-b6d9f8e92696` from source commit
  `3b08725`; all five launcher components remain installed and complete.
- Fresh DWM screenshots from one playing session passed list → F3 → list. The
  player frame contains `PLAYER MODE` / `F3 EXIT`, and the return-to-list frame has
  no stale `Loneliness 1A` / `2:14` cells in the lower-right region.
- Source tests after the renderer change: `192 passed` for `test_ui.py`; the full
  suite was green before this one-line expectation update and is being rerun now.
- After acceptance, the two inactive release directories were moved (recoverably)
  to `C:\Users\user\AppData\Local\Temp\ttools-old-releases-quarantine-20261205`.
  The only directory left under the active `releases` path is
  `1.1.0-preview.7-b6d9f8e92696`; no worktree, profile, Windows data, or foreign
  application was removed.

- Source HEAD: `6529054`; installed build: `1.1.0-preview.7-a91646ac51fe`.
- Rebuilt and installed all five launcher components through the normal installer;
  `ttools --status` is complete and `ttools --list` reports all five ready.
- Added a physical clear plus full-cell repaint for fullscreen F3 frames and made
  the QA capture explicitly test list → F3 → list with unique Windows Terminal PNGs.
- Refreshed the native pipe name on every tSpotify PID and changed
  `audio_output_pipe_wait_for_reader` to false to avoid daemon startup deadlock.
- Evidence: `artifacts/visual-qa/live-a916-final/`. The daemon reaches the current
  pipe configuration but remains buffering during `/player/play`; spectrum is NOT
  VERIFIED. This is a technical blocker, not a successful acceptance.
- A stale go-librespot child from an older release was found and terminated during
  QA; future installer/stop work must ensure child daemon cleanup, not only the
  Python frontend.

# 2026-12-05 — updated upstream playback runtime

- Replaced the bundled Windows `go-librespot.exe` with upstream `v0.10.7`
  (`go-librespot_windows_amd64.tar.gz`, archive SHA-256 recorded in
  `components/tspotify/runtime/windows-go-librespot/RUNTIME-PROVENANCE.md`).
- Installed the resulting complete five-app bundle: build
  `1.1.0-preview.7-e6c7a1eafdd8`.
- `ttools --status` and `ttools --list` pass for all five apps.
- Live QA still reaches buffering and does not produce native PCM FFT bars;
  spectrum remains explicitly unverified. The current next diagnostic is why the
  active tSpotify backend does not consume the per-process named pipe despite the
  updated runtime and valid `_ensure_native_fallback_config` unit probe.

## 2026-12-05 — Native PCM backend investigation

- Confirmed from the installed go-librespot runtime log that upstream `v0.10.7`
  returns `pipe output is not supported on Windows`; the Python named-pipe
  reader and current PID routing are therefore not sufficient with the stock
  binary.
- Confirmed the launcher now selects the integrated device when native PCM is
  enabled, rather than silently selecting an active phone/desktop device.
- Prepared a Windows named-pipe implementation in the upstream runtime source,
  but it is not published or marked verified: the source requires a CGO/MinGW
  toolchain to rebuild the FLAC/MP3 decoders, which is not installed yet.
- Native FFT remains UNVERIFIED until a rebuilt runtime or a true Windows
  process-loopback capture produces two differing non-zero live samples.

## 2026-12-05 — Windows native PCM and runtime self-containment

- Source commits: `a9bf452`, `fd3c8a1`, `01a9374`, `2f94ada`.
- Built custom Windows go-librespot with the `ttools_pipe` named-pipe backend using WinLibs GCC; stock upstream Windows runtime explicitly rejects pipe output.
- Corrected the Python side to be a named-pipe client, wait for the per-process pipe to appear, and route Windows native PCM capture through `capture_native_pcm`.
- Added bundled MinGW runtime dependencies and made launcher PATH/cwd include both the executable directory and `runtime` DLL directory.
- Live runtime log confirmed real track load with `paused: false` and no `pipe output is not supported`/`All pipe instances are busy` after the client/retry fixes.
- Native FFT acceptance remains `UNVERIFIED` until a clean fresh window proves two differing non-zero bars while that track is playing; stale loader dialogs and prior QA frames are excluded.
- Source test suite: `PYTHONPATH=components/tspotify/source/src py -3 -m pytest components/tspotify/source/tests -q` → `426 passed, 2 skipped`.
- QA script hardening: `scripts/capture-live-qa.ps1` now uses the real WindowsTerminal executable fallback, waits for `/status`, waits for a non-buffering loaded track, and records the status JSON before screenshots. `artifacts/visual-qa/live-native-final5/status-after-resume.json` proves the real Vorbis track at 44.1 kHz was loaded and playing in build `1.1.0-preview.7-89c070627750`; visual/FFT gates remain open because the capture was still contaminated by an old loader modal.

- Full suite reinstall completed with `tspotify,tsoundcloud,ttelegram,tthings,tvpn`; `ttools --status` is `complete: true` and `ttools --list` reports all five ready. The prior four-component install was an operator omission, not a missing component.
