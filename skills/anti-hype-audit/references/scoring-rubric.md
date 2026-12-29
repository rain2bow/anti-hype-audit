# Scoring Rubric & Verdict Rules

This rubric keeps internal scoring disciplined while ensuring the final report reads in **plain language** (no single-letter abbreviations or invented status codes in user-facing prose).

---

## 1. Unified `0–10` Scale

Evaluate every capability on one consistent **`0–10` scale** (`0.5` step granularity, with an uncertainty range `[low–high]` and Confidence `高/High | 中/Medium | 低/Low`):

| Score | Plain Meaning |
| :---: | :--- |
| `0–1` | Broken, empty, or actively harmful |
| `2–3` | Naive / minimal baseline (e.g., raw one-shot prompt or quick manual script) |
| `4–5` | Usable working tool or noticeable improvement, but rough edges or clear gaps |
| `6–7` | Solid, reliable workflow tool or mature standard open-source alternative |
| `8–9` | Industry-leading / production-grade standard |
| `10` | Idealized / near-flawless claim |

### Three Reference Anchors (Always Name Explicitly — Never Use Single-Letter Shorthand in Final Report)
1. **现有方案分 (Baseline Score, `0–10`)**: Effectiveness **without this project**, using a **specifically named alternative** (e.g., *"vanilla frontier LLM prompt"*, *"plain Git + coding agent PRs"*, *"LibreOffice / Blender"*). Never compare against an unnamed vague baseline.
2. **作者宣传分 (Claimed Score, `0–10`)**: Effectiveness promised or implied by the README, headline benchmarks, badges, and marketing copy.
3. **实测表现分 (Actual Score, `0–10`)**: Evidence-grounded effectiveness from reading source code and running safe checks.
   - Default to **out-of-the-box actual effectiveness**.
   - Only when fixable platform/setup friction depresses out-of-the-box effectiveness by `>= 1.0` point (e.g., broken on Windows but works cleanly on Linux/Docker), note the working-environment potential in plain words along with the exact precondition.

---

## 2. Four Core Diagnostics (Derived Directly from the Three Anchors + Runnability)

### 1. 实际提升 (Net Value Lift = `实测表现分 - 现有方案分`)
Answers: *"Does it genuinely beat the named alternative, and for whom?"*

| Range | Plain Label |
| :---: | :--- |
| `>= +2.0` | **明显提升** |
| `+0.5` to `+1.9` | **略有提升** |
| `-0.4` to `+0.4` | **基本持平** |
| `<= -0.5` | **不如现有方案** |

*Always state the absolute Actual score alongside the lift (e.g., `3.0 → 5.0 (+2.0)` vs `7.0 → 9.0 (+2.0)`).*

### 2. 宣传水分 (Hype Gap = `max(0, 作者宣传分 - 实测表现分)`)
Answers: *"How far ahead of reality is the author's marketing?"* (Independent of whether the tool is useful!)

| Range | Plain Label | Meaning |
| :---: | :--- | :--- |
| `<= 1.0` | **基本如实** | Claims match or understate reality (if Actual > Claimed, note `低调实在`) |
| `1.1 – 1.5` | **轻微包装** | Minor optimism or localized gaps; still within credible threshold (`<= 1.5`) |
| `1.6 – 3.0` | **明显夸大** | Do not trust marketing expectations; judge only the verified core |
| `> 3.0` | **严重吹牛** | Marketing claims are detached from reality |

### 3. 承诺兑现度 (Promise Fulfillment Rate)
Answers: *"Of the improvement promised over the baseline, how much was actually delivered?"*

- If `作者宣传分 > 现有方案分` and `实测表现分 >= 现有方案分`:
  - `round((实测表现分 - 现有方案分) / (作者宣传分 - 现有方案分) * 100)%` (if `实测表现分 > 作者宣传分`, write `>100%（超额兑现）`).
- If `作者宣传分 > 现有方案分` and `实测表现分 < 现有方案分`:
  - `0%（负提升）` — never emit confusing negative percentages.
- If `作者宣传分 <= 现有方案分` (honest prototype not claiming to beat mature alternatives):
  - `不适用（未宣称超越现有方案）`.
- **Small-Gap Guard**: When `0 < (作者宣传分 - 现有方案分) < 1.5`, single-point percentages amplify `±0.5` estimation noise; always read alongside the actual score interval and raw lift/gap.

### 4. 上手与运行 (Runnability & Operability, `0–10`) + Plain Status
Answers: *"Can a user safely install, load, or run it today — independent of whether the idea is valuable?"*

