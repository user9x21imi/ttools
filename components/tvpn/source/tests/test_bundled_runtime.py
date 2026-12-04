"""Reject corrupt binaries and unlisted material before packaging VPN runtime."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]
spec = importlib.util.spec_from_file_location('vpn_runtime_test', ROOT/'tools/download_windows_vpn.py')
runtime = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runtime)


class RuntimeInventoryTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.directory = self.root/'runtime'
        self.directory.mkdir()
        self.spec = {'installer':'engine.msi', 'files':{'engine.msi':{'sha256':hashlib.sha256(b'original').hexdigest()}}}
        self.specpath = self.root/'runtime.json'
        self.specpath.write_text(json.dumps(self.spec), encoding='utf-8')
        (self.directory/'engine.msi').write_bytes(b'original')
        license = self.root/'components/tvpn/source/licenses/OpenVPN-Windows-LICENSE.txt'
        license.parent.mkdir(parents=True)
        license.write_bytes(b'upstream license')
        (self.directory/license.name).write_bytes(license.read_bytes())
        (self.directory/'provenance.json').write_text(json.dumps(self.spec), encoding='utf-8')
        for name,value in [('ROOT', self.root), ('SPEC', self.specpath)]:
            patcher=patch.object(runtime,name,value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_accepts_complete_pinned_runtime(self):
        self.assertEqual(runtime.verify_runtime(self.directory), self.spec)

    def test_corrupt_engine_is_rejected(self):
        (self.directory/'engine.msi').write_bytes(b'replaced')
        with self.assertRaisesRegex(RuntimeError, 'corrupt'):
            runtime.verify_runtime(self.directory)

    def test_unlisted_credentials_cannot_enter_distributable(self):
        (self.directory/'client.pem').write_bytes(b'must never ship')
        with self.assertRaisesRegex(RuntimeError, 'inventory'):
            runtime.verify_runtime(self.directory)

    def test_missing_license_is_rejected(self):
        (self.directory/'OpenVPN-Windows-LICENSE.txt').unlink()
        with self.assertRaises(RuntimeError):
            runtime.verify_runtime(self.directory)


if __name__ == '__main__':
    unittest.main()
