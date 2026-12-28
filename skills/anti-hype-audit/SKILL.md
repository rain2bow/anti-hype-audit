---
name: anti-hype-audit
description: Evidence-first anti-hype auditing for GitHub repositories, ZIP/.skill archives, agent skills, and developer tools. Runs deterministic ingestion, static scanning, and optional SQLite incremental caching/persistence, classifies the target archetype, dispatches parallel multi-dimensional subagents (with sequential fallback), and evaluates three separated axes — real value lift over a named baseline (B to A), empirical runnability/operability (R), and hype/claim gap (C minus A and promise fulfillment) — plus a combined S-F decision grade in a structured Markdown audit report. Use when the user asks to evaluate whether a repo, skill, zip package, or tool is hype/vaporware/wrapper, audit its implementation depth and completeness, test whether it actually works, or judge its real value vs marketing claims.
---

# Anti-Hype Audit

Audit a GitHub repository, archive (`.zip`, `.skill`, `.tar.gz`), agent skill, or local project directory by separating and judging three independent axes:
1. **Real Value over a Named Baseline (`B → A`, Lift `ΔV = A - B`)** — Does it actually beat not using it or using a concrete alternative?
2. **Runnability & Operability (`R`, `0–10` + Status)** — Can a user actually run, load, or deploy it safely today, distinct from whether the idea is valuable?
3. **Hype & Claim Credibility (`ΔH = max(0, C - A)` & Fulfillment `F = (A - B)/(C - B)`)** — How far ahead of reality is the author's marketing?

Core principle: **Evidence over adjectives, code over claims, empirical runs over speculation, named baselines over abstract scores, and first-principles checks over project-specific checklists.**

## Workflow

Execute these 5 phases in order.

### Phase 0: Deterministic Ingestion, Static Pre-Scan & Optional Incremental Cache

Run the bundled zero-dependency Python scripts first to avoid wasting context window on boilerplate enumeration:

1. **Ingest target** into an isolated working directory using [scripts/ingest_target.py](./scripts/ingest_target.py):
   ```bash
   python "<skill_dir>/scripts/ingest_target.py" --target "<github_url_or_zip_or_dir>" --out "<work_dir>"
   ```
   - Supports GitHub URLs (including `/tree/<branch>[/<subpath>]` and SSH `git@github.com:` URLs), `.zip`, `.skill`, `.tar.gz`/`.tgz`, and local directories.
   - If `git clone` fails due to an offline sandbox restriction, retry only the ingestion command with network access enabled, or ask the user for a local archive.
   - Outputs `<work_dir>/inventory.json` (`target_key`, `source_dir`, file breakdown, directory tree, key files, `git_meta`, `inferred_archetype`).

2. **Optional incremental dedupe check** using [scripts/audit_store.py](./scripts/audit_store.py) (recommended for daily/batch scanning):
   ```bash
   python "<skill_dir>/scripts/audit_store.py" check --target-key "<target_key>" --commit "<commit_sha>"
   ```
   - If `should_skip == true` (both `scan_cached` and `audit_cached` are true, and the user did not request a forced re-audit), surface the cached scan/audit summary instead of repeating identical work.

3. **Run static pre-scan** using [scripts/static_scan.py](./scripts/static_scan.py):
   ```bash
   python "<skill_dir>/scripts/static_scan.py" --source "<source_dir>" --out "<work_dir>/static_scan.json"
   ```
   - Produces objective baselines: code/test/doc line ratios, stub/TODO/mock samples with `file:line`, strict `SKILL.md` frontmatter and broken-link checks, manifest summaries (including nested `package.json` hooks), hype-term counts, and `safety_gate`.
   - Optionally persist Phase 0 results right away for incremental history:
     ```bash
     python "<skill_dir>/scripts/audit_store.py" save-scan --inventory "<work_dir>/inventory.json" --static "<work_dir>/static_scan.json"
     ```

### Phase 1: Archetype Classification, Claim Ledger & Dispatch Plan

1. Read `inventory.json`, `static_scan.json`, and top-level `README.md` / `SKILL.md` (if present).
2. **Classify the target archetype** using [references/hype-patterns.md](./references/hype-patterns.md) into one primary archetype (plus optional secondary) so subagents apply the right baseline and lens:
   - `research_framework` (paper repos, optimizers, training/eval frameworks)
   - `tool_or_app` (CLIs, SDKs, harnesses, web/desktop apps, libraries, monorepos)
   - `agent_skill` (`SKILL.md` packages, domain methodology specs, hybrid skill+scripts)
   - `wrapper_or_demo` (API wrappers, showcases, starter templates, prototypes)
3. Extract a numbered **Claim Ledger (`C1..Cn`, typically 5–10 items)** of concrete author promises, each tagged with `file:line`.
4. Choose adaptive execution mode:
   - **Full 5-Agent Mode** (standard repos/tools/frameworks): dispatch Subagents A, B, C, D, E in parallel.
   - **Compact 3-Agent Mode** (pure-Markdown skills or compact utilities with `<= 10` prod code files and `<= 1,500` non-empty code lines): merge into 3 parallel subagents (`A+B`, `C+E`, `D`).
   - **Single-Agent Sequential Fallback** (runtimes without subagent support or under quota pressure): run the same 5 dimensions sequentially (`A → B → C → D → E`) in the main thread while keeping the exact evidence contracts.

