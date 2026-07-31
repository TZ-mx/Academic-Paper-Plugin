# Academic Paper Plugin v0.2.0 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将现有 Codex 单宿主 `Academic-Paper-Agent v0.1.1` 升级为 Codex/Claude Code 双宿主 `Academic-Paper-Plugin v0.2.0`，并实现实验完备性审查、双就绪门禁、零虚构 Demo 稿和真实结果定向替换。

**Architecture:** 仓库保留一个共享插件目录 `plugins/academic-paper-plugin/`，在其中同时放置 Codex 与 Claude Code 原生清单；全部 Skill、Python 控制器、Schema、模板和资源只维护一份。`paper_input.md` 2.0 用 `readiness_level` 区分 `planning`、`draft_ready` 和 `submission_ready`，确定性脚本负责结构、状态、哈希、Demo 隔离和投稿清零，模型 Skill 负责专业语义审查与写作。

**Tech Stack:** Python 3.11 标准库、PowerShell 5.1/7、Codex Plugin Marketplace、Claude Code 2.1.218+ Plugin Marketplace、Markdown/Mermaid、LaTeX、MATLAB、Visio Scientific Illustrator。

---

## 文件边界

| 路径 | 职责 |
| --- | --- |
| `.agents/plugins/marketplace.json` | Codex Marketplace |
| `.claude-plugin/marketplace.json` | Claude Code Marketplace |
| `plugins/academic-paper-plugin/.codex-plugin/plugin.json` | Codex 插件清单 |
| `plugins/academic-paper-plugin/.claude-plugin/plugin.json` | Claude Code 插件清单 |
| `plugins/academic-paper-plugin/scripts/paper_plugin.py` | 输入、状态、Demo、审计和 CLI |
| `plugins/academic-paper-plugin/schemas/*.json` | 输入、实验缺口、待补实验和 Demo 清单 Schema |
| `plugins/academic-paper-plugin/assets/*` | `paper_input.md` 2.0 模板与 Demo LaTeX 资源 |
| `plugins/academic-paper-plugin/skills/experiment-readiness-review/` | 专业实验完备性审查 Skill |
| `scripts/install-codex.ps1` | Codex 安装适配器 |
| `scripts/install-claude.ps1` | Claude Code 安装适配器 |
| `install.ps1` | `Codex`、`Claude`、`Both` 选择入口 |
| `tests/fixtures/*` | 2.0 有效、阻断、实验不完整和 Demo 项目 |
| `tests/test_*.py` | 行为、封装、安装和审计回归测试 |

## Task 1: 重命名共享插件并加入双宿主清单

**Files:**
- Modify: `tests/test_package.py`
- Move: `plugins/academic-paper-agent/` → `plugins/academic-paper-plugin/`
- Modify: `.agents/plugins/marketplace.json`
- Create: `.claude-plugin/marketplace.json`
- Create: `plugins/academic-paper-plugin/.claude-plugin/plugin.json`
- Modify: `plugins/academic-paper-plugin/.codex-plugin/plugin.json`

- [ ] **Step 1: 写入双宿主结构失败测试**

```python
def test_dual_host_manifests_share_plugin_identity(self) -> None:
    plugin_root = REPO_ROOT / "plugins" / "academic-paper-plugin"
    codex = json.loads(
        (plugin_root / ".codex-plugin" / "plugin.json").read_text(encoding="utf-8")
    )
    claude = json.loads(
        (plugin_root / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8")
    )
    claude_marketplace = json.loads(
        (REPO_ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8")
    )
    self.assertEqual("academic-paper-plugin", codex["name"])
    self.assertEqual(codex["name"], claude["name"])
    self.assertEqual(codex["version"], claude["version"])
    self.assertEqual("./plugins/academic-paper-plugin", claude_marketplace["plugins"][0]["source"])
```

- [ ] **Step 2: 运行测试并确认因新目录和 Claude 清单缺失而失败**

Run: `python -m unittest tests.test_package.PluginPackageTests.test_dual_host_manifests_share_plugin_identity -v`

Expected: `ERROR` 或 `FAIL`，指出 `plugins/academic-paper-plugin` 或 `.claude-plugin/marketplace.json` 不存在。

- [ ] **Step 3: 移动插件目录并写入两个宿主清单**

两个宿主清单共享以下身份字段：

```json
{
  "name": "academic-paper-plugin",
  "version": "0.2.0",
  "description": "Evidence-gated academic paper workflow with experiment-readiness review and safe parallel drafting.",
  "author": {
    "name": "Mingxin Song",
    "url": "https://github.com/TZ-mx"
  },
  "homepage": "https://github.com/TZ-mx/Academic-Paper-Plugin",
  "repository": "https://github.com/TZ-mx/Academic-Paper-Plugin",
  "license": "MIT"
}
```

Codex 清单继续保留其 `interface`、`skills` 等 Codex 专用字段；Claude 清单只保留 Claude Code 官方支持的插件字段。测试只要求共享字段逐项一致，不把任一宿主的专用字段复制给另一个宿主。

