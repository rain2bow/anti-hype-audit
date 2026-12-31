# Anti-Hype Audit Report Template (Plain-Language + Visual Charts)

Use this structure for final Markdown reports saved to disk. Write in the user's language (Chinese if prompted in Chinese, English otherwise).

## Strict Readability Rules (Must Follow)
1. **No single-letter jargon or invented codes in the report body**: Never write `B`, `C`, `A`, `A_oob`, `A_pot`, `ΔV`, `ΔH`, `F%`, `R`, `R1`, `R2`, `L0–L3`, `VERIFIED_PASS`, `PARTIAL_BUGS`, `BLOCKED_ENV`, or `BROKEN_OOB` in prose or headings. Always use plain, self-explanatory terms (e.g., `现有方案` / `作者宣传` / `实测表现` / `实际提升` / `宣传水分` / `承诺兑现度` / `上手与运行` / `实测通过` / `受限于本机环境未全跑`).
2. **Verdict first, in plain language**: Section 1 must give the clear conclusion in 3 plain sentences without forcing the reader to learn any scoring formula.
3. **Visual data charts upfront**: Always include the Mermaid `radar-beta` 5-dimension radar chart + Mermaid `xychart-beta` Existing vs Actual vs Claimed bar comparison + a compact progress-bar table so readers grasp the whole audit in 10 seconds both in rendered Markdown and plain text.
4. **No redundant tables**: Keep the 5 dimensions mutually distinct; only add a multi-scenario breakdown table when the repo has genuinely uneven modules/scenarios.

```markdown
# 深度验货报告：<项目名称>

> **项目地址**：`<URL 或压缩包/本地路径>`  
> **项目类型**：`<科研/优化框架 | 实用工具/应用 | Agent Skill | 封装壳/演示原型>`  
> **审计日期**：`<YYYY-MM-DD>` · **版本快照**：`<分支 @ commit / 文件名>`  
> **中间暂存目录**：`<work_dir>`（默认保留 `inventory.json`、`static_scan.json`、拉取源码与实测日志供复核；确认不再需要后可清理）  
> **证据说明**：`<一句话说明哪些已源码+实测核验、哪些因本机缺环境未复现>`

---

## 1. 一句话结论

**最终判定：<强烈推荐 (S) / 东西有用但别信宣传 (A) / 小众可用且实在 (B) / 宣传水分过大慎用 (C) / 诚实半成品·仅参考 (D) / 纯噱头·直接绕道 (F)>**

- **值不值得用**：相比 **「<具体点名的现有方案>」**（`X.X / 10`），本项目实测表现 **`X.X / 10`**（`<明显提升 +X.X / 略有提升 +X.X / 基本持平 / 不如现有方案>`）。`<一句话说清适合谁、不适合谁；若换到 Linux/Docker 等环境差距 >= 1 分，顺手注明“在 XX 环境下可达 X.X 分”>`。
- **能不能直接跑**：上手与运行 **`X.X / 10`**（`<实测通过 / 部分可用（有已知问题） / 受限于本机环境未全跑（不扣代码分） / 开箱报错>`）。`<一句话说清好不好装、有没有平台/依赖/安全门槛>`。
- **宣传水不水**：作者宣传水平约 **`X.X / 10`**，实测 **`X.X / 10`**（`<基本如实 / 轻微包装 / 明显夸大 / 严重吹牛>`，宣传水分 `X.X` 分，承诺兑现约 `XX%`）。`<一句话说清作者的话能信几分>`。

---

## 2. 多维评分与直观对比

### 2.1 五维能力雷达图（0–10 分，越靠外越好）

```mermaid
---
title: "五维能力体检（0–10 分）"
---
radar-beta
    axis val["相对价值"], run["上手运行"], honest["宣传可信"], tech["技术深度"], eng["工程完整"]
    curve score["本项目实测"]{X.X, X.X, X.X, X.X, X.X}
    max 10
    min 0
    graticule polygon
