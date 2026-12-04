from pathlib import Path

from tspotify.go_backend import GoLibrespotBackend


def test_explicit_runtime_override_is_used(monkeypatch, tmp_path):
    binary = tmp_path / "go-librespot.exe"
    dlls = tmp_path / "dlls"
    binary.write_bytes(b"runtime")
    dlls.mkdir()
    monkeypatch.setenv("TSPOTIFY_GOLIBRESPOT", str(binary))
    monkeypatch.setenv("TSPOTIFY_GOLIBRESPOT_DLL_DIR", str(dlls))

    found, found_dlls = GoLibrespotBackend.runtime_path()

    assert found == binary
    assert found_dlls == dlls


def test_missing_override_falls_back_to_bundled_runtime(monkeypatch, tmp_path):
    monkeypatch.setenv("TSPOTIFY_GOLIBRESPOT", str(tmp_path / "missing.exe"))
    monkeypatch.setenv("TSPOTIFY_INSTALL_PREFIX", str(tmp_path / "missing-prefix"))

    found, _ = GoLibrespotBackend.runtime_path()

    assert found is not None
    assert found.name == "go-librespot.exe"
    assert "windows-go-librespot" in str(found)


def test_login5_service_unavailable_does_not_request_reauthorization():
    backend = GoLibrespotBackend()

    backend._handle_line("ERROR login5: Service unavailable (503)")

    assert backend.connection_error
    assert "login5/AP" in backend.connection_error
    assert not backend.playback_authorization_required
    assert backend.authorization_url is None


def test_invalid_login5_credentials_request_reauthorization():
    backend = GoLibrespotBackend()

    backend._handle_line("ERROR login5 failed: INVALID_CREDENTIALS")

    assert backend.playback_authorization_required
    assert "авторизац" in backend.connection_error