Claude Marketplace 使用：

```json
{
  "$schema": "https://anthropic.com/claude-code/marketplace.schema.json",
  "name": "academic-paper-tools",
  "description": "Evidence-gated academic paper production for Codex and Claude Code.",
  "owner": {
    "name": "Mingxin Song"
  },
  "plugins": [
    {
      "name": "academic-paper-plugin",
      "source": "./plugins/academic-paper-plugin",
      "description": "Build auditable papers while incomplete experiments run in parallel.",
      "category": "productivity"
    }
  ]
}
```

- [ ] **Step 4: 更新测试常量和全部清单 URL**

`PLUGIN_ROOT` 统一改为：

```python
PLUGIN_ROOT = REPO_ROOT / "plugins" / "academic-paper-plugin"
```

- [ ] **Step 5: 运行包结构测试和两个宿主验证器**

Run:

```powershell
python -m unittest tests.test_package -v
claude plugin validate --strict .
claude plugin validate --strict .\plugins\academic-paper-plugin
python C:\Users\songm\.codex\skills\.system\plugin-creator\scripts\validate_plugin.py .\plugins\academic-paper-plugin
```

Expected: 全部通过。

- [ ] **Step 6: 提交**

```powershell
git add .agents .claude-plugin plugins tests/test_package.py
git commit -m "refactor: rename package and add dual-host manifests"
```

## Task 2: 将确定性控制器改为 Plugin 命名

**Files:**
- Modify: `tests/test_cli.py`
- Modify: `tests/test_intake_validation.py`
- Modify: `tests/test_locking.py`
- Modify: `tests/test_state.py`
- Move: `plugins/academic-paper-plugin/scripts/paper_agent.py` → `plugins/academic-paper-plugin/scripts/paper_plugin.py`
- Modify: all bundled `SKILL.md` and references containing `paper_agent.py`

- [ ] **Step 1: 写入新入口失败测试**

```python
def test_plugin_cli_is_the_only_runtime_entrypoint(self) -> None:
    scripts = PLUGIN_ROOT / "scripts"
    self.assertTrue((scripts / "paper_plugin.py").is_file())
    self.assertFalse((scripts / "paper_agent.py").exists())
```

- [ ] **Step 2: 运行测试并确认旧文件名导致失败**

Run: `python -m unittest tests.test_package.PluginPackageTests.test_plugin_cli_is_the_only_runtime_entrypoint -v`

Expected: `FAIL`，`paper_plugin.py` 尚不存在。

- [ ] **Step 3: 移动入口并统一内部符号**

执行显式重命名：

```text
PaperAgentError → PaperPluginError
prog="paper-agent" → prog="paper-plugin"
paper_agent.py → paper_plugin.py
```

保留 `.paper-agent/`，因为它是既有论文项目的状态协议目录，不是产品展示名称。

- [ ] **Step 4: 更新测试动态加载路径**

```python
MODULE_PATH = (
    REPO_ROOT
    / "plugins"
    / "academic-paper-plugin"
    / "scripts"
    / "paper_plugin.py"
)
```

- [ ] **Step 5: 运行全部现有 Python 测试**

Run: `python -m unittest discover -s tests -v`

Expected: 现有测试全部通过。

- [ ] **Step 6: 提交**

```powershell
git add plugins tests
git commit -m "refactor: rename deterministic runtime to paper plugin"
```

## Task 3: 升级 `paper_input.md` 2.0 并实现显式迁移

**Files:**
- Modify: `plugins/academic-paper-plugin/assets/paper_input.template.md`
- Modify: `plugins/academic-paper-plugin/schemas/paper-input.schema.json`
- Modify: `plugins/academic-paper-plugin/scripts/paper_plugin.py`
- Create: `tests/fixtures/v1-paper/paper_input.md`
- Create: `tests/fixtures/incomplete-paper/paper_input.md`
- Modify: `tests/fixtures/valid-paper/paper_input.md`
- Modify: `tests/fixtures/blocked-paper/paper_input.md`
- Create: `tests/test_protocol_migration.py`

- [ ] **Step 1: 写入 1.0 到 2.0 迁移失败测试**

```python
def test_migrate_v1_adds_readiness_and_review_sections(self) -> None:
    source = REPO_ROOT / "tests" / "fixtures" / "v1-paper" / "paper_input.md"
    migrated = self.paper_root / "paper_input.md"
    migrated.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")

    module.migrate_paper_input(migrated, target_version="2.0")
    document = module.parse_paper_input(migrated)

    self.assertEqual("2.0", document.metadata["schema_version"])
    self.assertEqual("planning", document.metadata["readiness_level"])
    self.assertIn("13. 实验完备性审查", document.sections)
    self.assertIn("14. 待补实验清单", document.sections)
    self.assertIn("15. 输入冲突与作者确认记录", document.sections)
```

- [ ] **Step 2: 运行迁移测试并确认函数缺失**

Run: `python -m unittest tests.test_protocol_migration -v`

Expected: `AttributeError`，尚无 `migrate_paper_input`。

- [ ] **Step 3: 更新模板和 Schema**

