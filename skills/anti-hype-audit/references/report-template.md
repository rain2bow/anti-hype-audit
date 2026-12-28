# Anti-Hype Audit Report Template (v2: B/C/A + Runnability)

Use this structure for final Markdown reports saved to disk. Write in the user's language (Chinese if prompted in Chinese, English otherwise).

```markdown
# 反噱头深度审计报告：<Target Name>

> **审计对象**：`<URL or archive/path>`  
> **目标类型**：`<code_repo | agent_skill | hybrid_skill_tool | lightweight_script_or_demo | docs_or_prompt_only>`  
> **审计时间**：`<YYYY-MM-DD>`  
> **审计快照**：`<branch @ commit_sha / archive filename>`  
> **证据覆盖与置信度**：`<说明哪些维度经源码+实测验证、哪些基准/运行因环境受阻未复现>`

---

## 1. 核心判决（分项诊断 + 合并定级）

- **合并定级**：**<S 务实高价值 / A 有真价值但宣传过头 / B 小而诚实 / C 略有提升但宣传不可信 / D 诚实半成品·参考 / F 高噱头低价值·避坑>**

### 1.1 三项分离判决（价值 · 可运行 · 可信度）
- **价值判定（Value · `B → A`）**：对比基线 **「<命名基线>」**（`B = X.X`），实际效果 **`A = X.X [区间]`**（若存在环境修复潜力另注 `A_pot = X.X`），**净提升 `ΔV = ±X.X`**（`<显著提升 / 轻度提升 / 持平 / 负提升>`）。适合 `<明确适用人群>`。
- **可运行判定（Runnability · `R`）**：**`R = X.X / 10`** · 状态 **`<VERIFIED_PASS | PARTIAL_BUGS | BLOCKED_ENV | BROKEN_OOB>`**（置信度 `High/Med/Low`）。`<一句话说明能否开箱运行、平台/安全/锁死前提>`。
- **噱头与可信度判定（Hype · `C vs A`）**：宣传 **`C = X.X`** vs 实际 **`A = X.X`**，**宣传落差 `ΔH = X.X`**（`<务实克制 / 轻微包装 / 中度夸大 / 重度噱头>`），**承诺兑现率 `F = XX%`**（或 `0% 负提升` / `N/A`）。`<一句话说明作者的话能信几分>`。

### 1.2 B / C / A 核心能力量化总表（0–10 刻度）

| 核心能力 / 场景 | 命名基线 (`B`) | 基线分 `B` | 宣传分 `C` | 实际分 `A` (置信度) | 净提升 `ΔV` (`A-B`) | 宣传落差 `ΔH` (`C-A`) | 兑现率 `F` |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| <能力 1> | <具体替代方案> | X.X | X.X | X.X *(High/Med)* | +X.X | X.X | XX% |
| **综合评估（出厂默认）** | <主基线> | **X.X** | **X.X** | **X.X `[low–high]`** | **±X.X** | **X.X** | **XX%** |
| *(可选)* **达标环境潜力 (`A_pot`)** | <前提条件，如 Linux/Docker> | X.X | X.X | X.X `[low–high]` | ±X.X | X.X | XX% |

### 1.3 五维诊断明细（0–10）

| 诊断维度 | 得分 (0–10) | 置信度 | 一句话证据摘要 |
| :--- | :---: | :---: | :--- |
| 实现技术 / 工艺深度 | X.X | High/Med/Low | ... |
| 完成度与工程卫生 | X.X | High/Med/Low | ... |
| 宣传诚实度 (`10 - ΔH`) | X.X | High/Med/Low | ... |
| 实测可运行度 (`R`) | X.X | High/Med/Low | ... |
| 相对基线价值 (`B → A`) | X.X | High/Med/Low | ... |

---

## 2. 项目客观体检（静态量化基线）

- **文件结构与规模**：总文件数 `N`，总大小 `X MB`，生产代码 `A` 行（`a` 文件），测试代码 `B` 行（`b` 文件），文档/Prompt `C` 行（`c` 文件）。
- **关键比例**：文码比 `X`，测码比 `Y`。
- **代码完整度信号**：`TODO/FIXME`: `N` | `NotImplemented`: `N` | `Stub/Pass`: `N` | `Mock/Placeholder`: `N`。
- **安全门控状态**：`<PASS | CAUTION | BLOCK_AUTO_RUN>`（区分真风险与测试误报）。
- **Git 维护轨迹**（如有）：最近提交 `<date>`，采样提交数 `N`，主要作者 `<authors>`。

---

## 3. 宣称 vs 现实对账表（Claims-vs-Reality Matrix）

| ID | 作者宣称（来源） | 核验结论 | 源码/文件证据 | 差距分析 |
| :---: | :--- | :---: | :--- | :--- |
| C1 | ... (`README.md:L12`) | 已证实 / 部分实现 / 夸大 / 画饼 / 未复现 | `src/...:L10-L45` | ... |

### 噱头模式命中与诚实加分项
- **命中的噱头/失真模式**：（附 `file:line` 证据）
- **诚实/务实加分项**：（反毒舌校准，记录作者坦诚说明局限之处）

---

## 4. 实现技术与完成度深挖

### 4.1 真实技术实现与架构剖析
### 4.2 完成度、测试真伪与安全卫生

---

## 5. 实测验证与可运行性记录（Empirical Verification）

- **安全门控判定**：`<PASS | CAUTION | BLOCK_AUTO_RUN>`
- **可运行状态**：`<VERIFIED_PASS | PARTIAL_BUGS | BLOCKED_ENV | BROKEN_OOB>`（最高层级 `<L0–L3>`）

| 层级 | 验证内容与命令 | 结果 | 关键输出 / 受阻原因 |
| :---: | :--- | :---: | :--- |
| L0 | ... | PASS / FAIL / BLOCKED / SKIPPED | ... |
| L1 | ... | ... | ... |
| L2 | ... | ... | ... |
| L3 | ... | ... | ... |

> 注：因缺外部依赖/API Key/数据集导致的 `BLOCKED_ENV` 仅降低置信度，不直接判定为“坏掉”。

---

## 6. 实用落地评估、避坑清单与试用指南

- **适合谁用 / 不适合谁用**：
- **最短安全跑通路径（Minimum Viable Trial）**：
- **必看避坑点**：
- **命名基线与替代方案对比**：
```
