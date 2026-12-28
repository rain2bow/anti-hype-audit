# anti-hype-audit

[English](README.md) · **简体中文**

**专门治 GitHub 热门项目、Agent Skill 和命令行工具里的“标题党”与“能看不能用”。**

看到一个爆火的仓库、Skill 或压缩包，不想自己花半天 clone、踩坑、看代码？把这个工具装进你的 AI 编程助手，它会自动拉代码、跑体检、翻源码、试运行，然后老老实实回答你最关心的三个问题：

1. **值不值得用？** —— 和你本来就在用的方案比，到底有没有真实提升？
2. **能不能跑通？** —— 今天拿到手能不能安全跑起来，还是缺这少那、开箱就崩？
3. **作者吹没吹牛？** —— 宣传效果和实际代码差多远，能信几分？

---

## 30 秒看懂怎么用（实际例子）

装好后，直接用日常说话的方式问你的 AI 编程助手：

> **你问**：帮我查一下 `https://github.com/owner/some-hot-tool` 到底是不是噱头，值不值得用，顺便测测能不能跑通。

**你会拿到一份带源码行号和实测日志的 Markdown 报告，开头结论大概长这样：**

```markdown
### 一句话结论：C 级（略有提升，但宣传水分太大，别按 README 预期投入）

- 值不值得用：相比直接让大模型手写脚本（基准 3.0 分），它实测能做到 5.0 分（确实多省点事，+2.0），
  但只适合 Linux/Docker 环境下已经有评测数据集的团队。
- 能不能跑通：6.0 / 10（部分可用）—— 核心命令能跑，但默认配置在 Windows 路径会报错；
  在线模型评估因为本机没配付费 Key 未运行（标记为缺环境，不算它坏掉）。
- 吹没吹牛：README 吹得像 9.0 分（全自动开箱即用），实际只有 5.0 分，落差 4.0 分，
  承诺只兑现了 33% —— 核心循环有 2 个关键步骤其实要人工写配置，源码在 src/runner.py:118-164。

避坑提醒：
1. 首页默认安装脚本包含远程下载执行，别直接复制跑；
2. 仓库里带的示例输出是硬编码补丁拼出来的，换个新场景容易失效。
```

**如果你平时想顺手“淘新工具”，也可以先搜再测：**

> **你问**：帮我找最近 3 个月创建、500 Star 以上的实用 Agent Skill 和 CLI 工具，先列个清单我挑一下，先别全测。

助手会先过滤掉 `awesome-*` 收藏夹这类水项目，给你一张带编号的精简清单；你回一句“**帮我测一下 1 和 4**”，它才会调用审计工具逐个深挖。

---

## 仓库里的两个 Skill

[`skills/`](skills/) 目录下放了两个配合使用的 Skill，可以一起装，也可以只装其中一个：

### 1. `anti-hype-audit`（项目/工具深度验货）
[查看说明](skills/anti-hype-audit/SKILL.md)

专门用来**给单个或多个项目“验真假”**，支持传 GitHub 链接（包括某个子目录或分支）、`.zip` / `.skill` / `.tar.gz` 压缩包，或者本地文件夹。

它会按顺序做这几件事：
- **先跑零依赖 Python 脚本摸底**：安全解压（防路径穿越、防压缩炸弹）、统计真实代码/测试/文档行数、检查 `SKILL.md` 格式和断链、先扫一遍有没有危险命令（如 `curl | bash`、硬编码密钥、恶意 `postinstall`）。
- **分头查账再交叉核对**：把“看技术实现”“查完成度与安全”“核对 README 每一句宣称”“真机试跑”“对比现有替代方案”拆开检查（支持多 Subagent 并行，单 Agent 环境会自动按顺序一步步查），所有结论必须贴出 `文件:行号` 或真实命令输出，不许空口评价。
- **分开打分，不搞一刀切**：
  - 有些项目**想法有用但包装过头**（例如基线 3 分、宣传 9 分、实际 5 分）：报告会同时告诉你“确实比不用强 +2 分”，也会明确提醒“但离宣传差 4 分，别被营销骗了”。
  - 有些项目**还没法在本地跑**（比如缺 GPU、缺付费 API Key）：会老实标成 `BLOCKED_ENV`（缺环境），只降低置信度，**不会冤枉它“代码是坏的”**。
  - 有些项目**开箱直接崩或默认不安全**（可运行度 `< 5.0`）：最高只能给到 `B` 级，绝不会因为概念好就给 `S` 级推荐。
