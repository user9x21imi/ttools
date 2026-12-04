# Troubleshooting

**A command fails or stays pending.** Errors are shown in the status panel. Spotify may rate-limit
shared application IDs or reject a request. Respect the displayed wait. Check `tspotify devices`,
or use `--device integrated` to avoid selecting an unintended phone/speaker.

**The engine cannot load audio.** Spotify's audio server may be unreachable even while the Web API works.
Check your network and Premium account; use an already-running official Spotify Connect device if available.
Do not confuse an accepted Web API request with confirmed decoded playback.

**Playback authorization is unavailable.** Web API authorization and native playback authorization are
separate. If tspotify reports that playback authorization is required, use the in-app authorization
action and complete the displayed supported flow; do not re-authorize just because a connection briefly
times out or returns a transient 503.

On Windows, the native engine can also advertise a local Zeroconf pairing device when that fallback is
enabled. This is a one-time user action: open the official Spotify application, choose the displayed
`tspotify` device in its device picker, and complete pairing there. No terminal command is required.
Pairing supplies playback credentials to tspotify; it is not the same as remote Spotify Connect control.
If the device is not shown, leave the current authorization intact and retry after the engine reports
that it is ready. Never copy credentials or pairing links into logs or bug reports.

The separate browser authorization flow uses a dedicated local playback callback on port `8988`; the
Web API login callback remains on `8989`. A browser error before reaching the callback is not proof that
the local engine rejected credentials. tSpotify keeps the native API responsive through `/auth/code`
while authentication is pending and does not treat that readiness response as successful login.

**No music after muted testing.** `--muted` starts at zero. Raise volume deliberately with `+`.
The Linux stream mute left by a zero-volume test is cleared only by an explicit positive-volume action.

**Dots are missing / squares appear.** Use a Unicode monospace font or `tspotify --ascii`.
No private-use icon font is needed. Windows Terminal is recommended over legacy conhost.

**No spectrum.** Linux captures only the integrated Spotify stream with `parec --monitor-stream`; no stream means no bars. On Windows/macOS, route Spotify alone into a dedicated virtual channel and set `TSPOTIFY_SPOTIFY_LOOPBACK` to its exact input name/ID. The old `TSPOTIFY_LOOPBACK` shared-output option is ignored. External Connect playback has no local audio stream. Playback remains independent; hide the spectrum with `L`, then `v`.

**QR callback fails on a phone.** The callback is a loopback address on the computer. Copy the complete
callback address from the phone and paste it in the QR sign-in prompt. Do not send it to anyone.

**Wrong redirect address.** Re-run `tspotify login`. The Web API uses `/ncspot_login`; the separate streaming
identity uses `/login`. A client ID must match the registered callback.

**You closed tspotify but hear music.** The current version stops its integrated engine on every exit.
A separately running desktop Spotify or another Connect device is independent; stop it in that app.
An older prototype process can be identified with your OS process viewer. `tspotify doctor` shows paths,
not credentials.

**Unsigned downloaded binary.** macOS/Windows may request OS approval. The installer never disables
Gatekeeper, SmartScreen, certificate validation or system protections.


**F7–F12 do nothing when minimized.** A terminal does not receive unfocused input. On KDE, run `tspotify install-shortcuts` once and restart. The client reports an ownership conflict if another desktop action uses the key. On other desktops, assign `tspotify control volume-up/down` commands using their shortcut settings. The foreground client must be running; these controls do not autostart it.
