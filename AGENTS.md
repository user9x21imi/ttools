# TTools — Orca / Codex / OpenCode operating contract

Scope: the entire `user9x21imi/ttools` repository and every agent session started for it through Orca. This is a persistent project policy, not a claim that the runtime is already configured. Apply the rules according to the actual agent's role, not the name of the chat.

## 1. Non-negotiable roles

- **Codex = Master / developer / architect / integrator.** Codex coordinates the project and may independently inspect, design, edit, test, build, install, review and integrate product code. Workers are an additional resource, never a prerequisite for progress.
- **Orca = the only agent orchestration layer.** Use its installed, documented worker lifecycle and messaging. Do not start Codex subagents, launch OpenCode directly as a separate orchestration mechanism, create another control hub, or use a custom scheduler in place of Orca.
- **OpenCode = optional implementation worker.** When an eligible free Worker is available, use it through Orca for independent research, implementation, review and testing. Workers may not spawn other agents or recursively orchestrate. Codex may perform product work directly when Workers are unavailable, quota-limited, rejected, or slower than the task requires.
- Do not use paid or unknown-price models, local inference (including Strata/Ollama/llama.cpp), or hidden model routers. OpenCode quota exhaustion is never a product blocker; continue with Codex or another eligible free Worker.
- The owner's explicit instructions govern scope and approvals. A rejected Worker result, technical error, or intermediate report is not completion; Codex must correct it and continue until acceptance or all justified alternatives are exhausted.

## 2. Current phase: Windows local only

The owner has deliberately removed SSH infrastructure. For the current acceptance phase, use **local Windows Orca environments only**. SSH, remote hosts, SteamOS/macOS workers, remote registration, VPN changes and cross-device infrastructure are out of scope. Do not reinstall, probe, repair, reconfigure or wait on them. Cloud model inference from the local OpenCode process is required; local execution of the worker is not local inference.

The repository remains cross-platform. Do not remove platform support, and distinguish Windows verification from unverified Linux/macOS behavior. Remote execution may be enabled in a separate task only after the owner explicitly opens that phase. No assumed SSH connection is a current dependency.

## 3. Orca worker lifecycle

- Resolve the actual Orca executable/command from the current Orca environment; prefer `ORCA_CLI_COMMAND` if available. On Windows prefer the real executable over an incompatible shell wrapper. Obtain exact syntax from the installed version's help or orchestration skill. Never invent options, IDs or commands.
- At initial setup or after a runtime/configuration change, check Orca status, installed agent IDs and registered repositories. Previously observed: Orca 1.4.282, runtime `ready`, agents `opencode` and `opencode2` (then default). These are historical hints, not current facts. Example discovery commands to verify against installed help: `orca status --json`, `orca agent installed --json`, `orca repo list --json`; consult the orchestration skill (e.g. `orca skills get orchestration --full` if supported).
- Dispatch using Orca's orchestration worker-start flow with the verified OpenCode agent, local environment, actual worktree and a self-contained task specification. Where supported, explicitly select the verified model/profile and record the actual effective selection. Prefer `opencode2` only if discovery confirms it is a suitable OpenCode worker.
- Read progress/results and steer using Orca's documented worker read/send/wait mechanisms. Respect recovery requests and worker IDs; do not blindly relaunch on timeout. A queued or started worker is not a completed worker.
- Each task specifies scope, allowed paths, expected output, acceptance checks, relevant platform, Git/commit policy and evidence to return. Use isolated worktrees for independent edits; serialize overlapping changes. Codex may integrate directly when no suitable Worker is available.
- Start only as many workers as useful for independent work and available provider quota. Avoid duplicate jobs, unnecessary agents, and concurrency against an exhausted shared quota. Use the same worker for a focused correction where safe; use a different worker/model for independent high-risk review where available.

## 4. Conserve Codex tokens by default