Front Matter 必须包含：

```yaml
schema_version: "2.0"
input_status: "draft"
readiness_level: "planning"
```

新增三个固定章节和 `EXPREC-*`、`DEMO-*`、`FIG-*`、`TABLE-*` ID 规则。贡献表新增创新依据、研究意义、最低证据和成熟度；实验表新增变量、公平比较、统计方案、验收条件和预计产物。

- [ ] **Step 4: 实现只接受显式调用的迁移函数**

```python
def _insert_front_matter_value(text: str, key: str, rendered_value: str) -> str:
    newline = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        raise PaperPluginError("INPUT_FRONT_MATTER_MISSING", "缺少 YAML Front Matter")
    closing_index = next(
        (
            index
            for index, line in enumerate(lines[1:], start=1)
            if line.strip() == "---"
        ),
        None,
    )
    if closing_index is None:
        raise PaperPluginError("INPUT_FRONT_MATTER_UNCLOSED", "YAML Front Matter 未闭合")
    if any(line.split(":", 1)[0].strip() == key for line in lines[1:closing_index]):
        raise PaperPluginError("INPUT_FRONT_MATTER_KEY_EXISTS", key)
    lines.insert(closing_index, f"{key}: {rendered_value}{newline}")
    return "".join(lines)


def _atomic_write_text(path: Path, text: str) -> None:
    temporary_path = path.with_suffix(path.suffix + ".tmp")
    temporary_path.write_text(text, encoding="utf-8", newline="")
    temporary_path.replace(path)


def migrate_paper_input(path: Path, target_version: str) -> Path:
    document = parse_paper_input(path)
    if target_version != "2.0":
        raise PaperPluginError("INPUT_MIGRATION_TARGET_UNSUPPORTED", target_version)
    if document.metadata.get("schema_version") != "1.0":
        raise PaperPluginError("INPUT_MIGRATION_SOURCE_UNSUPPORTED", "仅支持从 1.0 迁移")
    text = path.read_text(encoding="utf-8")
    text = _replace_front_matter_value(text, "schema_version", '"2.0"')
    text = _insert_front_matter_value(text, "readiness_level", '"planning"')
    text = text.replace(
        "# 13. 输入冲突与作者确认记录",
        "# 13. 实验完备性审查\n\n"
        "| review_id | 输入哈希 | 结论 | 最低缺口 | 生成时间 |\n"
        "| --- | --- | --- | --- | --- |\n\n"
        "# 14. 待补实验清单\n\n"
        "| recommendation_id | 等级 | 决策 | 映射实验 | 理由 |\n"
        "| --- | --- | --- | --- | --- |\n\n"
        "# 15. 输入冲突与作者确认记录",
    )
    _atomic_write_text(path, text)
    return path
```

- [ ] **Step 5: 增加 CLI 命令**

```powershell
python paper_plugin.py migrate-input <paper-root> --to 2.0 --confirm
```

没有 `--confirm` 时返回 `INPUT_MIGRATION_CONFIRMATION_REQUIRED`，不得自动迁移。

- [ ] **Step 6: 运行迁移、解析和现有回归测试**

Run:

```powershell
python -m unittest tests.test_protocol_migration tests.test_intake_validation tests.test_locking -v
```

Expected: 全部通过。

- [ ] **Step 7: 提交**

```powershell
git add plugins tests
git commit -m "feat: add paper input protocol v2 migration"
```

## Task 4: 实现草稿与投稿双校验配置

**Files:**
- Modify: `plugins/academic-paper-plugin/scripts/paper_plugin.py`
- Modify: `tests/test_intake_validation.py`
- Modify: `tests/test_locking.py`
- Modify: `tests/test_cli.py`

- [ ] **Step 1: 写入不完整实验双配置失败测试**

```python
def test_incomplete_experiments_pass_draft_and_block_submission(self) -> None:
    document = module.parse_paper_input(INCOMPLETE_ROOT / "paper_input.md")

    draft = module.validate_paper_input(document, INCOMPLETE_ROOT, profile="draft")
    submission = module.validate_paper_input(
        document,
        INCOMPLETE_ROOT,
        profile="submission",
    )

    self.assertFalse(draft.blocked)
    self.assertTrue(submission.blocked)
    self.assertIn(
        "SUBMISSION_MINIMUM_EXPERIMENT_INCOMPLETE",
        {issue.code for issue in submission.issues},
    )
```

- [ ] **Step 2: 运行测试并确认旧函数不接受 `profile`**

Run: `python -m unittest tests.test_intake_validation -v`

Expected: `TypeError` 或缺少投稿门禁错误码。

- [ ] **Step 3: 增加校验配置和就绪规则**

```python
VALIDATION_PROFILES = {"draft", "submission"}
READINESS_BY_PROFILE = {
    "draft": "draft_ready",
    "submission": "submission_ready",
}
```

结构、ID、冲突、`verified` 证据路径在两个配置中都阻断。`running`、`failed`、`placeholder` 和未验证主张在 `draft` 中登记警告，在 `submission` 中阻断。未确认的 `EXPREC-*` 在两个配置中都阻断锁定。

