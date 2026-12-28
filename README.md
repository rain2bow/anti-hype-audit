# anti-hype-audit

**English** · [简体中文](README.zh-CN.md)

**A BS detector for trending GitHub repos, Agent Skills, and CLI tools.**

Before you burn half an afternoon cloning a hyped repo, wrestling with broken installs, or trusting a flashy README, let your coding agent inspect the actual code, run safe checks, and give you straight answers to three questions:

1. **Is it actually better than what I already use?** (Real value over a named alternative)
2. **Does it actually run today?** (Setup friction, platform bugs, and safety gotchas)
3. **How much is the author exaggerating?** (Marketing claims vs. what the code actually does)

---

## Quick Example (30 Seconds to Understand)

Once installed, talk to your coding agent normally:

> **You:** Audit `https://github.com/owner/some-hot-tool` — is it hype or genuinely useful? Check if it actually runs.

**You get a Markdown report backed by `file:line` citations and real command output. The top verdict looks like this:**

```markdown
### Verdict: Grade C — Modest real help, heavily overhyped (don't buy into README expectations)

- Worth using? Compared to prompting a frontier LLM directly (baseline 3.0/10), it scores
  5.0/10 (+2.0 lift) — helpful only for Linux/Docker teams who already have labeled eval data.
- Runs out of the box? 6.0/10 (PARTIAL_BUGS) — Core CLI runs, but default paths break on Windows.
  Live LLM eval was skipped (no paid API key) and marked BLOCKED_ENV (not penalized as broken).
- How honest is the README? Promises 9.0/10 ("zero-config autonomous"), delivers 5.0/10
  (4.0-point hype gap, only 33% of promised gain delivered) — two headline steps actually require
  manual config wiring (src/runner.py:118-164).

Watch out for:
1. README's one-line installer pipes a remote script straight to bash — skip it.
2. Shipped examples look patched together for one demo rather than generalizing cleanly.
```

**Want to find fresh tools first instead of auditing one by one?**

> **You:** Find practical Agent Skills and CLI tools created in the last 3 months with 500+ stars. Show me a short list first before auditing anything.

Your agent filters out `awesome-*` link lists, shows a numbered summary table, and waits. Reply **`audit 1 and 4`**, and it hands only those picks to `anti-hype-audit`.

---

## What's Inside (`skills/`)

This repo includes **two companion Agent Skills** you can install together or separately:

### 1. `anti-hype-audit` — Deep Repo / Skill / Archive Inspector
[Skill spec](skills/anti-hype-audit/SKILL.md)

Give it a GitHub URL (including `/tree/<branch>/<subpath>` or SSH), a `.zip` / `.skill` / `.tar.gz` archive, or a local folder:

- **Runs zero-dependency Python scripts first**: Safely unpacks archives (blocking Zip/Tar Slip, symlinks, and zip bombs), counts real code vs. test vs. doc lines, checks `SKILL.md` syntax and broken links, and flags risky patterns (`curl | bash`, hardcoded keys/PEMs, nested `postinstall` hooks) before anything runs.
- **Checks from 5 angles with hard evidence**: Reviews architecture/code depth, completeness/tests/licenses, claim-by-claim README accuracy, safe empirical execution, and comparison against real alternatives. Uses parallel subagents when your runtime supports them, and falls back smoothly to sequential checks in single-agent tools. Every claim must cite `file:line` or exact terminal output.
- **Separates usefulness, runnability, and hype**:
  - A tool that beats a naive baseline (`3 → 5`) while overpromising (`9`) is called out honestly for **both**: real `+2` lift, massive `4`-point hype gap.
  - Missing local GPUs, datasets, or paid API keys are labeled `BLOCKED_ENV` (lowering confidence without falsely calling the project broken).
  - If a project crashes out of the box or has unsafe defaults (`R < 5.0`), its grade is capped at **`B`** — no `S` grade for broken software.
- **Optional local SQLite tracker (`audit_store.py`)**: Saves scan snapshots and audit verdicts locally so recurring scans skip unchanged commits automatically, and exports clean JSON for your own dashboard or Bench site.

### 2. `skill-cli-scout` — Configurable Discovery Radar
[Skill spec](skills/skill-cli-scout/SKILL.md)

Helps you spot newly emerging Agent Skills and CLI tools without manually browsing GitHub every day:

- **Fully configurable filters**: Sources (default `github`, optional `hn`), min stars (default `500`), lookback window (default `90` days), filter by creation date or recent push (`created` / `updated`), and scope (`both`, `skills`, or `cli`).
- **Always summarizes and asks first**: Strips out `awesome-*` bookmark lists and fluff, shows star velocity and plain-English one-liners, and **asks which items you want audited** before spending tokens on deep inspection.
- **Skips already-audited repos**: Pass `--audit-db` to automatically ignore repos already stored in `anti-hype-audit`'s SQLite database.

---

## How to Read the Scores & Grades

Every audit places three anchors on one **0–10 scale**:

- **`B` (Baseline)**: How well a **named alternative** works without this project (e.g., *"vanilla LLM prompt"* or *"plain Git + coding agent"*).
- **`C` (Claimed)**: What the README promises or implies.
- **`A` (Actual)**: What the code and tests actually deliver (plus `A_pot` if fixing a clear environment constraint like Linux/Docker raises it by `>= 1.0`).

Four plain numbers come straight out of those three:
- **Real Lift (`ΔV = A - B`)**: How much better it is than the named baseline.
- **Hype Gap (`ΔH = max(0, C - A)`)**: How far ahead of reality the marketing is (lower = more honest).
- **Promise Fulfillment (`F = (A - B) / (C - B)`)**: Share of promised improvement actually delivered.
- **Runnability (`R`, 0–10)**: How smoothly and safely it runs today.

