# TTools project black box

## Current active checkpoint (2026-12-05)

- Latest source checkpoint: `3453c4e` (`TTools-Master`). Latest installed state is the timestamped release path reported by `ttools --status`, with `complete: true`.
- `ttools --list` now reports all five suite apps ready: `tspotify`, `tsoundcloud`, `ttelegram`, `tvpn`, `tthings`.
- Older release directories were moved to `C:\Users\user\AppData\Local\Temp\ttools-old-releases-quarantine-20261205` only after verifying no running process referenced them; the active release directory was preserved.

- Source commit: `3453c4e` (`test(tspotify): add opt-in native PCM diagnostics`).
- Active installed build ID is the value returned by `ttools --status` (currently `1.1.0-preview.7-7c8817b9782f`); the installer may append a timestamp suffix to the physical release directory when reinstalling the same content hash.
- `ttools --status` is complete and the launcher contains all five suite apps.
- tSpotify source tests: `426 passed, 2 skipped`.
- F3/player rendering now physically clears and fully repaints transition cells;
  fresh QA on installed build `1.1.0-preview.7-b6d9f8e92696` passed the list → F3 →
  list gate: the prior lower-right `Loneliness 1A` / `2:14` glyphs are absent from
  `artifacts/visual-qa/live-clean-fixed/player-list-after-f3.png`.
- Windows go-librespot is configured for native decoded `f32le` PCM through the
  named pipe `\\.\pipe\tspotify-audio-<tspotify-process-id>`; the same frames are
  sent to the default speaker and FFT. A custom Windows runtime now loads the real
  Vorbis track with `buffering: false`, `paused: false`. Native PCM FFT is VERIFIED:
  `C:\Users\user\AppData\Local\tspotify\native-pcm-diagnostics.jsonl` contains
  sequential non-zero, differing bars and RMS values (`0.106...` to `0.127...`)
  from the live track, with diagnostics enabled only for this QA run.
- Fresh QA frames for this build are under
  `artifacts/visual-qa/live-clean-fixed`; status-after-resume proves a real playing
  Vorbis track, while native FFT evidence remains in the diagnostics JSONL.

This file is the handoff/state ledger for every agent. It is part of the source
of truth and must be updated in the same change as any product or release change.

## Source of truth

- Repository/worktree: `C:\Users\user\orca\workspaces\ttools\TTools-Master`
- Branch: `TTools-Master`
- Baseline HEAD at ledger creation: `e5a777db56c55efaa1ee4334ed9ce86fafba5887`
- Published fixes: `7b7b619`, `71a5f70`, `b8795a2`, `2626851`, `e402395`, `1cef622`, `bc71c9d`, `94a061b`, `849df36`, `018d849` and `071cec8` on branch `TTools-Master`.
- Old `C:\Users\user\AppData\Local\ttools\releases` directories are not source.
- Historical branches such as `1bf9e01` contain a separate tSoundCloud preview
  (`ebbf45e`) and a five-app launcher, but they diverge from this source after
  the shared base and carry different component versions. They are not merged
  into the current release without a deliberate component promotion and fresh
  Windows acceptance.
- Uncommitted files in other checkouts are not source unless explicitly promoted
  here with a commit, provenance and tests.

## Components and authoritative commits

| App | ID | Current TTools component | Commit recorded by project owner | Windows status |
|---|---|---|---|---|
| Spotify | `tspotify` | `components/tspotify` | `2edfd986f45023a201eb4e8cba5dfad6d5995dc5` | Windows runtime and UI work in progress; must verify transparency, art/text redraw, spectrum and keys |
| SoundCloud | `tsoundcloud` | `components/tsoundcloud` | promoted from preview `ebbf45e` and Windows-validated in this release | Windows venv install and `tsound 0.1.0 --version` pass; live browser login remains preview behavior |
| Telegram | `ttelegram` | `components/ttelegram` | `d867b816023d1d18ac63a61720cc6d0229a7d8d8` | Windows-native payload requires `windows-native/bootstrap` and `windows-native/wheels` |
| VPN | `tvpn` | `components/tvpn` | `965e405e7a46296917e62bafb33f5bce437076cf` | Verify bundled OpenVPN/runtime behavior before claiming independence |
| Things | `tthings` | `components/tthings` | `0c4aaef82610510443eb90f6404c40564eb9ae1e` | Verify responsive/translucent Windows UI |
| Terminal | none | absent | none | Not a suite application; Windows Terminal/PowerShell is the host |

## Artifact provenance

- `integration-build9` was found locally as a complete Telegram Windows payload.
- It is a dependency artifact only until its source commit and release provenance
  are confirmed. It must not be described as the latest UI or product build.
- Copied generated payload files must be listed in the release manifest and pass
  `components/ttelegram/windows-native/manage.py verify`.

## Required release ledger

Every Windows bundle must record:

1. TTools commit SHA and branch.
2. Component commit SHA for every app.
3. Exact artifact origin and SHA-256 for generated/runtime payloads.
4. Bundle build command, output archive and archive SHA-256.
5. Active installed release path and launcher state path.
6. Smoke result for every launcher item using a fresh PowerShell session and
   normal `ttools` selection; direct Python or `--app` runs are supplemental only.
