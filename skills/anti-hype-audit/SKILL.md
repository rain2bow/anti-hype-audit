---
name: anti-hype-audit
description: Evidence-first anti-hype auditing for GitHub repositories, ZIP/.skill archives, agent skills, and developer tools. Runs deterministic ingestion, static scanning, and optional SQLite incremental caching/persistence, classifies the target type, dispatches parallel multi-dimensional subagents (with sequential fallback), and delivers a plain-language Markdown audit report with visual Mermaid data charts upfront separating real value over named alternatives, practical runnability, and marketing honesty. Use when the user asks to evaluate whether a repo, skill, zip package, or tool is hype/vaporware/wrapper, audit its implementation depth and completeness, test whether it actually works, or judge its real value vs marketing claims.
---

# Anti-Hype Audit

Audit a GitHub repository, archive (`.zip`, `.skill`, `.tar.gz`), agent skill, or local project directory by answering three distinct questions with hard source and runtime evidence:
1. **Is it worth using?** — How much better is it than a specifically named alternative you would otherwise use?
2. **Does it actually run safely today?** — Setup friction, platform bugs, and safety posture, kept separate from whether the idea is valuable.
3. **Is the marketing honest?** — How far ahead of reality are the README claims, and what share of promised gains were actually delivered?

Core principle: **Evidence over adjectives, code over claims, empirical runs over speculation, named alternatives over abstract scores, and plain language + visual data charts over jargon.**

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
   - If `should_skip == true` (both `scan_cached` and `audit_cached` are true, and the user did not request a forced re-audit), surface the cached summary instead of repeating identical work.

3. **Run static pre-scan** using [scripts/static_scan.py](./scripts/static_scan.py):
   ```bash
   python "<skill_dir>/scripts/static_scan.py" --source "<source_dir>" --out "<work_dir>/static_scan.json"
   ```
   - Produces objective baselines: code/test/doc line ratios, stub/TODO/mock samples with `file:line`, strict `SKILL.md` frontmatter and broken-link checks, manifest summaries (including nested `package.json` hooks), hype-term counts, and `safety_gate`.
   - Optionally persist Phase 0 results right away for incremental history:
     ```bash
     python "<skill_dir>/scripts/audit_store.py" save-scan --inventory "<work_dir>/inventory.json" --static "<work_dir>/static_scan.json"
     ```

### Phase 1: Target Classification, Claim Ledger & Dispatch Plan

1. Read `inventory.json`, `static_scan.json`, and top-level `README.md` / `SKILL.md` (if present).
2. **Classify the target type** using [references/hype-patterns.md](./references/hype-patterns.md) into one primary category so subagents apply the right baseline and lens:
   - `research_framework` (paper repos, optimizers, training/eval frameworks)
   - `tool_or_app` (CLIs, SDKs, harnesses, web/desktop apps, libraries, monorepos)
   - `agent_skill` (`SKILL.md` packages, domain methodology specs, hybrid skill+scripts)
   - `wrapper_or_demo` (API wrappers, showcases, starter templates, prototypes)
3. Extract a numbered **Claim Ledger (`1..N`, typically 5–10 items)** of concrete author promises, each tagged with `file:line`.
4. Choose adaptive execution mode:
   - **Full 5-Agent Mode** (standard repos/tools/frameworks): dispatch Subagents A, B, C, D, E in parallel.
   - **Compact 3-Agent Mode** (pure-Markdown skills or compact utilities with `<= 10` prod code files and `<= 1,500` non-empty code lines): merge into 3 parallel subagents (`A+B`, `C+E`, `D`).
   - **Single-Agent Sequential Fallback** (runtimes without subagent support or under quota pressure): run the same 5 angles sequentially in the main thread while keeping the exact evidence contracts.

### Phase 2: Multi-Dimensional Exploration

Read [references/subagent-prompts.md](./references/subagent-prompts.md) before launching subagents. Launch all selected subagents in **parallel** in one turn (or run sequentially in single-agent runtimes), grounded in the **5 Universal Checks** (Prerequisite Cost, Default-Path Fidelity, Output Substance, Mechanism Integrity, Named-Baseline Delta) plus the chosen **Archetype Lens**:

