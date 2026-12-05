"""Spotify-only FFT capture. Never fall back to the mixed system output."""

import json
import os
import platform
import select
import shutil
import subprocess
import threading
import time
import ctypes
from ctypes import wintypes

import numpy as np

from . import paths


def native_pcm_pipe_name():
    return rf"\\.\pipe\tspotify-audio-{os.getpid()}"


class _WindowsPcmPipe:
    """Client for go-librespot's per-process f32le named-pipe output."""
    GENERIC_READ = 0x80000000
    FILE_SHARE_READ = 0x00000001
    FILE_SHARE_WRITE = 0x00000002
    OPEN_EXISTING = 3
    FILE_ATTRIBUTE_NORMAL = 0x00000080
    INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value

    def __init__(self, name):
        self.handle = None
        self.name = name

    def open(self):
        k = ctypes.windll.kernel32
        k.CreateFileW.restype = wintypes.HANDLE
        k.CreateFileW.argtypes = [
            wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
            wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE,
        ]
        self.handle = k.CreateFileW(
            self.name, self.GENERIC_READ,
            self.FILE_SHARE_READ | self.FILE_SHARE_WRITE,
            None, self.OPEN_EXISTING, self.FILE_ATTRIBUTE_NORMAL, None)
        if self.handle in (None, self.INVALID_HANDLE_VALUE):
            raise OSError(ctypes.get_last_error(), "CreateFileW pipe client failed")

    def read(self, size):
        k = ctypes.windll.kernel32
        k.ReadFile.restype = wintypes.BOOL
        k.ReadFile.argtypes = [
            wintypes.HANDLE, wintypes.LPVOID, wintypes.DWORD,
            ctypes.POINTER(wintypes.DWORD), wintypes.LPVOID,
        ]
        buf = ctypes.create_string_buffer(size)
        count = wintypes.DWORD()
        if not k.ReadFile(self.handle, buf, size, ctypes.byref(count), None):
            return b""
        return buf.raw[:count.value]

    def close(self):
        if self.handle:
            k = ctypes.windll.kernel32
            k.CloseHandle.restype = wintypes.BOOL
            k.CloseHandle.argtypes = [wintypes.HANDLE]
            k.CloseHandle(self.handle)
            self.handle = None


def spotify_capture_target():
    """Resolve a specific Spotify sink input and the monitor of its own sink."""
    env = dict(os.environ, LC_ALL="C.UTF-8")
    streams = json.loads(
        subprocess.check_output(
            ["pactl", "--format=json", "list", "sink-inputs"],
            timeout=3,
            env=env,
            stderr=subprocess.DEVNULL,
        )
    )
    candidates = []
    for stream in streams:
        props = stream.get("properties", {})
        if (
            props.get("application.process.binary", "").rsplit("/", 1)[-1] == "spotify_player"
            or props.get("node.name") == "alsa_playback.spotify_player"
            or props.get("application.name") == "PipeWire ALSA [spotify_player]"
        ):
            candidates.append(stream)
    if not candidates:
        return None
    stream = max(candidates, key=lambda item: item["index"])
    sinks = json.loads(
        subprocess.check_output(
            ["pactl", "--format=json", "list", "sinks"],
            timeout=3,
            env=env,
            stderr=subprocess.DEVNULL,
        )
    )
    sink = next((item for item in sinks if item["index"] == stream.get("sink")), None)
    if not sink or not sink.get("name"):
        return None
    return stream["index"], sink["name"] + ".monitor"