- [ ] **Step 4: 让锁定命令显式接受配置**

```python
def lock_paper_input(path: Path, confirmed: bool, profile: str) -> str:
    report = validate_paper_input(parse_paper_input(path), path.parent, profile)
    if report.blocked:
        raise PaperPluginError("INPUT_VALIDATION_BLOCKED", profile)
    readiness = READINESS_BY_PROFILE[profile]
    text = _replace_front_matter_value(text, "readiness_level", json.dumps(readiness))
```

CLI：

```powershell
python paper_plugin.py validate <paper-root> --profile draft
python paper_plugin.py lock <paper-root> --profile draft --confirm
python paper_plugin.py validate <paper-root> --profile submission
```

- [ ] **Step 5: 运行双配置测试**

Run:

```powershell
python -m unittest tests.test_intake_validation tests.test_locking tests.test_cli -v
```

Expected: 全部通过。

- [ ] **Step 6: 提交**

```powershell
git add plugins tests
git commit -m "feat: add draft and submission readiness gates"
```

## Task 5: 加入实验完备性审查 Skill 与结构化账本

**Files:**
- Create: `plugins/academic-paper-plugin/skills/experiment-readiness-review/SKILL.md`
- Create: `plugins/academic-paper-plugin/skills/experiment-readiness-review/references/review-contract.md`
- Create: `plugins/academic-paper-plugin/skills/experiment-readiness-review/agents/openai.yaml`
- Create: `plugins/academic-paper-plugin/schemas/experiment-gap-matrix.schema.json`
- Create: `plugins/academic-paper-plugin/schemas/supplement-experiment-backlog.schema.json`
- Modify: `plugins/academic-paper-plugin/scripts/paper_plugin.py`
- Create: `tests/test_experiment_readiness.py`
- Modify: `tests/test_package.py`

- [ ] **Step 1: 写入审查账本失败测试**

```python
def test_confirmed_recommendation_maps_to_registered_experiment(self) -> None:
    backlog = module.load_experiment_backlog(self.paper_root)
    result = module.validate_experiment_backlog(backlog, document)

    self.assertFalse(result.blocked)
    accepted = backlog["recommendations"][0]
    self.assertEqual("accepted", accepted["decision"])
    self.assertEqual("EXP-ABL-002", accepted["experiment_id"])
```

另加失败用例：`proposed` 建议阻断 `draft_ready`；`minimum + deferred` 阻断 `submission_ready`；`recommended + deferred` 只产生警告。

- [ ] **Step 2: 运行测试并确认账本函数缺失**

Run: `python -m unittest tests.test_experiment_readiness -v`

Expected: 缺少加载和校验函数。

- [ ] **Step 3: 定义补实验 JSON 契约**

```json
{
  "schema_version": "1.0",
  "input_hash": "<64位小写 SHA-256>",
  "recommendations": [
    {
      "recommendation_id": "EXPREC-MIN-001",
      "level": "minimum",
      "decision": "accepted",
      "experiment_id": "EXP-ABL-002",
      "contribution_ids": ["CONTRIB-001"],
      "claim_ids": ["CLM-002"],
      "rationale": "验证新增模块的独立作用",
      "acceptance_criteria": "预先登记的消融比较和统计方案完成"
    }
  ]
}
```

- [ ] **Step 4: 编写 Skill**

Skill 固定调用顺序：

```text
读取 paper_input.md
→ 建立贡献—主张—方法—实验矩阵
→ 调用 nature-reviewer 形成专业质疑
→ 按 minimum/recommended/optional 分类
→ 请求用户逐项确认
→ 写入四个标准产物
→ 调用确定性校验器
```

Skill 必须写明：不推断实验结果、不把建议自动视为接受、不因用户拒绝最低实验而伪造 `submission_ready`。

- [ ] **Step 5: 实现账本加载、Schema 校验和输入哈希校验**

实现 `load_experiment_backlog(paper_root)`：只读取 `.paper-plugin/supplement_experiment_backlog.json`，文件不存在、JSON 语法错误或顶层不是对象时分别返回稳定错误码。实现 `validate_experiment_backlog(backlog, document, profile)`：先按 `supplement-experiment-backlog.schema.json` 校验必填键和枚举，再比较 `input_hash` 与 `canonical_input_hash(document.path)`，最后逐项检查决定、实验 ID 及贡献/主张映射。函数返回现有 `ValidationReport`，`status` 仅由 `ValidationIssue.severity == "error"` 决定。

确定性决策矩阵如下：

| 条件 | draft | submission |
| --- | --- | --- |
| `decision=proposed` | error | error |
| `decision=accepted` 且无 `experiment_id` | error | error |
| `level=minimum, decision=deferred` | warning | error |
| `level=recommended, decision=deferred` | warning | warning |
| `level=optional, decision=deferred` | warning | warning |
| 映射 ID 不存在 | error | error |

