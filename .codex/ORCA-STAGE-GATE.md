# Orca stage completion gate (Codex in tTools)

This is opt-in per Codex session, not a global permission change. The repository declares an official synchronous Codex Stop hook. Review and trust its current command in Codex before relying on automatic continuation; do not bypass hook trust. OpenCode and other Orca engines do not run Codex hooks.

Before an acceptance run, the coordinator creates `artifacts/orca-stage-gate/<Codex-session-id>.json` with `expires_unix` (within the next 24 hours) and 1–16 distinct `stages`. Each stage specifies `id`, a repository-relative evidence `file`, and its expected lowercase `sha256`. Use deterministic independent evidence such as golden fixtures or verifier outputs whose expected bytes are controlled by the coordinator. Never instruct a worker to edit the spec. For non-deterministic product criteria, use the actual verifier independently; do not treat a worker-written PASS string or artifact hash alone as product acceptance.

A stopped turn is not proof of completion. Run `py -3 .codex/hooks/orca_stage_gate.py --verify <Codex-session-id>` from the repository root before marking the tracked task accepted. It returns nonzero on missing, expired, wrong or partial evidence. The Stop hook can return an automatic continuation only for tasks with a current specification; it asks Codex to fix the earliest failure and continue independent work. The bounded recovery stops after repeated identical evidence or eight continuation requests without granting acceptance. Explicit cancellation, quota, approvals and verified external dependencies are not bypassed.

For non-Codex Workers, use the same coordinator-side acceptance command and Orca's own supervised Dispatch follow-up mechanism (rather than treating a stopped terminal or a worker's self-report as acceptance). Do not send duplicate follow-ups on unverified liveness. After evidence passes, summarize the original fault, the actual fix, and the final verification together.

Regression: `py -3 tests/test_orca_stage_gate.py`.