- Perform full infrastructure/model/fallback discovery once per configuration epoch (initial setup or actual change), not for every product task. Reuse compact, non-secret verified inventory and status; refresh only when stale, when a provider/model fails, or when the configuration changes. A worker validates its effective model and task-specific context before implementation.
- Delegate repository exploration, long logs, research, diagnostics and review to OpenCode when useful. Codex may perform product implementation, tests, builds and integration directly when that is faster or Workers are unavailable.
- No continuous tight polling, repetitive health checks, speculative debugging by Codex, unnecessary context replay, or re-running successful checks. Use Orca's event/wait or reasonable bounded polling mechanism as supported. Continue independent work while another worker is blocked.
- Use small, self-contained task specifications and compact worker reports. Escalate from a small task to a larger one only when needed. Preserve task checkpoints and resume instead of restarting implementation after model changes.
- Initial verification is mandatory; once accepted, do not repeat it for routine work without a concrete reason. Do not treat Worker quota as a product blocker; preserve a checkpoint and continue with Codex.

## 5. Model discovery and free-only eligibility

The real OpenCode runtime in the local worker checkout is authoritative. Previously observed OpenCode version: 2.4.2; fallback plugin: `opencode-auto-fallback` 0.4.61. Check installed versions and supported commands, for example `opencode --version`, `opencode models`, and supported config/agent/plugin inspection commands. Verify the actual loaded configuration and effective model; sanitize outputs before reporting.

A candidate is eligible only when all of the following hold:

1. Its exact concrete ID exists in the current effective OpenCode model catalog and the provider is connected/available.
2. Current authoritative provider pricing or trusted billing/configuration evidence confirms that this exact route costs the owner nothing for this use, with no paid spillover, BYOK or automatic paid upgrade. A `:free` suffix or historical name alone is insufficient. Do not bypass provider limits or create accounts/credentials.
3. It satisfies the task's tool/function calling, code, context and other necessary capabilities. For a newly selected route, use a small non-destructive probe as needed; do not spend quota probing every candidate on every task. A known exhausted route is not probed repeatedly.
4. It is not a hidden router, wildcard or alias that may conceal the actual model/provider. Reject `kilo/kilo-auto/free`, `kilo/openrouter/free`, local/Strata and other opaque or paid routes.

Record verified model IDs, provider, free-status evidence, eligibility, capabilities and quota/cooldown information without secrets. Skip an unverified candidate individually; do not block other verified models because one candidate or quota endpoint is unknown. A missing quota counter alone is not proof of unavailability when free billing and actual route are verified; handle runtime quota responses normally. If no eligible route remains, report `BLOCKED_NO_VERIFIED_FREE_MODEL`.

## 6. Concrete difficulty routing

These IDs are an inventory snapshot from 2026-11-30, not current availability guarantees. Priority is an initial capability/size heuristic, **not a benchmark or measured quality ranking**; actual verified tool reliability, context, task results and provider health override the order. Prefer providers with independent quota pools when switching. Never force a smaller model onto a task that exceeds its capabilities.

### S0 — trivial edits, small documentation, simple test repair

Initial order (fast/low-cost in time; all routes must be free):

1. `opencode/nemotron-3.5-lightning-free`
2. `kilo/nvidia/nemotron-3.5-lightning:free`
3. `opencode/mimo-v2.6-flash-free`
4. `opencode/deepseek-v4.1-flash-free`
5. `opencode/hy4-flash-free`
6. Other eligible S0/S1 models; `kilo/liquid/lfm-3-1.7b:free` only for very narrow work after a tool-capability check, never as the default developer.

### S1 — localized implementation, component bugs, ordinary tests

1. `opencode/deepseek-v4.1-flash-free`
2. `opencode/mimo-v2.6-flash-free`
3. `opencode/nemotron-3.5-super-vl-free`
4. `kilo/nvidia/nemotron-3.5-super-vl:free`
5. `opencode/flint-40b-free`
6. `kilo/recursive/flint-v1.0:free`
7. `kilo/baidu/ernie-5.5-flash-preview:free`
8. Other eligible models with verified coding and tool capability, including S2 candidates.

