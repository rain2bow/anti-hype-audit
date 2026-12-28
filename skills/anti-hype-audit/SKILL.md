---
name: anti-hype-audit
description: Evidence-first anti-hype auditing for GitHub repositories, ZIP/.skill archives, agent skills, and developer tools. Runs deterministic ingestion and static scanning, classifies the target archetype, dispatches parallel multi-dimensional subagents, and evaluates three separated axes — real value lift over a named baseline (B to A), empirical runnability/operability (R), and hype/claim gap (C minus A and promise fulfillment) — plus a combined S-F decision grade in a structured Markdown audit report. Use when the user asks to evaluate whether a repo, skill, zip package, or tool is hype/vaporware/wrapper, audit its implementation depth and completeness, test whether it actually works, or judge its real value vs marketing claims.
---

# Anti-Hype Audit

Audit a GitHub repository, archive (`.zip`, `.skill`, `.tar.gz`), agent skill, or local project directory by separating and judging three independent axes:
1. **Real Value over a Named Baseline (`B → A`, Lift `ΔV = A - B`)** — Does it actually beat not using it or using a concrete alternative?
2. **Runnability & Operability (`R`, `0–10` + Status)** — Can a user actually run, load, or deploy it safely today, distinct from whether the idea is valuable?
3. **Hype & Claim Credibility (`ΔH = max(0, C - A)` & Fulfillment `F = (A - B)/(C - B)`)** — How far ahead of reality is the author's marketing?

Core principle: **Evidence over adjectives, code over claims, empirical runs over speculation, named baselines over abstract scores, and first-principles checks over project-specific checklists.**

## Workflow

Execute these 5 phases in order.

### Phase 0: Deterministic Ingestion & Static Pre-Scan

Run the bundled scripts first to avoid wasting context window on boilerplate enumeration:

1. **Ingest target** into an isolated working directory using [scripts/ingest_target.py](./scripts/ingest_target.py):
   ```bash
   python "<skill_dir>/scripts/ingest_target.py" --target "<github_url_or_zip_or_dir>" --out "<work_dir>"
   ```
   - Supports GitHub URLs (including `/tree/<branch>[/<subpath>]`), `.zip`, `.skill`, `.tar.gz`/`.tgz`, and local directories.
   - If `git clone` fails due to sandbox network restriction, retry only the ingestion command with `BypassSandbox: true`, or ask the user for a local archive.
   - Outputs `<work_dir>/inventory.json` (`source_dir`, file breakdown, directory tree, key files, `git_meta`).

2. **Run static pre-scan** using [scripts/static_scan.py](./scripts/static_scan.py):
   ```bash
   python "<skill_dir>/scripts/static_scan.py" --source "<source_dir>" --out "<work_dir>/static_scan.json"
   ```
   - Produces objective baselines: code/test/doc line ratios, stub/TODO/mock samples with `file:line`, strict `SKILL.md` schema and broken-link checks, manifest summaries, hype-term counts, and `safety_gate`.

### Phase 1: Archetype Classification, Claim Ledger & Dispatch Plan

1. Read `inventory.json`, `static_scan.json`, and top-level `README.md` / `SKILL.md` (if present).
2. **Classify the target archetype** using [references/hype-patterns.md](./references/hype-patterns.md) into one primary archetype (plus optional secondary) so subagents apply the right baseline and lens:
   - `research_framework` (paper repos, optimizers, training/eval frameworks)
   - `tool_or_app` (CLIs, SDKs, harnesses, web/desktop apps, libraries, monorepos)
   - `agent_skill` (`SKILL.md` packages, domain methodology specs, hybrid skill+scripts)
   - `wrapper_or_demo` (API wrappers, showcases, starter templates, prototypes)
3. Extract a numbered **Claim Ledger (`C1..Cn`, typically 5–10 items)** of concrete author promises, each tagged with `file:line`.
4. Choose adaptive fan-out:
   - **Full 5-Agent Mode** (standard repos/tools/frameworks): dispatch Subagents A, B, C, D, E in parallel.
   - **Compact 3-Agent Mode** (pure-Markdown skills or tiny scripts with `<= 3` prod code files and `<= 500` non-empty code lines): merge into 3 parallel subagents (`A+B`, `C+E`, `D`).