```

### 2.2 现有方案 vs 实测表现 vs 作者宣传（0–10 分）

```mermaid
xychart-beta
    title "对照方案 vs 实测表现 vs 作者宣传（0–10 分）"
    x-axis ["现有方案", "实测表现", "作者宣传"]
    y-axis "效果分" 0 --> 10
    bar [X.X, X.X, X.X]
```

> **一眼读懂上图**：`实测表现 - 现有方案` = **实际提升（`±X.X` 分）**；`作者宣传 - 实测表现` = **宣传水分（`X.X` 分，承诺兑现约 `XX%`）**。

### 2.3 各维度明细（含纯文本条与置信度）

| 评估维度 | 得分（0–10） | 可视化 | 置信度 | 一句话实证依据 |
| :--- | :---: | :--- | :---: | :--- |
| **相对现有方案价值** | **X.X** | `████████░░` | 高/中/低 | 对比「<现有方案>」实际提升 `±X.X` 分... |
| **上手与运行** | **X.X** | `████████░░` | 高/中/低 | ... |
| **宣传可信度** | **X.X** | `█████████░` | 高/中/低 | 宣传 `X.X` vs 实测 `X.X`，落差 `X.X` 分... |
| **技术实现深度** | **X.X** | `████████░░` | 高/中/低 | ... |
| **工程完成度** | **X.X** | `████████░░` | 高/中/低 | ... |

*(可选：仅当项目包含多个差异悬殊的功能模块或使用场景时，再附下表；单功能项目直接删除本小节)*

| 使用场景 / 模块 | 对照现有方案 | 现有方案分 | 作者宣传分 | 实测表现分 | 实际提升 | 宣传水分 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| <场景 1> | <具体替代方案> | X.X | X.X | X.X *(高/中)* | +X.X | X.X |

---

## 3. 宣传与现实逐条核对

| # | 作者怎么说的（来源） | 核对结果 | 源码 / 实测证据 | 真实情况说明 |
| :---: | :--- | :---: | :--- | :--- |
| 1 | ... (`README.md:L12`) | 已做到 / 部分做到 / 夸大 / 未实现 / 缺环境未复现 | `src/...:L10-L45` | ... |

- **需要注意的水分或隐患**：（列具体 `文件:行号`，没有则写“未发现明显夸大”）
- **值得肯定的坦诚之处**：（记录作者主动说明局限、不夸大的地方）

---

## 4. 源码实现与工程体检

- **客观规模（仅作背景参考）**：共 `N` 个文件（`X KB/MB`），生产代码 `A` 行（`a` 个文件），测试代码 `B` 行（`b` 个文件），文档/提示词 `C` 行。
- **核心路径完整度**：`<仅列出堵在核心主路径上的未实现/空壳占位及文件:行号；边缘注释中的普通 TODO 不算缺陷，未发现则写“核心路径完整，无阻塞性占位”>`。
- **安全预检结果**：`<通过 / 需留意 / 拦截高危命令>`（区分真风险与测试样例）。
- **核心技术剖析**：（3–5 条直白要点，带 `文件:行号`，讲清是真干货还是薄封装）
- **工程与安全短板**：（测试真伪、CI、跨平台、许可证一致性、默认权限/风险）

---

## 5. 实测运行记录

- **运行结论**：`<实测通过 / 部分可用（有已知问题） / 受限于本机环境未全跑 / 开箱报错>`

| 测试环节 | 实际执行的检查与命令 | 结果 | 关键输出 / 未跑原因 |
| :--- | :--- | :---: | :--- |
| 静态与格式检查 | ... | 通过 / 失败 / 缺环境跳过 | ... |
| 启动与加载检查 | ... | ... | ... |
| 核心功能 / 单元测试 | ... | ... | ... |
| 边界与异常输入测试 | ... | ... | ... |

> 注：因本机缺少付费 API Key、GPU 或外部数据集未能跑通的环节，仅降低置信度，不会误判为代码损坏。

---

## 6. 怎么用与避坑清单

- **适合谁用 / 不适合谁用**：
- **最短安全试用步骤**：
- **必看避坑点**：
- **如果不用它，更好的替代方案**：
```
