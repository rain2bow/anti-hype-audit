# anti-hype-audit（反噱头深度审计与高价值 Skill/CLI 发现套件）

[English](README.md) · **简体中文**

一个坚持**证据优先（Evidence-First）**的 Agent Skills 工具集，覆盖从**高信号项目发现**到**深度源码实测反噱头审计**的完整闭环。

本仓库在 [`skills/`](skills/) 下内置 **两个互补 Skill**：

| Skill | 定位 | 核心能力 |
| :--- | :--- | :--- |
| [**`anti-hype-audit`**](skills/anti-hype-audit/SKILL.md) | **深度反噱头审计** | 零依赖安全拉取与静态体检、本地 SQLite 增量去重与审计库、自适应多维 Subagent 并发审计（含单 Agent 串行回退）、分离评估 **价值 (`B → A`) / 可运行度 (`R`) / 宣传落差 (`C vs A`)** 并给出 `S–F` 合并定级。 |
| [**`skill-cli-scout`**](skills/skill-cli-scout/SKILL.md) | **可配置趋势发现哨兵** | 按用户可配置条件发现近期高实用价值的 Agent Skill 与 CLI 工具（默认 GitHub、`>= 500` Star、近 3 个月创建、同时覆盖技能与 CLI），先去噪总结并询问确认，再按需交由 `anti-hype-audit` 实测验证。 |

---

## 核心审计框架（`anti-hype-audit`）

### 1. 三项分离坐标（`0–10` 刻度）+ 合并定级

每项核心能力与综合结论都在同一把 `0–10` 刻度尺上锚定三个点：

- **`B`（命名基线）**：不用该项目、改用**具体点名的替代方案**时的效果（例如“裸前沿模型直接提示”“普通 Git + 编码 Agent 提 PR”“LibreOffice / Blender”）。
- **`C`（宣传效果）**：README、标题或战绩宣称/暗示的水准。
- **`A`（实际效果）**：基于源码与实测证据的真实效果（当平台缺陷或安装摩擦把出厂效果拉低 `≥ 1.0` 分时，同时给出出厂实测 `A_oob` 与达标环境潜力 `A_pot`）。

由此结合可运行度 `R = round((R1 + R2) / 2, 1)` 直接导出四项核心指标：

| 指标 | 定义 | 回答的问题 |
| :--- | :--- | :--- |
| **实际净提升 (`ΔV`)** | `A - B`（并列显示绝对水平 `A`） | 相对命名基线有没有真实提升？适合谁？ |
| **宣传落差 (`ΔH`)** | `max(0, C - A)` | 作者的宣传比现实高出多少？（与好不好用无关） |
| **承诺兑现率 (`F`)** | `(A - B) / (C - B)` *（含 `0%` / `N/A` 与小分母稳定提示）* | 宣称的增量里实际兑现了多少？ |
| **可运行度 (`R`)** | `0–10` + `VERIFIED_PASS` / `PARTIAL_BUGS` / `BLOCKED_ENV` / `BROKEN_OOB` | 今天在真实环境里能不能安全跑通或加载？ |

因本机缺依赖、缺付费 API Key 或缺数据集导致的未运行项统一标为 `BLOCKED_ENV`（只降置信度，绝不冤枉判为“坏掉”）。若出厂 `R < 5.0`（开箱崩溃或默认不安全），合并定级封顶为 **`B`**，同时单独标注达标环境潜力 `A_pot` 与修复前提。报告同时给出**价值 / 可运行 / 可信度三句分离诊断**与 **`S / A / B / C / D / F` 合并定级**。

### 2. 五条第一性原理通用检验 + 四类目标视角

所有审计对象统一过五道通用防线（详见 [hype-patterns.md](skills/anti-hype-audit/references/hype-patterns.md)）：

1. **输入前提检验**：发挥效果需要用户自备哪些隐性前提（数据集、评测器、硬件、OS、付费 Key、云账号）？
2. **默认路径检验**：开箱默认配置、安装命令、许可证与权限边界是否与首页主打宣传一致？
3. **产物与结果检验**：直接检查项目附带或生成的实际产物（示例、输出、检查点），判断是连贯抽象还是过拟合/补丁堆砌。
4. **机制闭环检验**：核心机制是否真正闭环，还是关键环节悄悄退化成桩代码、人工操作或循环自评？
5. **基线增量检验**：相对现实替代基线 `B` 是否带来净收益？

先将目标归类为四大通用原型之一（`research_framework` 学术/优化框架、`tool_or_app` 工具/应用/库、`agent_skill` Agent Skill、`wrapper_or_demo` 封装壳/演示），以匹配正确基线和**反毒舌校准**（例如不因纯 Markdown Skill 没有代码行数而误判为噱头）。

---

## 配套发现技能（`skill-cli-scout`）

[`skills/skill-cli-scout/`](skills/skill-cli-scout/SKILL.md) 负责在深度审计前做高频、可配置的候选筛选：

