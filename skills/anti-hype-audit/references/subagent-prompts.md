# Multi-Dimensional Subagent Prompts & Evidence Contracts

Use these templates when dispatching audit subagents in Phase 2.
Every subagent **must** ground every claim in concrete evidence: `relative/path:line_range` or exact command + verbatim output. Unsupported adjectives and opaque single-letter jargon are forbidden.

## Dispatch Strategy (Adaptive & Portable)

- **Full 5-Agent Mode** (standard repos, tools, research frameworks, multi-module projects): Launch Subagents A, B, C, D, E in parallel.
- **Compact 3-Agent Mode** (pure-Markdown skills or compact utilities with `<= 10` prod code files and `<= 1,500` non-empty code lines):
  - Agent 1 = Tech + Engineering Completeness (A + B)
  - Agent 2 = Claim Honesty + Baseline Value & Setup Operability (C + E)
  - Agent 3 = Empirical Verification & Runnability (D)
- **Single-Agent Sequential Fallback** (when the host runtime does not support subagents, or when subagent quotas are exhausted): Execute the same 5 angles sequentially in the main conversation, preserving the exact evidence contract (`file:line` and verbatim command output).

Runtime capability mapping:
- Subagents A, B, C, E: **read-only exploration subagent** (file reading & search; no workspace writes required).
- Subagent D (Empirical Verification): **sandboxed command-execution subagent** (runs checks strictly under the Safety Pre-Gate).

---

## Common Context Block (Prepend to Every Subagent Prompt)

```text
Target Name: <name>
Target Source Dir: <absolute path to source_dir>
Target Archetype: <research_framework | tool_or_app | agent_skill | wrapper_or_demo>
Static Scan Summary: <key metrics from static_scan.json>
Claim Ledger:
- 1: <claim text> (source: <file:line>)
- 2: ...

Hard Rules:
1. Read actual source files — never trust README/SKILL.md assertions at face value.
2. Every finding MUST cite `path/to/file:line` (or exact command + output for Subagent D).
3. If something cannot be verified (missing API key, dataset, or dep), state clearly that it was skipped due to local environment constraints — never fabricate results or score skipped checks as broken.
4. Keep THREE questions strictly separate: (1) Value over a named alternative, (2) Runnability & setup friction, (3) Marketing honesty vs actual code.
5. Apply the 5 Universal Checks and the lens for `<Target Archetype>` in `references/hype-patterns.md`.
6. Use plain, self-explanatory names (Baseline Score / Claimed Score / Actual Score / Net Lift / Hype Gap / Runnability) — never emit unexplained single-letter abbreviations in prose. Use 0–10 scales (0.5 step) with [low–high] intervals and Confidence (High|Medium|Low).
7. Static scan numbers (LOC, test ratio, TODO/FIXME count, marketing-word frequency) are ONLY starting clues to locate anomalies — NEVER score up or down from raw counts alone. Always inspect source to check whether large LOC is real substance or bloat, whether TODOs/stubs actually block the core execution path, and whether marketing words contradict code (vs. fulfilled claims or quoted counter-examples).
```

---

## Subagent A: Tech & Architecture Auditor

Prompt focus:
- **Mechanism Integrity**: Inspect entry points, core modules, data structures, dependencies, and control flow. Distinguish genuine engineering/domain substance from thin wrappers or generic prose.
- **Output & Artifact Substance**: Whenever the repo ships generated artifacts, examples, templates, or checkpoints, inspect them directly to verify structural coherence, generalizability, and maintainability.
- **Default-Path Fidelity**: Verify whether headline architectural mechanisms are actually active and connected on the default path.

Required Output Sections:
1. `Architecture & Mechanism Reality` (3–5 plain-language, evidence-cited bullets)
2. `Substance & Artifact Quality Assessment`
3. `Key Technical Strengths` & `Technical Limitations` (evidence-cited)
4. `Dimension Score`: 技术实现深度 / Tech Depth (`0–10`, Confidence `High|Medium|Low`, 2-line rationale).

---

## Subagent B: Engineering Completeness & Hygiene Auditor

Prompt focus:
- Audit stubs/TODOs/mocks in critical paths, test authenticity, CI health, error handling, cross-platform hygiene, broken links, license consistency across root and subpackages, and security posture (default permissions, secrets, external calls).