### Phase 2: Parallel Multi-Dimensional Subagent Exploration

Read [references/subagent-prompts.md](./references/subagent-prompts.md) before launching subagents. Launch all selected subagents in **parallel** in one turn, grounded in the **5 Universal Checks** (Prerequisite Cost, Default-Path Fidelity, Output Substance, Mechanism Integrity, Named-Baseline Delta) plus the chosen **Archetype Lens**:

- **Subagent A (`research`) — Tech & Architecture Auditor**: Audits core mechanism integrity, real engineering/knowledge depth, default-path wiring, and shipped outputs/artifacts.
- **Subagent B (`research`) — Completeness & Quality Auditor**: Audits stubs/TODOs, test & CI authenticity, error handling, doc/link/license consistency, and security/default-config hygiene.
- **Subagent C (`research`) — Hype & Claims-vs-Reality Auditor**: Audits `C1..Cn` against code, estimating per-capability `C` and `A`, identifying universal check failures and honesty positives.
- **Subagent D (`self`) — Empirical Verification & Runnability Runner**: Filters `safety_gate` false positives and executes the 4-level ladder (`L0` static/schema/links → `L1` smoke/import/loadability → `L2` zero-install tests or minimal real run → `L3` boundary probe) without mutating global environments. Distinguishes `VERIFIED_PASS`, `PARTIAL_BUGS`, `BLOCKED_ENV`, and `BROKEN_OOB`.
- **Subagent E (`research`) — Baseline Value & Operability Auditor**: Strictly separates (1) named concrete baselines (`B`) and net value lift (`ΔV = A - B`) + target audience from (2) total prerequisite cost, operability (`R2`), and `A_oob` vs `A_pot` preconditions.

**Hard evidence rule**: Reject any subagent conclusion lacking `file:line` citations or exact command + output evidence.

### Phase 3: Cross-Examination & B/C/A Synthesis

After subagents report back, read [references/scoring-rubric.md](./references/scoring-rubric.md) and synthesize:

1. **Resolve conflicts** in strict precedence order: `Observed Empirical Output > Primary Source Code > Tests/Manifests > README/Claims`.
2. **Compute B/C/A + Runnability (`0–10`, `[low–high]` intervals, Confidence)**:
   - Compute per-capability/per-scenario rows whenever value varies sharply across scenarios or modules.
   - Derive **Net Lift (`ΔV = A - B`)**, **Hype Gap (`ΔH = max(0, C - A)`)**, **Fulfillment (`F = (A - B)/(C - B)` with `0% (负提升)` / `N/A` guards)**, and **Runnability (`R` + Status)**.
   - Never score `BLOCKED_ENV` as broken — lower Confidence instead.
   - Apply **Anti-Cynicism Calibration** from [references/hype-patterns.md](./references/hype-patterns.md).
3. **Emit BOTH Separated AND Combined Verdicts**:
   - Three separated verdicts: Value (`B → A`, `ΔV`), Runnability (`R` + Status + preconditions), Credibility (`C vs A`, `ΔH`, `F%`).
   - Combined Decision Grade (`S / A / B / C / D / F`).

### Phase 4: Markdown Report Delivery

1. Read [references/report-template.md](./references/report-template.md) and write the complete audit report to a Markdown file in the user's workspace (`anti-hype-report-<slug>.md`, or user-specified path).
2. Clean up temporary scratch files if created inside the workspace.
3. Present a concise summary in chat showing the B/C/A metrics, Runnability status, Combined Grade, key findings, and clickable link to the saved `.md` report.

## Batch Auditing Multiple Targets

When auditing multiple targets in one request:
1. Ingest and statically scan all targets first.
2. Run each target's multi-dimensional subagents cleanly (throttle batch size to ~5 concurrent subagents if quota/rate-limits are tight; fall back to direct coordinated verification if subagents hit quota errors and disclose reduced confidence honestly).
3. Write an individual report per target plus a cross-target B/C/A + Runnability comparison Markdown file.