| 配置项 | 默认值 | 支持选项 / CLI 参数 |
| :--- | :--- | :--- |
| **来源 (`--sources`)** | `github` | `github`、`hn`（Hacker News Algolia）或 `github,hn`（可选补充网页搜索） |
| **最低 Star (`--min-stars`)** | `500` | 任意整数阈值 |
| **时间窗口 (`--days` / `--since`)** | `90` 天（近 3 个月） | 任意天数或指定起始日期 `YYYY-MM-DD` |
| **时间字段 (`--time-field`)** | `created` | `created`（创建时间）或 `updated` / `pushed`（近期更新/推送） |
| **覆盖范围 (`--scope`)** | `both` | `both`（技能 + CLI）、`skills`（仅搜技能）或 `cli`（仅搜 CLI） |
| **增量去重** | 可选 | `--seen <seen.json>` 及/或 `--audit-db ~/.anti-hype-audit/audit.db`（自动跳过已审计仓库） |

**三阶段流转**：
1. **确定性发现与去噪**（`scripts/discover.py`）：抓取候选、过滤 `awesome-*` 合集列表与搬运噪声、区分 `skill` / `hybrid` / `cli` 并计算星标增速（`★/天`）。
2. **先汇总再询问（强制确认门）**：输出带编号的候选总结表与初步信号（许可证、维护活跃度、星标增速），**明确询问你是否需要验证其中项目**。
3. **按需交接审计**：仅在你回复编号确认后，调用 **`anti-hype-audit`** 进行源码深挖、沙箱实测并生成完整 Markdown 报告。

---

## 整体工作流架构

```text
[可选前置发现] skill-cli-scout (scripts/discover.py)
  可配置 GitHub / HN 检索 → 噪声过滤 → 编号汇总 → 用户确认待测目标
  │
  ▼
[深度反噱头审计] anti-hype-audit
  输入：GitHub 链接（支持 /tree/<branch>[/<subpath>] 与 SSH）| .zip / .skill / .tar.gz | 本地目录
  ├─ Phase 0：确定性 Python 脚本体检（零第三方依赖）
  │    ├─ scripts/ingest_target.py   安全解压（防 Zip/Tar Slip 与压缩炸弹）/ 浅克隆 → inventory.json
  │    ├─ scripts/static_scan.py     文码比/测码比、TODO/stub、YAML SKILL.md 校验、分级安全门控 → static_scan.json
  │    └─ scripts/audit_store.py     本地 SQLite 增量缓存与审计库（按 target_key+commit 去重、WAL、JSON 导出）
  ├─ Phase 1：目标原型分类 + 编号宣称清单提取（C1..Cn，绑定 file:line）
  ├─ Phase 2：自适应多维审计（完整 5 路 / 轻量 3 路 / 单 Agent 串行回退）
  │    ├─ Subagent A（只读）  实现技术、架构机制与产物质量
  │    ├─ Subagent B（只读）  完成度、测试真伪、许可证与安全卫生
  │    ├─ Subagent C（只读）  噱头检测与宣称对账（C vs A）
  │    ├─ Subagent D（沙箱）  分层实测验证（L0 静态 → L1 冒烟 → L2 实跑 → L3 边界探针）
  │    └─ Subagent E（只读）  命名基线价值（B → A）与上手可运行度（R）
  ├─ Phase 3：交叉质证与偏见校准（实测输出 > 源码事实 > 测试与清单 > README 宣称）
  └─ Phase 4：生成结构化 Markdown 报告 + 可选 SQLite 持久化与 Bench JSON 导出
```

---

## 安装方式

所有脚本仅依赖 Python 3.8+ 标准库（`audit_store.py` 需内置 `sqlite3`），拉取 GitHub 仓库需本机安装 `git`。

### 方式一：复制到全局 Skills 目录（推荐）

**macOS / Linux（同时安装两个 Skill）：**
```bash
git clone https://github.com/rain2bow/anti-hype-audit.git
mkdir -p ~/.agents/skills
cp -r anti-hype-audit/skills/anti-hype-audit ~/.agents/skills/
cp -r anti-hype-audit/skills/skill-cli-scout ~/.agents/skills/
```

**Windows（PowerShell — 同时安装两个 Skill）：**
```powershell
git clone https://github.com/rain2bow/anti-hype-audit.git
New-Item -ItemType Directory -Force "$HOME\.agents\skills" | Out-Null
Copy-Item -Recurse -Force anti-hype-audit\skills\anti-hype-audit "$HOME\.agents\skills\"
Copy-Item -Recurse -Force anti-hype-audit\skills\skill-cli-scout "$HOME\.agents\skills\"
```

根据你使用的 Agent 运行时，将目录复制到对应位置（如 `~/.agents/skills/`、`~/.claude/skills/`、`~/.codex/skills/` 或工作区 `.agents/skills/`）。

### 方式二：通过 `skills` CLI 安装

```bash
npx skills add rain2bow/anti-hype-audit -g
```

---

## 使用示例

### 1. 先发现后按需审计（`skill-cli-scout` → `anti-hype-audit`）

