# Scoring Rubric & Verdict Matrix (v2: B/C/A + Runnability Model)

Every audit separates **real value over a named baseline**, **runnability/operability**, and **hype/claim inflation**, then synthesizes both **separated diagnostics** and a **combined decision grade**.

---

## 1. The Unified `0–10` Capability Scale (B / C / A)

Measure every core capability (and the overall summary) on one consistent **`0–10` scale** (`0.5` step granularity, with uncertainty range `[low–high]` and Confidence `High | Medium | Low`):

| Anchor | Meaning |
| :---: | :--- |
| `0–1` | Broken, empty, or actively harmful |
| `2–3` | Minimal / naive baseline (e.g., raw one-shot LLM prompt, manual script) |
| `4–5` | Usable working tool or clear improvement, but noticeable gaps or rough edges |
| `6–7` | Solid, reliable workflow tool or mature standard open-source baseline |
| `8–9` | Industry-leading / production-grade incumbent standard |
| `10` | Idealized / near-flawless claim |

### The Three Anchor Points
1. **`B` — Baseline (基线效果, `0–10`)**: Effectiveness **without this project**, using a **specifically named alternative** (e.g., *"vanilla frontier LLM prompt"*, *"plain Git + coding agent PRs"*, *"LibreOffice / GIMP / Blender"*, *"Codex CLI / Claude Code"*).
   - *Hard rule:* Never use an unnamed vague baseline. If no defensible baseline can be named, mark Lift as `N/A (无明确基线)`.
2. **`C` — Claimed (宣传效果, `0–10`)**: Effectiveness promised or implied by the README, headline benchmarks, badges, and marketing copy.
3. **`A` — Actual (实际效果, `0–10`)**: Evidence-grounded effectiveness based on source code and empirical runs.
   - Report **`A_oob`** (Out-of-the-Box Actual) for what works today out of the box.
   - When real platform/setup friction depresses `A_oob` by `>= 1.0` point relative to the tool's intended environment (e.g., broken on Windows but works on Linux/WSL2; unsafe on host OS but effective in Docker), also report **`A_pot`** (Working-Env Potential) and state the exact precondition!

---

## 2. Four Separated Core Metrics

Compute directly from `B`, `C`, `A` (use `A_oob` as default for out-of-the-box verdicts, and show `A_pot` alongside when applicable):

### Metric 1: Net Value Lift (`ΔV = A - B`) + Absolute Level (`A`)
Answers: *"Does it actually improve over the named baseline, and where does it land in absolute terms?"*

| Range | Band | Interpretation |
| :---: | :--- | :--- |
| `ΔV >= +2.0` | **显著正向提升** | Meaningful, clear value gain over the baseline |
| `+0.5 <= ΔV < +2.0` | **轻度正向提升** | Real but incremental / niche value gain |
| `-0.5 < ΔV < +0.5` | **基本持平** | Negligible gain over simply using the baseline |
| `ΔV <= -0.5` | **负提升** | Worse than baseline (higher friction, regressions, or beaten by mature OSS) |

*Always report `A` alongside `ΔV` (e.g., `B=3.0 → A=5.0 (+2.0)` vs `B=7.0 → A=9.0 (+2.0)`).*

### Metric 2: Hype / Claim Gap (`ΔH = max(0, C - A)`)
Answers: *"How far ahead of reality is the author's marketing?"* (Independent of whether the tool is useful!)

| Range | Band | Credibility Verdict |
| :---: | :--- | :--- |
| `ΔH <= 1.0` | **务实克制 (Grounded)** | Claims align with or understate reality (`A > C` → note `低调实干`) |
| `1.0 < ΔH <= 1.5` | **轻微包装 (Mild Polish)** | Minor marketing optimism or localized gaps; still within credible threshold (`<= 1.5`) |
| `1.5 < ΔH <= 3.0` | **中度夸大 (Inflated)** | Noticeable gap; **do not trust marketing expectations**, judge only verified core |
| `ΔH > 3.0` | **重度噱头 (Heavy Hype)** | Claims are severely detached from reality |

### Metric 3: Promise Fulfillment Rate (`F`)
Answers: *"Of the incremental gain the author promised (`C - B`), how much was actually delivered (`A - B`)?"*

- If `C > B` and `A >= B`:
  - `F = round((A - B) / (C - B) * 100)%` (if `A > C`, write `>100% (超额兑现)`).
- If `C > B` and `A < B`:
  - `F = 0% (负提升)` — never emit confusing negative percentages.
- If `C <= B` (author did not claim to beat the baseline, e.g., honest prototype):
  - `F = N/A (未宣称超越基线)` — avoids division by zero.
- **Small-Denominator Stability Guard**: When `0 < C - B < 1.5`, a `±0.5` shift in `A` causes large swings in `F%`. Always interpret `F%` alongside the `[low–high]` interval on `A` and raw `ΔV` / `ΔH` rather than over-reading a single percentage.

*Worked illustration:* `B = 3.0, C = 9.0, A = 5.0` → **`ΔV = +2.0` (有真实提升)**, **`ΔH = 4.0` (中重度夸大)**, **`F = 33%` (仅兑现 1/3 承诺)** → *"确实比传统方案好，但和宣传差距过大，绝不可按 9 分预期投入。"*

### Metric 4: Runnability & Operability (`R`, `0–10`) + Execution Status
Answers: *"Can a user actually run, load, or deploy it safely today — independent of whether the idea is valuable?"*

