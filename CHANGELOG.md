# Changelog

## 0.8.1 — 2026-12-29

- 统一写作、润色和终审中的客观第三人称规则。以方法、数据和结果为主语，避免机械被动和逐行复述表格。
- 论文按实际操作命名方法和对照，用消融和受控比较说明设计依据。保留复现条件、评估数据复用情况与反例，内部运行代号和试错记录留在溯源材料中。

## 0.8.0 — 2026-12-29

- 区分只读咨询、局部写作、结构草稿与正式交付。新增 `status --brief` 显示下一步、缺失产物和失效阶段。
- 将任务定义和补实验决定纳入变更检查。草稿转正式稿时保留未变的前期工作，重新检查整稿及后续阶段。
- 核对主张、指标和实验证据的关联以及摘要使用范围，检查审稿意见处理记录、编译日志、图表计划及交付文件。
- 新增 `delivery-manifest` 生成项目内的交付清单。旧版正式项目升级时需复核锁、审稿记录和最终审计。局部写作沿用原稿。
- 增加包含真实 LaTeX 和 BibTeX 编译、审后修订与重复审计的流程回归检查。

## 0.7.0 — 2026-12-29

- 全文默认规划 30 篇参考文献，支持用户调整。按任务相关性、分区依据和会议轨道选文，保留原始出处。
- 新增只读 DOI 查询与本地引用检查。投稿流程核对逐篇来源、正文依据、条目变动和重复文献。原有项目升级时按实际核验情况补齐引文记录。
- 安装依赖新增 bibtexparser，供本地文献检查和投稿审计解析 BibTeX。

## 0.6.1 — 2026-12-29

- 修复 Windows 干净检出时 R 和 TXT 文件的换行差异导致的技能校验失败。技能校验仍逐文件检查内容。
- 模板入口测试按解析后的真实路径比较，兼容同一目录在 Windows 下的长短路径。保留原有的入口歧义验证。

## 0.6.0 — 2026-12-29

- 新增英文论文表达技能，结合段落语境精简防御性写法，核对条件、数字、反例及结论强度。
- 重写主笔的分章写作指南，细化摘要五步、引言问题与贡献、方法图文映射、实验分析及结论。统筹技能在写作前区分实验规划、证据复用、局部编辑和正式生产。
- 统一 Codex 与 Claude Code 入口、英文润色交接、组件清单及审计版本。纳入下列两批本地更新。

## 本地更新 2026-12-25 16:20

- 保持插件版本 0.5.0。调整 `scripts/paper_plugin.py`、内置模板、`paper-intake`、`paper-orchestrator`、`song-paper`、`paper-auditor`、写作和润色参考、两端清单与中英文说明。首次动笔先确定目录，优先使用已选位置，未指定时询问并提供项目根目录作为默认位置。
- `prepare` 仅准备或定位 LaTeX 稿件，`init` 再创建正式事实协议。局部编辑只写指定内容。首批合写题目与摘要、引言、相关工作，`advance --stage opening` 一次核对四处正文。方法独立成批，接着写实验、讨论和结论。正文只在所选 LaTeX 工程内维护，正式流程按章节注释分别核对，保留事实与审计记录。
- 修复模板 `IEEEtran_test.bst` 末尾多余字符导致的 BibTeX 错误。保留原有作者列名设置。未改作者已有稿件。旧版项目如需切换到正式分阶段核验，保留原稿并在迁入内容后重新校验，单章节编辑无需迁移。
- 更新 `scripts/generate-skill-lock.py`、`skills/skill-lock.json` 和已有测试。双端清单、技能锁和 70 项测试通过。临时中文路径工程通过 pdfLaTeX、BibTeX、两次 pdfLaTeX 编译、分批写作、修订与状态失效检查。项目规则检查保留控制器 4 条原有提示，无新增。仅更新本地安装与软件包。

## 本地更新 2026-12-25 15:12

- 根据 Yuan1z0825/nature-skills 提交 `f8896bc3` 更新 `plugins/academic-paper-plugin/skills/` 下的审稿 1.5.0、写作 1.5.0、润色 6.6.0、引文 2.1.0、制图 2.8.0 精简版及共享资料 1.6.0。审稿支持三份互盲意见、问题分级和独立数值复核。
- 保留现有主笔与制图分工，不打包第三方演示图库。调整引文与制图脚本的错误报告，更新 `requirements.txt`、`THIRD_PARTY_NOTICES.md`、`scripts/generate-skill-lock.py` 和 `skills/skill-lock.json`。插件版本仍为 0.5.0。
- 插件清单及依赖锁校验通过，67 项插件测试、73 项上游测试及 3 项工具自检通过。插件内的引文脚本仍有 6 项原有规则提示，本次无新增。源码和本地缓存已比对，未发布。

## 0.5.0 — 2026-12-24

- 支持直接从项目目录、普通 Markdown 和实验结果进入论文流程。新增只读 `inventory` 命令，材料不足时由技能按需追问。
- 明确 `song-paper` 主笔，`paper-orchestrator` 管理阶段，`method-system-figure` 和主笔共用方法模块、数据流与章节标题。仅预览不推进正式状态。
- 方法图优先直线连线，图内展开缩写，逐项核对预测、特征和监督目标。更新 Codex 和 Claude Code 入口、审阅要求及技能锁文件。
- 保持 `paper_input.md` 2.0 协议和原有正式投稿校验。

## 0.4.0 — 2026-12-10

- 新增 `method-system-figure`。从实现或已核实的实验步骤绘制方法图，按阶段、模块和短步骤组织流程，再由图确定方法章标题。需要时用第二张图展开网络或训练阶段。
- 更新实验章规则。每项实验按设置、结果、解释组织，定量图、实景和定性对照均由 MATLAB 生成，精确数值用简洁 LaTeX 表格呈现。
- 内置 TikZ 方法图样式和 MATLAB 低饱和配色。审计支持 TikZ 与 Visio 方法图、MATLAB 定性图和 LaTeX 源表格。

## 0.3.0 — 2026-08-12

- 新增理工科实验/计算/仿真/系统验证适用范围门禁，空项目、无实验项目和不支持的论文类型不再进入正式流程。
- 严格校验 Markdown 表头、核心对象数量、typed evidence links、作者确认和补实验逐项覆盖；修复默认实验表列数错误。
- 锁定外部数据、配置、脚本和模板的 SHA-256；同路径替换会失效依赖阶段，重新锁定可保留不受影响的方法阶段。
- 分离 Demo 与投稿审计，启用 Demo JSON Schema、水印和定量断言检查，并新增可追溯的 `demo-finalize` 归档流程。
- 投稿终审新增 submission-profile attestation，绑定输入与所有受审文件哈希；旧报告或审计后修改不再允许交付。
- 拆分 `artifact_plan` 与最终 `artifact_manifest`，新增文献核验、Discussion、合规声明和主稿装配阶段。
- 增加阶段内容门禁、有效 PDF/LaTeX 错误检查、账本解析、图表导出哈希、交付清单深校验、状态结构校验和项目级进程锁。
- 修复技能共享资源、CLI 路径、提示词、许可证归属、Nature Figure 失效引用和 IEEE 模板仓库截图污染。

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
