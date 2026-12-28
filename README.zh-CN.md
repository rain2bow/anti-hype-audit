# anti-hype-audit（反噱头深度审计 Skill）

[English](README.md) · **简体中文**

一个坚持**证据优先（Evidence-First）**的 Agent Skill，用于审计 GitHub 仓库、`.zip` / `.skill` / `.tar.gz` 压缩包、Agent Skill 与开发者工具。

它不轻信 README 文案、Star 数或模糊的单一总分，而是先通过零依赖 Python 脚本做确定性拉取与静态体检，再并行派发多维 Subagent 深挖源码与沙箱实测，将**相对命名基线的真实价值**、**可运行与落地度**、**宣传噱头落差**严格拆分，最终输出带完整 `文件:行号` 证据链的结构化 Markdown 报告。

---

## 核心评估框架

### 1. 三项分离坐标（`0–10` 刻度）+ 合并定级

每项核心能力与综合结论都在同一把 `0–10` 刻度尺上锚定三个点：

- **`B`（命名基线）**：不用该项目、改用**具体点名的替代方案**时的效果（例如“裸前沿模型直接提示”“普通 Git + 编码 Agent 提 PR”“LibreOffice / Blender”）。
- **`C`（宣传效果）**：README、标题或战绩宣称/暗示的水准。
- **`A`（实际效果）**：基于源码与实测证据的真实效果（当平台缺陷或安装摩擦把出厂效果拉低 `≥ 1.0` 分时，同时给出出厂实测 `A_oob` 与达标环境潜力 `A_pot`）。

由此直接导出四项核心指标：

| 指标 | 定义 | 回答的问题 |
| :--- | :--- | :--- |
| **实际净提升 (`ΔV`)** | `A - B`（并列显示绝对水平 `A`） | 相对命名基线有没有真实提升？适合谁？ |
| **宣传落差 (`ΔH`)** | `max(0, C - A)` | 作者的宣传比现实高出多少？（与好不好用无关） |
| **承诺兑现率 (`F`)** | `(A - B) / (C - B)` *（含 `0%` / `N/A` 边界保护）* | 宣称的增量里实际兑现了多少？ |
| **可运行度 (`R`)** | `0–10` + `VERIFIED_PASS` / `PARTIAL_BUGS` / `BLOCKED_ENV` / `BROKEN_OOB` | 今天在真实环境里能不能安全跑通或加载？ |

因本机缺依赖、缺付费 API Key 或缺数据集导致的未运行项统一标为 `BLOCKED_ENV`（只降置信度，绝不冤枉判为“坏掉”）。报告同时给出**价值 / 可运行 / 可信度三句分离诊断**与 **`S / A / B / C / D / F` 合并定级**。

### 2. 五条第一性原理通用检验 + 四类目标视角

所有审计对象统一过五道通用防线（详见 [hype-patterns.md](skills/anti-hype-audit/references/hype-patterns.md)）：

1. **输入前提检验**：发挥效果需要用户自备哪些隐性前提（数据集、评测器、硬件、OS、付费 Key、云账号）？
2. **默认路径检验**：开箱默认配置、安装命令、许可证与权限边界是否与首页主打宣传一致？
3. **产物与结果检验**：直接检查项目附带或生成的实际产物（示例、输出、检查点），判断是连贯抽象还是过拟合/补丁堆砌。
4. **机制闭环检验**：核心机制是否真正闭环，还是关键环节悄悄退化成桩代码、人工操作或循环自评？
5. **基线增量检验**：相对现实替代基线 `B` 是否带来净收益？

先将目标归类为四大通用原型之一（`research_framework` 学术/优化框架、`tool_or_app` 工具/应用/库、`agent_skill` Agent Skill、`wrapper_or_demo` 封装壳/演示），以匹配正确基线和**反毒舌校准**（例如不因纯 Markdown Skill 没有代码行数而误判为噱头）。

---

## 五阶段工作流