返回稳定错误码：`READINESS_BACKLOG_MISSING`、`READINESS_INPUT_HASH_MISMATCH`、`READINESS_DECISION_REQUIRED`、`READINESS_EXPERIMENT_MAPPING_MISSING`。

- [ ] **Step 6: 更新 Skill 锁并运行测试**

Run:

```powershell
python scripts\generate-skill-lock.py
python -m unittest tests.test_experiment_readiness tests.test_package -v
```

Expected: 新 Skill 被完整打包，锁文件一致。

- [ ] **Step 7: 提交**

```powershell
git add plugins scripts tests
git commit -m "feat: add experiment readiness review and backlog"
```

## Task 6: 让运行状态支持双模式和定向失效

**Files:**
- Modify: `plugins/academic-paper-plugin/scripts/paper_plugin.py`
- Modify: `plugins/academic-paper-plugin/skills/paper-orchestrator/references/stage-contracts.md`
- Modify: `tests/test_state.py`

- [ ] **Step 1: 写入模式和组件失效失败测试**

```python
def test_experiment_update_keeps_method_stage_passed(self) -> None:
    state = self._lock_and_initialize(module, profile="draft")
    state["stages"]["method"]["status"] = "passed"
    state["stages"]["experiments"]["status"] = "passed"
    state["component_hashes"] = module.compute_input_component_hashes(
        module.parse_paper_input(self.paper_root / "paper_input.md")
    )
    module._write_json(self.paper_root / ".paper-plugin" / "run_state.json", state)

    input_path = self.paper_root / "paper_input.md"
    text = input_path.read_text(encoding="utf-8")
    input_path.write_text(
        text.replace("results/main.csv", "results/main-v2.csv"),
        encoding="utf-8",
    )

    refreshed = module.get_run_status(self.paper_root)

    self.assertEqual("passed", refreshed["stages"]["method"]["status"])
    self.assertEqual("stale", refreshed["stages"]["experiments"]["status"])
    self.assertEqual("pending", refreshed["stages"]["abstract"]["status"])
```

- [ ] **Step 2: 运行测试并确认当前全量失效行为失败**

Run: `python -m unittest tests.test_state -v`

Expected: Method 被错误地置为 `pending` 或 `stale`。

- [ ] **Step 3: 增加输入组件哈希**

```python
STAGE_INPUT_COMPONENTS = {
    "method": {"metadata", "methods", "terms"},
    "experiments": {"experiments", "metrics", "claims"},
    "related_work": {"methods", "claims", "citation_seeds"},
    "introduction": {"contributions", "claims", "experiments"},
    "abstract": {"contributions", "claims", "experiments"},
    "conclusion": {"contributions", "claims", "experiments"},
}
```

`run_state.json` 记录：

```json
{
  "readiness_level": "draft_ready",
  "manuscript_mode": "demo",
  "input_component_hashes": {},
  "minimum_experiments_remaining": 1,
  "demo_placeholders": 3
}
```

- [ ] **Step 4: 增加实验审查与 Demo 阶段**

在 `STAGE_ORDER` 中加入：

```text
experiment_readiness
backlog_confirmation
demo_compile
result_replacement
submission_validation
```

`draft_ready` 不允许推进 `submission_validation`；`submission_ready` 不允许存在未通过的 Demo 清零检查。

- [ ] **Step 5: 运行状态测试**

Run: `python -m unittest tests.test_state -v`

Expected: 全部通过，方法阶段在仅结果变化时保留。

- [ ] **Step 6: 提交**

```powershell
git add plugins tests
git commit -m "feat: add mode-aware state and targeted invalidation"
```

## Task 7: 实现零虚构 Demo 产物和投稿清零审计

**Files:**
- Create: `plugins/academic-paper-plugin/assets/paper_demo.sty`
- Create: `plugins/academic-paper-plugin/schemas/demo-manifest.schema.json`
- Modify: `plugins/academic-paper-plugin/scripts/paper_plugin.py`
- Create: `tests/fixtures/demo-paper/`
- Create: `tests/test_demo_safety.py`
- Modify: `tests/test_cli.py`

- [ ] **Step 1: 写入 Demo 隔离和正式审计失败测试**

```python
def test_submission_audit_rejects_every_demo_marker(self) -> None:
    report = module.audit_project(DEMO_ROOT, profile="submission")
    codes = {issue.code for issue in report.issues}

    self.assertIn("AUDIT_DEMO_PENDING_MACRO", codes)
    self.assertIn("AUDIT_DEMO_EXPERIMENT_TOKEN", codes)
    self.assertIn("AUDIT_DEMO_PATH_REFERENCED", codes)
    self.assertIn("AUDIT_DEMO_ARTIFACT_REFERENCED", codes)
```

```python
def test_demo_manifest_rejects_numeric_placeholder_data(self) -> None:
    manifest = {
        "schema_version": "1.0",
        "artifacts": [{
            "artifact_id": "DEMO-FIG-001",
            "experiment_id": "EXP-ABL-002",
            "kind": "placeholder_figure",
            "contains_numeric_data": True
        }]
    }
    report = module.validate_demo_manifest(manifest)
    self.assertIn("DEMO_NUMERIC_DATA_FORBIDDEN", {item.code for item in report.issues})
```