- **本地 SQLite 记账（可选）**：内置 `audit_store.py`，把每次扫描和审计结果存到本地数据库里，每天定时扫新项目时可以自动跳过没改过代码的旧仓库，也能一键导出 JSON 给自己的榜单/展示网站用。

### 2. `skill-cli-scout`（近期热门 Skill & CLI 淘金）
[查看说明](skills/skill-cli-scout/SKILL.md)

专门用来**定期发现最近冒头的实用 Agent Skill 和命令行工具**，避免每天自己去 GitHub 刷榜。

- **筛选条件全可调**：来源（默认 GitHub，可选加上 Hacker News）、最低 Star 数（默认 `500`）、时间范围（默认近 `90` 天）、按创建时间还是按最近更新时间筛（默认创建时间）、覆盖范围（默认 Skill + CLI 都找，也可只搜 Skill 或只搜 CLI）。
- **先汇总、等你点头再深测**：自动过滤掉 `awesome-*` 列表、教程合集等噪音，整理成带编号、星标增速和一句话说明的清单；**不会擅自替你把 20 个仓库全测一遍浪费额度**，而是等你挑好编号，再交给 `anti-hype-audit` 验货。
- **支持联动去重**：配合 `--audit-db` 可以直接跳过已经审计过的仓库。

---

## 分数和评级怎么看

报告里用统一的 **0–10 分** 尺子标出三个数，一眼就能看明白：

- **`B`（对照基线）**：不用这个项目，改用你平时顺手的替代方案（会明确点名，比如“直接问大模型”“普通 Git + 编程助手”）能打几分。
- **`C`（作者宣传）**：README 和标题吹到了几分。
- **`A`（实测实际）**：翻完源码、试跑完实际能打几分（如果换个环境如 Linux/Docker 就能明显变好，会额外标出潜力分 `A_pot` 和前提条件）。

由此算出四个直观数字：
- **真实提升 `ΔV = A - B`**：比对照方案多赚了多少分（正数才算有提升）。
- **吹牛落差 `ΔH = max(0, C - A)`**：宣传比实际高出多少分（越小越实在）。
- **承诺兑现率 `F = (A - B) / (C - B)`**：作者宣称的进步里，实际做到了百分之几。
- **可运行度 `R`（0–10）**：上手难不难、能不能安全跑通。

最后给一个好记的总评级：
- **`S` 级**：真有明显提升，且作者很实在，拿到就能用。
- **`A` 级**：东西确实不错，但作者吹得太猛，滤掉水分后可用。
- **`B` 级**：提升不大，但作者没吹牛，适合特定小众场景。
- **`C` 级**：只有一点点用，但宣传严重注水，别抱高期待。
- **`D` 级**：诚实的半成品/实验品，当学习参考还行，干活不如老方案。
- **`F` 级**：既吹得天花乱坠，又不如现成方案，直接绕道。

---

## 安装方式

脚本只用 **Python 3.8+ 标准库**（无需 `pip install` 任何第三方包；使用本地 SQLite 记录需要标准 Python 内置的 `sqlite3`），拉取 GitHub 仓库需要本机有 `git`。

### 方式一：复制到你的 Agent Skills 目录（推荐）

**macOS / Linux：**
```bash
git clone https://github.com/rain2bow/anti-hype-audit.git
mkdir -p ~/.agents/skills
cp -r anti-hype-audit/skills/anti-hype-audit ~/.agents/skills/
cp -r anti-hype-audit/skills/skill-cli-scout ~/.agents/skills/
```

**Windows（PowerShell）：**
```powershell
git clone https://github.com/rain2bow/anti-hype-audit.git
New-Item -ItemType Directory -Force "$HOME\.agents\skills" | Out-Null
Copy-Item -Recurse -Force anti-hype-audit\skills\anti-hype-audit "$HOME\.agents\skills\"
Copy-Item -Recurse -Force anti-hype-audit\skills\skill-cli-scout "$HOME\.agents\skills\"
```

如果你用的是其他工具，把这两个目录放到对应位置即可（例如 `~/.claude/skills/`、`~/.codex/skills/`，或当前项目下的 `.agents/skills/`）。