```text
输入：GitHub 链接（支持 /tree/<branch>）| .zip / .skill / .tar.gz | 本地目录
  │
  ├─ Phase 0：确定性 Python 脚本体检（仅依赖标准库）
  │    ├─ scripts/ingest_target.py   安全解压（防 Zip Slip）/ 浅克隆 → inventory.json
  │    └─ scripts/static_scan.py     文码比/测码比、TODO/stub 扫描、严格 SKILL.md 校验、安全门控 → static_scan.json
  │
  ├─ Phase 1：目标原型分类 + 编号宣称清单提取（C1..Cn，绑定 file:line）
  │
  ├─ Phase 2：自适应并行 Subagent 审计（完整 5 路 / 轻量目标 3 路）
  │    ├─ Subagent A（只读）  实现技术、架构机制与产物质量
  │    ├─ Subagent B（只读）  完成度、测试真伪、许可证与安全卫生
  │    ├─ Subagent C（只读）  噱头检测与宣称对账（C vs A）
  │    ├─ Subagent D（沙箱）  分层实测验证（L0 静态 → L1 冒烟 → L2 实跑 → L3 边界探针）
  │    └─ Subagent E（只读）  命名基线价值（B → A）与上手可运行度（R）
  │
  ├─ Phase 3：交叉质证与偏见校准（实测输出 > 源码事实 > 测试与清单 > README 宣称）
  │
  └─ Phase 4：生成结构化 Markdown 审计报告（anti-hype-report-<slug>.md）
```

---

## 安装方式

脚本仅依赖 Python 3.8+ 标准库，拉取 GitHub 仓库需本机安装 `git`。

### 方式一：直接复制到全局 Skills 目录（推荐）

```bash
git clone https://github.com/<your-username>/anti-hype-audit.git
cp -r anti-hype-audit/skills/anti-hype-audit ~/.agents/skills/
```

根据你使用的 Agent 运行时，将 `skills/anti-hype-audit` 复制到对应目录（如 `~/.agents/skills/`、`~/.claude/skills/`、`~/.codex/skills/` 或工作区 `.agents/skills/`）。

### 方式二：通过 `skills` CLI 安装

```bash
npx skills add <your-username>/anti-hype-audit -g
```

---

## 使用示例

安装后直接在对话中触发：

```text
用 anti-hype-audit 审计一下 https://github.com/owner/repo，判断它到底有没有价值、是不是噱头，并输出 Markdown 报告。
```

```text
帮我审查这个压缩包 ./my-skill.zip 的完成度、实测可用性和真实价值。
```

也可以单独运行确定性预处理脚本：

```bash
python skills/anti-hype-audit/scripts/ingest_target.py --target https://github.com/owner/repo --out ./audit-work
python skills/anti-hype-audit/scripts/static_scan.py --source ./audit-work/repo --out ./audit-work/static_scan.json
```

---

## 仓库结构

```text
anti-hype-audit/
├── LICENSE
├── README.md
├── README.zh-CN.md
├── .gitignore
└── skills/
    └── anti-hype-audit/
        ├── SKILL.md                        # 核心五阶段编排流程
        ├── scripts/
        │   ├── ingest_target.py            # 安全解压、浅克隆、inventory.json 生成
        │   └── static_scan.py              # 代码/测试/文档占比、stub 扫描、严格 SKILL.md 校验、安全门控
        └── references/
            ├── hype-patterns.md            # 5 条通用第一性原理检验、4 类目标视角与反毒舌校准
            ├── subagent-prompts.md         # 5 路（或 3 路）Subagent 标准化任务契约
            ├── scoring-rubric.md           # B/C/A（0–10）公式、可运行度 R 与 S–F 合并定级矩阵
            └── report-template.md          # 最终 Markdown 审计报告模板
```

---

## 边界与局限说明

- **多 Agent 依赖**：完整并发体验依赖支持 Subagent 的 Agent 运行时（如 Antigravity、Claude Code、Codex）；在单 Agent 环境中仍可按相同 5 个维度串行执行。
- **实测安全边界**：默认不盲跑远程管道安装脚本（如 `curl | sh`）、不污染全局依赖、不消耗付费 API 额度；遇到缺依赖、缺 Key 或缺数据集的项目会如实标为 `BLOCKED_ENV` 并降置信度，绝不编造运行结果。
- **估计区间**：`B` 与 `A` 均为基于源码与实测证据的工程判断并附带 `[区间]` 与置信度标签，不应视为绝对自动化真值。

---

## 许可证

[MIT](LICENSE)