### S2 — multi-file changes, complex bugs, integration, platform-specific behavior

1. `kilo/nvidia/nemotron-3-ultra-550b-a55b:free`
2. `opencode/nemotron-3.5-super-vl-free`
3. `kilo/nvidia/nemotron-3.5-super-vl:free`
4. `opencode/deepseek-v4.1-flash-free`
5. `opencode/mimo-v2.6-flash-free`
6. Other verified candidates meeting the required coding, reasoning and context threshold (including the supplemental pool below). Prefer independent providers after shared-quota failure.

### S3 — architecture, difficult release failures, security-sensitive changes

Use the strongest verified S2-capable candidate for a narrowly scoped implementation/diagnostic pass, then an independent OpenCode review pass using a different eligible model where possible. Initial preference: Nemotron Ultra, Nemotron Super VL (verified route), DeepSeek V4.1 Flash, then MiMo V2.6 Flash if the task fits. Split the work into independently verifiable S1/S2 tasks where helpful. If independent review cannot run for lack of eligible quota, Codex performs the review directly and records that Worker review was unavailable.

### Supplemental candidate pool (not a mandatory downgrade path)

Evaluate these previously observed concrete IDs alongside the above for suitable classes; do not assume capability or rank from a preview/codename:

- `opencode/seaglass-alpha-free`
- `opencode/tidepool-alpha-free`
- `opencode/beam-free`
- `opencode/iceman-free`
- `kilo/nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free`
- `kilo/particle-ai/particle-1:free`

Include all newly discovered, explicitly verified concrete free models that satisfy the task. Re-rank based on recent worker evidence. Historical profiles `multi-agent`, `oc-review`, and `oc-local` are not model IDs. Do not use `oc-local`; do not use a recursively delegating profile. Choose or configure a single-agent OpenCode profile as described below.

## 7. Automatic switcher configuration and quota handling

**Standing authorization:** the owner authorizes the initial setup and ongoing maintenance of the free-only OpenCode fallback configuration and the necessary single-worker profile for this project. Codex orchestrates it; an OpenCode worker performs writes. The authorized scope is limited to the active switcher configuration and the minimum OpenCode profile/permission settings required to enforce this contract. No separate approval is needed for routine changes within that scope. Do not install other software, alter credentials, billing, SSH, VPN, global unrelated profiles, or disable security controls.

The historical plugin is `opencode-auto-fallback` v0.4.61. Its observed schema included `defaultFallback`, per-agent `fallback`, `cooldownMs`, `maxRetries`, logging and large-context options. Discover the installed schema and effective configuration path instead of assuming historical paths or option semantics. Check whether changes need a new session or service reload; do not disrupt unrelated active sessions.

Setup/maintenance worker requirements:

- Inspect the active plugin, loaded agent profile(s), fallback and overrides. Detect multiple switchers, implicit provider defaults, router aliases and any large-context route that could bypass the free-only list. Remove or disable prohibited routes in the project's effective configuration, without touching unrelated settings.
- Prefer isolated project/worker-profile configuration if supported. If the plugin only accepts a shared config, serialize configuration changes, check other running tasks and preserve unrelated profiles. Never race concurrent workers editing the same config.
- Back up original files locally with restricted access; never commit personal configuration, credentials or logs. Validate schema and exact model IDs, write atomically, reload only as necessary, confirm effective settings, and roll back on failed validation. Record the non-secret diff. No invented options or unsupported behavior.
- Build the primary and fallback chains from **all** currently eligible task-capable free concrete candidates, in preference order. Do not impose an arbitrary three-model cap. Deduplicate IDs and account for shared provider/account quota; skip already exhausted routes/pools until eligible again. Do not use a single global chain that allows S0-only models to receive S3 tasks.
- Configure at most one retry for genuinely transient failures before fallback, with verified semantics. Honor provider `Retry-After`, documented reset times and a conservative cooldown (at least 120 seconds for rate limits when no longer reset time is known; use longer cooldown for known daily quotas). Prevent rapid repeated calls across workers. Persistent or project-shared health state is preferred if supported; otherwise Orca tracks a compact session-level exclusion ledger.
- Validate that fallback never escapes the approved list, including default, large-context, provider and retry routes. If the installed plugin cannot express the necessary safeguards, use its supported subset plus Orca-controlled dispatch to another verified OpenCode worker from a checkpoint. Do not add a competing orchestrator, fake success, or allow an unverified/paid route.

