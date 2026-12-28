# anti-hype-audit

[English](README.md) · **简体中文**

帮你查清楚一个 GitHub 仓库、Agent Skill 或命令行工具：**到底有没有用、能不能跑通、作者有没有吹牛**。

---

## 快速开始（Getting Started）

### 1. 安装

需要 Python 3.8+（仅用标准库，无需额外装包）和 `git`：

```bash
# 方式一：通过 skills CLI 一键安装
npx skills add rain2bow/anti-hype-audit -g
```

或手动复制到你的 Agent Skills 目录（如 `~/.agents/skills/`、`~/.claude/skills/`、`~/.codex/skills/`）：

```bash
git clone https://github.com/rain2bow/anti-hype-audit.git
mkdir -p ~/.agents/skills
cp -r anti-hype-audit/skills/anti-hype-audit ~/.agents/skills/
cp -r anti-hype-audit/skills/skill-cli-scout ~/.agents/skills/
```

Windows PowerShell：
```powershell
git clone https://github.com/rain2bow/anti-hype-audit.git
New-Item -ItemType Directory -Force "$HOME\.agents\skills" | Out-Null
Copy-Item -Recurse -Force anti-hype-audit\skills\anti-hype-audit "$HOME\.agents\skills\"
Copy-Item -Recurse -Force anti-hype-audit\skills\skill-cli-scout "$HOME\.agents\skills\"
```

### 2. 直接用下面两句提示词

#### 场景 A：先搜近期热门工具，再挑着验货（搜索 + 分析）

```text
用 skill-cli-scout 帮我找最近 3 个月创建、500 Star 以上的实用 Agent Skill 和 CLI 工具，先过滤水项目并列个清单，我挑好编号后再用 anti-hype-audit 验证实用性和噱头程度。
```

**效果**：先从 GitHub（可选加 HN）拉出近期热门项目、过滤掉 `awesome-*` 收藏夹，给你一张带编号和一句话说明的清单；你回复编号（比如 `测一下 1 和 4`）后，再只对你选中的项目做源码核查与实测。

#### 场景 B：直接分析某个仓库或压缩包（单独分析）

```text
用 anti-hype-audit 审计一下 https://github.com/owner/repo（或 ./tool.zip），告诉我它比常规方案到底强多少、能不能直接跑通、README 有没有吹牛，并输出 Markdown 报告。
```

**效果**：自动安全拉取/解压、翻源码、做安全预检并尝试实跑，输出一份带 `文件:行号` 证据的 Markdown 报告，分别告诉你**值不值得用**、**能不能跑通**、**宣传水不水**，以及避坑点与 `S–F` 总评级。

---

## 包含的两个 Skill

| Skill | 作用 |
| :--- | :--- |
| [**`skill-cli-scout`**](skills/skill-cli-scout/SKILL.md) | **近期热门 Skill & CLI 发现**：按自定义来源（默认 GitHub）、Star 数（默认 500）、时间范围（默认近 3 个月，可按创建或更新时间）和类型（Skill + CLI 或仅搜 Skill）筛出候选，先总结再等你挑着测。 |
| [**`anti-hype-audit`**](skills/anti-hype-audit/SKILL.md) | **深度防噱头验货**：先跑安全扫描与代码体检，再核对源码和实测运行结果，把“有没有价值”“能不能跑”“吹没吹牛”分开说清楚；自带本地 SQLite（`audit_store.py`）记录历史，支持增量去重与导出 JSON。 |

---

## 项目结构

```text
anti-hype-audit/
├── skills/
│   ├── anti-hype-audit/     # 深度防噱头验货 Skill（安全拉取/扫描、SQLite 持久化、评分与报告模板）
│   └── skill-cli-scout/     # 近期热门 Skill & CLI 发现 Skill（GitHub/HN 搜索、去噪、SQLite 去重）
├── tests/                   # 单元测试与安全回归测试
└── .github/workflows/       # Linux + Windows CI
```

## 开发与测试

```bash
python -m unittest discover -s tests -v
```

详细打分规则与脚本用法见 [`skills/anti-hype-audit/SKILL.md`](skills/anti-hype-audit/SKILL.md) 和 [`skills/skill-cli-scout/SKILL.md`](skills/skill-cli-scout/SKILL.md)。

## 许可证

[MIT](LICENSE)
