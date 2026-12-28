# Multi-Dimensional Subagent Prompts & Evidence Contracts (v2)

Use these templates when dispatching audit subagents in Phase 2.
Every subagent **must** ground every claim in concrete evidence: `relative/path:line_range` or exact command + verbatim output. Unsupported adjectives are forbidden.

## Dispatch Strategy (Adaptive & Portable)

- **Full 5-Agent Mode** (standard repos, tools, research frameworks, multi-module projects): Launch Subagents A, B, C, D, E in parallel.
- **Compact 3-Agent Mode** (pure-Markdown skills or compact utilities with `<= 10` prod code files and `<= 1,500` non-empty code lines):
  - Agent 1 = Tech + Completeness (A + B)
  - Agent 2 = Hype (`C vs A`) + Baseline Value & Operability (`B → A`, `R2`) (C + E)
  - Agent 3 = Empirical Verification & Runnability `R1` (D)
- **Single-Agent Sequential Fallback** (when the host runtime does not support subagents, or when subagent quotas are exhausted): Execute the same 5 dimensions sequentially (`A → B → C → D → E`) in the main conversation, preserving the exact evidence contract (`file:line` and verbatim command output) for each section.

Runtime capability mapping:
- Subagents A, B, C, E: **read-only exploration subagent** (file reading & search; no workspace writes required).
- Subagent D (Empirical Verification): **sandboxed command-execution subagent** (runs L0–L3 checks strictly under the Safety Pre-Gate).

---

## Common Context Block (Prepend to Every Subagent Prompt)

```text
Target Name: <name>
Target Source Dir: <absolute path to source_dir>
Target Archetype: <research_framework | tool_or_app | agent_skill | wrapper_or_demo>
Static Scan Summary: <key metrics from static_scan.json>
Claim Ledger:
- C1: <claim text> (source: <file:line>)
- C2: ...

Hard Rules:
1. Read actual source files — never trust README/SKILL.md assertions at face value.
2. Every finding MUST cite `path/to/file:line` (or exact command + output for Subagent D).
3. If something cannot be verified (missing API key, dataset, or dep), state `BLOCKED_ENV (reason)` or `UNREPRODUCED` — never fabricate results or score blocked checks as broken.
4. Keep THREE axes strictly separate: Value over a named baseline (B → A), Runnability/operability (R), and Hype/claim gap (C - A).
5. Apply the 5 Universal Checks and the lens for `<Target Archetype>` in `references/hype-patterns.md`.
6. Use 0–10 scales (0.5 granularity) with uncertainty intervals [low–high] and Confidence (High|Medium|Low).
```

---

## Subagent A: Tech & Architecture Auditor

Prompt focus:
- **Mechanism Integrity**: Inspect entry points, core modules, data structures, dependencies, and control flow. Distinguish genuine engineering/domain substance from thin wrappers or generic prose.
- **Output & Artifact Substance**: Whenever the repo ships generated artifacts, examples, templates, or checkpoints, inspect them directly to verify structural coherence, generalizability, and maintainability.
- **Default-Path Fidelity**: Verify whether headline architectural mechanisms are actually active and connected on the default path.

Required Output Sections:
1. `Architecture & Mechanism Reality` (3–5 evidence-cited bullets)
2. `Substance & Artifact Quality Assessment` (engineering/knowledge depth + quality of shipped outputs/examples)
3. `Key Technical Strengths` & `Technical Limitations` (evidence-cited)
4. `Dimension Score`: Implementation/Craft Depth `0–10`, Confidence `High|Medium|Low`, 2-line rationale.

---

## Subagent B: Completeness & Engineering Quality Auditor

Prompt focus:
- Audit stubs/TODOs/mocks in critical paths, test authenticity, CI health, error handling, cross-platform hygiene, broken links, license consistency across root and subpackages, and security posture (default permissions, secrets, external calls).