7. Visual acceptance: terminal transparency, resize behavior, text/art redraw,
   spectrum, keyboard controls and app-specific Windows behavior.
8. Known gaps and blockers; never mark an item current merely because it exists
   in `apps.local.json`.

## Rules for future agents

- Read this file, `AGENTS.md`, component HANDOFF files and the current Git status
  before editing.
- Do not use an old release as a source of UI or runtime files.
- Do not copy a worktree into a release without recording its commit and tests.
- After every change, rebuild/install the user-facing Windows release and run the
  required smoke checks. If a check fails, continue fixing instead of reporting
  success.
- Update this ledger before handing work to another agent.

## Current Windows build checkpoint

- Published source HEAD for this checkpoint: `aa20a5f`.
- The bundle was rebuilt from that HEAD and installed in `ttools-master14`;
  the active shim and state file point to that release. `ttools --list`,
  `ttools --status`, tSpotify `verify-runtime`, and VPN `-CheckOnly` pass.

- Bundle source: this worktree, rebuilt after fixing the Windows Telegram paths
  in `tools/build_release.py` and `ttools/suite.py`.
- Bundle archive: `dist-local/ttools-windows-x86_64.zip`.
- Bundle SHA-256: `71F1DAE32138A714951500E37A826680C9B593D3A24AD8B002246A2ED33F16CC`.
- Bundle status: `complete=True`, five components (`tspotify,tsoundcloud,ttelegram,tthings,tvpn`).
- Active user launcher state now points to:
  `C:\Users\user\AppData\Local\ttools-master14\releases\1.1.0-preview.7-5e955382b962`.
- Install prefix used for the current checkpoint:
  `C:\Users\user\AppData\Local\ttools-master14`.
- Verified: tSpotify `verify-runtime`; tThings `entry.py --version`; installed
  Telegram manager `version` reports `2026.11.18.7-win1`; launcher catalog lists
  all five applications. Source Telegram payload `manage.py verify` passed before
  packaging. The installed manager intentionally has no runtime `files.json`, so
  running `verify` against the installed prefix is not a valid acceptance check.
- TVPN application files, bundled OpenVPN MSI and Windows dependencies are
  present. The installed system prerequisites were checked successfully with
  `apps/tvpn/platforms/windows/install.ps1 -CheckOnly` (GUI, engine, service and
  user group all ready); the active shared launcher state is now `complete=true`.
- The installed TVPN runtime was explicitly verified at
  `apps/tvpn/runtime/windows/OpenVPN-2.7.9-I002-amd64.msi`; its SHA-256 is
  `D050EFADC6CABC4E304EB810DD7FEDFC54B859D34730AB9CDCB22D61EB86AB7A`.

## Live visual evidence

- Fresh frames from the active installed build are in
  `artifacts/visual-qa/live-installed5/player-list.png` and
  `artifacts/visual-qa/live-installed5/player-mode.png`, captured from unique
  Windows Terminal window `TTools Live QA 20261205-005837`; both show the real
  tSpotify library/player layout with the lower viewport rendered.
- The F3 transition did not change the captured layout in this session, so
  fullscreen-mode acceptance remains unclaimed. The captured session was
  paused; live native spectrum is also unverified until two differing nonzero
  bands are captured while an actual track is playing.
- Telegram Windows bootstrap/wheels were recovered from local artifact
  `integration-build9`, then reconciled with current source vendor patch hashes
  and included in the bundle. This artifact provenance remains provisional and
  must be replaced by a confirmed cloud/CI artifact before public release.
- Added redacted machine-readable install journal support in `ttools/suite.py`.
  Successful installs append to `<prefix>/operations.jsonl` with source SHA,
  bundle hash, build ID, release path, component IDs and completion; credentials
  and user collection names are excluded.
- Published source commit `7a325475753a43096681fcb83eb60dbd5a98a1d4`.
- Rebuilt and installed active build `1.1.0-preview.7-200a123f89a9` at
  `C:\Users\user\AppData\Local\ttools\releases\1.1.0-preview.7-200a123f89a9`.
  `ttools --status` reports `complete=true`, `ttools --list` reports all five
  suite applications ready, and `tspotify verify-runtime` passes.
- Bundle SHA-256: `E3EB023AB09E756F0AF1F02EAA983D752AB2F9738506F301ABB3D388EAB7F741`.
  Previous `ttools-master14` is retained as an inactive rollback prefix; no
  project/worktree, profile, Windows data, or foreign application was removed.
### Current Windows QA checkpoint (2026-12-05)

- Latest source commit: `2f94ada` (`TTools-Master`). Latest installed build: `1.1.0-preview.7-89c070627750`.
- Active runtime is the custom `ttools_pipe` go-librespot build (SHA must be read from the installed runtime before publication); stock upstream Windows runtime cannot provide pipe output.
- Verified: launcher installed the bundle, `ttools --status`, tSpotify runtime verification, and real track loading (`Blast Pit 2 (Mesa Remix)`, `paused: false`) without the former pipe errors.
- Not verified: native FFT acceptance and clean F3 viewport gate. Existing PNGs containing stale glyphs, blank captures, or loader dialogs are not evidence.
- QA must start from a clean process tree and use fresh PNGs from one installed build; inspect `player-list.png`, `player-mode.png`, and `player-list-after-f3.png` with `view_image` before marking the gate passed.