- **Subagent A (read-only) — Tech & Architecture Auditor**: Audits core mechanism integrity, real engineering/knowledge depth, default-path wiring, and shipped outputs/artifacts.
- **Subagent B (read-only) — Engineering Completeness & Hygiene Auditor**: Audits stubs/TODOs, test & CI authenticity, error handling, doc/link/license consistency, and security/default-config hygiene.
- **Subagent C (read-only) — Claims-vs-Reality & Honesty Auditor**: Audits every numbered claim against code, estimating claimed vs actual effectiveness, overclaim signals, and honesty positives.
- **Subagent D (sandboxed execution) — Empirical Verification & Runnability Runner**: Filters `safety_gate` false positives and executes safe static, smoke, core/test, and boundary checks without mutating global environments. Never penalizes environment-blocked checks (missing API key/GPU/dataset) as broken code.
- **Subagent E (read-only) — Baseline Value & Setup Operability Auditor**: Strictly separates (1) named concrete alternatives and real net gain + target audience from (2) total prerequisite cost, platform/safety friction, and setup preconditions.

**Hard evidence rule**: Reject any subagent conclusion lacking `file:line` citations or exact command + output evidence.

### Phase 3: Cross-Examination & Plain-Language Synthesis

After subagents report back, read [references/scoring-rubric.md](./references/scoring-rubric.md) and synthesize:

1. **Resolve conflicts** in strict precedence order: `Observed Command Output > Primary Source Code > Tests/Manifests > README Claims`.
2. **Compute the 5 non-overlapping 0–10 scores** (with `[low–high]` intervals and Confidence):
   - **相对现有方案价值 / Value over Alternative**, **上手与运行 / Runnability**, **宣传可信度 / Claim Honesty**, **技术实现深度 / Tech Depth**, and **工程完成度 / Engineering Completeness**.
   - Also compute the three comparison bars (**现有方案 / Baseline**, **实测表现 / Actual**, **作者宣传 / Claimed**), net lift, hype gap, and promise fulfillment rate.
   - Apply the **Runnability Cap**: when Runnability `< 5.0`, out-of-the-box final grade is capped at `B` (disclosing working-env potential in plain words).
   - Never score environment-blocked checks as broken — lower Confidence instead.
   - Apply **Anti-Cynicism Calibration** from [references/hype-patterns.md](./references/hype-patterns.md).

### Phase 4: Visual Plain-Language Report Delivery & Optional SQLite Persistence

1. Read [references/report-template.md](./references/report-template.md) and write the complete audit report to a Markdown file in the user's workspace (`anti-hype-report-<slug>.md`, or user-specified path):
   - **Start with the plain-language verdict** (no single-letter abbreviations like `B/C/A/ΔV/ΔH/F/R/L0–L3` or raw English status codes in prose).
   - **Include both Mermaid charts** (5-dimension `radar-beta` radar chart + Existing vs Actual vs Claimed `xychart-beta` bar comparison) plus the compact progress-bar summary table.
   - Keep sections concise and evidence-cited (`file:line` and verbatim command output).
2. **Persist structured audit results** into the local SQLite database (optional for one-off audits, recommended for daily/batch tracking or exporting to a dashboard/Bench site):
   ```bash
   python "<skill_dir>/scripts/audit_store.py" save-audit --json "<work_dir>/audit_result.json"
   ```
   Required `audit_result.json` fields: `target_key`, `target_name`, `archetype`, `baseline_name`, `b_score`, `c_score`, `a_oob`, `runnability`, `run_status`, `grade`, `confidence`, `tldr` (optional: `repo_url`, `commit_sha`, `a_pot`, `scenarios`, `report_path`, `audited_at`). `delta_v`, `delta_h`, `fulfillment`, enum validity, and the `R < 5.0` grade cap are enforced deterministically.
   Use `audit_store.py list`, `history`, or `export --out audits.json` to inspect stored verdicts or feed downstream static dashboards.
3. **Keep temporary artifacts by default (do NOT auto-delete)**: Preserve `<work_dir>` (containing `inventory.json`, `static_scan.json`, fetched/extracted source, and intermediate verification outputs) so the user can inspect intermediate evidence directly.
4. Present a concise plain-language summary in chat showing the final verdict, key numbers, top findings, clickable link to the saved `.md` report, and the preserved `<work_dir>` path — then **explicitly ask the user whether they want to clean up `<work_dir>`**, and delete it only if the user confirms.

## Batch & Daily Incremental Auditing

When auditing multiple targets or running scheduled discovery scans:
1. Check each candidate against `scripts/audit_store.py check` to skip unchanged commits already scanned/audited.
2. Ingest, statically scan, and `save-scan` for all new/changed targets first.
3. Run each target's multi-dimensional subagents cleanly (throttle batch size to ~5 concurrent subagents if rate-limits are tight; fall back to sequential execution if subagents hit quota errors and disclose honestly).
4. Write an individual report per target, call `save-audit` for each, and optionally run `audit_store.py export --out bench-audits.json` plus a cross-target comparison Markdown file.