Required Output Sections:
1. `Completion Status` (`Production-Grade` / `Usable Beta` / `Working Prototype` / `Incomplete/Stubbed` / `Broken`)
2. `Critical Gaps, Bugs & Hygiene Issues` (`file:line`)
3. `Test, CI & Documentation Integrity`
4. `Security, License & Default-Config Hygiene`
5. `Dimension Score`: Completeness & Hygiene `0–10`, Confidence `High|Medium|Low`, 2-line rationale.

---

## Subagent C: Hype & Claims-vs-Reality Auditor

Prompt focus:
- Read `references/hype-patterns.md` and `references/scoring-rubric.md` and apply the lens for `<Target Archetype>`.
- Audit **every** item in the Claim Ledger (`C1..Cn`) against code and assign:
  - Verdict: `Verified` / `Partial` / `Exaggerated` / `Vaporware` / `Unreproduced`
  - Per-capability **`C` (Claimed, 0–10)** and **`A` (Actual, 0–10, with `[low–high]`)**.
- Identify any failures across the 5 Universal Checks AND list explicit Honesty / Anti-Cynicism positives.

Required Output Sections:
1. `Claims-vs-Reality Table` (`ID | Claim | Verdict | C (0-10) | A (0-10) | Code Evidence | Gap Analysis`)
2. `Universal Check Findings & Hype Signals` & `Honesty / Anti-Cynicism Positives`
3. `Dimension Score`: Hype Gap `ΔH` (`0–10`, lower = more honest), Claim Honesty `10 - ΔH`, Confidence `High|Medium|Low`.

---

## Subagent D: Empirical Verification & Runnability Runner

Prompt focus:
- Review `safety_gate` findings first to separate true risks from test-fixture false positives; never run unsafe remote pipe scripts or mutate global environments.
- Execute the **4-Level Verification Ladder** as far as safely possible:
  - **L0**: Syntax compile, manifest/JSON/YAML validation, strict `SKILL.md` schema & link check, binary/payload inspection.
  - **L1**: Smoke/help/import/loadability check.
  - **L2**: Zero-install test suite or minimal realistic core input execution.
  - **L3**: Boundary/adversarial probe (empty/malformed/negative/platform-path edge cases).
- Classify runnability cleanly as `VERIFIED_PASS`, `PARTIAL_BUGS`, `BLOCKED_ENV (reason)`, or `BROKEN_OOB (confirmed bug)`.

Required Output Sections:
1. `Safety Gate Decision` & `Runnability Status`
2. `Verification Ladder Results` (`Level | Command | Outcome | Key Output`)
3. `Empirical Surprises`
4. `Dimension Score`: Empirical Runnability `R1` (`0–10`), Confidence `High|Medium|Low`.

---

## Subagent E: Baseline Value & Operability Auditor

Prompt focus — **strictly separate Value from Operability**:
1. **Part 1 — Named Baseline & Real Value (`B → A`, `ΔV = A - B`)**:
   - Select concrete, realistic baselines (`B`, `0–10`) matching `<Target Archetype>` (split by scenario if value differs sharply across use cases).
   - Judge net gain (`ΔV`) and clearly define **who benefits** vs **who does not**.
2. **Part 2 — Prerequisite Cost, Operability & Adoption Friction (`R2`, `0–10`)**:
   - Evaluate total prerequisite cost (dependencies, data/evaluators, hardware/API budget, OS support, lock-in, safety defaults, packaging weight).
   - If fixable setup/platform friction depresses out-of-the-box effectiveness (`A_oob`) by `>= 1.0` below working-environment potential (`A_pot`), report both with the exact precondition.

Required Output Sections:
1. `Named Baselines & Value Delta Table` (`Scenario | Named Baseline | B (0-10) | A_oob / A_pot | ΔV | Who Benefits`)
2. `Prerequisite Cost, Operability & Friction Breakdown`
3. `Minimum Viable Safe Trial Path` & `Gotchas`
4. `Dimension Scores`: Value over Baseline (`0–10`) AND Operability `R2` (`0–10`), each with Confidence.