Runtime failures:

| Failure | Required action |
| --- | --- |
| Explicit quota exhausted / daily limit / billing required | No blind retry. Quarantine the route and any proven shared quota pool until its reset; immediately select the next eligible route. |
| 429 or temporary rate limit | Respect Retry-After/reset; retry at most once only if appropriate, otherwise switch. |
| 500/502/503/504/529 or temporary upstream error | One bounded retry at most; cooldown then switch. |
| 401/402/403, invalid auth, disabled provider, model not found | Quarantine as appropriate; no repeated retry and no credential changes. |
| Context overflow or missing tools | Select a verified suitable concrete candidate or split task; do not fall back to an incapable model. |
| Compilation, tests, tool or implementation error | Diagnose/fix within OpenCode; do not switch just to hide a code failure. |

Every eligible distinct route can be attempted once per task sweep (apart from the single allowed transient retry). **No fixed candidate-count limit.** Keep exact attempted IDs, provider/shared-quota state and failure reasons; do not cycle indefinitely. On fallback, keep the same worktree and checkpoint. If the plugin cannot carry a session across a route failure, use Orca to resume or launch a replacement OpenCode worker with the compact task checkpoint. After all suitable routes are unavailable, record `FREE_CAPACITY_UNAVAILABLE` and continue product work with Codex. Resume Worker use when a verified free route becomes available; never invent reset times.

## 8. Initial acceptance: prove the local chain before product work

Run this once initially, and again only on material changes or a genuine regression. Codex may dispatch test workers via Orca; when Workers are unavailable, Codex performs the same non-secret checks directly. If the old configuration could silently charge money, do not start an unsafe model call; bootstrap a verified free explicit route with a documented safe isolated configuration or report the exact blocker. The owner may perform a one-time instruction-file install if a worker cannot safely bootstrap.

1. **Discovery:** confirm local Orca runtime and actual OpenCode worker ID; confirm exact current catalog, free route, active config/plugin and single-worker profile. Confirm no SSH dependence and no forbidden fallback route.
2. **Policy loading:** verify the root `AGENTS.md` is present in the actual worktree; check global and relevant nested instructions for conflicts. Start a fresh session and have Codex and OpenCode each report their respective role. Do not expose private system prompts or secrets.
3. **Real delegation:** When a free Worker is available, Codex starts a genuine OpenCode worker through Orca. If unavailable, Codex performs an equivalent deterministic local check and records the substitution. No product files are changed for this probe.
4. **Fallback:** verify the effective approved chain and prove a real first-to-second free-model transition using a supported controlled quota/error simulation or an actual observed limit. Validate preserved checkpoint and successful resumed output, exact model IDs and no prohibited routes. Do not manufacture a provider quota event, invalidate credentials, spend tokens deliberately exhausting quotas, or call a paid route. If only a mock/config validation is possible, label it accordingly and leave live fallback unverified.
5. **Parallelism:** dispatch two independent small workers if free quota permits, verify distinct task/worktree ownership and correct collection of both results. No SSH or remote machine tests.
6. **Quota conservation:** record which work came from Workers and which was performed by Codex. No paid or hidden-router route is allowed.
7. **Acceptance report:** PASS/FAIL/UNVERIFIED per item with actual worker IDs when Workers were used, selected models, sanitized evidence, fallback transitions and cleanup status. The chain is fully accepted only when actual delegation and required live fallback behavior are proven. Do not label it 100% operational based solely on config or a simulated transition. Fix failed items via Codex or OpenCode. Continue product work when live Worker delegation is unavailable.

