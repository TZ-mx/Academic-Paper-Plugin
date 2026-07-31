# IEEE 内置 LaTeX 模板实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将脱敏后的 IEEE 期刊模板作为 Academic Paper Plugin 的默认可复制 LaTeX 模板。

**Architecture:** 模板作为插件静态资产保存；两个控制 Skill 约定 IEEE 场景的复制位置和其他期刊的替换责任。测试直接检查模板内容、资产完整性和 README/Skill 契约，不引入新的 CLI 接口。

**Tech Stack:** LaTeX、Python unittest、PowerShell、Codex/Claude Code Plugin。

---

### Task 1: 定义模板资产回归契约

**Files:**
- Modify: `tests/test_package.py`

- [ ] **Step 1: 写入失败测试**

在 `PluginPackageTests` 中新增 `test_bundled_ieee_template_is_sanitized_and_complete`，要求
`assets/latex-templates/ieee-journal/` 包含 `main.tex`、`ref.bib`、`fig1.png`、`IEEEtran.cls`、
`IEEEtran_test.bst` 和 `README.md`，要求 `main.tex` 包含 `\\documentclass[journal]{IEEEtran}` 与
`\\includegraphics[width=\\columnwidth]{fig1}`，且不含原题目、作者、机构、基金项目编号和旧方法名。

- [ ] **Step 2: 运行失败测试**

运行：`python -m unittest tests.test_package.PluginPackageTests.test_bundled_ieee_template_is_sanitized_and_complete -v`

预期：因模板目录尚不存在而失败。

- [ ] **Step 3: 实现脱敏模板资产**

创建模板目录，复制 IEEE 类与样式文件、`fig1.png` 和空 `ref.bib`；编写无旧论文内容的
`main.tex` 与模板使用说明。

- [ ] **Step 4: 运行单项测试**

运行同一 unittest 命令，预期通过。

### Task 2: 接入论文工作流和文档

**Files:**
- Modify: `plugins/academic-paper-plugin/skills/paper-intake/SKILL.md`
- Modify: `plugins/academic-paper-plugin/skills/paper-orchestrator/SKILL.md`
- Modify: `README.md`
- Modify: `README.en.md`
- Modify: `tests/test_package.py`

- [ ] **Step 1: 写入失败断言**

扩展 `test_controller_skills_define_parallel_draft_safety` 与 README 测试，要求包含
`latex-templates/ieee-journal`、`<paper-root>/template/` 和“其他期刊由作者提供官方模板”的规则。

- [ ] **Step 2: 运行失败测试**

运行：`python -m unittest tests.test_package -v`

预期：因控制 Skill 与 README 尚未声明内置 IEEE 模板规则而失败。

- [ ] **Step 3: 最小工作流修改**

在 `paper-intake` 明确 IEEE 默认模板复制规则；在 `paper-orchestrator` 明确模板起点和非 IEEE
替换规则；在中英文 README 增加模板位置、复制命令和责任边界。

- [ ] **Step 4: 运行包测试**

运行：`python -m unittest tests.test_package -v`

预期：全部通过。

### Task 3: 锁、打包与发布验证

**Files:**
- Modify: `plugins/academic-paper-plugin/skills/skill-lock.json`
- Modify: `CHANGELOG.md`

- [ ] **Step 1: 重建 Skill 锁**

运行：`python scripts/generate-skill-lock.py`

- [ ] **Step 2: 执行完整验证**

运行：

```powershell
python -m unittest discover -s tests
.\scripts\verify-package.ps1 -SkipTests
python ..\..\tools\lint_project_rules.py "自动论文\Academic-Paper-Plugin\tests\test_package.py"
```

预期：全部通过。

- [ ] **Step 3: 提交与发布**

更新 `CHANGELOG.md`，提交模板资产、Skill、README、测试和锁文件；推送 `main`，构建发行包，创建新的补丁标签和 GitHub Release。
