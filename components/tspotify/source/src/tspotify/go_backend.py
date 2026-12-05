"""Optional Windows go-librespot transport.

The daemon owns its native WASAPI output and exposes a small local REST API.
Credentials live in a separate profile; this module never reads or copies the
spotify-player cache.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import threading
import time
import webbrowser
from pathlib import Path

import httpx

from . import paths, session

PLAYBACK_CALLBACK_PORT = 8988


class GoLibrespotBackend:
    """Backend adapter for a user-provided go-librespot Windows runtime."""

    local_load = True
    local_queue = False
    local_enabled = True
    local_modes = False
    native_state = True
    native_jam = False
    atomic_modes = False

    def __init__(self, muted=False, external=False, on_authorize=None):
        self.muted = muted
        self.external = external
        self.on_authorize = on_authorize
        self.preferred_volume = 0 if muted else session.load()["volume"]
        self.process = None
        self.connection_error = None
        self.playback_authorization_required = False
        self.authorization_url = None
        self.native_pairing_available = False
        self.device_id = None
        self.event = {}
        self._stop = threading.Event()
        self._reader = None
        self._port = int(os.environ.get("TSPOTIFY_GOLIBRESPOT_PORT", "3678"))
        self._base = f"http://127.0.0.1:{self._port}"
        self._reauthorization_thread = None
        self._log_path = paths.DATA / "go-librespot-runtime.log"

    @staticmethod
    def runtime_paths():
        """Return the bundled runtime locations, with an explicit override first."""
        override = os.environ.get("TSPOTIFY_GOLIBRESPOT")
        if override:
            binary = Path(override).expanduser()
            yield binary, Path(os.environ.get("TSPOTIFY_GOLIBRESPOT_DLL_DIR", binary.parent / "runtime"))
        prefix = os.environ.get("TSPOTIFY_INSTALL_PREFIX")
        if prefix:
            root = Path(prefix) / "runtime" / "windows-go-librespot"
            yield root / "go-librespot.exe", root / "runtime"
        # Source checkout layout, useful for local development and packaging.
        root = Path(__file__).resolve().parents[3] / "runtime" / "windows-go-librespot"
        yield root / "go-librespot.exe", root / "runtime"

    @classmethod
    def runtime_path(cls):
        for binary, dll_dir in cls.runtime_paths():
            if binary.is_file():
                return binary, dll_dir
        return None, None

    @classmethod
    def configured(cls) -> bool:
        binary, _ = cls.runtime_path()
        return os.name == "nt" and bool(binary)

    def _config_dir(self):
        value = os.environ.get("TSPOTIFY_GOLIBRESPOT_PROFILE")
        return Path(value).expanduser() if value else paths.DATA / "go-librespot"

    def _config(self):
        directory = self._config_dir()
        directory.mkdir(parents=True, exist_ok=True)
        config = directory / "config.yml"
        if not config.exists():
            config.write_text(
                "credentials:\n"
                "  type: interactive\n"
                "  interactive:\n"
                f"    callback_port: {PLAYBACK_CALLBACK_PORT}\n",
                encoding="utf-8",
            )
        self._ensure_native_fallback_config(config)
        return directory

    def _ensure_native_fallback_config(self, config):
        """Add missing native-playback defaults without touching credentials.

        Profiles created by older releases are user data.  Do not rewrite or
        parse-and-reserialize them: append only settings that are absent so
        comments, ordering and stored credentials remain intact.
        """
        text = config.read_text(encoding="utf-8")
        original_text = text
        additions = []
        # A random callback port is fragile with browser security software and
        # makes redirect failures indistinguishable from Spotify failures. Add
        # a dedicated fixed port, without touching non-interactive credentials.
        if re.search(r"(?m)^credentials\s*:\s*$", text) and re.search(
            r"(?m)^\s+type\s*:\s*interactive\s*$", text
        ) and not re.search(r"(?m)^\s+callback_port\s*:", text):
            text = re.sub(
                r"(?m)^(credentials\s*:\s*)$",
                r"\1\n  interactive:\n    callback_port: " + str(PLAYBACK_CALLBACK_PORT),
                text,
                count=1,
            )
        if not re.search(r"(?m)^zeroconf_enabled\s*:", text):
            additions.append("zeroconf_enabled: true")
        if not re.search(r"(?m)^zeroconf_port\s*:", text):
            additions.append("zeroconf_port: 0")
        # A Windows named-pipe backend gives the UI the daemon's own decoded
        # PCM.  It avoids the inaccurate shared-system loopback spectrum while
        # keeping playback in this process.  Existing profiles remain
        # untouched unless explicitly opted in for this runtime.
        if os.name == "nt" and os.environ.get("TSPOTIFY_NATIVE_PCM", "0") == "1":
            from .audio import native_pcm_pipe_name
            if re.search(r"(?m)^audio_backend\s*:\s*wasapi\s*$", text):
                text = re.sub(r"(?m)^audio_backend\s*:\s*wasapi\s*$", "audio_backend: pipe", text, count=1)
            # The pipe name is process-scoped.  A persistent profile may have
            # been created by an earlier tSpotify PID; refresh only this
            # generated routing setting, never credentials or user state.
            text = re.sub(
                r"(?m)^audio_output_pipe\s*:\s*.*$",
                lambda _match: f"audio_output_pipe: '{native_pcm_pipe_name()}'",
                text,
                count=1,
            )
            if not re.search(r"(?m)^audio_backend\s*:", text):
                additions.append("audio_backend: pipe")
            if not re.search(r"(?m)^audio_output_pipe\s*:", text):
                additions.append(f"audio_output_pipe: '{native_pcm_pipe_name()}'")
            if not re.search(r"(?m)^audio_output_pipe_format\s*:", text):
                additions.append("audio_output_pipe_format: f32le")
            if not re.search(r"(?m)^audio_output_pipe_wait_for_reader\s*:", text):
                additions.append("audio_output_pipe_wait_for_reader: false")
            else:
                text = re.sub(
                    r"(?m)^audio_output_pipe_wait_for_reader\s*:\s*.*$",
                    "audio_output_pipe_wait_for_reader: false",
                    text,
                    count=1,
                )
        elif not re.search(r"(?m)^audio_backend\s*:", text):
            additions.append("audio_backend: wasapi")
        if not re.search(r"(?m)^server\s*:\s*$", text):
            additions.extend(("server:", "  enabled: true", "  address: 127.0.0.1", f"  port: {self._port}"))
        if additions or text != original_text:
            separator = "" if not text or text.endswith("\n") else "\n"
            config.write_text(text + separator + "\n".join(additions) + "\n", encoding="utf-8")

    @staticmethod
    def _zeroconf_enabled(config_dir):
        try:
            text = (config_dir / "config.yml").read_text(encoding="utf-8")
        except OSError:
            return False
        return bool(re.search(r"(?mi)^zeroconf_enabled\s*:\s*(?:true|yes|1)\s*$", text))

    def start(self, *, quiet=False):
        if os.name != "nt":
            raise RuntimeError("go-librespot backend доступен только на Windows")
        binary, bundled_dll_dir = self.runtime_path()
        if not binary:
            raise RuntimeError("Не найден Windows runtime go-librespot")
        env = os.environ.copy()
        dll_dir = env.get("TSPOTIFY_GOLIBRESPOT_DLL_DIR") or str(bundled_dll_dir)
        # Keep both the runtime DLL directory and the executable directory in
        # the child search path.  Custom CGO builds may place their MinGW CRT
        # beside go-librespot while the upstream audio DLLs remain in runtime/.
        dll_paths = [str(binary.parent)]
        if dll_dir:
            dll_paths.append(dll_dir)
        env["PATH"] = os.pathsep.join(dll_paths + [env.get("PATH", "")])
        config_dir = self._config()
        self.process = subprocess.Popen(
            [str(binary), "--config_dir", str(config_dir)],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            # Keep the native runtime's DLL directory as the child working
            # directory too.  Windows' safe DLL search can omit PATH entries
            # for transitive MinGW dependencies when the parent is launched
            # from Windows Terminal, even though PATH contains the directory.
            cwd=str(binary.parent),
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        self._reader = threading.Thread(target=self._read, daemon=True, name="tspotify-go-librespot")
        self._reader.start()
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            if self.connection_error:
                self.close()
                raise RuntimeError(self.connection_error)
            # go-librespot keeps / and /status pending while login5/session
            # bootstrap is incomplete.  /auth/code is intentionally a
            # non-blocking readiness endpoint and returns 204 while waiting.
            if self.alive() and self._get("/auth/code") is not None:
                self.native_pairing_available = self._zeroconf_enabled(config_dir)
                return
            time.sleep(0.05)
        if not self.alive():
            raise RuntimeError("go-librespot завершился при запуске")
        # The daemon may be waiting for the user's interactive OAuth approval.
        if self.authorization_url:
            return
        raise RuntimeError("go-librespot API не стал доступен за 3 секунды")

    def _read(self):
        for line in self.process.stdout or ():
            try:
                # Keep native-runtime diagnostics across a curses crash or
                # Windows Terminal capture.  The upstream daemon never gets
                # credentials from stdout; cap this file to avoid unbounded
                # growth while preserving the latest failure reason.
                self._log_path.parent.mkdir(parents=True, exist_ok=True)
                with self._log_path.open("a", encoding="utf-8") as log:
                    log.write(line)
                if self._log_path.stat().st_size > 512 * 1024:
                    data = self._log_path.read_bytes()[-256 * 1024 :]
                    self._log_path.write_bytes(data)
            except OSError:
                pass
            self._handle_line(line)

    def _handle_line(self, line):
        """Classify daemon output without turning transient outages into OAuth."""
        lower = line.lower()
        transient = any(
            marker in lower
            for marker in ("503", "service unavailable", "temporarily unavailable", "rate limit", "too many requests")
        )
        if "login" in lower and transient:
            self.connection_error = (
                "go-librespot временно недоступен (login5/AP); повторное подключение без повторной авторизации"
            )
            self.playback_authorization_required = False
            return
        match = re.search(r"https?://[^\s]+", line)
        if match and ("login" in lower or "auth" in lower):
            self.authorization_url = match.group(0).rstrip(".,)")
            if self.on_authorize:
                self.on_authorize(self.authorization_url)
        if "login" in lower and any(x in lower for x in ("invalid", "failed", "error", "denied")):
            self.connection_error = "go-librespot не завершил playback-авторизацию"
            self.playback_authorization_required = True

    def _get(self, path):
        try:
            response = httpx.get(self._base + path, timeout=0.25)
            if response.status_code == 204:
                return {}
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError):
            return None

    def _post(self, path, body=None):
        response = httpx.post(self._base + path, json=body or {}, timeout=0.8)
        response.raise_for_status()
        return response.json() if response.content else {}

    def alive(self):
        return bool(self.process and self.process.poll() is None)

    def ready(self):
        """Return true only when the local daemon control API is reachable."""
        return self.alive() and self._get("/auth/code") is not None

    def close(self):
        self._stop.set()
        if self.process and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.process.kill()
        self.process = None
        self.native_pairing_available = False

    def restart(self):
        """Reconnect the daemon without touching either credential store."""
        self.close()
        self.connection_error = None
        self.authorization_url = None
        self.start(quiet=True)
        return True

    def begin_reauthorization(self):
        """Start a user-requested reconnect in the background.

        go-librespot owns its separate interactive credential store.  A retry
        never removes or replaces it; the daemon decides whether the existing
        credential is usable and emits a new authorization URL when required.
        The URL is surfaced to the TUI and is opened only by the explicit A
        key handler.
        """
        if self._reauthorization_thread and self._reauthorization_thread.is_alive():
            return False
        self.playback_authorization_required = False
        self.connection_error = None

        def reconnect():
            try:
                self.restart()
            except BaseException as error:
                self.connection_error = str(error)
                self.playback_authorization_required = True

        self._reauthorization_thread = threading.Thread(
            target=reconnect, name="tspotify-go-librespot-reauthorization", daemon=True
        )
        self._reauthorization_thread.start()
        return True

    def load_track(self, uri, context_uri=None, position_ms=0, uris=None):
        body = {"uri": context_uri or uri}
        if context_uri and context_uri != uri:
            body["skip_to_uri"] = uri
        if position_ms:
            body["position"] = int(position_ms)
        self._post("/player/play", body)

    def local_control(self, command, value=0):
        routes = {
            "play": "/player/resume",
            "pause": "/player/pause",
            "play-pause": "/player/playpause",
            "next": "/player/next",
            "previous": "/player/prev",
        }
        if command in routes:
            return self._post(routes[command])
        raise RuntimeError("Команда не поддерживается go-librespot")

    def playback(self, fallback=None):
        value = self._get("/status")
        if not value:
            return fallback or {}
        item = value.get("track") or {}
        return {
            "item": item,
            "is_playing": not value.get("paused", True) and not value.get("stopped", False),
            "is_loading": bool(value.get("buffering", False)),
            "progress_ms": value.get("position", 0),
            "device": {"name": value.get("device_name", "tspotify")},
        }

    def approve_authorization(self):
        if not self.authorization_url:
            return False
        url = self.authorization_url
        self.authorization_url = None
        return bool(webbrowser.open(url, new=2))

    def queue_authorization(self, url):
        self.authorization_url = url
