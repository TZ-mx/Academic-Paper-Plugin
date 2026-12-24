# Academic Paper Plugin

[English](README.en.md)

Academic Paper Plugin 支持 Codex 和 Claude Code。给出论文项目文件夹、普通 Markdown、实验结果，或同时提供几种材料即可。插件先读已有内容，缺什么就针对性追问。无需提前填写 `paper_input.md`。

```text
$paper-orchestrator 请阅读当前项目中的方法说明.md 和 results 目录，先核对主实验和缺项，再按我的写作风格组织论文。
```

`paper-intake` 整理事实，`paper-orchestrator` 管理阶段，`song-paper` 主笔并统一术语。第三章由 `method-system-figure` 先画系统图，双方共用同一份模块、符号和标题对应表。仅要求预览时，交付指定的静态图，不启动全文写作。

## 核心能力

- 用 `paper-intake` 把零散材料规范为论文输入协议。
- 为方法、贡献、指标、实验、主张、素材、引用种子和未知项分配稳定 ID。
- 校验原始结果路径、实验状态、主张—证据关系、未知项和禁止推断规则。
- 由作者明确确认后锁定输入；输入发生变化时自动使后续状态失效。
- 依次核对证据和引用、梳理主张、规划图表、撰写正文并独立审计。
- 根据代码先绘制方法系统图，再按阶段和模块组织方法章。
- 检查数值溯源、引用真实性、MATLAB 图源、可编辑方法图源、LaTeX 编译和全文一致性。
- 将长任务状态写入 `.paper-plugin/run_state.json`，不依赖聊天上下文恢复。

## Academic Paper Studio（VS Code 长期形态）

本仓库的 Codex/Claude Code 插件是最快落地的论文生产工具；`Academic Paper Studio` 是未来
面向持续对话和长任务的 VS Code 形态。两者共享 `paper_input.md`、实验完备性审查、Demo 安全
规则和论文领域 Skill，但运行边界不同：

| 形态 | 当前定位 | 状态保存 | 适合场景 |
|---|---|---|---|
| Academic Paper Plugin | Codex/Claude Code 的 Skill/Plugin | 项目 `.paper-plugin/` | 直接从实验材料生成和审计论文 |
| Academic Paper Studio | 本地 VS Code Agent | `.paper-agent/` + global SQLite | 持续聊天、上下文、记忆、模型配置和可恢复任务 |