## 9. Product work and completion contract

Once initial setup is accepted, dispatch normal product work without repeating the full acceptance checklist. Workers preserve unrelated changes, read relevant project guidance, use existing repository build/test commands discovered in manifests, CI and documentation, and run scoped tests followed by required integration checks. Do not guess build commands, edit generated files by default, change dependencies unnecessarily, or claim a cross-platform test ran when it did not.

### 9.1 Build Update Policy

After every product code/config/docs change that affects the product, Codex or the implementing worker must update/install the user-facing Windows build so invoking `ttools` in a normal terminal immediately reflects the change. The implementing party must run the project-supported Windows install/update procedure (e.g., `install.ps1`, `install.sh`, or `install-local.py`) and report evidence of the successful installation, including the command used and confirmation of the updated build version. Using `pip install -e .` is accepted only as a documented local-development fallback for testing changes before a release installer is run; it is not a replacement for a proper release installer.

A worker or Codex report must be compact and include: task/worker ID when applicable, completed/blocked/failed status, changed paths and commit IDs, actual model/provider when applicable, commands and pass/fail evidence, outstanding risks, and confirmation that no paid or hidden-router model was used. Redact secrets and personal host paths. Return bounded excerpts only where they prove a result.

For every future Windows change, acceptance must use a fresh PowerShell session,
enter only `ttools` with no arguments, wait for the launcher, and select the
target application inside the launcher. `--app`, demo/no-splash flags, direct
Python invocation, and direct executable invocation do not satisfy acceptance.

Codex accepts only when report, relevant Git diff/status and verification evidence agree. Delegate focused corrections, integration, commits and PR operations to OpenCode when available; otherwise Codex performs them directly under the owner's standing authorization. Do not silently overwrite unrelated changes or merge/push without the task's required authorization. A blocked Worker is not a reason to block implementation.

## 9.2 Mandatory visual QA

Every user-facing tTools change must be tested as a normal user through a fresh PowerShell session: enter only `ttools`, wait for the launcher, select the target application inside the launcher, and inspect the actual rendered result. Direct Python, executable, demo, `--app`, and no-splash launches do not satisfy acceptance.

After every significant change, Codex must update the installed Windows suite, capture and inspect sequential frames for cold and repeat launch, launcher-to-splash and splash-to-application transitions, mode changes, resize/fullscreen, cover art, timeline, spectrum, rapid input, and exit. A screenshot is evidence only when its visual content has been opened and analyzed for stale cells, frame overlap, flicker, buffer damage, transparency regressions, and input/render defects. When the visual surface is unavailable, the result must remain `IMPLEMENTED`/`TESTED` and must not be called `VISUALLY VERIFIED` or `ACCEPTED`.

Maintain a lightweight reusable visual-regression script or harness where practical, including frame capture and startup timing. Add an automated regression test for every discovered lifecycle/dirty-render bug, including splash/Fastfetch residue over Player Mode. Keep real playback, UI-only behavior, and externally unavailable Spotify states explicitly separated in evidence.

Use the status vocabulary `IMPLEMENTED`, `TESTED`, `VISUALLY VERIFIED`, and `ACCEPTED`; never assign a stronger status while visible defects or required unverified scenarios remain. Continue the development loop after each finding: implement, build/install, launch normally, capture, inspect, correct, repeat, integrate, and proceed to the next unfinished requirement.

### 9.3 Windows fallback capture and input harness