```text
用 skill-cli-scout 帮我找最近 3 个月创建、star >= 500 的实用 Agent Skill 和 CLI 工具，先总结列表，等我挑选后再验证实用性。
```

```text
仅搜索最近 30 天有更新、star >= 200 的 Agent Skills（来源 GitHub + HN）。
```

### 2. 直接深度审计（`anti-hype-audit`）

```text
用 anti-hype-audit 审计一下 https://github.com/owner/repo，判断它到底有没有价值、是不是噱头，并输出 Markdown 报告。
```

```text
帮我审查这个压缩包 ./my-skill.zip 的完成度、实测可用性和真实价值。
```

### 3. 独立 CLI 与本地 SQLite 增量存储

```bash
# 1. 发现近期高信号 Skill 与 CLI（自动跳过已在 audit.db 中审计过的仓库）
python skills/skill-cli-scout/scripts/discover.py --sources github --min-stars 500 --days 90 --time-field created --scope both --audit-db ~/.anti-hype-audit/audit.db --out ./candidates.json

# 2. 拉取与静态扫描（--source 填入 inventory.json 返回的 source_dir，如 ./audit-work/repo 或 ./audit-work/extracted）
python skills/anti-hype-audit/scripts/ingest_target.py --target https://github.com/owner/repo --out ./audit-work
python skills/anti-hype-audit/scripts/static_scan.py --source ./audit-work/repo --out ./audit-work/static_scan.json

# 3. 写入本地 SQLite、做增量去重、保存 B/C/A 审计结论并导出 Bench 网站 JSON
python skills/anti-hype-audit/scripts/audit_store.py save-scan --inventory ./audit-work/inventory.json --static ./audit-work/static_scan.json
python skills/anti-hype-audit/scripts/audit_store.py check --target-key github:owner/repo --commit <sha>
python skills/anti-hype-audit/scripts/audit_store.py save-audit --json ./audit-work/audit_result.json
python skills/anti-hype-audit/scripts/audit_store.py list
python skills/anti-hype-audit/scripts/audit_store.py export --out ./bench-audits.json
```

### 运行单元测试

```bash
python -m unittest discover -s tests -v
```

---

## 仓库结构

```text
anti-hype-audit/
├── .github/workflows/ci.yml                # 跨平台（Linux/Windows）Python 单元测试 CI
├── LICENSE
├── README.md
├── README.zh-CN.md
├── .gitignore
├── tests/
│   └── test_anti_hype_audit.py             # 零依赖 unittest 测试套件（安全防护、解析器、SQLite、发现脚本）
└── skills/
    ├── anti-hype-audit/
    │   ├── SKILL.md                        # 核心五阶段反噱头审计编排流程
    │   ├── scripts/
    │   │   ├── ingest_target.py            # 安全解压（防 Zip/Tar Slip 与压缩炸弹）、浅克隆
    │   │   ├── static_scan.py              # 代码/测试/文档占比、YAML SKILL.md 校验、分级安全门控
    │   │   └── audit_store.py              # 本地 SQLite 增量扫描缓存与 B/C/A 审计记录存储
    │   └── references/
    │       ├── hype-patterns.md            # 5 条通用第一性原理检验、4 类目标视角与反毒舌校准
    │       ├── subagent-prompts.md         # 5 路 / 3 路轻量 / 串行回退标准化任务契约
    │       ├── scoring-rubric.md           # B/C/A（0–10）公式、可运行度 R 封顶规则与 S–F 定级矩阵
    │       └── report-template.md          # 最终 Markdown 审计报告模板
    └── skill-cli-scout/
        ├── SKILL.md                        # 三阶段可配置发现与确认后交接流程
        ├── config.example.json             # 默认筛选配置示例
        ├── scripts/
        │   └── discover.py                 # 零依赖 GitHub + HN 检索、去噪分类与 SQLite 去重
        └── references/
            └── triage-criteria.md          # 快速元数据初筛与交接指引
```

---

## 边界与局限说明

- **多 Agent 依赖**：完整并发体验依赖支持 Subagent 的 Agent 运行时（如 Antigravity、Claude Code、Codex）；在单 Agent 环境中已内置串行回退路径，可按相同 5 个维度依次执行。
- **实测安全边界**：默认不盲跑远程管道安装脚本（如 `curl | sh`）、不污染全局依赖、不消耗付费 API 额度；遇到缺依赖、缺 Key 或缺数据集的项目会如实标为 `BLOCKED_ENV` 并降置信度，绝不编造运行结果。
- **GitHub 搜索限流**：未认证的 GitHub Search API 限额为 10 次/分钟；`skill-cli-scout` 已做请求间隔并支持通过环境变量 `GITHUB_TOKEN` / `GH_TOKEN` 提升配额。
- **估计区间**：`B` 与 `A` 均为基于源码与实测证据的工程判断并附带 `[区间]` 与置信度标签，不应视为绝对自动化真值。

---

## 许可证

[MIT](LICENSE)
