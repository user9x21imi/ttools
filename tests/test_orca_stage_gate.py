import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

FILE = Path(__file__).resolve().parents[1] / ".codex/hooks/orca_stage_gate.py"
SPEC = importlib.util.spec_from_file_location("orca_stage_gate", FILE)
gate = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gate)

class GateTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.base = self.root / "artifacts/orca-stage-gate"
        self.base.mkdir(parents=True)
        self.spec = self.base / "test-session.json"
        self.write_spec()

    def write_spec(self, stage_two="phase-two.txt", expiry=1100):
        self.spec.write_text(json.dumps({"expires_unix": expiry, "stages": [
            {"id": "repair", "file": "phase-one.txt", "sha256": hashlib.sha256(b"repaired").hexdigest()},
            {"id": "integration", "file": stage_two, "sha256": hashlib.sha256(b"integrated").hexdigest()},
        ]}), encoding="utf-8")

    def test_bad_first_attempt_can_recover_and_then_requires_integration(self):
        one, two = self.root / "phase-one.txt", self.root / "phase-two.txt"
        one.write_bytes(b"broken")
        first = gate.stop(self.root, "test-session", now=1000)
        self.assertEqual(first["decision"], "block")
        self.assertIn("repair (mismatch)", first["reason"])
        one.write_bytes(b"repaired")
        second = gate.stop(self.root, "test-session", active=True, now=1000)
        self.assertEqual(second["decision"], "block")
        self.assertNotIn("repair (", second["reason"])
        self.assertIn("integration (missing)", second["reason"])
        two.write_bytes(b"integrated")
        self.assertEqual(gate.stop(self.root, "test-session", active=True, now=1000), {})

    def test_stalled_work_does_not_loop_forever(self):
        for expected in [True, True, False]:
            result = gate.stop(self.root, "test-session", now=1000)
            self.assertEqual(result.get("decision") == "block", expected)
        self.assertIn("NOT passed", result["systemMessage"])

    def test_other_session_and_expired_scope_are_not_blocked(self):
        self.assertEqual(gate.stop(self.root, "some-other-session", now=1000), {})
        self.assertEqual(gate.stop(self.root, "test-session", now=1101), {})

    def test_evidence_cannot_escape_repository(self):
        self.write_spec(stage_two="../outside.txt")
        self.assertIn("invalid", gate.stop(self.root, "test-session", now=1000)["systemMessage"])

if __name__ == "__main__":
    unittest.main()