### 方式二：用 `skills` CLI 一键安装

```bash
npx skills add rain2bow/anti-hype-audit -g
```

---

## 进阶：命令行直接跑脚本（适合定时扫描 / 搭展示站）

除了在对话里让 AI 调用，你也可以直接跑里面的零依赖脚本：

```bash
# 1. 搜索近 3 个月 500+ Star 的 Skill 和 CLI，并自动跳过已审计过的仓库
python skills/skill-cli-scout/scripts/discover.py --sources github --min-stars 500 --days 90 --time-field created --scope both --audit-db ~/.anti-hype-audit/audit.db --out ./candidates.json

# 2. 安全拉取单个仓库 + 做静态代码体检（--source 填 inventory.json 里的 source_dir）
python skills/anti-hype-audit/scripts/ingest_target.py --target https://github.com/owner/repo --out ./audit-work
python skills/anti-hype-audit/scripts/static_scan.py --source ./audit-work/repo --out ./audit-work/static_scan.json

# 3. 写入本地 SQLite（默认 ~/.anti-hype-audit/audit.db），查重 & 导出 JSON
python skills/anti-hype-audit/scripts/audit_store.py save-scan --inventory ./audit-work/inventory.json --static ./audit-work/static_scan.json
python skills/anti-hype-audit/scripts/audit_store.py check --target-key github:owner/repo --commit <sha>
python skills/anti-hype-audit/scripts/audit_store.py save-audit --json ./audit-work/audit_result.json
python skills/anti-hype-audit/scripts/audit_store.py list
python skills/anti-hype-audit/scripts/audit_store.py export --out ./bench-audits.json
```

运行自带的单元测试：

```bash
python -m unittest discover -s tests -v
```

---

## 目录结构

```text
anti-hype-audit/
├── .github/workflows/ci.yml                # Linux + Windows 自动单元测试
├── tests/test_anti_hype_audit.py           # 18 项安全、解析与 SQLite 回归测试
├── README.md                               # 英文说明
├── README.zh-CN.md                         # 中文说明
└── skills/
    ├── anti-hype-audit/                    # 深度验货 Skill
    │   ├── SKILL.md
    │   ├── scripts/
    │   │   ├── ingest_target.py            # 安全拉取/解压（防路径穿越与压缩炸弹）
    │   │   ├── static_scan.py              # 代码/测试占比、SKILL.md 检查、危险命令预检
    │   │   └── audit_store.py              # 本地 SQLite 记录、增量去重与 JSON 导出
    │   └── references/
    │       ├── hype-patterns.md            # 常见水分套路与防误杀规则
    │       ├── subagent-prompts.md         # 多路分工（含单 Agent 串行回退）
    │       ├── scoring-rubric.md           # 打分与 S–F 评级细则
    │       └── report-template.md          # Markdown 报告模板
    └── skill-cli-scout/                    # 热门 Skill & CLI 发现 Skill
        ├── SKILL.md
        ├── config.example.json             # 默认筛选配置
        ├── scripts/discover.py             # GitHub / HN 搜索、去噪与 SQLite 去重
        └── references/triage-criteria.md   # 初筛清单与确认流程
```

---

## 坦诚说清楚几点局限

- **跑得快不快看运行时**：如果所用 Agent 支持并行开多个 Subagent（如 Antigravity、Claude Code、Codex），查得更细且相互独立；单 Agent 环境也能用，但会按顺序查，隔离度弱一些。
- **不帮你冒风险**：默认不会盲跑来路不明的 `curl | sh` 安装命令，不会往你本机全局乱装包，也不会花你的付费 API 额度；遇到缺依赖、缺 Key 会直接标 `BLOCKED_ENV`，不瞎编结果。
- **打分不是绝对真理**：文件统计、安全预检和数据库计算是 100% 确定性的，但最终的 0–10 打分仍然是 AI 基于源码证据做的工程判断，所以报告里都会附带分数区间和原代码行号，方便你自己复核。
- **GitHub 未登录限流**：`skill-cli-scout` 未配置 `GITHUB_TOKEN` 时受 GitHub 公开搜索 10 次/分钟限额约束，高频使用建议配一个只读 Token。

---

## 许可证

[MIT](LICENSE)
