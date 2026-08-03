# Changelog

## Unreleased — Academic Paper Studio M2 integration

- Sync the Plugin design plan with the independent VS Code Studio implementation.
- Document the boundary between the Codex/Claude Code Plugin and the local Studio Agent.
- Record the implemented M2 core: project identity, local conversations, Context Manifest, memory,
  deterministic Auto routing, LangGraph SQLite checkpoints, Run recovery and safe edit transactions.
- Clarify that Quick Edit dispatch, Paper Workflow, streaming recovery UI, literature/LaTeX/Visio
  integration and VSIX packaging remain future milestones.

## 0.2.3 — 2026-07-31

- 在内置 IEEE journal 模板中恢复完整、可编译且已脱敏的作者页脚结构。
- 保留作者会员信息、基金与通讯作者、单位与联系方式、数据与代码可用性三类 `\thanks` 声明。
- 增加自动检查，防止真实邮箱、链接、DOI 或实验数值被误带入公开模板。
- 在 GitHub Actions 中实际编译内置 IEEE 模板，防止 LaTeX 语法回归。

## 0.2.2 — 2026-07-31

- 内置经过脱敏和实际编译验证的 IEEE journal LaTeX 模板。
- 保留 `fig1.png` 作为图片位置示例，并新增模板隐私、结构和第三方许可检查。
- 让 `paper-intake` 与 `paper-orchestrator` 在 IEEE 场景中直接使用内置模板；其他期刊继续要求作者提供官方模板。

## 0.2.1 — 2026-07-31

- 修复 Codex Marketplace 本地源目录移动或仓库改名后，旧路径失效导致安装器无法启动迁移的问题。
- 增加缺失 Marketplace 源路径和后续 TOML 配置段的回归测试。

## 0.2.0 — 2026-07-31

- Rename the project and plugin identity to Academic Paper Plugin.
- Add native Codex and Claude Code manifests and installation adapters.
- Upgrade `paper_input.md` to protocol 2.0 with explicit migration.
- Add `planning`, `draft_ready`, and `submission_ready` readiness levels.
- Add professional experiment-readiness review and author-confirmed supplement backlog.
- Add zero-fabrication Demo drafting with submission-clearing audit gates.
- Add component-level state invalidation for real-result replacement.
- Keep Visio Scientific Illustrator as a separately installed plugin.
