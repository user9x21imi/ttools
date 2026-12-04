"""Opt-in Codex Stop gate. Read only declared local evidence; never execute task input."""
import hashlib
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIMIT = 2_000_000
ID = re.compile(r"[A-Za-z0-9_-]{1,80}\Z")
SHA = re.compile(r"[0-9a-f]{64}\Z")

def inside(base, path):
    path = (base / path).resolve()
    if not path.is_relative_to(base):
        raise ValueError("path outside gate scope")
    return path

def read_json(path, limit=64_000):
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("oversized JSON")
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("JSON object required")
    return data

def evaluate(root, session, now=None):
    if not isinstance(session, str) or not ID.fullmatch(session):
        raise ValueError("invalid session ID")
    base = inside(root, "artifacts/orca-stage-gate")
    spec = inside(base, session + ".json")
    if not spec.is_file():
        return None
    data = read_json(spec)
    now = time.time() if now is None else now
    expiry = data.get("expires_unix")
    if type(expiry) is not int or not now < expiry <= now + 86400:
        return None
    checks = data.get("stages")
    if not isinstance(checks, list) or not 1 <= len(checks) <= 16:
        raise ValueError("1 to 16 stages required")
    results = {}
    for check in checks:
        if not isinstance(check, dict):
            raise ValueError("invalid stage")
        name, file, digest = (check.get(k) for k in ("id", "file", "sha256"))
        if not isinstance(name, str) or not ID.fullmatch(name) or name in results:
            raise ValueError("invalid or duplicate stage ID")
        if not isinstance(file, str) or len(file) > 400 or not isinstance(digest, str) or not SHA.fullmatch(digest):
            raise ValueError("stage needs a file and an expected SHA-256")
        proof = inside(root, file)
        try:
            if not proof.is_file():
                results[name] = "missing"
                continue
            with proof.open("rb") as stream:
                raw = stream.read(LIMIT + 1)
            results[name] = "pass" if len(raw) <= LIMIT and hashlib.sha256(raw).hexdigest() == digest else "mismatch"
        except OSError:
            results[name] = "unreadable"
    return spec, results

def stop(root, session, active=False, now=None):
    try:
        monitored = evaluate(root, session, now)
    except (ValueError, OSError, RuntimeError) as error:
        return {"systemMessage": f"Orca acceptance configuration invalid; result is UNVERIFIED ({type(error).__name__})."}
    if monitored is None:
        return {}
    spec, results = monitored
    pending = [f"{key} ({value})" for key, value in results.items() if value != "pass"]
    if not pending:
        return {}
    fingerprint = hashlib.sha256(spec.read_bytes()).hexdigest()
    state = inside(spec.parent, spec.stem + ".state.json")
    try:
        old = read_json(state) if state.is_file() else {}
    except (ValueError, OSError):
        old = {}
    same_plan = old.get("fingerprint") == fingerprint
    total = min(8, int(old.get("total", 0))) if same_plan and type(old.get("total")) is int else 0
    repeats = min(2, int(old.get("repeats", 0))) + 1 if same_plan and old.get("results") == results and type(old.get("repeats")) is int else 0
    if total >= 8 or repeats >= 2 or (active and not old):
        return {"systemMessage": "Orca acceptance is NOT passed. Automatic recovery stopped; preserve evidence and report exact blockers: " + ", ".join(pending)}
    next_state = {"fingerprint": fingerprint, "results": results, "total": total + 1, "repeats": repeats}
    try:
        temp = inside(spec.parent, state.name + ".tmp")
        temp.write_text(json.dumps(next_state), encoding="utf-8")
        temp.replace(state)
    except OSError:
        return {"systemMessage": "Orca acceptance is UNVERIFIED: could not safely record bounded recovery."}
    return {"decision": "block", "reason": "Acceptance evidence is incomplete: " + ", ".join(pending) +
        ". Do not deliver a final report yet. Diagnose the earliest failed stage, attempt a justified reversible fix, re-run its verification, and proceed to remaining independent stages. Do not edit the acceptance specification or invent evidence. Respect user approvals, cancellations, quotas and scope. If an external step is mandatory, do all independent work and report the exact blocker rather than claiming success."}

def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--verify":
        try:
            checked = evaluate(ROOT, sys.argv[2])
        except (ValueError, OSError, RuntimeError):
            checked = None
        results = checked[1] if checked else {}
        ok = bool(results) and all(v == "pass" for v in results.values())
        print(json.dumps({"accepted": ok, "stages": results}))
        return 0 if ok else 1
    try:
        event = json.load(sys.stdin)
        outcome = stop(ROOT, event.get("session_id"), event.get("stop_hook_active") is True) if event.get("hook_event_name") == "Stop" else {}
    except (ValueError, OSError, AttributeError, RuntimeError):
        outcome = {"systemMessage": "Orca acceptance could not be verified; do not mark the stage accepted."}
    print(json.dumps(outcome))
    return 0

if __name__ == "__main__":
    sys.exit(main())
