# anti-hype-audit

**English** · [简体中文](README.zh-CN.md)

Find out whether a trending GitHub repo, Agent Skill, or CLI tool is **actually useful, actually runnable, and honestly marketed**.

---

## Getting Started

### 1. Install

Requires Python 3.8+ (standard library only, zero `pip install`) and `git`:

```bash
# Option 1: Install via skills CLI
npx skills add rain2bow/anti-hype-audit -g
```

Or copy into your Agent Skills directory (e.g. `~/.agents/skills/`, `~/.claude/skills/`, `~/.codex/skills/`):

```bash
git clone https://github.com/rain2bow/anti-hype-audit.git
mkdir -p ~/.agents/skills
cp -r anti-hype-audit/skills/anti-hype-audit ~/.agents/skills/
cp -r anti-hype-audit/skills/skill-cli-scout ~/.agents/skills/
```

Windows PowerShell:
```powershell
git clone https://github.com/rain2bow/anti-hype-audit.git
New-Item -ItemType Directory -Force "$HOME\.agents\skills" | Out-Null
Copy-Item -Recurse -Force anti-hype-audit\skills\anti-hype-audit "$HOME\.agents\skills\"
Copy-Item -Recurse -Force anti-hype-audit\skills\skill-cli-scout "$HOME\.agents\skills\"
```

### 2. Copy-Paste Prompts

#### Discover + Audit (Search first, verify only what you pick)

```text
Use skill-cli-scout to find practical Agent Skills and CLI tools created in the last 3 months with 500+ stars. Filter out curated link lists and show me a numbered summary first; once I pick items, verify their real usefulness and hype level with anti-hype-audit.
```

**What it does:** Searches GitHub (and optionally Hacker News), drops `awesome-*` bookmark lists, and shows a clean numbered shortlist. Reply with item numbers (e.g. `audit 1 and 4`) to run deep code inspection only on the ones you care about.

#### Audit a Single Repo or Archive Directly

```text
Use anti-hype-audit to inspect https://github.com/owner/repo (or ./tool.zip). Tell me if it actually beats standard alternatives, whether it runs out of the box, and how much the README exaggerates, then save a Markdown report.
```

**What it does:** Safely clones/unpacks the target, runs static & safety checks, reads the actual source code, tests whether it runs, and writes an evidence-cited (`file:line`) Markdown report separating **real value**, **runnability**, and **hype**, plus gotchas and an `S–F` grade.

---

## Included Skills

| Skill | What It Does |
| :--- | :--- |
| [**`skill-cli-scout`**](skills/skill-cli-scout/SKILL.md) | **Discover trending Skills & CLIs**: Configurable source (default GitHub), min stars (default 500), time window (default last 3 months, by created or updated date), and scope (skills + CLI or skills-only). Always summarizes first and asks before auditing. |
| [**`anti-hype-audit`**](skills/anti-hype-audit/SKILL.md) | **Deep anti-hype inspection**: Safely unpacks & scans code, checks claims against source, tests runnability without blind installs, and separates value, runnability, and hype. Includes an optional local SQLite store (`audit_store.py`) for incremental dedupe and JSON export. |

---

## Repository Structure

```text
anti-hype-audit/
├── skills/
│   ├── anti-hype-audit/     # Deep anti-hype audit skill (safe ingest/scan, SQLite store, scoring & report templates)
│   └── skill-cli-scout/     # Trending skill & CLI discovery skill (GitHub/HN search, noise filter, SQLite dedupe)
├── tests/                   # Unit & security regression tests
└── .github/workflows/       # Linux + Windows CI
```

## Tests

```bash
python -m unittest discover -s tests -v
```

See [`skills/anti-hype-audit/SKILL.md`](skills/anti-hype-audit/SKILL.md) and [`skills/skill-cli-scout/SKILL.md`](skills/skill-cli-scout/SKILL.md) for full options and CLI usage.

## License

[MIT](LICENSE)