Combined grades:
- **`S`**: Big real lift, honest README, runs cleanly.
- **`A`**: Real value, but heavily overhyped — ignore the marketing and use the core.
- **`B`**: Modest lift, honest author — good fit for a specific niche.
- **`C`**: Small lift, misleading hype — don't invest based on README claims.
- **`D`**: Honest prototype/experiment — fine to read/learn from, weaker than existing tools.
- **`F`**: Loud hype and worse than existing alternatives — skip it.

---

## Installation

All bundled scripts use **Python 3.8+ standard library only** (zero `pip install`; `audit_store.py` uses stdlib `sqlite3`) and `git` for GitHub URLs.

### Option 1: Copy into your Agent Skills directory (Recommended)

**macOS / Linux:**
```bash
git clone https://github.com/rain2bow/anti-hype-audit.git
mkdir -p ~/.agents/skills
cp -r anti-hype-audit/skills/anti-hype-audit ~/.agents/skills/
cp -r anti-hype-audit/skills/skill-cli-scout ~/.agents/skills/
```

**Windows (PowerShell):**
```powershell
git clone https://github.com/rain2bow/anti-hype-audit.git
New-Item -ItemType Directory -Force "$HOME\.agents\skills" | Out-Null
Copy-Item -Recurse -Force anti-hype-audit\skills\anti-hype-audit "$HOME\.agents\skills\"
Copy-Item -Recurse -Force anti-hype-audit\skills\skill-cli-scout "$HOME\.agents\skills\"
```

Use your runtime's skills folder if different (e.g., `~/.claude/skills/`, `~/.codex/skills/`, or `.agents/skills/` inside a workspace).

### Option 2: Install via `skills` CLI

```bash
npx skills add rain2bow/anti-hype-audit -g
```

---

## Standalone CLI (For Daily Scans or Your Own Bench Site)

You can also run the bundled scripts directly without an agent:

```bash
# 1. Scout recent high-signal skills & CLI tools (skipping repos already in audit.db)
python skills/skill-cli-scout/scripts/discover.py --sources github --min-stars 500 --days 90 --time-field created --scope both --audit-db ~/.anti-hype-audit/audit.db --out ./candidates.json

# 2. Safe ingest + static scan (pass source_dir from inventory.json, e.g., ./audit-work/repo)
python skills/anti-hype-audit/scripts/ingest_target.py --target https://github.com/owner/repo --out ./audit-work
python skills/anti-hype-audit/scripts/static_scan.py --source ./audit-work/repo --out ./audit-work/static_scan.json

# 3. Persist to local SQLite (default: ~/.anti-hype-audit/audit.db), dedupe & export JSON
python skills/anti-hype-audit/scripts/audit_store.py save-scan --inventory ./audit-work/inventory.json --static ./audit-work/static_scan.json
python skills/anti-hype-audit/scripts/audit_store.py check --target-key github:owner/repo --commit <sha>
python skills/anti-hype-audit/scripts/audit_store.py save-audit --json ./audit-work/audit_result.json
python skills/anti-hype-audit/scripts/audit_store.py list
python skills/anti-hype-audit/scripts/audit_store.py export --out ./bench-audits.json
```

Run the unit test suite:

```bash
python -m unittest discover -s tests -v
```

---

## Repository Structure

```text
anti-hype-audit/
├── .github/workflows/ci.yml                # Cross-platform (Linux + Windows) unit test CI
├── tests/test_anti_hype_audit.py           # 18 regression tests (security, parsers, SQLite, scout)
├── README.md
├── README.zh-CN.md
└── skills/
    ├── anti-hype-audit/                    # Deep audit skill
    │   ├── SKILL.md
    │   ├── scripts/
    │   │   ├── ingest_target.py            # Safe clone/extract (Zip/Tar Slip + bomb guard)
    │   │   ├── static_scan.py              # LOC ratios, SKILL.md validator, safety pre-gate
    │   │   └── audit_store.py              # Local SQLite cache, history & JSON export
    │   └── references/
    │       ├── hype-patterns.md            # Common hype patterns & anti-cynicism guardrails
    │       ├── subagent-prompts.md         # Multi-angle review prompts + sequential fallback
    │       ├── scoring-rubric.md           # B/C/A scoring math & S–F grade rules
    │       └── report-template.md          # Markdown report template
    └── skill-cli-scout/                    # Discovery scout skill
        ├── SKILL.md
        ├── config.example.json             # Default filter settings
        ├── scripts/discover.py             # GitHub / HN search, noise filter & SQLite dedupe
        └── references/triage-criteria.md   # Quick triage & handoff guide
```

---

## Honest Limitations

- **Parallel speed depends on your agent runtime**: Subagent-capable runtimes (Antigravity, Claude Code, Codex) get independent parallel checks; single-agent runtimes still work sequentially, with less isolation.
- **Safety over blind execution**: Never runs untrusted `curl | sh` installers, mutates global packages, or spends paid API credits by default. Blocked checks are honestly marked `BLOCKED_ENV`.
- **Scores are structured judgment, not ground truth**: File stats, security scans, and SQLite math are 100% deterministic, while 0–10 scores are AI engineering estimates backed by cited lines and intervals so you can verify them yourself.
- **GitHub Search rate limit**: Unauthenticated GitHub Search allows 10 requests/minute (`skill-cli-scout` respects spacing and supports `GITHUB_TOKEN` / `GH_TOKEN`).

---

## License

[MIT](LICENSE)