- [ ] **Step 2: 运行测试并确认 Demo 审计不存在**

Run: `python -m unittest tests.test_demo_safety -v`

Expected: 缺少 `profile`、`validate_demo_manifest` 和稳定错误码。

- [ ] **Step 3: 创建固定 Demo LaTeX 资源**

`paper_demo.sty` 定义：

```latex
\RequirePackage{draftwatermark}
\SetWatermarkText{DRAFT --- INCOMPLETE EXPERIMENTS --- NOT FOR SUBMISSION}
\SetWatermarkScale{0.22}
\newcommand{\PaperPending}[2]{%
  \fbox{\parbox{0.94\linewidth}{\textbf{PENDING #1:} #2}}%
}
```

- [ ] **Step 4: 实现 Demo 初始化和清单校验**

CLI：

```powershell
python paper_plugin.py demo-init <paper-root>
python paper_plugin.py audit <paper-root> --profile demo
python paper_plugin.py audit <paper-root> --profile submission
```

Demo 只能写入 `.paper-agent/demo/`。`demo_manifest.json` 每项必须有 `DEMO-*`、`EXP-*`、替换目标和 `contains_numeric_data: false`。

- [ ] **Step 5: 实现投稿扫描**

扫描正式 `main.tex`、章节、图表清单和 LaTeX 日志中的：

```text
\PaperPending
TBD: EXP-
DEMO-
.paper-agent/demo/
NOT FOR SUBMISSION
```

任一匹配均返回错误并阻断正式交付。

- [ ] **Step 6: 运行 Demo、安全审计和 CLI 测试**

Run:

```powershell
python -m unittest tests.test_demo_safety tests.test_cli -v
```

Expected: 全部通过。

- [ ] **Step 7: 提交**

```powershell
git add plugins tests
git commit -m "feat: enforce zero-fabrication demo workflow"
```

## Task 8: 更新全部论文 Skill 的阶段契约

**Files:**
- Modify: `plugins/academic-paper-plugin/skills/paper-intake/**`
- Modify: `plugins/academic-paper-plugin/skills/paper-orchestrator/**`
- Modify: `plugins/academic-paper-plugin/skills/paper-auditor/**`
- Modify: `plugins/academic-paper-plugin/skills/song-paper/**`
- Modify: `plugins/academic-paper-plugin/skills/nature-writing/**` only where dispatcher contracts require
- Modify: `plugins/academic-paper-plugin/skills/skill-lock.json`
- Modify: `tests/test_package.py`

- [ ] **Step 1: 写入 Skill 契约失败测试**

```python
def test_controller_skills_define_parallel_draft_safety(self) -> None:
    required_terms = {
        "paper-intake": ("readiness_level", "experiment-readiness-review"),
        "paper-orchestrator": ("draft_ready", "submission_ready", "demo_manifest.json"),
        "paper-auditor": ("AUDIT_DEMO", "minimum"),
        "song-paper": ("\\PaperPending", "禁止编造"),
    }
    for skill, terms in required_terms.items():
        content = (SKILLS_ROOT / skill / "SKILL.md").read_text(encoding="utf-8")
        for term in terms:
            self.assertIn(term, content)
```

- [ ] **Step 2: 运行测试并确认旧 Skill 缺少新契约**

Run: `python -m unittest tests.test_package.PluginPackageTests.test_controller_skills_define_parallel_draft_safety -v`

Expected: `FAIL`。

- [ ] **Step 3: 更新职责边界**

固定优先级：

```text
paper_input.md 事实和禁止推断
→ experiment-readiness-review 的已确认补实验决策
→ paper-orchestrator 的双模式阶段契约
→ song-paper 的论文规范
→ Nature 与科学写作专家 Skill
```

所有 Skill 必须区分“Demo 可写”和“正式可写”。`nature-polishing` 不得移除待补标记，`nature-figure` 不得为 Demo 生成数值趋势，`nature-reviewer` 的实验审查与最终审查必须使用不同输出文件。

- [ ] **Step 4: 重新生成并验证 Skill 锁**

Run:

```powershell
python scripts\generate-skill-lock.py
python scripts\generate-skill-lock.py --check
python -m unittest tests.test_package -v
```

Expected: 全部通过。

- [ ] **Step 5: 提交**

```powershell
git add plugins tests
git commit -m "docs: align bundled skills with parallel draft gates"
```

## Task 9: 实现 Codex、Claude Code 和 Both 安装选择

**Files:**
- Create: `scripts/install-codex.ps1`
- Create: `scripts/install-claude.ps1`
- Modify: `install.ps1`
- Modify: `tests/test_package.py`
- Create: `tests/test_installers.py`

- [ ] **Step 1: 写入安装目标失败测试**

