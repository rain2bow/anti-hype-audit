# anti-hype-audit

**English** · [简体中文](README.zh-CN.md)

An evidence-first Agent Skill for auditing GitHub repositories, `.zip` / `.skill` / `.tar.gz` archives, agent skills, and developer tools.

Instead of judging a project by its README, star count, or single opaque score, `anti-hype-audit` runs deterministic ingestion and static scanning, dispatches parallel multi-dimensional subagents, and separates **real value over a named baseline**, **empirical runnability**, and **marketing claim inflation** into a structured Markdown report.

---

## Core Framework

### 1. Three Separated Axes (`0–10` Scale) + Combined Decision Grade

Every audited capability (and overall summary) is anchored on three explicit points:

- **`B` (Baseline)**: Effectiveness without this project, using a **specifically named alternative** (e.g., a vanilla frontier LLM prompt, plain Git + agent PRs, or a mature open-source tool).
- **`C` (Claimed)**: Effectiveness promised or implied by the README and marketing copy.
- **`A` (Actual)**: Evidence-grounded effectiveness from source code and empirical checks (reporting both out-of-the-box `A_oob` and working-environment potential `A_pot` when platform or setup friction depresses `A_oob` by `>= 1.0`).

From `B`, `C`, and `A` plus Runnability `R`, the audit derives:

| Metric | Definition | What It Answers |
| :--- | :--- | :--- |
| **Net Value Lift (`ΔV`)** | `A - B` (shown alongside `A`) | Does it actually beat the named baseline, and for whom? |
| **Hype Gap (`ΔH`)** | `max(0, C - A)` | How far ahead of reality are the author's claims? |
| **Promise Fulfillment (`F`)** | `(A - B) / (C - B)` *(with `0%` / `N/A` guards)* | How much of the promised gain was actually delivered? |
| **Runnability (`R`)** | `0–10` + `VERIFIED_PASS` / `PARTIAL_BUGS` / `BLOCKED_ENV` / `BROKEN_OOB` | Can a user actually run, load, or deploy it safely today? |

Missing local dependencies, paid API keys, or datasets are labeled `BLOCKED_ENV` (lowering confidence without unfairly scoring the project as broken). The report presents **both** three separated verdicts (Value, Runnability, Credibility) and a combined **`S / A / B / C / D / F`** grade.

### 2. Five Universal First-Principles Checks + Four Archetype Lenses

Every target is checked against five general invariants (see [hype-patterns.md](skills/anti-hype-audit/references/hype-patterns.md)):

1. **Prerequisite & Assumption Cost** — Hidden data, evaluator, hardware, OS, or platform prerequisites.
2. **Default-Path Fidelity** — Whether the out-of-the-box config, install command, license, and permissions match the headline claims.
3. **Output & Artifact Substance** — Direct inspection of shipped outputs, examples, or checkpoints for coherence vs. overfitting or brittle patch accumulation.
4. **Mechanism Integrity** — Whether the core loop actually works as claimed or silently degrades to stubs, manual labor, or circular self-checking.
5. **Named-Baseline Delta** — Whether actual results beat a realistic alternative.

Targets are classified into one primary archetype (`research_framework`, `tool_or_app`, `agent_skill`, or `wrapper_or_demo`) so the audit applies the right baseline and anti-cynicism guardrails (for example, pure-Markdown skills are evaluated on knowledge delta and loadability rather than penalized for having zero code lines).

---

## Workflow Architecture