When Computer Use native capture/input is unavailable, use the repository script
`scripts/windows-visual-qa.ps1`. It uses only PowerShell 7, .NET `System.Drawing`,
Win32 window activation, and `System.Windows.Forms.SendKeys`; it installs no extra
software and does not change Computer Use or Orca infrastructure. The harness starts
a fresh PowerShell window, runs the ordinary `ttools` command with no arguments, sends
only the launcher selection key, captures timestamped desktop frames and writes a
JSON manifest under `artifacts/visual-qa/`. Use `-KeepOpen` when further interaction
is needed. Full acceptance requires PowerShell 7.7+; when that exact executable is
unavailable, `-AllowOlderPwsh` permits limited evidence and records the actual version
without changing the user's environment. Open every relevant PNG and analyze the actual pixels for splash residue,
stale cells, dirty-region damage, flicker, transparency, layout and input effects.
Capturing files without opening and analyzing them is not visual verification. This
fallback is Windows-only and preserves the same acceptance rule: `ttools` first, then
application selection inside the launcher.

## 10. Repository placement and persistence

Store this exact policy at `AGENTS.md` in the Git repository root (discover the root with `git rev-parse --show-toplevel` in the actual checkout). The source of truth is the versioned repository, not a personal Downloads directory or a single disposable Orca worktree. Commit the instruction file separately through an OpenCode worker when authorized. Preserve existing project rules by merging non-conflicting guidance rather than blindly overwriting it.

Ensure the Master and every worker worktree contain the intended committed version; existing worktrees may need safe synchronization. Never overwrite dirty worktrees or discard unrelated changes to propagate policy. For OpenCode, global (`~/.config/opencode/AGENTS.md` or its effective platform/config location), project and nested instructions may combine; also inspect configured instruction sources and any applicable `CLAUDE.md` fallback. Resolve conflicting instructions explicitly. Start fresh sessions for initial adoption and after important changes. No personal absolute paths, credentials, private hostnames or machine-specific logs belong in this public project file.

This policy guides agents but is not itself a security boundary or configuration change. Where supported, enforce the single-worker/no-subagent permissions and approved model routes technically; verify behavior rather than claiming the Markdown alone guarantees compliance.

### 9.4 Continuous Windows Motion + Player Mode stage

The Windows Motion + Player Mode work is one continuous stage. Preserve its checkpoint
in `CHECKPOINT_WINDOWS_MOTION.md` and continue through implementation, deterministic
VT/ConPTY checks, installation and the next available acceptance step; an intermediate
commit, harness correction, or reversible host limitation is not completion. When a
visible Windows Terminal surface is unavailable, use safe isolated terminal-frame
evidence for rendering, input interruption, resize and timing, while keeping DWM
transparency and real native playback explicitly unverified. Never close or capture a
user-owned window or copy its credentials to make the stage appear accepted.

### Stage stop criteria

For an acceptance stage, persist a criterion matrix with one of PASS, FAIL, EXTERNAL BLOCKER or UNVERIFIED per criterion and a verifying command or artifact. A helper-script commit, a checkpoint update, or a failed attempt is not a stopping condition. If a method fails, try the next justified reversible method and continue independent criteria. Do not retry an identical failed path without new evidence. Stop only when every in-scope criterion was evidenced or is explicitly blocked after the available alternatives were exercised; never report the stage accepted with open criteria.

For Windows tSpotify, no credentials are needed for a separate offline rendering pass: use the installed `ttools --app tspotify --demo` via `scripts/windows-conpty-qa.py --offline-demo`. Label this as demo/ConPTY evidence only. It does not cover interactive launcher selection, real Windows Terminal/DWM, OAuth, audio or live spectrum. Keep the separately testable renderer and launcher work moving when account authorization is pending. A missing frame is a failed check, not an elapsed startup measurement. Never retain OAuth URLs in QA artifacts.

For supervised stages, use the repository acceptance gate described in .codex/ORCA-STAGE-GATE.md. Verify deterministic evidence independently before accepting a stopped turn or a worker_done result. Treat unresolved evidence as incomplete and use Orca's bounded follow-up for recoverable failures.
