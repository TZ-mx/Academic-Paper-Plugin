# Academic Paper Plugin

[English](README.en.md)

Academic Paper Plugin 支持 Codex 和 Claude Code。首次写作即使只写一个章节，也先使用你指定的目录。没指定时先询问，未指定其他位置就用当前项目根目录。插件导入内置 LaTeX 模板或复用现有稿件，直接编辑正文。仅审稿、查资料或预览图件时不初始化论文。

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

插件内置 13 个 Skill。

| Skill | 职责 |
| --- | --- |
| `paper-intake` | 生成、校验和锁定 `paper_input.md` |
| `experiment-readiness-review` | 从审稿人视角评估最低、推荐和可选补实验，并记录作者决策 |
| `paper-orchestrator` | 统筹论文和实验规划、阶段状态与证据检查 |
| `paper-auditor` | 独立审计主张、数值、引用、图表和 LaTeX |
| [song-paper](plugins/academic-paper-plugin/skills/song-paper/SKILL.md) | 作者的章节结构、论证、术语和最终行文 |
| [academic-anti-defensive-writing](plugins/academic-paper-plugin/skills/academic-anti-defensive-writing/SKILL.md) | 英文去冗余辩解、保留科学限定、复核证据与语气 |
| [`method-system-figure`](plugins/academic-paper-plugin/skills/method-system-figure/SKILL.md) | 从代码或实验步骤绘制方法系统图，并把阶段和模块对应到正文标题 |
| `nature-writing` | Nature 风格章节结构和论证 |
| `scientific-writing` | 科学写作和报告规范 |
| `nature-citation` | 指定 Nature 或 CNS 范围时检索与导出，常规论文由 Song Paper 统筹引用 |
| `nature-polishing` | 学术语言和 LaTeX 版面润色 |
| `nature-figure` | 科学图表规划与质量规范 |
| `nature-reviewer` | 独立审稿视角 |

