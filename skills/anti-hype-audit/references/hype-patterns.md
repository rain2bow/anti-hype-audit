# Universal Anti-Hype Framework & Target Archetype Lenses

Use this reference during Subagent A/C/E audits and Phase 3 synthesis.
Principles here are **diagnostic lenses**, never automatic verdicts — every finding must be backed by concrete `file:line` or empirical command evidence.

---

## 1. Five Universal First-Principles Checks (Apply to Every Target)

Rather than hunting for project-specific quirks, test every target against five general engineering invariants:

| # | Universal Check | Core Question | Typical Failure Signals |
| :---: | :--- | :--- | :--- |
| **1** | **Prerequisite & Assumption Cost (输入前提检验)** | What must the user already supply (data, evaluator, runtime, hardware, paid API, OS, cloud account) for the method to work, and is that cost honestly stated? | Hidden setup/eval tax; works only on curated toy/benchmark inputs; undocumented runtime, OS, or platform lock-in. |
| **2** | **Default-Path Fidelity (默认路径检验)** | Does the **default out-of-the-box path** (default config, install command, branch, license, permissions) match what the README headlines? | Headline guardrails disabled by default; root metadata/license contradicted by core subpackages; default install broken or bloated; surprise side effects (auto-updates, telemetry, ad footers). |
| **3** | **Output & Artifact Substance (产物与结果检验)** | Look directly at what the project actually **produces or ships** (examples, checkpoints, demos, test outputs). Is it coherent, generalizable, and maintainable? | Brittle/repetitive/overfitted generated artifacts; broken formatting or dead UI controls in examples; screenshot-only illusions with no reproducible inputs; unmaintainable patch accumulation instead of clean abstraction. |
| **4** | **Mechanism Integrity (机制闭环检验)** | Does the core mechanism actually close the loop as claimed, or does a load-bearing step silently degrade to stubs, heuristics, manual labor, or circular self-checking? | Buzzword laundering over trivial control flow; circular/gameable evaluation signals; claimed memory/automation that never feeds back into execution; mock/stubbed core paths. |
| **5** | **Named-Baseline Delta (对照方案增量检验)** | Against a concrete, realistic alternative a user would otherwise use, does the actual result deliver genuine net gain, and for whom? | Marginal or negative lift once real alternatives are named; high complexity theater for trivial gains; solution looking for a problem. |

---

## 2. Archetype Classification & Specialized Lenses

Classify the target in Phase 1 into **one primary archetype** (plus optional secondary) so subagents apply the right lens and baseline without overfitting to a single project type.

### Archetype 1: Academic Research / Optimization / Eval Framework (`research_framework`)
*Examples: paper repos, prompt/skill/agent optimizers, training loops, benchmark harnesses.*
- **Default Baseline (对照现有方案)**: Traditional/manual workflow or the paper's named baseline.
- **Key Focus**:
  1. **Benchmark-to-Reality Transfer**: Are headline metrics reproducible from this repo (data, splits, scripts), and does the method still work when the user lacks a pre-built objective verifier?
  2. **Feedback Signal Integrity**: When objective ground truth is absent, does scoring resist gaming/reward-hacking and avoid circular self-judging?
  3. **Artifact Generalizability**: Inspect checked-in outputs/checkpoints to distinguish principled generalization from dataset-specific memorization or structural degradation.

### Archetype 2: Developer Tool / Application / Library (`tool_or_app`)
*Examples: CLI tools, SDKs, agent harnesses, web/desktop apps, MCP servers, monorepos.*
- **Default Baseline (对照现有方案)**: Mature open-source or first-party standard tool in the same category.
- **Key Focus**:
  1. **Architecture & Independence**: Real core engineering vs thin glue; self-hosting viability vs opaque cloud/API lock-in; clean dependency and license consistency across sub-modules.
  2. **Operational & Safety Posture**: Cross-platform compatibility, test authenticity (behavior tests vs mocks/flaky skips), error handling on non-happy paths, and sandbox/permission/credential boundaries.
  3. **Adoption Friction**: Clone/install weight, runtime version cliffs, and whether actual workflows beat mature incumbents.

### Archetype 3: Agent Skill / Prompt & Workflow Spec (`agent_skill`)
*Examples: `SKILL.md` bundles, design/domain methodology specs, hybrid skill+script packages.*
- **Default Baseline (对照现有方案)**: Vanilla frontier LLM with a concise direct prompt, or simple team conventions.
- **Key Focus**:
  1. **Knowledge Delta (Not LOC)**: Does it encode non-obvious domain craft, concrete invariants, edge-case traps, or deterministic helper scripts that a base model reliably misses — vs generic platitudes wrapped in personas?
  2. **Executable vs Prose Boundary**: Are claimed automated checks/pipelines backed by real runnable scripts, or purely rhetorical LLM self-review?
  3. **Packaging & Context Hygiene**: Strict frontmatter/link validity, progressive disclosure (context token cost), and repository payload cleanliness.

### Archetype 4: Wrapper / Demo / Showcase / Template (`wrapper_or_demo`)
*Examples: API wrappers, starter kits, UI design explorations, proof-of-concept prototypes.*
- **Default Baseline (对照现有方案)**: Calling the upstream library/API directly or using standard starter templates.
- **Key Focus**:
  1. **Net Wrapper Thickness**: Does it add genuine orchestration, state, validation, or UX beyond forwarding calls to upstream libraries?
  2. **Scope Honesty**: Is it transparently scoped as a demo/reference, or marketed as a production drop-in replacement while covering only hardcoded happy paths?

---

## 3. Anti-Cynicism Calibration Guardrails (防止“反向噱头”误伤)

An audit that dismisses everything is itself hype. Explicitly protect these legitimate cases:

1. **Small & Honest Utility**: Concise code that solves one concrete pain point reliably and states its scope plainly → Low hype gap, judge value fairly against its real baseline.
2. **Focused Pure-Markdown Skill**: Zero code files, *yet* encodes crisp, non-obvious domain craft that measurably improves model outputs → Never penalize for `code = 0`; evaluate on knowledge delta, loadability, and prose-vs-execution honesty.
3. **Transparent Experimental Prototype**: Author openly flags alpha/WIP/data-loss/weak-model limits → Give explicit honesty credit; reflect immaturity in actual effectiveness and runnability instead.
4. **Uneven Multi-Module Repo**: When parts of a repo are deeply engineered while other parts are weak or over-marketed, split the scenario table by capability instead of smearing everything into one cynical verdict.
5. **Static Counts Are Clues, Not Quality Scores**: Neither small LOC (e.g., a crisp 200-line utility) nor large LOC (e.g., 20,000 lines of over-engineered glue) indicates quality by itself; similarly, TODO totals only matter if they block the core execution path, and README marketing words only matter when actual code fails to back them up.
