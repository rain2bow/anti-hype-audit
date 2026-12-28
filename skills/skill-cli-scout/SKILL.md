---
name: skill-cli-scout
description: Discover recently created or updated high-signal Agent Skills and CLI tools with configurable sources (default GitHub, optional Hacker News / web), minimum star threshold (default 500), lookback window and time field (default created within 3 months, configurable to updated/pushed), and coverage scope (default skills and CLI, or skills-only / cli-only). Summarizes candidates first, then asks the user which ones to verify for practicality and hype using the anti-hype-audit skill. Use when the user asks to find recent useful agent skills or CLI tools, scout trending GitHub repos by stars/time window, or run a discover-then-audit workflow.
---

# Skill & CLI Scout

Discover recent, high-signal **Agent Skills** and **CLI tools**, present a concise noise-filtered summary first, and **ask the user before running deep verification via `anti-hype-audit`**.

## Default Configuration (All User-Configurable)

Extract overrides from the user's message (or a config JSON file such as [config.example.json](./config.example.json)); apply these defaults whenever omitted:

| Parameter | Default | Supported Values / CLI Flag |
| :--- | :--- | :--- |
| **Source** | `github` | `github`, `hn` (Hacker News Algolia), or `github,hn` (+ optional `web` supplement via search tool) (`--sources`) |
| **Min Stars** | `500` | Any non-negative integer (`--min-stars`) |
| **Time Window** | `90` days (3 months) | Any `--days N` or explicit `--since YYYY-MM-DD` |
| **Time Field** | `created` | `created` (repo creation date) or `updated` / `pushed` (recent code activity) (`--time-field`) |
| **Coverage** | `both` (Skills + CLI) | `both`, `skills` (Skills only), or `cli` (CLI tools only) (`--scope`) |
| **Extra Filters & Dedupe** | `exclude_awesome=true`, `limit=20` | `--keywords`, `--topics`, `--limit`, `--include-awesome`, `--seen <file>`, `--audit-db <sqlite_db>` |

## Workflow

Execute these 3 phases strictly in order. **Never jump directly into deep cloning/auditing before Phase 2 user confirmation.**

### Phase 1: Deterministic Discovery & Triage

1. **Run the discovery script** [scripts/discover.py](./scripts/discover.py) (zero third-party dependencies):
   ```bash
   python "<skill_dir>/scripts/discover.py" \
     --sources github \
     --min-stars 500 \
     --days 90 \
     --time-field created \
     --scope both \
     --limit 20 \
     --out "<work_dir>/candidates.json"
   ```
   - If blocked by an offline sandbox restriction, retry only this discovery command with network access enabled.
   - If the user also requested web sources (`web`), supplement with targeted web searches and merge any newly found GitHub repos (applying the same star/date filters).
   - For recurring daily scouting, pass `--seen <seen.json>` and/or `--audit-db ~/.anti-hype-audit/audit.db` to skip repositories already seen or audited in `anti-hype-audit`'s local SQLite store.

2. **Apply fast editorial triage** using [references/triage-criteria.md](./references/triage-criteria.md):
   - Filter out leftover curated link lists, wrapper spam, or off-topic repos that slipped past regex filters.
   - Group remaining candidates cleanly into **Agent Skills** (`skill` / `hybrid`) and **CLI Tools** (`cli`), noting star count, star velocity (`★/day`), created/pushed dates, primary language, license, and a plain-language one-liner of what real problem it claims to solve.
   - Flag obvious preliminary signals worth checking (e.g., `NO LICENSE` / `AGPL`, pure-Markdown skill, high velocity spike, likely wrapper) — clearly marked as **preliminary metadata signals, NOT audited verdicts**.

### Phase 2: Present Summary & Confirm Deep Verification (Mandatory Gate)

Present the discovery report cleanly in chat:
1. State the exact active filter configuration (`sources`, `min_stars`, `since`, `time_field`, `scope`) and total candidates found vs shown.
2. Output a numbered summary table (`#1..#N`) so the user can pick items effortlessly by number.
3. Highlight 2–4 standout candidates that look most worth verifying (and why).
4. **Stop and ask the user explicitly**:
   - Ask whether they want to verify the real practicality, runnability, and hype level of any candidates, and invite them to reply with item numbers (e.g., `1, 3, 5`) or repo URLs (or adjust filter thresholds and re-search).

### Phase 3: Conditional Handoff to `anti-hype-audit`

Only after the user confirms which candidates to verify:
1. Activate and follow the **`anti-hype-audit`** skill (`SKILL.md`) for the selected repositories.
2. Run full deterministic ingestion, static scan, archetype classification, multi-dimensional exploration, and B/C/A + Runnability synthesis (optionally persisting results via `audit_store.py`).
3. Save individual Markdown reports (`anti-hype-report-<slug>.md`) and a comparison table (when 2+ candidates are verified) into the workspace, and present the final verdict summary with clickable links.
