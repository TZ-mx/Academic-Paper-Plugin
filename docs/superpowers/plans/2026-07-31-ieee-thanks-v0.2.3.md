# IEEE Thanks Completeness v0.2.3 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 补全 IEEE 模板的作者、基金、单位、联系方式和数据声明脚注，并完成本机 Codex Marketplace 恢复与 v0.2.3 发布。

**Architecture:** `main.tex` 保留 IEEEtran 原生 `\author`、`\IEEEmembership` 和三段 `\thanks`，内容全部使用中性可编译引导文字。失效 Draw.io Marketplace 通过备份后精确删除其两个 TOML 配置段恢复，不修改其他 Marketplace。

**Tech Stack:** LaTeX、Python unittest、PowerShell、Codex/Claude Code Plugin、GitHub Actions。

---

### Task 1: 恢复 Codex Marketplace 全局配置

**Files:**
- External config: `C:\Users\songm\.codex\config.toml`

- [x] **Step 1: 验证失效源**

确认 `drawio-scientific-tools` 指向的本地目录不存在，并确认 Codex CLI 错误明确来自该源。

- [x] **Step 2: 创建带时间戳备份**

将 `config.toml` 完整复制为同目录备份文件，并验证备份 SHA-256 与原文件一致。

- [x] **Step 3: 精确删除两个 TOML 段**

仅删除 `[marketplaces.drawio-scientific-tools]` 和
`[plugins."drawio-scientific-illustrator@drawio-scientific-tools"]`，保留其余文本不变。

- [x] **Step 4: 验证恢复**

运行 `npx --yes @openai/codex@latest plugin marketplace list --json`，要求成功且仍包含
`academic-paper-tools`。

### Task 2: 测试驱动补全 IEEE 作者脚注

**Files:**
- Modify: `tests/test_package.py`
- Modify: `plugins/academic-paper-plugin/assets/latex-templates/ieee-journal/main.tex`
- Modify: `plugins/academic-paper-plugin/assets/latex-templates/ieee-journal/README.md`

- [x] **Step 1: 写失败测试**

要求模板包含 `\IEEEmembership` 和恰好三段 `\thanks`，分别出现 Funding Agency、
Corresponding Author、Institution、Author Email、Data Repository 与 Code Repository，
同时继续禁止真实邮箱、URL、实验数值和旧论文标识。

- [x] **Step 2: 验证测试失败**

运行单项 unittest，预期因当前模板没有 `\thanks` 而失败。

- [x] **Step 3: 实现最小完整作者块**

在 `\author` 内加入 IEEE membership 与三段脱敏 `\thanks`，并在模板 README 解释每段用途。

- [x] **Step 4: 编译和测试**

运行单项 unittest 与 `pdflatex -interaction=nonstopmode -halt-on-error main.tex`，要求通过。

### Task 3: 发布 v0.2.3

**Files:**
- Modify: `.claude-plugin/marketplace.json`
- Modify: `plugins/academic-paper-plugin/.claude-plugin/plugin.json`
- Modify: `plugins/academic-paper-plugin/.codex-plugin/plugin.json`
- Modify: `scripts/generate-skill-lock.py`
- Modify: `tests/test_installers.py`
- Modify: `CHANGELOG.md`

- [x] **Step 1: 将发行版本统一更新为 0.2.3**

更新双宿主清单、锁生成器、安装器测试和变更日志。

- [x] **Step 2: 执行完整验证**

运行 58 项以上 unittest、包验证、项目 Python 规则检查和 Release ZIP 内容检查。

- [x] **Step 3: 提交并推送**

提交主分支，创建并推送 `v0.2.3` 标签，发布带 SHA-256 的 GitHub Release。

- [x] **Step 4: 本机双宿主升级**

运行 `.\install.ps1 -Target Both`，要求 Codex 与 Claude Code 均报告 0.2.3 enabled。
