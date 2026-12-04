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


def test_new_profile_keeps_zeroconf_available_for_explicit_native_pairing(monkeypatch, tmp_path):
    monkeypatch.setenv("TSPOTIFY_GOLIBRESPOT_PROFILE", str(tmp_path / "profile"))
    backend = GoLibrespotBackend()

    profile = backend._config()
    config = (profile / "config.yml").read_text(encoding="utf-8")

    assert "zeroconf_enabled: true" in config
    assert "zeroconf_port: 0" in config
    assert "credentials:\n  type: interactive" in config


def test_existing_interactive_profile_gets_dedicated_callback_port(monkeypatch, tmp_path):
    profile = tmp_path / "profile"
    profile.mkdir()
    (profile / "config.yml").write_text(
        "credentials:\n  type: interactive\n", encoding="utf-8"
    )
    monkeypatch.setenv("TSPOTIFY_GOLIBRESPOT_PROFILE", str(profile))

    GoLibrespotBackend()._config()
    config = (profile / "config.yml").read_text(encoding="utf-8")

    assert "interactive:\n    callback_port: 8988" in config


def test_existing_profile_gets_native_fallback_without_rewriting_credentials(monkeypatch, tmp_path):
    profile = tmp_path / "profile"
    profile.mkdir()
    original = "# user profile\ncredentials:\n  type: spotify_token\n  token: keep-me\n"
    (profile / "config.yml").write_text(original, encoding="utf-8")
    monkeypatch.setenv("TSPOTIFY_GOLIBRESPOT_PROFILE", str(profile))

    backend = GoLibrespotBackend()
    backend._config()
    config = (profile / "config.yml").read_text(encoding="utf-8")

    assert config.startswith("# user profile\ncredentials:\n")
    assert "zeroconf_enabled: true" in config
    assert "audio_backend: wasapi" in config
    assert "  token: keep-me" in config


def test_pairing_readiness_respects_explicit_zeroconf_disable(tmp_path):
    profile = tmp_path / "profile"
    profile.mkdir()
    (profile / "config.yml").write_text("zeroconf_enabled: false\n", encoding="utf-8")

    assert not GoLibrespotBackend._zeroconf_enabled(profile)


def test_ready_uses_non_blocking_auth_code_probe(monkeypatch):
    backend = GoLibrespotBackend()
    backend.process = object()
    monkeypatch.setattr(backend, "alive", lambda: True)
    paths = []

    def probe(path):
        paths.append(path)
        return {}

    monkeypatch.setattr(backend, "_get", probe)

    assert backend.ready()
    assert paths == ["/auth/code"]
