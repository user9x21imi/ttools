"""Exercise the real Windows terminal UI with private, account-free demo data."""

from concurrent.futures import Future, TimeoutError
import os
import sys
from threading import Thread
import time

import pytest

try:
    from winpty import PtyProcess
except ImportError:
    PtyProcess = None


def test_normal_launch(tmp_path):
    if PtyProcess is None:
        pytest.skip("Windows PTY backend is unavailable")

    env = dict(os.environ, TTOOLS_AUTOUPDATE="0")
    env.pop("TSPOTIFY_INSTALL_PREFIX", None)
    for key in ("TSPOTIFY_CONFIG_DIR", "TSPOTIFY_CACHE_DIR", "TSPOTIFY_DATA_DIR"):
        directory = tmp_path / key.lower()
        directory.mkdir()
        env[key] = str(directory)

    proc = PtyProcess.spawn(
        [sys.executable, "-m", "tspotify", "--demo"],
        env=env,
        dimensions=(40, 120),
    )
    intro = Future()
    main_screen = Future()
    chunks = []

    def read_terminal():
        output = ""
        try:
            while True:
                chunk = proc.read(4096)
                chunks.append(chunk)
                if main_screen.done():
                    continue
                output += chunk
                if (not intro.done() and "tspotify" in output and "SYSTEM" in output
                        and any("⠁" <= char <= "⣿" for char in output)):
                    intro.set_result(True)
                if "DEMO / NO AUDIO" in output:
                    main_screen.set_result(True)
        except EOFError:
            if not intro.done():
                intro.set_result(False)
        except Exception as error:
            if not intro.done():
                intro.set_exception(error)

    reader = Thread(target=read_terminal, daemon=True)
    reader.start()
    try:
        try:
            started = intro.result(timeout=10)
        except TimeoutError:
            started = False
        assert started, f"Spotify intro did not render: {''.join(chunks)[-1000:]!r}"
        assert proc.isalive(), "Spotify exited before receiving Ctrl+Q"
        assert main_screen.result(timeout=5), "Spotify did not render its main screen"
        # Allow the short input-suppression window after the intro to expire.
        time.sleep(0.2)
        proc.write("\x11")
        deadline = time.monotonic() + 5
        while proc.isalive() and time.monotonic() < deadline:
            time.sleep(0.05)
        assert not proc.isalive(), "Demo UI did not exit after Ctrl+Q"
        assert proc.exitstatus == 0
    finally:
        if proc.isalive():
            proc.terminate(force=True)
        reader.join(timeout=2)
    assert "_render_grid" not in "".join(chunks)