```text
Input: GitHub URL (incl. /tree/<branch>) | .zip / .skill / .tar.gz | Local directory
  │
  ├─ Phase 0: Deterministic Python Scripts (zero third-party dependencies)
  │    ├─ scripts/ingest_target.py   Safe extraction (Zip Slip guard) / shallow git clone → inventory.json
  │    └─ scripts/static_scan.py     LOC ratios, stub/TODO scan, strict SKILL.md check, safety pre-gate → static_scan.json
  │
  ├─ Phase 1: Archetype Classification & Claim Ledger (C1..Cn with file:line)
  │
  ├─ Phase 2: Adaptive Parallel Subagents (5-agent full mode / 3-agent compact mode)
  │    ├─ Subagent A (read-only)  Tech, Architecture & Artifact Substance
  │    ├─ Subagent B (read-only)  Completeness, Tests, License & Security Hygiene
  │    ├─ Subagent C (read-only)  Hype & Claims-vs-Reality (C vs A)
  │    ├─ Subagent D (sandboxed)  Empirical Verification Ladder (L0 → L3)
  │    └─ Subagent E (read-only)  Named-Baseline Value (B → A) & Operability (R)
  │
  ├─ Phase 3: Cross-Examination (Empirical Output > Source Code > Tests > README)
  │
  └─ Phase 4: Structured Markdown Audit Report (anti-hype-report-<slug>.md)
```

---

## Installation

Requires Python 3.8+ (standard library only for bundled scripts) and `git` for GitHub URLs.

### Option 1: Copy into your Agent Skills directory (Recommended)

```bash
git clone https://github.com/<your-username>/anti-hype-audit.git
cp -r anti-hype-audit/skills/anti-hype-audit ~/.agents/skills/
```

Depending on your agent runtime, place `skills/anti-hype-audit` in its skills folder (for example `~/.claude/skills/`, `~/.codex/skills/`, `~/.agents/skills/`, or `.agents/skills/` in a workspace).

### Option 2: Install via `skills` CLI

```bash
npx skills add <your-username>/anti-hype-audit -g
```

---

## Usage

Once installed, ask your coding agent naturally:

```text
Audit https://github.com/owner/repo with anti-hype-audit and write a Markdown report.
```

```text
Check this zip archive (./my-tool.zip) — is it hype or genuinely useful? Test whether it actually runs.
```

You can also run the deterministic pre-scan scripts standalone:

```bash
python skills/anti-hype-audit/scripts/ingest_target.py --target https://github.com/owner/repo --out ./audit-work
python skills/anti-hype-audit/scripts/static_scan.py --source ./audit-work/repo --out ./audit-work/static_scan.json
```

---

## Repository Structure

```text
anti-hype-audit/
├── LICENSE
├── README.md
├── README.zh-CN.md
├── .gitignore
└── skills/
    └── anti-hype-audit/
        ├── SKILL.md                        # Core 5-phase orchestration workflow
        ├── scripts/
        │   ├── ingest_target.py            # Safe archive extraction, shallow clone, inventory.json
        │   └── static_scan.py              # LOC ratios, stubs, strict SKILL.md validation, safety pre-gate
        └── references/
            ├── hype-patterns.md            # 5 universal checks, 4 archetype lenses, anti-cynicism guardrails
            ├── subagent-prompts.md         # Standardized contracts for the 5 (or 3) audit subagents
            ├── scoring-rubric.md           # B/C/A (0–10) formulas, Runnability R, S–F decision matrix
            └── report-template.md          # Final Markdown audit report template
```

---

## Limitations & Scope

- **Multi-agent runtime**: Full parallel execution expects an agent runtime supporting subagents (e.g., Antigravity, Claude Code, Codex). In single-agent runtimes, the same 5 dimensions can still be executed sequentially.
- **Empirical boundaries**: By default, verification avoids running untrusted install scripts (`curl | sh`), mutating global packages, or spending paid API credits. Checks requiring external keys, GPUs, or uninstalled dependencies are transparently marked `BLOCKED_ENV` rather than fabricated.
- **Estimated intervals**: `B` and `A` scores carry `[low–high]` uncertainty intervals and confidence labels (`High / Medium / Low`) — treat them as structured engineering judgment grounded in cited evidence, not automated ground truth.

---

## License

[MIT](LICENSE)
