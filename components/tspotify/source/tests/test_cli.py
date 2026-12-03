import pytest

from tspotify import cli


def test_doctor_does_not_print_credentials(capsys, monkeypatch):
    monkeypatch.setattr(cli, "engine_path", lambda install=False: None)
    cli.main(["doctor"])
    output = capsys.readouterr().out
    assert "Version:" in output and "Login:" in output
    assert "access_token" not in output


def test_playback_login_backs_up_native_credentials_only(tmp_path, monkeypatch):
    from tspotify import paths

    native = tmp_path / "credentials.json"
    native.write_text('{"username":"user","auth_data":"private"}', encoding="utf-8")
    token = tmp_path / "web-token.json"
    token.write_text('{"access_token":"private"}', encoding="utf-8")
    monkeypatch.setattr(paths, "BACKEND_CACHE", tmp_path)
    monkeypatch.setattr(paths, "prepare", lambda: None)

    class FakeBackend:
        def __init__(self, **kwargs): pass
        def start(self, quiet=False): pass
        def close(self): pass

    monkeypatch.setattr(cli, "Backend", FakeBackend)
    cli.playback_login()
    assert not native.exists()
    assert list(tmp_path.glob("credentials.json.previous-*"))
    assert token.read_text(encoding="utf-8") == '{"access_token":"private"}'


def test_playback_login_restores_native_credentials_when_flow_fails(tmp_path, monkeypatch):
    from tspotify import paths

    native = tmp_path / "credentials.json"
    native.write_text('{"auth_data":"private"}', encoding="utf-8")
    monkeypatch.setattr(paths, "BACKEND_CACHE", tmp_path)
    monkeypatch.setattr(paths, "prepare", lambda: None)

    class FailedBackend:
        def __init__(self, **kwargs): pass
        def start(self, quiet=False): raise RuntimeError("AP unavailable")
        def close(self): pass

    monkeypatch.setattr(cli, "Backend", FailedBackend)
    with pytest.raises(RuntimeError, match="AP unavailable"):
        cli.playback_login()
    assert native.exists()


def test_engine_is_stopped_when_frontend_initialization_fails(monkeypatch):
    calls = []

    class API:
        external = False

        def select_device(self, *args):
            return None

        def control(self, *args):
            return "paused"

        def close(self):
            calls.append("api-close")

    class Engine:
        def __init__(self, **kwargs):
            calls.append(("engine", kwargs["muted"]))

        def start(self, *, quiet=False):
            calls.append("start")

        def close(self):
            calls.append("engine-close")

    monkeypatch.setattr(cli.auth, "access_token", lambda: "fake")
    monkeypatch.setattr(cli, "Spotify", API)
    monkeypatch.setattr(cli, "Backend", Engine)
    import curses

    def failure(*args):
        raise RuntimeError("fake display unavailable")

    monkeypatch.setattr(curses, "wrapper", failure)
    with pytest.raises(SystemExit) as error:
        cli.main(["--muted", "--device", "integrated", "--no-splash"])
    assert error.value.code == 1
    assert ("engine", True) in calls and calls[-2:] == ["engine-close", "api-close"]


def test_existing_desktop_device_does_not_start_an_integrated_audio_engine(monkeypatch):
    calls = []

    class API:
        external = True
        backend = None

        def select_device(self, *args):
            return {"name": "Desktop Spotify"}

        def close(self):
            calls.append("closed")

    monkeypatch.setattr(cli.auth, "access_token", lambda: "fake")
    monkeypatch.setattr(cli, "Spotify", API)
    monkeypatch.setattr(cli, "Backend", lambda **kwargs: pytest.fail("must not start another player"))
    import curses

    monkeypatch.setattr(curses, "wrapper", lambda fn: None)
    cli.main(["--no-splash"])
    assert calls == ["closed"]