### Phase 2: Multi-Dimensional Exploration

Read [references/subagent-prompts.md](./references/subagent-prompts.md) before launching subagents. Launch all selected subagents in **parallel** in one turn (or run sequentially in single-agent runtimes), grounded in the **5 Universal Checks** (Prerequisite Cost, Default-Path Fidelity, Output Substance, Mechanism Integrity, Named-Baseline Delta) plus the chosen **Archetype Lens**:

- **Subagent A (read-only) — Tech & Architecture Auditor**: Audits core mechanism integrity, real engineering/knowledge depth, default-path wiring, and shipped outputs/artifacts.
- **Subagent B (read-only) — Completeness & Quality Auditor**: Audits stubs/TODOs, test & CI authenticity, error handling, doc/link/license consistency, and security/default-config hygiene.
- **Subagent C (read-only) — Hype & Claims-vs-Reality Auditor**: Audits `C1..Cn` against code, estimating per-capability `C` and `A`, identifying universal check failures and honesty positives.
- **Subagent D (sandboxed execution) — Empirical Verification & Runnability Runner**: Filters `safety_gate` false positives and executes the 4-level ladder (`L0` static/schema/links → `L1` smoke/import/loadability → `L2` zero-install tests or minimal real run → `L3` boundary probe) without mutating global environments. Distinguishes `VERIFIED_PASS`, `PARTIAL_BUGS`, `BLOCKED_ENV`, and `BROKEN_OOB`.
- **Subagent E (read-only) — Baseline Value & Operability Auditor**: Strictly separates (1) named concrete baselines (`B`) and net value lift (`ΔV = A - B`) + target audience from (2) total prerequisite cost, operability (`R2`), and `A_oob` vs `A_pot` preconditions.

**Hard evidence rule**: Reject any subagent conclusion lacking `file:line` citations or exact command + output evidence.

### Phase 3: Cross-Examination & B/C/A Synthesis

After subagents report back, read [references/scoring-rubric.md](./references/scoring-rubric.md) and synthesize:

1. **Resolve conflicts** in strict precedence order: `Observed Empirical Output > Primary Source Code > Tests/Manifests > README/Claims`.
2. **Compute B/C/A + Runnability (`0–10`, `[low–high]` intervals, Confidence)**:
   - Compute per-capability/per-scenario rows whenever value varies sharply across scenarios or modules.
   - Derive **Net Lift (`ΔV = A - B`)**, **Hype Gap (`ΔH = max(0, C - A)`)**, **Fulfillment (`F = (A - B)/(C - B)` with `0% (负提升)` / `N/A` and small-denominator guards)**, and **Runnability (`R = round((R1 + R2) / 2, 1)` + Status)**.
   - Apply the **Runnability Cap**: `R < 5.0` caps the out-of-the-box Combined Grade at `B` (disclosing `A_pot` and its precondition separately).
   - Never score `BLOCKED_ENV` as broken — lower Confidence instead.
   - Apply **Anti-Cynicism Calibration** from [references/hype-patterns.md](./references/hype-patterns.md).
3. **Emit BOTH Separated AND Combined Verdicts**:
   - Three separated verdicts: Value (`B → A`, `ΔV`), Runnability (`R` + Status + preconditions), Credibility (`C vs A`, `ΔH`, `F%`).
   - Combined Decision Grade (`S / A / B / C / D / F`).

### Phase 4: Markdown Report Delivery & Optional SQLite Persistence

1. Read [references/report-template.md](./references/report-template.md) and write the complete audit report to a Markdown file in the user's workspace (`anti-hype-report-<slug>.md`, or user-specified path).
2. **Persist structured audit results** into the local SQLite database (optional for one-off audits, recommended for daily/batch tracking or exporting to a dashboard/Bench site):
   ```bash
   python "<skill_dir>/scripts/audit_store.py" save-audit --json "<work_dir>/audit_result.json"
   ```
   Required `audit_result.json` fields: `target_key`, `target_name`, `archetype`, `baseline_name`, `b_score`, `c_score`, `a_oob`, `runnability`, `run_status`, `grade`, `confidence`, `tldr` (optional: `repo_url`, `commit_sha`, `a_pot`, `scenarios`, `report_path`, `audited_at`). `delta_v`, `delta_h`, `fulfillment`, enum validity, and the `R < 5.0` grade cap are enforced deterministically.
   Use `audit_store.py list`, `history`, or `export --out audits.json` to inspect stored verdicts or feed downstream static dashboards.
3. Clean up temporary scratch files if created inside the workspace.
4. Present a concise summary in chat showing the B/C/A metrics, Runnability status, Combined Grade, key findings, and clickable link to the saved `.md` report.

## Batch & Daily Incremental Auditing

When auditing multiple targets or running scheduled discovery scans:
1. Check each candidate against `scripts/audit_store.py check` to skip unchanged commits already scanned/audited.
2. Ingest, statically scan, and `save-scan` for all new/changed targets first.
3. Run each target's multi-dimensional subagents cleanly (throttle batch size to ~5 concurrent subagents if rate-limits are tight; fall back to sequential execution if subagents hit quota errors and disclose honestly).
4. Write an individual report per target, call `save-audit` for each, and optionally run `audit_store.py export --out bench-audits.json` plus a cross-target comparison Markdown file.