Split explicitly into:
1. **Execution / Loadability Status (`Status`)**:
   - `VERIFIED_PASS`: Core L1–L3 checks passed cleanly.
   - `PARTIAL_BUGS`: Runs, with confirmed non-fatal bugs or missing paths.
   - `BLOCKED_ENV`: Could not run due to missing local dependency, paid API key, GPU, or dataset. **Crucial rule: `BLOCKED_ENV` lowers Confidence (`Medium`/`Low`), NEVER auto-penalizes `A` or `R` as "broken"!**
   - `BROKEN_OOB`: Deterministic crash, missing entry point, or platform failure confirmed on target OS/runtime.
   - *(For pure-Markdown Agent Skills: evaluate **Loadability & Actionability** — strict YAML frontmatter schema compliance, link integrity, clone/context weight, and operational clarity.)*
2. **Operability Score (`R`, `0–10`)**: Defined deterministically as **`R = round((R1 + R2) / 2, 1)`** (combining observed empirical runnability/loadability `R1` from Subagent D with prerequisite/platform/lock-in/safety operability `R2` from Subagent E):
   - `8.0–10.0`: Drop-in ready, clean install, safe defaults.
   - `6.0–7.5`: Usable with minor setup steps or documented caveats.
   - `4.0–5.5`: High friction (heavy deps, platform limits, cloud/license lock-in, or unsafe defaults requiring containerization).
   - `0.0–3.5`: Broken out of the box or unacceptably fragile/unsafe.

---

## 3. Combined Decision Matrix (`ΔV 价值提升 × ΔH 宣传落差`, Modulated by `R`)

Every report provides **both**:
1. **Three Separated Verdicts** (Value `B→A (ΔV)`, Runnability `R + Status`, Credibility `C vs A (ΔH, F%)`), AND
2. **One Combined Action Grade (`S / A / B / C / D / F`)**:

| Net Value Lift (`ΔV = A - B`) | Grounded / Credible (`ΔH <= 1.5`) | Inflated / Hyped (`ΔH > 1.5`) |
| :--- | :--- | :--- |
| **Significant Lift (`ΔV >= +2.0`)** | **S · 务实高价值** *(requires `R >= 5.0`)*<br>`R >= 6.0`: 推荐直接使用；`5.0 <= R < 6.0`: 值得按前提配置后用；**`R < 5.0` 封顶为 B 级**（出厂不可直接推荐，另注修复前提下的 `A_pot` 潜力） | **A · 有真价值但宣传过头** *(requires `R >= 5.0`)*<br>滤掉营销话术，仅按实际 `A` 预期采用（`R < 5.0` 时降为 **B 级**并标明落地门槛） |
| **Modest Lift (`+0.5 <= ΔV < +2.0`)** | **B · 小而诚实 · 特定场景可用**<br>定位克制，符合适用人群则值得按需用 | **C · 略有提升但宣传不可信**<br>兑现率低，勿按宣传投入；仅在缺更好方案时谨慎参考 |
| **Flat or Negative (`ΔV < +0.5`)** | **D · 诚实半成品 / 实验参考**<br>作者未欺骗，但当前弱于基线，仅适合学习研究 | **F · 高噱头低价值 · 劝退避坑**<br>既夸大其词又不如传统方案，直接跳过 |

*Runnability Cap Rule:* **`R < 5.0` caps the out-of-the-box Combined Grade at `B`** — a target that crashes out of the box or ships with unsafe defaults cannot receive an `S` or `A` out-of-the-box recommendation, even if its concept or working-env potential (`A_pot`) is strong. Always disclose `A_pot` and the exact precondition when this cap triggers.

*Multi-Capability Variance Rule:* For large/multi-module repos (e.g., monorepos with both strong modules and broken/locked modules), **always compute per-capability B/C/A rows** and explicitly highlight the split rather than letting a single average hide the truth.

---

## 4. Five Supporting Diagnostic Dimensions (`0–10` + Confidence)

| Dimension | What It Measures |
| :--- | :--- |
| **实现技术 / 工艺深度** | Real engineering / non-obvious domain craft vs thin wrapper / generic prose |
| **完成度与工程卫生** | Real implementation vs stubs, test authenticity, CI, link/license/packaging hygiene |
| **宣传诚实度** | Directly anchored to `10 - ΔH` (cross-checked against Claim Ledger) |
| **实测可运行度 (`R`)** | L0–L3 empirical pass rate, platform/setup friction, safety & lock-in posture |
| **相对基线价值 (`B→A`)** | Real problem fit, named-baseline lift `ΔV`, target audience clarity |

Confidence levels:
- `High`: Core source directly read AND L1–L2+ verification ran cleanly (or deterministic defect empirically confirmed).
- `Medium`: Core source thoroughly read, but live benchmark/runtime partially `BLOCKED_ENV` (e.g., API key / external dataset).
- `Low`: Significant visibility or execution gaps; treat scores as provisional estimates.

---

## 5. Cross-Examination & Anti-Cynicism Rules

1. **Authority Precedence on Conflicts**: `Observed Empirical Output > Primary Source Code > Automated Tests & Manifests > README / Marketing Claims`.
2. **Anti-Cynicism Guardrail**: Small utilities, focused pure-Markdown skills with concrete domain craft, and candidly labeled experiments must NOT be penalized on `ΔH` for being small or experimental — reflect maturity/scope honestly in `A` and `R` instead.
3. **No Fake Precision**: Always state uncertainty intervals (`[low–high]`) when `A` or `B` involves estimation, and explicitly mark unreproduced paper benchmarks as `未复现`.