Nature 系列 Skill 来自
[Yuan1z0825/nature-skills](https://github.com/Yuan1z0825/nature-skills)，按 Apache-2.0
许可打包了运行所需子集；`scientific-writing` 的来源和许可见
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

## 论文规划与英文表达

先区分规划、撰写、润色和投稿审计。仅规划时依据[实验规划规则](plugins/academic-paper-plugin/skills/paper-orchestrator/references/experiment-planning.md)，把每个挑战对应到设计、对照、指标、证据和章节。区分已有证据、可复用结果与确需补充的实验。不会因咨询而启动训练或创建论文工程。

全文按[参考文献规则](plugins/academic-paper-plugin/skills/song-paper/references/citation-rules.md)默认规划 **30 篇**，依据实际论证和投稿限制调整。可在 `paper_input.md` 中设置 `target_reference_count`，也可直接告诉插件数量、年份或分区要求。优先选择直接支撑论述的高质量一区、二区期刊和领域顶会，保留方法、数据集与指标的原始出处。中科院分区、JCR 分区和会议目录分开核实。局部润色保留原有引用。

在插件目录中执行以下只读命令。`lookup-doi` 仅把指定 DOI 发送给 Crossref，返回出版信息及更正、撤稿线索。`references` 检查单文件 IEEE 稿件，核对实际引用与编译文献表，列出重复项和缺失项。正式投稿审计还会核对[逐篇核验记录](plugins/academic-paper-plugin/skills/paper-orchestrator/references/stage-contracts.md#citation_verification)。书目信息和原文支持程度分别核实。

~~~powershell
python plugins/academic-paper-plugin/scripts/paper_plugin.py lookup-doi 10.1145/3310194
python plugins/academic-paper-plugin/scripts/paper_plugin.py references "<paper-root>"
~~~

主笔遵循[分章写作指南](plugins/academic-paper-plugin/skills/song-paper/references/section-framework.md)。摘要依次交代背景、挑战、方法、实测结果和结论。引言用挑战引出贡献，相关工作按技术差异组织，方法沿图讲清输入输出，实验先写条件再解释结果，结论回到最初问题。英文段落写成或修改后检查一次，避免提前替审稿人提问、重复限定或夸大结论。技术否定、反例和影响结论的条件要保留。

```text
$paper-orchestrator 只规划论文和对照实验，指出哪些已有结果能直接复用。
$song-paper 参考我已有的论文风格，根据项目结果写英文摘要和引言。
$academic-anti-defensive-writing 只检查英文防御性表达，给出原句位置和建议，不修改文件。
$academic-anti-defensive-writing 直接润色现有英文稿并重新编译，保留数值、引用及科学含义。
```

## 工作流

```mermaid
flowchart TD
    A["用户请求"] -->|只读审阅或核查| R["检查原稿和证据，返回发现"]
    A -->|仅规划| P["核对主张、证据、对照和成本，交付规划"]
    A -->|写作或修订| B["确认论文目录，优先沿用指定位置"]
    B --> C["prepare 导入模板或复用已有 LaTeX"]
    C --> D["核对材料、实测结果和引文"]
    D -->|指定章节| E["在原稿中只写指定内容并检查"]
    D -->|开始写作| F["首批交付题目、摘要、引言、相关工作"]
    D -->|正式全稿| L["核对证据缺口，确认材料及范围"]
    L -->|结果未齐且需要结构稿| W["带水印的结构草稿"]
    W -->|补齐实测结果| L
    L -->|正式稿| S["锁定投稿版本，核对主张及引文，完成开篇"]
    S --> G["核验方法图，单独写方法"]
    G --> H["写实验、讨论与结论，回查摘要"]
    H --> J["检查英文表达与实测证据"]
    E --> K["核对改动范围和英文措辞后交付"]
    J --> I["编译、独立审稿、逐条修订、重新编译"]
    I --> N["核对证据与图表，生成本地交付清单"]
```

一般的首次起草先完成第一批。明确要求全文时继续完成后续章节。尚无实测结果时，摘要暂不写量化结论。局部修改不要求填写事实协议。正式流程的证据、状态与审计记录单独保存，正文只在 LaTeX 工程中维护。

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
以及基金与通讯作者、单位与联系方式、数据与代码可用性三类 `\thanks` 页脚格式；所有内容均已替换为中性
占位符，不包含原论文的正文、身份信息、基金信息、实验数值或引用。

在插件仓库中可执行以下命令。省略目标目录时，先将工作目录切到论文项目根目录，再用控制器绝对路径运行。

```powershell
python plugins\academic-paper-plugin\scripts\paper_plugin.py prepare "D:\papers\my-paper"
```

新项目直接得到上述四个文件，入口为 `<paper-root>/main.tex`。已有主文件或旧版 `<paper-root>/template/` 中的唯一入口会直接复用。遇到歧义时先确认，不覆盖已有文件。其他期刊应优先使用官方模板。投稿前替换作者信息、说明文字和示例图表，并核对版式。

## 第一次使用

### 1. 直接写作或整理正式项目

```text
$song-paper 请在当前项目中开始写论文，先写题目、摘要、引言和相关工作。
$song-paper 只更新现有论文的实验部分，使用已核对的结果。
```

需要完整证据管理时再整理输入。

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

正式流程使用 `init`，它会先执行同样的模板准备，再创建 `paper_input.md`。只写指定内容时使用 `prepare` 即可。

```powershell
python plugins\academic-paper-plugin\scripts\paper_plugin.py init D:\papers\my-paper
```

### 2. 校验并锁定

```powershell
python plugins\academic-paper-plugin\scripts\paper_plugin.py validate D:\papers\my-paper --profile planning
```

用 `experiment-readiness-review` 核对已有结果和缺口，复用已确认的决定。将本次确认的范围和补实验决定登记在同一版输入和账本中。查看 `.paper-plugin/input_validation_report.md`。按实际阶段选择下列分支，校验通过且作者确认当前版本后再运行相应的锁定命令。

**工作草稿**达到 `draft_ready` 后可锁定草稿。仅在仍有实验进行且需要结构稿时执行后两步。在演示审计前引用水印并以 `TBD: EXP-*` 标记待补结果，禁止任何预测数值、模拟误差条或未经核验的显著性结论。

```powershell
python plugins\academic-paper-plugin\scripts\paper_plugin.py validate "D:\papers\my-paper" --profile draft
python plugins\academic-paper-plugin\scripts\paper_plugin.py lock "D:\papers\my-paper" --confirm --profile draft
python plugins\academic-paper-plugin\scripts\paper_plugin.py demo-init "D:\papers\my-paper"
python plugins\academic-paper-plugin\scripts\paper_plugin.py audit "D:\papers\my-paper" --profile demo
```

**正式全稿**达到 `submission_ready` 后可以直接进入投稿流程，也可从草稿升级。仅运行校验不会改变锁定状态。已锁定且材料未变的正式稿直接续写。

```powershell
python plugins\academic-paper-plugin\scripts\paper_plugin.py validate "D:\papers\my-paper" --profile submission
python plugins\academic-paper-plugin\scripts\paper_plugin.py lock "D:\papers\my-paper" --confirm --profile submission
```

如有演示稿，在实测结果全部核验并完成正式锁定后运行 `demo-finalize "<paper-root>"`，移除正文中的水印引用和占位符。任务定义、原始数据、配置、脚本、模板或补实验决定变更时，复核差异并重锁。草稿升级保留未变的前期工作，从整稿装配或更早受影响的阶段重查。每次重新锁定都需重做最终审计和交付核验。

### 3. 执行完整论文流水线

```text
$paper-orchestrator 从已锁定的 paper_input.md 开始，按证据门禁完成论文并保留全部源文件。
```

流水线固定顺序为：

```text
evidence_ledger → citation_verification → claim_ledger → terminology_ledger → story
→ section_contracts → title → abstract → introduction → related_work
→ figure_plan → method → experiments → discussion → conclusion
→ compliance → assembly → polish → latex_compile
→ independent_review → correction → final_review → delivery
```

完成第一批后可一次运行 `advance "<paper-root>" --stage opening`。四处内容需同时通过，控制器按注释边界分别核对。正式流程保留 `% <paper-plugin:...>` 标记，`assembly` 起核对整稿。旧项目先保留原稿，迁入标记后重新核对。局部编辑无须迁移。

查看状态与推进证据检查的命令如下。

```powershell
python plugins\academic-paper-plugin\scripts\paper_plugin.py status "D:\papers\my-paper" --brief
python plugins\academic-paper-plugin\scripts\paper_plugin.py advance D:\papers\my-paper --stage evidence_ledger
```

`status --brief` 列出下一步、缺失文件和失效阶段。去掉 `--brief` 可查看完整状态。
`advance` 会先检查该阶段的规范产物并记录聚合 SHA-256。规范产物被删除或修改后，该阶段会
自动变为 `stale`，所有下游阶段回到 `pending`。主要中间产物包括：

```text
.paper-plugin/evidence_ledger.jsonl
.paper-plugin/citation_ledger.jsonl
.paper-plugin/claim_ledger.jsonl
.paper-plugin/story.json
.paper-plugin/section_contracts.json
.paper-plugin/artifact_plan.json
.paper-plugin/artifact_manifest.json
main.tex
.paper-plugin/builds/pre_review/main.pdf
.paper-plugin/builds/pre_review/main.log
.paper-plugin/independent_review_report.md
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

正式全稿保留审前 PDF 和日志。按[审阅记录格式](plugins/academic-paper-plugin/skills/paper-orchestrator/references/stage-contracts.md#independent_review)记录问题与处置，通过 `independent_review` 和 `correction` 后重新编译，检查最终页面。确认图表源文件和导出文件已放在论文目录，编号与计划一致。依次执行以下命令，每一步通过后再继续。

```powershell
python plugins\academic-paper-plugin\scripts\paper_plugin.py audit "D:\papers\my-paper" --profile submission
python plugins\academic-paper-plugin\scripts\paper_plugin.py advance "D:\papers\my-paper" --stage final_review
python plugins\academic-paper-plugin\scripts\paper_plugin.py delivery-manifest "D:\papers\my-paper"
python plugins\academic-paper-plugin\scripts\paper_plugin.py advance "D:\papers\my-paper" --stage delivery
```

交付清单用于本地溯源，含内部审阅记录和材料路径。向期刊提交时只选择期刊要求的公开文件。插件不会代为投稿。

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