Required Output Sections:
1. `Completion Status` (`Production-Grade` / `Usable Beta` / `Working Prototype` / `Incomplete/Stubbed` / `Broken`)
2. `Critical Gaps, Bugs & Hygiene Issues` (`file:line`)
3. `Test, CI & Documentation Integrity`
4. `Security, License & Default-Config Hygiene`
5. `Dimension Score`: 工程完成度 / Engineering Completeness (`0–10`, Confidence `High|Medium|Low`, 2-line rationale).

---

## Subagent C: Claims-vs-Reality & Honesty Auditor

Prompt focus:
- Read `references/hype-patterns.md` and `references/scoring-rubric.md` and apply the lens for `<Target Archetype>`.
- Audit **every** item in the Claim Ledger against source code and assign:
  - Verdict: `已做到 (Verified)` / `部分做到 (Partial)` / `夸大 (Exaggerated)` / `未实现 (Vaporware)` / `缺环境未复现 (Unreproduced)`
  - Estimated **作者宣传分 (Claimed, 0–10)** and **实测表现分 (Actual, 0–10, with `[low–high]`)**.
- List both hype/overclaim signals AND explicit Honesty / Anti-Cynicism positives.

Required Output Sections:
1. `Claims-vs-Reality Table` (`# | Author Claim | Verdict | Claimed (0-10) | Actual (0-10) | Code Evidence | Plain Gap Explanation`)
2. `Overclaim Signals` & `Honesty Positives`
3. `Dimension Score`: 宣传水分 (Hype Gap, `0–10`, lower = more honest) and 宣传可信度 (`10 - Hype Gap`), Confidence `High|Medium|Low`.

---

## Subagent D: Empirical Verification & Runnability Runner

Prompt focus:
- Review `safety_gate` findings first to separate true risks from test-fixture false positives; never run unsafe remote pipe scripts or mutate global environments.
- Execute the **4-stage practical verification** as far as safely possible:
  1. **Static & Schema Check**: Syntax compile, manifest/JSON/YAML validation, strict `SKILL.md` schema & link check.
  2. **Smoke & Loadability Check**: `--help`, import, or skill loadability check.
  3. **Core Execution / Unit Tests**: Zero-install test suite or minimal realistic core input run.
  4. **Edge & Boundary Probe**: Empty, malformed, negative, or cross-platform path edge cases.
- Classify status cleanly as `实测通过 (VERIFIED_PASS)`, `部分可用 (PARTIAL_BUGS)`, `受限于本机环境未全跑 (BLOCKED_ENV: reason)`, or `开箱报错 (BROKEN_OOB: confirmed bug)`.

Required Output Sections:
1. `Safety Gate Decision` & `Run Status`
2. `Empirical Test Table` (`Stage | Command | Outcome | Key Output`)
3. `Empirical Surprises`
4. `Dimension Score`: Empirical Runnability (`0–10`, Confidence `High|Medium|Low`).

---

## Subagent E: Baseline Value & Setup Operability Auditor

Prompt focus — **strictly separate Value from Setup Friction**:
1. **Part 1 — Named Alternative & Real Value**:
   - Select concrete, realistic alternatives (`现有方案分`, `0–10`) matching `<Target Archetype>` (split by scenario only if value differs sharply across modules).
   - Judge net gain (`实际提升 = 实测表现分 - 现有方案分`) and clearly state **who benefits** vs **who does not**.
2. **Part 2 — Setup Friction & Operability**:
   - Evaluate total prerequisite cost (dependencies, data/evaluators, hardware/API budget, OS support, lock-in, safety defaults, packaging weight).
   - If fixable setup/platform friction depresses out-of-the-box effectiveness by `>= 1.0` below working-environment potential, state both clearly with the exact precondition.

Required Output Sections:
1. `Named Alternative & Value Comparison` (`Scenario | Named Alternative | Baseline (0-10) | Actual (0-10) | Net Lift | Who Benefits`)
2. `Prerequisite Cost, Platform & Safety Friction`
3. `Minimum Safe Trial Steps` & `Gotchas`
4. `Dimension Scores`: 相对现有方案价值 (`0–10`) AND Setup Operability (`0–10`), each with Confidence.
