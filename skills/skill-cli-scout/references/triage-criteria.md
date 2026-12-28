# Discovery Triage & Preliminary Signal Guide

Use this reference in Phase 1 after `scripts/discover.py` returns `candidates.json`.
Remember: **Discovery triage is fast metadata screening, NOT a final audit.** Never assign B/C/A scores or claim a repo is "proven useful" or "vaporware" until `anti-hype-audit` inspects its source code and runs verification.

## 1. Quick Noise Filter (Drop Before Summarizing)

Drop candidates that slip past regex filters when they clearly are:
- Curated bookmark/link lists, course notes, or translated mirrors without runnable code or actionable `SKILL.md` specs.
- Unrelated libraries/models/datasets that merely mention `"cli"` or `"skill"` incidentally in their description.
- Empty placeholder repos or promotional landing pages.

## 2. Plain-Language Summarization Rules

For every kept candidate (`#1..#N`):
- Strip marketing buzzwords ("revolutionary", "10x", "all-in-one") and describe in **one plain sentence** what concrete task it targets.
- Distinguish clearly between:
  - **`Skill`**: Agent Skill package (`SKILL.md`, prompt workflow, references, helper scripts).
  - **`CLI`**: Standalone command-line tool, TUI, coding agent harness, or MCP server.
  - **`Hybrid`**: Both a runnable CLI/tool and bundled Agent Skills / plugins.

## 3. Preliminary Signals to Flag (Before User Decides to Audit)

Surface helpful metadata cues without overclaiming:
- **License cue**: Flag `AGPL-3.0`, `GPL`, `NOASSERTION`, or `NONE` early (matters for commercial adoption).
- **Maintenance cue**: Note `created_at` vs `pushed_at` (e.g., created 80 days ago and pushed yesterday = actively iterating; created 80 days ago and untouched since day 1 = possible one-shot dump).
- **Velocity cue**: High `star_velocity_per_day` often indicates viral hype *or* a breakout hit — a prime target to recommend for `anti-hype-audit` verification!
- **Scope mismatch cue**: If `scope=skills` is requested, prioritize repos explicitly structured as Agent Skills rather than general agent frameworks.

## 4. Recommended Handoff Prompt Format

End Phase 2 concisely:
- List `#1..#N` in a compact table (`# | Repo | Type | ★ (★/d) | Created / Pushed | Lang / License | 解决的问题（初步） | 初步观察`).
- Recommend 2–4 high-signal picks to audit first (explaining why in one line each).
- Ask: *"是否需要对其中项目进行深度实用性与反噱头验证？直接回复编号（如 `1, 3, 5`）即可调用 `anti-hype-audit` 输出实测报告；也可以调整筛选条件（如降低 star 阈值、切换为按更新时间或仅搜技能）重搜。"*