Studio 的核心代码位于独立仓库
[TZ-mx/Academic-Paper-Studio](https://github.com/TZ-mx/Academic-Paper-Studio)。当前已完成
M0–M2 核心底座：本地项目身份、JSONL 对话、Context Manifest、项目记忆、确定性 Auto 路由、
LangGraph SQLite checkpoint、Run 恢复以及安全编辑事务。Chat 已能通过 Security Host 调用
已探测模型；Quick Edit 自动补丁、Paper Workflow、`paper_input.md` 领域图、流式恢复 UI、
文献/LaTeX/Visio 接入和正式 VSIX 仍在后续 M3–M5。

Studio 不要求用户安装 Codex 或 Claude Code，但它仍复用本仓库定义的论文协议和 Skill 语义。
第一阶段两种形态可以独立安装在同一台学生电脑上；API Key、模型配置和项目数据分别保存在
各自的本地边界内，不会因为安装插件就共享明文凭据。

插件内置 12 个 Skill：

| Skill | 职责 |
| --- | --- |
| `paper-intake` | 生成、校验和锁定 `paper_input.md` |
| `experiment-readiness-review` | 从审稿人视角评估最低、推荐和可选补实验，并记录作者决策 |
| `paper-orchestrator` | 控制完整生命周期、阶段状态和硬门禁 |
| `paper-auditor` | 独立审计主张、数值、引用、图表和 LaTeX |
| `song-paper` | 个人论文框架、章节逻辑和专业工具调度 |
| [`method-system-figure`](plugins/academic-paper-plugin/skills/method-system-figure/SKILL.md) | 从代码或实验步骤绘制方法系统图，并把阶段和模块对应到正文标题 |
| `nature-writing` | Nature 风格章节结构和论证 |
| `scientific-writing` | 科学写作和报告规范 |
| `nature-citation` | 面向具体主张的文献检索与引用 |
| `nature-polishing` | 学术语言和 LaTeX 版面润色 |
| `nature-figure` | 科学图表规划与质量规范 |
| `nature-reviewer` | 独立审稿视角 |

Nature 系列 Skill 来自
[Yuan1z0825/nature-skills](https://github.com/Yuan1z0825/nature-skills)，按 Apache-2.0
许可打包了运行所需子集；`scientific-writing` 的来源和许可见
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

## 工作流

```mermaid
flowchart TD
A["项目目录、Markdown 或结果文件"] --> B["paper-intake 读取材料"]
    B --> C{"当前任务证据充分且一致？"}
    C -->|否| D["向作者追问缺少的材料或选择"]
    D --> B
    C -->|全文流程| E["审查实验完备性，作者确认后锁定"]
    E --> F["核验证据、引用和主张"]
    F --> G["song-paper 规划章节、术语和图表"]
    G --> G1["method-system-figure 绘图并核对数据流"]
    G1 --> H["song-paper 按图写方法，按证据写实验"]
    C -->|仅预览| P["核对方法并交付静态预览"]
    H --> I["Discussion 与 Related Work"]
    I --> J["Introduction"]
    J --> K["Abstract、Title 与 Conclusion"]
    K --> L["LaTeX 编译与独立审计"]
    L -->|发现硬错误| M["定点修正后重新审计"]
    L -->|全部通过| N["论文、源文件与审计报告"]
```

生成顺序有意不同于论文阅读顺序。Abstract 和 Introduction 必须依赖已经稳定的方法、结果和
主张，不允许过早承诺尚未被实验支持的结论。

## 系统要求

基础安装要求：

- Windows 10/11 x64。
- Codex 桌面端/CLI，或 Claude Code 2.1.218 及以上版本。
- Python 3.11 或更高版本。
- Node.js 22 或更高版本；安装程序在无法直接执行 `codex` 时会明确使用
  `npx --yes @openai/codex@latest`。
- Git，用于克隆和更新插件。

完整论文流程还需要按任务安装：

- TeX Live，用于 LaTeX 编译、交叉引用和最终 PDF 检查。
- MATLAB 及脚本所需工具箱，用于实验图，包括实景和定性对照。
- TikZ 由 TeX Live 编译。选择 Visio 时，使用 Microsoft Visio 桌面版和独立的 Visio Scientific Illustrator 插件。
- IEEE 期刊可以直接使用插件内置模板；其他期刊需要作者提供官方 LaTeX 模板。

各阶段检查所选工具和源文件。方法图使用可编辑源，实验图使用可复现的 MATLAB 源，最终排版以实际 LaTeX 编译为准。

### 安装前置软件

可在 PowerShell 中使用 Windows Package Manager 安装基础工具：

```powershell
winget install --id Git.Git -e
winget install --id Python.Python.3.11 -e
winget install --id OpenJS.NodeJS.LTS -e
python -m pip install -r plugins\academic-paper-plugin\requirements.txt
npm install --global @anthropic-ai/claude-code@2.1.218
```

安装后重新打开 PowerShell，并检查：

```powershell
git --version
python --version
node --version
npx --yes @openai/codex@latest --version
```

TeX Live 建议从 [TeX Live on Windows](https://www.tug.org/texlive/windows.html) 获取官方
安装器。安装后确认 `pdflatex --version` 可用。MATLAB 从
[MathWorks Downloads](https://www.mathworks.com/downloads/) 安装，并安装论文脚本声明的
工具箱；本插件不会猜测工具箱依赖。Microsoft Visio 桌面版通过 Microsoft 365 或组织许可
安装，首次使用前应手动启动一次。

## 安装 Visio Scientific Illustrator

Visio Scientific Illustrator 保持为独立插件，本仓库不复制其二进制文件或 Skill。这样它
可以独立升级，也可以被其他科研工作流复用。

官方仓库与完整安装说明：
[TZ-mx/Visio-Illustrator](https://github.com/TZ-mx/Visio-Illustrator)。

```powershell
git clone https://github.com/TZ-mx/Visio-Illustrator.git
Set-Location Visio-Illustrator
.\install.ps1
```

如果 WindowsApps 中的 `codex.exe` 无法直接执行，可在该仓库根目录使用：

```powershell
npx --yes @openai/codex@latest plugin marketplace add (Get-Location).Path
npx --yes @openai/codex@latest plugin add visio-scientific-illustrator@visio-scientific-tools
```

安装完成后重新启动 Codex 或新建任务。最终方法图的正式来源应为 VSDX，并建立
`VSDX → PDF/SVG/PNG → LaTeX` 映射。

## 安装 Academic Paper Plugin

```powershell
git clone https://github.com/TZ-mx/Academic-Paper-Plugin.git
Set-Location Academic-Paper-Plugin
.\install.ps1 -Target Codex
.\install.ps1 -Target Claude
.\install.ps1 -Target Both
```

三条命令三选一。`Both` 会依次安装两个宿主；任一宿主失败时整体返回失败，不会静默切换到另一个宿主。安装程序会：

1. 校验 Python、Node.js、对应宿主版本和各自原生插件清单；
2. 将本仓库注册为 `academic-paper-tools` Marketplace；
3. 安装并启用 `academic-paper-plugin@academic-paper-tools`；
4. 核对已安装版本；
5. 报告 LaTeX、MATLAB 和 Visio 能力是否可用。

只做安装前检查，不修改宿主配置：

```powershell
.\install.ps1 -Target Codex -CheckOnly
.\install.ps1 -Target Claude -CheckOnly
.\install.ps1 -Target Both -CheckOnly
```

也可以手动安装：

```powershell
npx --yes @openai/codex@latest plugin marketplace add (Get-Location).Path
npx --yes @openai/codex@latest plugin add academic-paper-plugin@academic-paper-tools
claude plugin marketplace add (Get-Location).Path --scope user
claude plugin install academic-paper-plugin@academic-paper-tools --scope user
```

安装或更新后请重启对应宿主，或新建任务，使新增 Skill 被重新发现。

## 内置 IEEE LaTeX 模板

插件内置了经过脱敏的 IEEE journal 模板：

```text
plugins/academic-paper-plugin/assets/latex-templates/ieee-journal/
```

其中保留 `IEEEtran.cls`、`IEEEtran_test.bst`、空 `ref.bib` 和带醒目
`NON-SUBMISSION PLACEHOLDER` 的引导性 `main.tex`。`main.tex` 还保留了 IEEE 作者 `\IEEEmembership` 会员信息，
以及基金与通讯作者、
单位与联系方式、数据与代码可用性三类 `\thanks` 页脚格式；所有内容均已替换为中性
占位符，不包含原论文的正文、身份信息、基金信息、实验数值或引用。

`paper-intake` 在目标为 IEEE 且论文项目没有模板时，会把整个目录复制到
`<paper-root>/template/`。也可以在插件仓库根目录手动复制：

```powershell
Copy-Item -Recurse `
  .\plugins\academic-paper-plugin\assets\latex-templates\ieee-journal `
  D:\papers\my-paper\template
```

生成后的入口为 `<paper-root>/template/main.tex`。投稿前必须用已验证图表替换完整的
LaTeX 图占位环境。作者还需要逐项替换 `\author` 和 `\thanks`
中的方括号占位符；不适用的声明应删除，不能编造内容。

如果目标是其他期刊，用户需要从期刊官方渠道取得完整 LaTeX 模板，并整体替换
`<paper-root>/template/`；插件不会把 IEEE 模板自动改造成其他期刊格式，也不会自行搜索
非官方模板。

## 第一次使用

### 1. 整理输入

在 Codex 或 Claude Code 中说明论文项目目录和现有材料，并调用对应宿主中的 `paper-intake`：

```text
$paper-intake 请检查这个项目中的实验结果、代码和素材，生成标准 paper_input.md。
```

该 Skill 会收集：

- 目标期刊、模板、语言、论文类型和篇幅；
- 研究问题、任务输入输出和边界；
- 方法模块、公式依据、代码路径和候选贡献；
- 指标定义、单位、优劣方向和计算脚本；
- 主实验、消融、泛化、鲁棒性、复杂度与定性实验；
- `verified`、`running`、`failed`、`placeholder` 四种实验状态；
- 每项结果的原始文件、配置、日志和生成脚本路径；
- 图片、视频、场景照片、Mermaid、Visio 和其他绘图素材；
- 已有工作、DOI、检索关键词和允许使用的来源；
- 未知信息、冲突信息和明确禁止推断事项；
- 带 `CLM-*` ID 的原子论文主张及其证据关系。

可选的 `inventory` 命令只读列出候选文件。它不运行代码，也不判断证据是否有效。目录扫描跳过隐藏项、常见依赖和链接，最多检查 20,000 个目录项。每类显示前 20 条路径。若出现 `more` 或 `scan_limit_reached`，请缩小到对应子目录。显式路径缺失或目录访问失败时返回已有清单、错误详情和退出码 4。文件的实际内容由技能继续核对。

```powershell
python plugins\academic-paper-plugin\scripts\paper_plugin.py inventory "D:\papers\notes.md" "D:\runs\results"
```

确定论文目录后可初始化模板。

```powershell
python plugins\academic-paper-plugin\scripts\paper_plugin.py init D:\papers\my-paper
```

### 2. 校验并锁定

```powershell
python plugins\academic-paper-plugin\scripts\paper_plugin.py validate D:\papers\my-paper --profile planning
```

随后调用 `experiment-readiness-review`。它会从专业审稿人视角给出最低、推荐和可选补实验，
并等待作者逐项确认。接受的建议必须映射到 `EXP-*`；不得自动接受建议或虚构结果。
确认完成并达到 `draft_ready` 后，再运行 `validate --profile draft` 并锁定。

实验仍在进行时，可以继续生成带水印的结构稿：

```powershell
python plugins\academic-paper-plugin\scripts\paper_plugin.py demo-init D:\papers\my-paper
python plugins\academic-paper-plugin\scripts\paper_plugin.py audit D:\papers\my-paper --profile demo
```

Demo 稿只能使用 `TBD: EXP-*` 和 `DEMO_ONLY — NOT FOR SUBMISSION`，禁止任何预测数值、
模拟误差条、显著性或看似真实的表格。

真实结果全部登记并验证后运行 `demo-finalize`，它会归档而不是删除 Demo 审计历史：

```powershell
python plugins\academic-paper-plugin\scripts\paper_plugin.py demo-finalize D:\papers\my-paper
```

读取：

```text
D:\papers\my-paper\.paper-plugin\paper_input.validation.json
D:\papers\my-paper\.paper-plugin\input_validation_report.md
```

所有硬错误解决后，Codex 会向作者展示确认摘要。只有作者明确确认，才执行：

```powershell
python plugins\academic-paper-plugin\scripts\paper_plugin.py lock D:\papers\my-paper --confirm --profile draft
```

锁定会保存规范化哈希、输入快照和外部数据/配置/脚本哈希。此后修改输入或同路径替换
证据文件都会使依赖阶段失效，必须重新校验和确认。

### 3. 执行完整论文流水线

```text
$paper-orchestrator 从已锁定的 paper_input.md 开始，按证据门禁完成论文并保留全部源文件。
```

流水线固定顺序为：

```text
evidence_ledger → citation_verification → claim_ledger → terminology_ledger → story
→ section_contracts → figure_plan
→ method → experiments → discussion → related_work → introduction
→ abstract → title → conclusion → compliance → assembly → polish → latex_compile
→ independent_review → correction → final_review → delivery
```

查看或推进确定性状态：

```powershell
python plugins\academic-paper-plugin\scripts\paper_plugin.py status D:\papers\my-paper
python plugins\academic-paper-plugin\scripts\paper_plugin.py advance D:\papers\my-paper --stage evidence_ledger
```

`advance` 会先检查该阶段的规范产物并记录聚合 SHA-256。规范产物被删除或修改后，该阶段会
自动变为 `stale`，所有下游阶段回到 `pending`。主要中间产物包括：

```text
.paper-plugin/evidence_ledger.jsonl
.paper-plugin/citation_ledger.jsonl
.paper-plugin/claim_ledger.jsonl
.paper-plugin/story.md
.paper-plugin/figure_plan.md
.paper-plugin/artifact_plan.json
.paper-plugin/artifact_manifest.json
.paper-plugin/sections/*.tex
.paper-plugin/manuscript_pre_review.tex
.paper-plugin/builds/pre_review/main.pdf
.paper-plugin/builds/pre_review/main.log
.paper-plugin/independent_review_report.md
.paper-plugin/manuscript_corrected.tex
.paper-plugin/correction_report.md
.paper-plugin/final_audit_report.md
.paper-plugin/final_audit_attestation.json
.paper-plugin/delivery_manifest.json
```

`advance` 只应由编排 Skill 在阶段产物和门禁均已检查后调用；CLI 仍会再次执行确定性门禁。

### 4. 独立审计

```text
$paper-auditor 独立审计当前论文，不要在同一轮直接改稿。
```

确定性预检：

```powershell
python plugins\academic-paper-plugin\scripts\paper_plugin.py validate D:\papers\my-paper --profile submission
python plugins\academic-paper-plugin\scripts\paper_plugin.py audit D:\papers\my-paper --profile submission
```

最终交付至少包含：

- 锁定的 `paper_input.md`；
- 规范路径 `main.tex`、`ref.bib`、`main.pdf` 和 `main.log`；
- 证据、主张、引用和术语账本；
- 所有实验图的 MATLAB 源码和素材映射；
- 方法图的 TikZ 或 VSDX 源码、导出文件和 LaTeX 映射；
- `.paper-plugin/independent_review_report.md` 和最终独立审计报告。

## 方法章和实验章

第 III 章采用系统概述图与按需展开的细节图。先读实际运行的代码或核实过的实验流程，按
阶段、编号模块和简写步骤绘制系统图。箭头标清数据、监督和权重的来源与去向。能清晰用一图
表达时用一图，需要展开训练或网络时再加细节图。正文依次使用图中阶段和模块的名称。标题栏仅放编号和标题，图内展开缩写。优先直线连接，特征或预测和对应目标接入同一损失组。复核训练与推理路径后，由 `song-paper` 统一图注、公式和正文。

```text
$method-system-figure 根据我的实验代码绘制系统概述图，再按图组织第 III 章。
```

第 IV 章的每项实验依次写设置、结果和原因分析。精确对照用简洁的 LaTeX 表格，跨条件结果
可用标注热力图，敏感性用折线图，消融可用横向变化图。同协议的定性对照和数值结果放在一起。
实验图由 MATLAB 生成并保留同名 `.m` 入口，使用低饱和配色、对齐的标签和可读的坐标。
可直接复用 [MATLAB 样式](plugins/academic-paper-plugin/skills/song-paper/assets/paper_figure_style.m)。

## 硬门禁

以下情况会停止受影响的阶段：

- `paper_input.md` 乱码、字段缺失、枚举非法或路径无法解析；
- 正式主张没有已完成实验或已验证文献证据；
- `running`、`failed`、`placeholder` 或推断结果试图进入正文；
- 冲突项没有作者决定；
- 引用元数据不能通过 DOI、出版社或合法学术数据库验证；
- 图表数值无法回溯到原始结果和指标定义；
- 实验图缺少 MATLAB 源、方法图缺少可编辑 TikZ 或 Visio 源、图表导出与稿件引用不匹配；
- LaTeX 存在编译错误、缺图、未定义引用或未定义文献；
- Abstract 的数量化结论不能回溯到 `CLM-*`、`EXP-*` 和 `MET-*`；
- 最终独立 Reviewer 尚未通过。

## 更新与卸载

更新本地克隆后，重新运行安装程序：

```powershell
git pull --ff-only
.\install.ps1 -Target Both
```

查看安装状态：

```powershell
npx --yes @openai/codex@latest plugin list --json
claude plugin list --json
```

卸载插件：

```powershell
npx --yes @openai/codex@latest plugin remove academic-paper-plugin@academic-paper-tools
claude plugin uninstall academic-paper-plugin@academic-paper-tools --scope user
```

Marketplace 是否保留由用户自行决定；移除命令和当前 Codex 版本支持的选项可通过
`npx --yes @openai/codex@latest plugin marketplace --help` 查看。

## 开发与发布验证

```powershell
python -m unittest discover -s tests -v
.\scripts\verify-package.ps1
.\scripts\build-release.ps1
```

发布压缩包输出到 `dist\Academic-Paper-Plugin-<version>.zip`。`skill-lock.json` 记录内置
Skill 的文件数量和 SHA-256，用于检查公开包是否与测试版本一致。

## 边界

本插件不会运行缺失的实验、伪造引用、推断作者没有提供的设置，也不会保证论文被期刊接收。
它提供的是可恢复、可审计、证据优先的生成流程。作者仍需对研究设计、伦理合规、数据许可、
署名、利益冲突和最终投稿承担责任。

## 许可证

本仓库原创代码采用 MIT License。打包的第三方 Skill 保留各自许可，详见
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) 和 [licenses](licenses/)。