class Audio:
    def __init__(self, source=None):
        self.bars = [0.0] * 32
        self.enabled = True
        self.source = source or (lambda: True)
        self.stop = threading.Event()
        self.capture_lock = threading.Lock()
        self.process = None
        self.status = "ожидаю поток Spotify"
        self._diagnostic_path = None
        if os.environ.get("TSPOTIFY_NATIVE_PCM_DIAGNOSTICS") == "1":
            self._diagnostic_path = paths.DATA / "native-pcm-diagnostics.jsonl"
            try:
                self._diagnostic_path.unlink(missing_ok=True)
            except OSError:
                pass
        self.n = 2048
        self.window = np.hanning(self.n).astype(np.float32)
        edges = np.geomspace(3, self.n // 2 - 1, 33).astype(int)
        self.bands = [(int(edges[i]), max(int(edges[i]) + 1, int(edges[i + 1]))) for i in range(32)]
        self.thread = threading.Thread(target=self.run, daemon=True, name="tspotify-audio-spectrum")
        self.thread.start()

    def update(self, data):
        if not self.enabled or self.stop.is_set():
            return
        samples = np.asarray(data, dtype=np.float32)
        if samples.ndim > 1:
            samples = samples.mean(axis=1)
        if len(samples) != self.n:
            return
        bins = np.abs(np.fft.rfft(samples * self.window)) / self.n
        peaks = np.array([bins[lo:hi].max(initial=0) for lo, hi in self.bands])
        db = 20 * np.log10(np.maximum(peaks, 1e-8))
        self.bars = np.clip((db + 74) / 65, 0, 1).tolist()
        if getattr(self, "_diagnostic_path", None) is not None:
            try:
                with self._diagnostic_path.open("a", encoding="utf-8") as handle:
                    json.dump(
                        {"time": time.time(), "rms": float(np.sqrt(np.mean(samples * samples))),
                         "bars": [round(float(value), 6) for value in self.bars]},
                        handle,
                    )
                    handle.write("\n")
            except OSError:
                pass

    def stop_capture(self):
        with self.capture_lock:
            process, self.process = self.process, None
            if process:
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait(timeout=2)
                if process.stdout:
                    process.stdout.close()
        self.bars = [0.0] * 32

    def capture_linux(self):
        target, checked, buffer = None, 0.0, bytearray()
        while not self.stop.is_set():
            if time.monotonic() >= checked:
                desired = None
                if not self.source():
                    self.status = "внешний Spotify · аудиопоток недоступен"
                elif not self.enabled:
                    self.status = "выключен"
                else:
                    try:
                        desired = spotify_capture_target()
                        self.status = "только Spotify" if desired else "ожидаю поток Spotify"
                    except (OSError, ValueError, subprocess.SubprocessError):
                        self.status = "поток Spotify недоступен"
                if desired != target or (self.process and self.process.poll() is not None):
                    self.stop_capture()
                    target, buffer = desired, bytearray()
                    if target:
                        with self.capture_lock:
                            if self.stop.is_set():
                                return
                            self.process = subprocess.Popen(
                                [
                                    "parec",
                                    "--monitor-stream=" + str(target[0]),
                                    "--device=" + target[1],
                                    "--format=float32le",
                                    "--rate=32000",
                                    "--channels=1",
                                    "--latency-msec=60",
                                ],
                                stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL,
                            )
                checked = time.monotonic() + 1
            process = self.process
            if not process or process.poll() is not None:
                self.bars = [0.0] * 32
                self.stop.wait(0.2)
                continue
            try:
                readable, _, _ = select.select([process.stdout], [], [], 0.2)
                if not readable:
                    continue
                data = os.read(process.stdout.fileno(), self.n * 4)
                if not data:
                    self.stop_capture()
                    target = None
                    self.stop.wait(0.5)
                    continue
                buffer.extend(data)
                while len(buffer) >= self.n * 4:
                    frame = bytes(buffer[: self.n * 4])
                    del buffer[: self.n * 4]
                    self.update(np.frombuffer(frame, dtype="<f4"))
            except (OSError, ValueError):
                if not self.stop.is_set():
                    self.stop_capture()
                    target = None

    def capture_dedicated_loopback(self):
        if platform.system() == "Windows" and os.environ.get("TSPOTIFY_NATIVE_PCM", "0") == "1":
            self.capture_native_pcm()
            return
        # A default speaker loopback contains every system sound. It is not a
        # Spotify spectrum and must never be presented as one. Prefer an
        # explicitly configured channel, otherwise accept only a loopback
        # device whose name identifies Spotify/tSpotify.
        configured = os.environ.get("TSPOTIFY_SPOTIFY_LOOPBACK")
        if not configured:
            try:
                import soundcard as sc
                candidates = sc.all_microphones(include_loopback=True)
            except (ImportError, OSError, RuntimeError):
                self.status = "нужен отдельный канал Spotify · TSPOTIFY_SPOTIFY_LOOPBACK"
                return
            device = next(
                (
                    item
                    for item in candidates
                    if any(
                        marker in (item.name or "").casefold()
                        for marker in ("spotify", "tspotify")
                    )
                ),
                None,
            )
            if device is None:
                self.status = "нужен отдельный канал Spotify · TSPOTIFY_SPOTIFY_LOOPBACK"
                return
            configured = device.name
        else:
            try:
                import soundcard as sc
                candidates = sc.all_microphones(include_loopback=True)
            except (ImportError, OSError, RuntimeError):
                self.status = "loopback Spotify недоступен"
                return
            device = next((item for item in candidates if configured in (item.name, str(item.id))), None)
        if device is None:
            self.status = "loopback Spotify недоступен"
            return
        while not self.stop.is_set():
            if not self.source() or not self.enabled:
                self.bars = [0.0] * 32
                self.status = "ожидаю локальный поток Spotify"
                self.stop.wait(0.5)
                continue
            self.status = "Spotify loopback" if configured else "системный loopback"
            with device.recorder(samplerate=32000, channels=2, blocksize=self.n) as recorder:
                while not self.stop.is_set() and self.source() and self.enabled:
                    self.update(recorder.record(numframes=self.n))

    def capture_native_pcm(self):
        """Read only go-librespot's decoded PCM, and feed playback + FFT."""
        try:
            import soundcard as sc
            speaker = sc.default_speaker()
        except (ImportError, OSError, RuntimeError):
            self.status = "native PCM недоступен"
            return
        pipe = _WindowsPcmPipe(native_pcm_pipe_name())
        self.status = "ожидаю native PCM Spotify"
        try:
            # The reader thread starts before the first track is requested;
            # wait for go-librespot to create this process-scoped pipe instead
            # of treating the normal pre-playback race as a fatal failure.
            while not self.stop.is_set() and self.source() and self.enabled:
                try:
                    pipe.open()
                    break
                except OSError:
                    self.stop.wait(0.1)
            if not pipe.handle:
                return
            self.status = "Spotify native PCM"
            buffer = bytearray()
            with speaker.player(samplerate=44100, channels=2, blocksize=self.n) as player:
                while not self.stop.is_set() and self.source() and self.enabled:
                    data = pipe.read(self.n * 2 * 4)
                    if not data:
                        break
                    buffer.extend(data)
                    while len(buffer) >= self.n * 2 * 4:
                        frame = bytes(buffer[: self.n * 2 * 4])
                        del buffer[: self.n * 2 * 4]
                        samples = np.frombuffer(frame, dtype="<f4").reshape(-1, 2)
                        player.play(samples)
                        self.update(samples)
        except (OSError, RuntimeError, ValueError):
            self.status = "native PCM Spotify недоступен"
        finally:
            pipe.close()

    def run(self):
        try:
            if platform.system() == "Linux" and shutil.which("parec") and shutil.which("pactl"):
                self.capture_linux()
            elif platform.system() == "Windows" and os.environ.get("TSPOTIFY_NATIVE_PCM", "0") == "1":
                # The integrated go-librespot backend exposes this process's
                # decoded PCM through the per-process named pipe.  Do not
                # silently fall back to a system/dedicated loopback here:
                # that would mix unrelated audio and cannot prove tSpotify's
                # own spectrum.
                self.capture_native_pcm()
            else:
                self.capture_dedicated_loopback()
        except (ImportError, OSError, RuntimeError, subprocess.SubprocessError):
            self.status = "захват Spotify недоступен · музыка работает без спектра"
        finally:
            self.stop_capture()

    def close(self):
        self.stop.set()
        self.stop_capture()
        self.thread.join(timeout=3)