```python
def test_each_install_target_passes_check_only(self) -> None:
    for target in ("Codex", "Claude", "Both"):
        result = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(REPO_ROOT / "install.ps1"),
                "-Target",
                target,
                "-CheckOnly",
            ],
            cwd=REPO_ROOT,
            text=True,
            encoding="utf-8",
            capture_output=True,
            check=False,
        )
        self.assertEqual(0, result.returncode, result.stderr)
```

另加无效 `-Target Auto` 必须失败的测试，确保不存在宿主 fallback。

- [ ] **Step 2: 运行测试并确认旧安装器不支持 `Target`**

Run: `python -m unittest tests.test_installers -v`

Expected: PowerShell 参数绑定失败。

- [ ] **Step 3: 拆分宿主适配器**

根安装器参数：

```powershell
param(
    [ValidateSet("Codex", "Claude", "Both")]
    [string]$Target,
    [switch]$CheckOnly,
    [string]$CodexExecutable,
    [string]$ClaudeExecutable
)
```

非交互环境未提供 `Target` 时抛出明确错误；交互终端使用 `PromptForChoice`。`Both` 顺序执行两个适配器，一个失败即整体失败，不撤销另一个已经成功的安装。

- [ ] **Step 4: 实现 Codex 旧 ID 迁移**

Codex 适配器：

```text
检测 academic-paper-agent@academic-paper-tools
→ 删除旧插件
→ 检查旧 Marketplace 根路径
→ 注册当前仓库
→ 安装 academic-paper-plugin@academic-paper-tools
→ 验证 0.2.0 且 enabled=true
```

- [ ] **Step 5: 实现 Claude Code 原生安装**

Claude 适配器执行并验证：

```powershell
claude plugin validate --strict <repo-root>
claude plugin validate --strict <plugin-root>
claude plugin marketplace add <repo-root> --scope user
claude plugin install academic-paper-plugin@academic-paper-tools --scope user
claude plugin details academic-paper-plugin@academic-paper-tools
```

- [ ] **Step 6: 运行 CheckOnly 和安装器测试**

Run:

```powershell
python -m unittest tests.test_installers tests.test_package -v
.\install.ps1 -Target Codex -CheckOnly
.\install.ps1 -Target Claude -CheckOnly
.\install.ps1 -Target Both -CheckOnly
```

Expected: 全部通过。

- [ ] **Step 7: 提交**

```powershell
git add install.ps1 scripts tests
git commit -m "feat: add codex and claude installation targets"
```

## Task 10: 更新构建、CI、README 和发布包

**Files:**
- Modify: `scripts/verify-package.ps1`
- Modify: `scripts/build-release.ps1`
- Modify: `.github/workflows/test.yml`
- Modify: `README.md`
- Modify: `README.en.md`
- Create: `CHANGELOG.md`
- Modify: `THIRD_PARTY_NOTICES.md` when new bundled content requires attribution
- Modify: `tests/test_package.py`

- [ ] **Step 1: 写入发布包失败测试**

```python
def test_release_metadata_uses_plugin_name_and_dual_install_docs(self) -> None:
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    build = (REPO_ROOT / "scripts" / "build-release.ps1").read_text(encoding="utf-8")
    self.assertIn("Academic-Paper-Plugin-$($manifest.version).zip", build)
    self.assertIn(r".\install.ps1 -Target Codex", readme)
    self.assertIn(r".\install.ps1 -Target Claude", readme)
    self.assertIn("experiment-readiness-review", readme)
    self.assertIn("禁止编造实验数据", readme)
```

- [ ] **Step 2: 运行测试并确认旧名称和单宿主文档导致失败**

Run: `python -m unittest tests.test_package -v`

Expected: `FAIL`。

- [ ] **Step 3: 更新包验证器**

验证器必须检查：

- 两个 Marketplace 和两个插件清单名称、版本一致。
- 11 个内置 Skill 完整。
- 三个新 Schema 可解析。
- `paper_plugin.py` 是唯一控制器入口。
- 正式资源中不存在旧仓库 URL 和旧插件 ID。
- Claude `validate --strict` 在本机可用时通过；CI 安装 Claude Code 后强制执行。

- [ ] **Step 4: 更新构建和 CI**

发布包加入 `.claude-plugin`、两个安装适配器、`CHANGELOG.md`，归档名改为：

```text
Academic-Paper-Plugin-0.2.0.zip
```

CI 使用 `npm install --global @anthropic-ai/claude-code@2.1.218` 安装固定版本 Claude Code CLI，再执行双清单验证、Python 测试、包验证和构建归档。

- [ ] **Step 5: 重写中英文 README**

README 必须覆盖：

- 产品定位和 Demo 安全边界。
- Codex、Claude Code、Both 安装。
- Visio Scientific Illustrator 独立安装链接。
- Python、Node.js、LaTeX、MATLAB、Visio 前置条件。
- `paper_input.md` 2.0、补实验清单和双就绪门禁。
- 从 `v0.1.1` 迁移和旧插件卸载。
- 更新、卸载、故障诊断和完整命令示例。

- [ ] **Step 6: 运行完整测试和构建**

Run:

```powershell
python -m unittest discover -s tests -v
.\scripts\verify-package.ps1
.\scripts\build-release.ps1
```