- **Plain Run Status** (mapped cleanly to `audit_store.py` enum `VERIFIED_PASS | PARTIAL_BUGS | BLOCKED_ENV | BROKEN_OOB` only when writing JSON to SQLite):
  - **实测通过** (`VERIFIED_PASS`): Core static, smoke, test, and boundary checks passed cleanly.
  - **部分可用（有已知问题）** (`PARTIAL_BUGS`): Runs, with confirmed non-fatal bugs or missing paths.
  - **受限于本机环境未全跑** (`BLOCKED_ENV`): Could not run live checks due to missing local dependency, paid API key, GPU, or dataset. **Hard rule: lowers Confidence, NEVER penalizes code quality or marks the project broken.**
  - **开箱报错** (`BROKEN_OOB`): Deterministic crash, missing entry point, or platform failure confirmed out of the box.
- **Score (`0–10`)**: Average of empirical test runnability and practical setup/platform/safety friction (`round((empirical_score + setup_operability_score) / 2, 1)`):
  - `8.0–10.0`: Drop-in ready, clean install, safe defaults.
  - `6.0–7.5`: Usable with minor setup steps or documented caveats.
  - `4.0–5.5`: High friction (heavy deps, platform limits, cloud/license lock-in, or unsafe defaults).
  - `0.0–3.5`: Broken out of the box or unacceptably fragile/unsafe.

---

## 3. Final Decision Verdict (Plain Verdict + Grade)

Combine **实际提升 (Net Value Lift)** and **宣传水分 (Hype Gap)**, modulated by **上手与运行 (Runnability)**:

| 实际提升 (vs 现有方案) | 宣传基本实在（水分 `<= 1.5`） | 宣传明显夸大（水分 `> 1.5`） |
| :--- | :--- | :--- |
| **明显提升 (`>= +2.0`)** | **强烈推荐 (S)** *(要求上手与运行 `>= 5.0`)*<br>`>= 6.0` 可直接用；`5.0–5.9` 按前提配置后用；**`< 5.0` 封顶为 B 级**（出厂不可直接推荐，另注修复后潜力） | **东西有用，但别信宣传 (A)** *(要求上手与运行 `>= 5.0`)*<br>滤掉营销话术，按实测水平采用（`< 5.0` 时降为 **B 级**并标明坑点） |
| **略有提升 (`+0.5` 至 `+1.9`)** | **小众可用且实在 (B)**<br>定位克制，符合适用人群则值得按需用 | **宣传水分过大，慎用 (C)**<br>承诺兑现度低，勿按宣传投入；仅在缺更好方案时参考 |
| **持平或更差 (`< +0.5`)** | **诚实半成品·仅参考 (D)**<br>作者未欺骗，但当前不如现有方案，仅适合学习研究 | **纯噱头·直接绕道 (F)**<br>既夸大其词又不如现有方案，直接跳过 |

*Runnability Cap Rule*: **上手与运行 `< 5.0` 时，出厂综合定级封顶为 B 级**（不能给 `S` 或 `A`），同时用大白话注明修复前提下的潜力表现。

---

## 4. Five Non-Overlapping Chart Dimensions (`0–10`, Shown in Radar Chart)

Use these exact 5 distinct dimensions in the report's Mermaid `radar-beta` radar chart and summary table (no redundant sub-tables):

| Dimension | What It Measures (Distinct Scope) |
| :--- | :--- |
| **相对现有方案价值** | Real problem fit and actual improvement over the named alternative |
| **上手与运行** | Empirical pass rate, installation/platform friction, safety & lock-in posture |
| **宣传可信度** | Directly anchored to `10 - 宣传水分` (cross-checked against every README claim) |
| **技术实现深度** | Genuine engineering / non-obvious domain craft vs thin wrapper or generic prose |
| **工程完成度** | Real implementation vs stubs, test authenticity, CI, link/license/packaging hygiene |

---

## 5. Cross-Examination & Anti-Cynicism Rules

1. **Evidence Precedence**: `Observed Command Output > Primary Source Code > Tests & Manifests > README Claims`.
2. **Anti-Cynicism Guardrail**: Small utilities, focused pure-Markdown skills with concrete domain craft, and candidly labeled prototypes must NOT be penalized on 宣传可信度 for being small or experimental — reflect maturity/scope honestly in 实测表现 and 上手与运行 instead.
3. **Static Metrics Are Entry Clues, Not Verdicts**: Never reward or penalize raw static counts (LOC, test ratio, TODO totals, marketing-word frequency) in isolation — a clean 200-line tool can beat a 20,000-line bloated codebase, mature repos legitimately carry non-critical TODOs, and marketing terms only count as hype when contradicted by actual source/runtime behavior.
4. **Progress Bar Helper** (for the plain-text fallback column in the report table): round score to nearest integer `k` (`0–10`) and render `█` × `k` + `░` × `(10 - k)` (e.g., `8.0` → `████████░░`).
