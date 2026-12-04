"""Validate the pinned, bundled Windows VPN runtime before release packaging."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "components" / "tvpn" / "source" / "platforms" / "windows" / "runtime.json"


def verify_runtime(directory: Path):
    directory = Path(directory)
    if not directory.is_dir():
        raise RuntimeError("VPN runtime directory is missing")
    spec = json.loads(SPEC.read_text(encoding="utf-8")) if SPEC.exists() else {}
    files = spec.get("files", {})
    if not files:
        raise RuntimeError("VPN runtime inventory is missing")
    expected = set(files) | {"provenance.json", "OpenVPN-Windows-LICENSE.txt"}
    actual = {p.name for p in directory.iterdir() if p.is_file()}
    unexpected = actual - expected
    if unexpected:
        raise RuntimeError("runtime inventory contains unlisted files: " + ", ".join(sorted(unexpected)))
    for name, metadata in files.items():
        path = directory / name
        if not path.is_file():
            raise RuntimeError(f"runtime file is missing: {name}")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest.lower() != str(metadata.get("sha256", "")).lower():
            raise RuntimeError(f"runtime file is corrupt: {name}")
    license_path = directory / "OpenVPN-Windows-LICENSE.txt"
    if not license_path.is_file():
        raise RuntimeError("OpenVPN Windows license is missing")
    return spec


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path, default=ROOT / "components/tvpn/runtime/windows", nargs="?")
    args = parser.parse_args()
    verify_runtime(args.directory)
    print("Windows VPN runtime verified")