Expected: 测试、验证和归档全部成功。

- [ ] **Step 7: 提交**

```powershell
git add .github README.md README.en.md CHANGELOG.md scripts plugins tests THIRD_PARTY_NOTICES.md
git commit -m "release: prepare dual-host academic paper plugin v0.2.0"
```

## Task 11: 本机双宿主安装和端到端验证

**Files:**
- Modify only when a test exposes a confirmed root cause.
- Record verification evidence in the release notes or final handoff, not in temporary source files.

- [ ] **Step 1: 运行本机完整预检**

Run:

```powershell
.\install.ps1 -Target Both -CheckOnly
claude --version
npx --yes @openai/codex@latest --version
```

Expected: Claude Code ≥ 2.1.218，Codex CLI 可运行，两个宿主预检通过。

- [ ] **Step 2: 安装到 Codex 和 Claude Code**

Run: `.\install.ps1 -Target Both`

Expected:

```text
academic-paper-plugin@academic-paper-tools 0.2.0 enabled
```

同时旧 `academic-paper-agent@academic-paper-tools` 不再安装。

- [ ] **Step 3: 验证宿主清单**

Run:

```powershell
npx --yes @openai/codex@latest plugin list --json
claude plugin list --json
claude plugin details academic-paper-plugin@academic-paper-tools
```

Expected: 两个宿主均报告 0.2.0、启用状态和 11 个 Skill。

- [ ] **Step 4: 运行不完整实验端到端样例**

流程：

```text
init
→ migrate-input 或生成 2.0
→ validate --profile draft
→ experiment-readiness-review
→ 用户确认样例 backlog
→ lock --profile draft
→ demo-init
→ audit --profile demo
→ validate --profile submission
```

Expected: Demo 审计通过；投稿校验因 `minimum` 实验未完成而阻断；Demo 中没有实验数值。

- [ ] **Step 5: 注入真实样例结果并验证替换**

将测试 fixture 的真实结果登记为 `verified`，生成正式 MATLAB 图和 LaTeX 表格，移除 Demo 引用后运行：

```powershell
python .\plugins\academic-paper-plugin\scripts\paper_plugin.py audit <paper-root> --profile submission
```

Expected: 不再报告 Demo 残留或最低实验缺失。

- [ ] **Step 6: 运行代码规则检查**

仅检查本次修改的 Python 文件：

```powershell
python tools\lint_project_rules.py <本次修改的 Python 文件路径>
```

若工作树不包含父项目 linter，从父项目根目录传入工作树内的绝对 Python 路径。

- [ ] **Step 7: 提交测试暴露的必要修正**

只有存在真实修正时提交：

```powershell
git add <修正文件>
git commit -m "fix: resolve dual-host acceptance findings"
```

## Task 12: 审查、改名、推送和发布 `v0.2.0`

**Files:**
- No source changes unless final review finds a concrete issue.

- [ ] **Step 1: 对实现进行完整自审**

检查：

- 设计 2.0 每项要求都有测试。
- 没有旧插件路径、旧 GitHub URL和旧产品展示名称。
- 没有自动宿主 fallback。
- 没有自动接受补实验建议。
- 没有 Demo 数值生成路径。
- 正式审计能机械阻断全部 Demo 标记。

- [ ] **Step 2: 运行最终验证**

Run:

```powershell
python -m unittest discover -s tests -v
.\scripts\verify-package.ps1
.\scripts\build-release.ps1
git diff --check
git status --short
```

Expected: 全部通过且工作树干净。

- [ ] **Step 3: 合并功能分支**

在原仓库 `main` 上快进合并 `codex/academic-paper-plugin-v0.2.0`，不改写用户其他仓库状态。

- [ ] **Step 4: 通过 GitHub API 重命名仓库**

使用当前 GitHub CLI 登录态执行仓库改名，命令不得打印令牌：

```powershell
gh auth status
gh api --method PATCH repos/TZ-mx/Academic-Paper-Agent -f name=Academic-Paper-Plugin
```

然后更新本地远端：

```powershell
git remote set-url origin https://github.com/TZ-mx/Academic-Paper-Plugin.git
```

- [ ] **Step 5: 创建签名说明标签、推送并验证 CI**

Run:

```powershell
git tag -a v0.2.0 -m "Academic-Paper-Plugin v0.2.0"
git push origin main
git push origin v0.2.0
```

等待 GitHub Actions 完成。任何失败先按系统化调试确定根因，再写失败测试和修正。

- [ ] **Step 6: 创建发布版本**

发布 `Academic-Paper-Plugin-0.2.0.zip`，附带 SHA-256、迁移说明、双宿主安装命令、Visio 独立安装链接和 Demo 安全声明。

- [ ] **Step 7: 验证公开安装路径**

在干净临时目录中从新仓库 URL 克隆，分别执行：

```powershell
.\install.ps1 -Target Codex -CheckOnly
.\install.ps1 -Target Claude -CheckOnly
```

确认旧仓库 URL 重定向、新仓库 README、Release 资产、标签和安装说明均可访问。
