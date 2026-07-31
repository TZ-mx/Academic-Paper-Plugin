# Academic Paper Studio 架构设计

版本：1.0

日期：2026-07-31

状态：待用户最终复核

关联项目：[Academic Paper Plugin](https://github.com/TZ-mx/Academic-Paper-Plugin)

第一版平台：Windows 10/11、VS Code Desktop、本地运行时、用户自带模型 API

## 1. 设计结论

Academic Paper Studio 是一个面向科研论文生产的 VS Code 扩展，也是 Academic Paper
Plugin 的独立 Agent 产品形态。它不复制 Codex、Claude Code 或完整通用编码 Agent，而是
利用 VS Code 现有的文件编辑、LaTeX、Git、Diff、终端和扩展生态，提供论文专用聊天、
长期任务编排、证据门禁、图表生产、断点恢复和本地记忆。

产品由两个进程组成：

1. `Academic Paper Studio Extension`：TypeScript 编写的 VS Code 界面层，负责聊天、
   项目面板、流程状态、文件上下文、Diff、人工审核和运行时生命周期管理。
2. `Academic Paper Agent Runtime`：Python 编写的本地服务，负责 LangGraph 状态机、
   对话线程、上下文装配、模型调用、记忆、工具权限、MCP 调用和论文流水线。

现有 Academic Paper Plugin 继续作为 Codex/Claude Code 产品，不因 Studio 开发而改名或
失去独立安装能力。Studio 第一版内置经过版本锁定的论文协议、Skill、脚本和模板快照，
不要求用户安装 Codex 或 Claude Code。Visio Scientific Illustrator 仍独立安装，由
Runtime 通过 MCP 调用。

第一版采用 local-first，而不是 cloud-first：

- 论文工程、对话、记忆、checkpoint、任务日志、工具记录和生成产物全部保存在用户本地。
- API Key 只保存在 VS Code SecretStorage 或操作系统凭据库。
- 不建设中央账号、云端论文数据库、云端记忆或默认遥测服务。
- 使用远程大模型、文献数据库或图像服务时，只发送完成该次调用所需的上下文；发送前后均
  记录本地数据出站清单。远程供应商对请求的处理仍受其服务条款约束，因此“本地保存”不等于
  “调用远程模型时数据从不离开电脑”。
- 用户选择 Ollama 或其他本地端点，并关闭远程文献与图像工具时，可以进入离线模式。

## 2. 目标与非目标

### 2.1 产品目标

- 在 VS Code 内完成论文项目初始化、输入标准化、对话、写作、审查、图表、编译和交付。
- 复用 Academic Paper Plugin 已实现的 `paper_input.md` 2.0、证据账本、主张账本、
  Demo 安全规则、补实验清单和投稿门禁。
- 支持普通学术问答、当前文件解释、选中文本修改和有限的论文相关编程。
- 支持持续数小时或数天的论文任务，进程崩溃、VS Code 重启或电脑重启后可以恢复。
- 将写作模型、视觉理解模型和图像生成模型解耦，让文本模型也能安全完成论文主体工作。
- 支持 DeepSeek、Qwen、OpenAI、Anthropic、Gemini、OpenRouter、Ollama 和自定义端点。
- 让每次模型调用都能说明使用了哪些上下文、Skill、工具、文件和记忆。
- 默认禁止跨论文传播实验事实，避免旧论文数据污染新论文。
- 可以打包为 VSIX，并发布到 VS Code Marketplace。

### 2.2 第一版非目标

- 不开发新的代码编辑器、PDF 阅读器、Git 客户端或 LaTeX IDE。
- 不 fork Code-OSS，不开发 Electron/Tauri 独立桌面应用。
- 不实现 Codex 级别的通用自主编码、全语言索引和任意电脑控制。
- 不建设账号、支付、订阅、团队云空间或多人实时协同系统。
- 不让 Agent 自动执行缺失实验或编造实验结果、引用、趋势、图表和图片解释。
- 不把大模型聊天记录当成论文事实来源。
- 不把实验数值图交给图像生成模型。
- 不因为某个模型或工具失败而静默改用另一供应商或另一生产路线。

## 3. 总体架构

```mermaid
flowchart LR
    subgraph vscode["Academic Paper Studio Extension"]
        editor["TeX / Markdown / Bib / MATLAB / Python 编辑器"]
        chat["论文聊天与 Quick Edit"]
        dashboard["论文流水线与任务面板"]
        approval["人工审核与 Diff"]
        settings["模型、工具与隐私设置"]
    end

    subgraph runtime["Academic Paper Agent Runtime"]
        api["本地认证 RPC 与事件流"]
        router["Chat / Quick Edit / Paper Workflow 路由"]
        graph["LangGraph 生命周期编排"]
        context["上下文装配与压缩"]
        memory["分层记忆与本地检索"]
        model["模型能力注册与路由"]
        permission["工具权限与人工中断"]
    end

    subgraph specialists["受控专业执行器"]
        research["文献调研 Agent"]
        experiment["实验完备性 Reviewer"]
        figure["图表规划 Agent"]
        consistency["章节一致性 Agent"]
        reviewer["独立审稿 Agent"]
    end

    subgraph tools["论文工具层"]
        core["Academic Paper Core 快照"]
        skills["song-paper / Nature / Scientific Writing"]
        literature["文献检索与引用验证"]
        latex["LaTeX 编译与审计"]
        matlab["MATLAB 数值图"]
        visio["Visio Illustrator MCP"]
        image["Vision / Image Generation / Mermaid"]
    end

    vscode <-->|"127.0.0.1 + 安装级认证令牌"| api
    api --> router
    router --> graph
    graph --> context
    context --> memory
    graph --> model
    graph --> permission
    graph --> specialists
    specialists --> tools
    graph --> tools
```

VS Code Extension 不直接持有论文状态机。Runtime 是运行状态的唯一权威，Extension 是可
重连的客户端。Runtime 只监听 `127.0.0.1`，启动时使用随机可用端口，并要求每个请求携带
安装级认证令牌。令牌保存在 SecretStorage，不写入项目目录或日志。

第一版默认在最后一个 VS Code 客户端断开时，将运行任务推进到最近的安全 checkpoint 后
暂停。用户可以逐项目启用“允许后台继续”，此时 Runtime 在 VS Code 关闭后继续运行，但遇到
人工门禁、外部工具权限、预算上限或错误仍会暂停。

后台模式由 Studio 安装的 Windows Runtime Host 启动隐藏子进程，不注册系统服务，也不设置
开机自启动。进程注册表保存 PID、实例 ID、端口、RPC 版本、Runtime 版本、启动时间和心跳；
Extension 重连时先验证安装级令牌和进程身份，再复用实例。Host 可以在 VS Code 关闭后继续，
但用户注销、电脑关机或进程崩溃后停止；下次 Extension 激活时从 checkpoint 恢复，不宣称
跨重启持续运行。没有活跃 run 的旧 Runtime 在兼容窗口结束后由版本化清理任务回收。

## 4. 核心 Agent 能力

### 4.1 意图路由

每次用户输入先进入确定性路由器，并形成显式模式：

| 模式 | 作用 | 可用工具 |
|---|---|---|
| `chat` | 普通问答、论文知识解释、方案讨论 | 模型、只读文件上下文 |
| `quick_edit` | 修改当前或选中的论文相关文件 | 读文件、生成 Diff、经确认写文件 |
| `paper_workflow` | 启动或继续完整论文生命周期 | LangGraph、Skill、MCP、编译和审计 |

模型可以建议切换模式，但不能自行扩大权限。模式切换显示在聊天界面并写入事件日志。

### 4.2 任务与运行管理

每个长期任务是一个 `run`，拥有独立 `run_id`、起始 conversation、输入快照、图版本、
预算、工具权限和状态。状态枚举固定为：

```text
created
running
waiting_user
waiting_tool
paused
failed
cancelled
completed
stale
```

`stale` 表示 run 的锁定输入、节点契约或依赖产物已经变化，不能直接继续。合法主转换为：

```text
created -> running | cancelled
running -> waiting_user | waiting_tool | paused | failed | completed | stale | cancelled
waiting_user | waiting_tool -> running | paused | failed | stale | cancelled
paused | failed | stale -> running | cancelled
completed | cancelled -> immutable; only fork to a new run
```

`waiting_tool` 仅表示工具调用仍有明确的等待对象；远程调用结果因崩溃而未知时必须进入
`waiting_user`，中断类型为 `outcome_unknown`，不能当作普通超时自动重试。

每个 LangGraph 节点拥有：

- 明确输入和结构化输出 Schema。
- 前置门禁和完成条件。
- 最大重试次数、可重试错误类型和退避策略。
- 幂等键和产物哈希。
- 允许访问的文件、Skill、模型和工具集合。
- 是否允许并行、是否要求人工审核。
- 失败后的恢复、回滚或分支规则。

Runtime 同一时间只允许一个进程写同一论文项目的状态数据库。多个只读 VS Code 窗口可以
连接，但第二个写入客户端必须申请项目写锁。项目根目录先解析为最终规范路径，并按 Windows
大小写规则归一化；锁记录 `project_id`、规范路径、Runtime PID、实例 ID、租约截止时间和
心跳。只有认证 Runtime 可以续租；PID 消失且租约过期后才清理 stale lock。第一版不直接在
UNC 或网络盘上运行 SQLite。项目位于 OneDrive 等同步目录时，Runtime 数据库和锁迁移到本机
`globalStorage`，论文源文件仍留在项目目录，并明确提示不能跨电脑并发运行同一项目。

`.paper-agent/project.json` 保存随机 UUID `project_id`、`origin_project_id`、状态存储模式和
项目标记 nonce；Runtime Registry 维护 `project_id` 到当前规范路径与本机状态目录的映射。
同一 `project_id` 出现在不同路径时先停止写入，并让用户确认是“项目移动”还是“创建独立
副本”。移动操作在核验标记 nonce、关键账本哈希和旧锁后更新映射；独立副本生成新
`project_id`，保留 `origin_project_id` 追踪来源，并重建项目 memory 命名空间。不能把复制
目录默认为同一项目，也不能让两个副本共享锁和 globalStorage 数据库。

### 4.3 对话管理

对话与论文运行不是同一个概念：

- `project_id` 对应一个论文工程。
- `conversation_id` 对应一次连续聊天。
- `thread_id` 对应 LangGraph 的短期状态线程。
- `run_id` 对应一次可恢复的论文任务。

一次 conversation 可以启动多个 run；一个 run 只能绑定一个起始 conversation，但可以在
后续 conversation 中被恢复。新聊天不会自动加载所有旧聊天，而是加载项目摘要、相关决策和
用户选择的历史线程。

映射规则固定如下：

- 一个 conversation 分支对应一个 `conversation_id`，拥有一个聊天 `thread_id`。
- 一个 paper workflow run 拥有独立的执行 `thread_id`，不复用聊天 thread。
- conversation 只通过不可变的 `run_ref` 引用 run；后续 conversation 发送的恢复命令写入
  run 事件流，不改变 run 的起始 conversation。
- 编辑或重发历史消息会创建新的 conversation 分支和 thread，原消息、原 run 与正式产物保持
  不变。
- `Fork` 创建新的 `run_id` 和执行 thread，只复制选中 checkpoint 的结构化状态与不可变产物
  引用；后续写入使用新版本路径，经过 Diff 审核后才能合并到正式文件。

对话管理提供：

- 流式文本、进度、工具调用、文件引用、图片和人工中断事件。
- 停止生成、暂停任务、取消 run、继续 run、从 checkpoint 分支。
- 用户编辑或重发历史消息时创建新分支，不覆写已经产生正式产物的历史分支。
- 原始消息本地保存为 JSONL；压缩后仍保留原文，摘要只替代模型上下文，不删除审计记录。
- 附件记录本地路径、内容哈希、MIME 类型、用户说明、视觉验证状态和允许发送的供应商。
- 每个回答显示它属于普通聊天还是某个论文 run，避免聊天建议被误认为已执行任务。

### 4.4 上下文管理

上下文不是“把整个论文目录全部塞给模型”。每次模型调用均由 Context Builder 生成
`context_manifest`，记录选用了什么以及为什么选用。

上下文按权威性和相关性分层：

1. 系统安全规则、当前模式和节点契约。
2. 当前 `paper_input.md` 锁定快照和作者已经确认的决定。
3. 与当前主张 ID、实验 ID、图表 ID 和章节 ID 直接相关的原始证据。
4. 当前文件、选中文本和用户显式附加的文件。
5. 当前 conversation 的近期消息和经过验证的线程摘要。
6. 项目记忆、用户偏好和术语表。
7. 按需加载的 Skill 和工具说明。
8. 语义检索得到的历史片段。

Context Builder 的固定规则：

- 先根据模型能力注册表取得真实 context window，并预留输出和安全余量。
- 原始证据优先于摘要，锁定输入优先于聊天记忆，项目事实优先于用户习惯。
- 只加载与当前节点相关的 Skill，不把全部 Skill 常驻系统提示词。
- 长文件按标题、对象 ID、行区间和内容哈希切片，不按固定字符盲切。
- 历史消息超过预算时，保留最近消息、未解决中断和明确决定，对较早内容生成结构化摘要。
- 文献搜索和子 Agent 的原始长结果写入本地文件，主线程只接收带来源的精简报告。
- 每次模型调用保存 `context_manifest.json`，包含来源、哈希、token 估算、是否发送至远程
  服务和被排除内容的原因。
- 任何摘要都不能覆盖原始证据；摘要与来源哈希不匹配时标记为 `stale` 并重新生成。

为满足审计和恢复，manifest 还必须保存系统提示词版本、节点提示词、工具 Schema 版本、
模型供应商与模型 ID、推理参数、capability profile 版本、tokenizer 版本，以及每个实际注入
片段的本地不可变快照。普通源文件路径与哈希用于显示来源，快照用于源文件修改或删除后重建
当时的模型输入。敏感快照只保存在本地 run 目录，并遵循项目删除策略。这里保证的是“重建
当时输入”，不承诺远程非确定性模型能够重新生成完全相同的输出。

Deep Agents 的文件上下文、自动压缩和子 Agent 隔离只用于开放式专业节点。顶层论文图仍由
LangGraph 确定性控制。相关能力依据：
[Deep Agents Context Engineering](https://docs.langchain.com/oss/python/deepagents/context-engineering)。

### 4.5 记忆管理

记忆分为六层，禁止用一个向量库代替所有层。

| 层级 | 范围 | 内容 | 是否进入其他论文 |
|---|---|---|---:|
| 对话短期记忆 | thread | 近期消息、线程摘要、未解决问题 | 否 |
| Run 工作记忆 | run | 计划、草稿、工具中间结果、节点输出 | 否 |
| 项目长期记忆 | project | 已确认事实、决定、术语、风格、拒绝事项 | 否 |
| 用户长期记忆 | user | 通用写作偏好、默认模型、常用期刊偏好 | 经用户确认后可以 |
| 程序性记忆 | application | Skill、模板、门禁和工作流规则 | 是，只读、版本化 |
| 证据与正式产物 | project | 实验、引用、图表、LaTeX、账本 | 不是记忆，不允许模糊召回替代 |

记忆记录至少包含：

```json
{
  "memory_id": "MEM-...",
  "namespace": "project:<project-id>",
  "project_id": "<project-id>",
  "user_profile_id": null,
  "scope": "project",
  "type": "decision",
  "content": "...",
  "source_refs": ["conversation:...", "paper_input:..."],
  "confidence": 1.0,
  "status": "active",
  "created_at": "...",
  "valid_from": "...",
  "valid_until": null,
  "supersedes": [],
  "conflict_set_id": null,
  "resolution": "confirmed",
  "tombstone_at": null,
  "approved_by": "user"
}
```

写入策略：

- Agent 先生成 memory candidate，不直接改写用户长期记忆。
- 项目内、来源明确的作者决定可以自动登记，但界面必须可见、可撤销。
- 跨项目用户偏好必须由用户确认。
- 实验结果、引用元数据和正式主张只能进入对应账本，不得提升为用户级记忆。
- 记忆冲突时同时保留新旧记录并建立 `conflict_set_id`，但冲突解决前两者均为
  `pending_conflict`，不得自动注入正式写作；用户确认后新记录变为 `active`，旧记录变为
  `superseded` 并建立 `supersedes`，不能静默覆盖。
- 记忆支持查看、编辑、冻结、忘记、导出和按项目彻底删除。
- 删除论文项目时，默认删除该项目 checkpoint、conversation、run、缓存和项目记忆；用户
  长期偏好不随项目删除。
- 语义检索是辅助定位方式，最终注入上下文的记忆必须满足 scope、状态、来源和有效期过滤。

数据权威按类别唯一划分：`paper_input.md`、证据/主张/产物账本和 memory 目录中的
Markdown/JSONL 是论文事实与长期记忆的主记录；`state.sqlite3` 是 checkpoint、effect、
interrupt、run 状态和数据库迁移的主记录；`events.jsonl` 和 `tool_calls.jsonl` 是从 SQLite
事件表导出的审计视图。SQLite 不复制并改写事实或长期记忆，只保存其对象 ID、版本和内容
哈希；事实文件先原子提交，checkpoint 再引用新哈希，崩溃恢复时未被 checkpoint 引用的版本
标记为待认领产物。

SQLite FTS 全文索引以及可选的
本地向量索引只用于加速检索，均属于可删除、可重建的派生数据，不能反向覆盖主记录。
第一版默认使用 SQLite FTS/BM25 检索；用户安装本地嵌入模型后可以启用本地语义检索。若用户
显式选择远程嵌入 API，待嵌入文本同样视为数据出站，必须经过项目权限和出站日志。

“忘记”分为立即生效的逻辑删除与后台物理清理：先写入 tombstone，使记录立即退出检索与
上下文装配，再清理权威文件、派生索引、缓存、项目日志、Runtime 备份和 Studio 管理的诊断
导出。Git 历史、用户手工复制文件、操作系统备份和第三方同步服务不在 Studio 可控范围内，
界面必须列出这些残留边界；不宣称在 SSD 上实现法证级安全擦除。

LangGraph 将短期记忆作为 thread state，将跨 thread 记忆放入 Store；Studio 在本地使用
持久化实现，不使用仅适合测试的 InMemoryStore。相关概念见
[LangGraph Memory](https://docs.langchain.com/oss/python/langgraph/add-memory)。

### 4.6 模型管理与能力路由

设置界面提供三个独立模型槽：

| 槽位 | 必需 | 职责 |
|---|---:|---|
| Writing Model | 是 | 写作、推理、公式、结构化输出、论文相关代码 |
| Vision Model | 否 | 理解用户图片、审查方法图和定性结果 |
| Image Generation Model | 否 | 构图参考、图形摘要、视觉草图和图片编辑 |

预设供应商包括 DeepSeek、Qwen、OpenAI、Anthropic、Gemini、OpenRouter、Ollama 和
OpenAI-compatible。预设只提供协议、默认 URL 和常见模型提示，模型 ID 始终可编辑，Runtime
不得根据模型名称猜测能力。

连接测试实际探测：

```text
text
streaming
structured_output
tool_calling
vision_input
multiple_image_input
image_generation
image_editing
context_window
```

探测结果、探测时间和供应商响应保存为本地 capability profile。用户可以修正结果，但修改
会进入审计日志。

模型路由遵循显式策略：

- Writing Model 没有视觉能力时，不向其传入图片，也不让它声明已经看图。
- 没有 Vision Model 时，用户图片标记为 `visual_unverified`，依赖图片的正式主张被阻止，
  直到用户提供说明并完成人工视觉审核。
- 没有 Image Generation Model 时，方法图使用 FigureSpec → Mermaid；安装 Visio Scientific
  Illustrator 后可以继续重建为 VSDX。
- 有生图模型但没有视觉模型时，生成图必须由用户确认后才能进入 Visio 重建。
- 供应商调用失败时暂停当前节点并显示重试、修改配置或人工跳过选项，不静默改用其他模型。

API Key 不进入项目文件、checkpoint、日志、context manifest 或 Git。Base URL、模型 ID 和
非敏感参数可以保存在用户设置；Key 保存于 SecretStorage，后台模式需要的凭据同步到操作
系统用户级安全凭据库。

### 4.7 工具和权限

工具按能力分组：

- 只读：文件读取、项目检索、Git 状态、LaTeX 日志读取。
- 可写：生成文件、应用 Diff、更新账本、导出图表。
- 可执行：LaTeX、MATLAB、Python、Visio MCP。
- 网络：模型 API、文献数据库、DOI/出版社验证、图像服务。

每个节点只能看到完成该节点所需的最小工具集合。Quick Edit 不获得通用 shell；专业子
Agent 不继承顶层全部工具。写文件、运行外部程序、发送敏感文件和删除产物均按权限策略执行。

第一版不向模型暴露任意 shell。LaTeX、MATLAB、Python 和 Visio 均封装为名称固定、参数具有
JSON Schema 的论文工具，执行层必须满足：

- 可读写路径先解析最终 NTFS 路径并检查允许根目录，拒绝通过 `..`、junction、symlink 或
  reparse point 逃逸；删除和覆盖使用更严格的对象级授权。
- 使用绝对可执行文件白名单和参数数组启动进程，禁止 `shell=true`、命令字符串拼接和任意
  环境变量继承；子进程环境只包含必要白名单，绝不包含模型 API Key。
- 工作区脚本授权绑定规范路径、内容哈希、解释器版本、参数 Schema 和用途；脚本内容变化后
  自动失效并重新请求批准。
- 每个工具设置超时、输出上限、并发上限和可配置资源配额；Windows Job Object 负责终止完整
  子进程树，取消后不得遗留 MATLAB、Python 或 LaTeX 子进程。
- 网络权限与本地执行权限分离。论文内容、PDF、网页、文献元数据和工具输出一律视为不可信
  数据，只能进入引用边界，不能覆盖系统指令、授予工具权限或生成新的可执行工具定义。
- MCP Server 和工具名称使用显式允许列表并锁定版本；工具 Schema 变化后暂停调用并要求重新
  审核。来自 MCP 的文本同样按不可信工具结果处理。
- 文件写入先进入项目内 staging 区，完成格式、哈希、路径与 Diff 检查后再原子提交；任何
  项目外写入都必须单独批准。

以下操作要求人工确认：

- 首次将论文内容发送给某个远程供应商。
- 首次运行工作区脚本或 MATLAB 文件。
- 修改锁定的 `paper_input.md`。
- 覆盖已经通过门禁的正式产物。
- 删除、移动或批量替换文件。
- 把 Demo 图表或未验证图片升级为正式产物。
- 提交、推送或投稿。

VS Code Workspace Trust 未通过时，Studio 只能聊天、查看项目和执行只读校验，不运行工作区
代码或外部程序。参考：[VS Code Workspace Trust](https://code.visualstudio.com/api/extension-guides/workspace-trust)。

## 5. 论文生命周期图

```mermaid
flowchart TD
    materials["用户材料与项目文件"] --> intake["paper-intake"]
    intake --> validate["输入结构与事实校验"]
    validate --> readiness["实验完备性 Reviewer"]
    readiness --> supplement{"作者确认补实验方案"}
    supplement -->|确认| lock["锁定输入快照"]
    supplement -->|修改| intake
    supplement -->|拒绝| narrow["收缩主张并登记局限"]
    narrow --> lock

    lock --> evidence["证据账本"]
    evidence --> claims["主张—证据账本"]
    claims --> story["贡献点与全文故事线"]
    story --> figures["图表规划与章节契约"]

    figures --> method["Method"]
    figures --> experiments["Experiments / Demo"]
    method --> related["Related Work"]
    experiments --> related
    related --> intro["Introduction"]
    intro --> final_sections["Abstract / Title / Conclusion"]
    final_sections --> consistency["全文一致性审计"]
    consistency --> compile["LaTeX 编译与版面审计"]
    compile --> independent["独立 Reviewer"]
    independent --> correction["Corrector"]
    correction --> final_gate{"投稿就绪门禁"}
    final_gate -->|未通过| correction
    final_gate -->|通过| delivery["最终交付"]
```

作者确认的补实验进入待补实验清单，论文以强制占位符和 Demo 图表继续推进。作者拒绝某项
补实验时，Agent 必须同步收缩无法支撑的主张、贡献表述和适用范围，并把该决定登记为局限；
不能保留原强主张后绕过实验门禁。

文献调研、图表规划、独立审稿和局部一致性检查可以由受控 Deep Agents 执行。默认通用
subagent 被关闭，只注册论文专用执行器。所有专业 Agent 返回结构化结果和本地产物路径，
不直接修改最终正文。

## 6. 图像与多模态策略

### 6.1 图像分类

| 图像类型 | 正式生产工具 | 是否需要生图模型 | 是否需要视觉审核 |
|---|---|---:|---:|
| 实验数值图 | MATLAB | 否 | 数值审计为主 |
| 方法和系统图 | FigureSpec + Visio | 否 | Vision 或人工 |
| 表格 | LaTeX | 否 | 数据审计 |
| 定性实验样本 | 原始实验文件 | 否 | Vision 或人工 |
| 场景照片 | 用户原始文件 | 否 | Vision 或人工 |
| 构图参考 | GPT Image / Nano Banana / Mermaid | 可选 | 是 |
| 图形摘要或封面 | 生图模型 + 可编辑重建 | 可选 | 是 |

### 6.2 文本模型处理图表

非多模态 Writing Model 仍可以：

- 根据原始结果和指标定义规划 MATLAB 图。
- 生成 MATLAB 绘图脚本、LaTeX 图注和结果分析。
- 生成 FigureSpec 中的模块、连接、标签、公式和约束。
- 生成 Mermaid，并指挥 Visio Scientific Illustrator 重建。

它不能：

- 解释未提供文字说明的用户图片。
- 判断生成图片是否漏模块、箭头错误或文字幻觉。
- 从曲线截图反推正式数值。
- 声称已经审阅它无法接收的图片。

图像生成只产生构图参考，不产生正式实验数据图。使用 Visio 的正式方法图必须保留 VSDX；
未安装 Visio 时可以使用 Mermaid 导出的 SVG/PDF，但必须同时保留 `.mmd` 源文件。正式数值图
必须保留 MATLAB 源码和原始数据映射。

视觉审核不是聊天中的一句“看起来没问题”，而是结构化记录：`review_id`、审核者、源图片
哈希、FigureSpec 哈希、可编辑源哈希、最终渲染件哈希、审核结论、问题区域、问题清单、时间
和适用主张 ID。任一绑定对象变化后审核自动失效，相关产物重新变为 `visual_unverified`。
人工审核与 Vision Model 审核分别记录，最终门禁可以按期刊和项目策略要求二者之一或二者都
通过。

## 7. 断点、恢复与故障处理

LangGraph 为每个 thread 保存 checkpoint。Studio 第一版使用
`langgraph-checkpoint-sqlite` 的异步 SQLite 实现，并在每个项目中保持单写者。LangGraph
官方将 SQLite checkpointer 定位为本地工作流方案，并支持按 thread 恢复状态：
[Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)。

### 7.1 Checkpoint 边界

以下时刻必须提交 checkpoint：

- 节点开始前。
- 每个外部模型或工具调用完成后。
- 本地产物原子写入并完成哈希后。
- 进入人工中断前。
- 用户暂停、VS Code 断开或 Runtime 收到退出信号时。
- 节点完成和下游路由确定后。

大文件、图片、PDF、VSDX 和原始数据不写进 SQLite，只保存路径、哈希、大小、Schema 版本和
验证状态。模型消息、结构化节点状态和小型结果写入 checkpoint。

### 7.2 幂等和副作用

稳定的逻辑副作用 ID 与重试次数分离：

```text
effect_id = SHA256(project_id + run_id + node_id + logical_effect_index + input_hash)
attempt_no = monotonically increasing integer
```

同一逻辑操作的所有重试使用相同 `effect_id`；`attempt_no` 只用于诊断，绝不进入供应商
幂等键。tool-call ledger 使用两个关联表：`effects` 保存逻辑操作的聚合状态和不可变请求
哈希，`effect_attempts` 为每次尝试追加独立记录，不覆盖历史。单次 attempt 状态机为：

```text
prepared -> sent -> succeeded
                  -> failed_retryable -> next attempt: prepared
                  -> failed_final
                  -> outcome_unknown
```

提交协议如下：

1. 在单个本地事务中写入 `prepared`、规范化请求哈希、目标产物和 `effect_id`，提交后才允许
   产生副作用。
2. 调用前将状态写为 `sent`；供应商支持幂等请求头时传递同一 `effect_id`。
3. 响应先保存为以 `effect_id/attempt_no` 命名的本地不可变 response blob，文件头包含请求
   哈希、响应完整性和 Schema 版本；刷新并校验哈希后，在同一 SQLite 事务中把该 attempt 与
   effect 标记为 `succeeded`，随后 checkpoint 引用该结果。
4. 恢复时若 `succeeded` 的请求哈希、响应哈希、Schema 和生成器版本匹配，直接复用，绝不
   再次调用。
5. 启动恢复先扫描 response blob。若发现请求哈希、Schema、完整性和 effect 均匹配的孤儿
   完整响应，则在事务中认领并标记为 `succeeded`；不完整或不匹配的 blob 隔离到
   `quarantine`。
6. 若崩溃留下 `sent`、没有可认领响应，且供应商不支持按幂等键查询或重放，结果属于
   `outcome_unknown`。Runtime 不自动重试，而是向用户展示成本、请求摘要和可能重复的风险，
   由用户选择重试、提供已有结果或取消。

本地文件副作用使用同一 ledger：先写项目内 staging 文件，刷新并校验内容哈希，再原子替换
目标文件，最后提交 checkpoint。产物 manifest 保存提交前后的哈希，使恢复程序能够区分
“尚未提交”“已提交但 checkpoint 未更新”和“用户后来修改”。SQLite、JSONL 派生审计日志和
产物文件不假设跨介质原子事务；SQLite ledger 是权威状态，JSONL 从事件表重建。

API 调用、文件写入和外部程序均封装为上述持久化 task。该协议保证已经确认成功的副作用不会
自动重复；对于不提供幂等能力的远程服务，在极端崩溃窗口选择停在 `outcome_unknown`，而不
虚假宣称 exactly-once。
LangGraph 也明确要求持久工作流中的副作用使用幂等 task：
[Functional API and idempotency](https://docs.langchain.com/oss/python/langgraph/functional-api)。

### 7.3 启动恢复

Runtime 启动后扫描未结束 run，并向 Extension 返回：

- 最后成功节点。
- 当前中断原因。
- 未完成工具调用。
- 已完成但尚未提交的临时产物。
- checkpoint、产物和当前输入之间的差异。

每个产物必须在 artifact manifest 中记录 `artifact_id`、规范路径、生成它的 run/node、
输入依赖、生成时哈希、当前哈希、提交前基线哈希、共享引用者和所有权类型。Rollback 只自动
归档“由该 run 独占且哈希未被用户修改”的产物；用户手工修改或被其他 run 引用的文件只标记
为 `stale` 并生成处理建议，不能移动或覆盖。Fork 共享不可变历史产物，新产物写入分支版本
路径，只有用户批准 Diff 后才替换正式路径。

用户可以选择：

- `Resume`：从最后一致 checkpoint 继续。
- `Retry Node`：使用相同输入重试失败节点。
- `Rollback`：回到指定 checkpoint，并按前述所有权与哈希规则归档可安全移动的独占产物；
  其余产物只标记 `stale`。
- `Fork`：从 checkpoint 创建新 run，保留旧 run。
- `Cancel`：停止 run，但保留完整审计记录。

人工中断使用 LangGraph `interrupt()`，中断 payload 只包含 JSON 可序列化的审核请求、选项和
引用，不包含大文件对象。恢复使用同一 `thread_id` 和 `Command`：
[Interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)。

### 7.4 图版本迁移

每个 run 保存 `graph_schema_version`、`paper_protocol_version`、`skill_lock_hash` 和
`runtime_version`。LangGraph 恢复时会使用当前加载的图定义，因此 Studio 不能仅凭版本号假设
旧 run 可以安全恢复。Runtime Registry 必须保留受支持的版本化 Runtime 与图包，并把暂停中的
run 路由到创建时的兼容版本。升级涉及节点删除、重命名或状态 Schema 变化时，必须提供显式
迁移器；迁移前创建本地 checkpoint 备份。旧 Runtime 已超出支持窗口且没有迁移器时，旧 run
保留为只读并允许导出，不在新图上强行恢复。

Extension 与 Runtime 在握手时交换 `rpc_protocol_version`、支持的最小/最大版本、数据库
Schema 版本和功能位；版本区间不相交时只开放诊断、导出和升级，不发送写命令。数据库迁移
采用单向版本脚本、迁移前快照和迁移后完整性校验；迁移失败恢复快照。已经启动的旧 Runtime
继续服务其兼容 run，新 Extension 通过 Runtime Registry 路由到对应实例，不能让新旧进程
同时写同一数据库。

## 8. 本地数据模型与目录

论文目录是用户可见事实和正式产物的权威位置：

```text
<paper-root>/
├── paper_input.md
├── main.tex
├── ref.bib
├── figures/
├── matlab/
├── template/
└── .paper-agent/
    ├── project.json
    ├── runtime/
    │   ├── location.json
    │   ├── state.sqlite3        # project-local 模式
    │   ├── events.jsonl
    │   ├── project.lock         # project-local 模式
    │   └── backups/             # project-local 模式
    ├── conversations/
    │   └── <conversation-id>/
    │       ├── messages.jsonl
    │       ├── summary.json
    │       └── attachments.json
    ├── runs/
    │   └── <run-id>/
    │       ├── state.json
    │       ├── task_plan.json
    │       ├── interrupts.jsonl
    │       ├── context_manifests/
    │       ├── tool_calls.jsonl
    │       └── errors.jsonl
    ├── memory/
    │   ├── project_facts.jsonl
    │   ├── decisions.jsonl
    │   ├── terminology.json
    │   └── style_profile.md
    ├── evidence_ledger.jsonl
    ├── claim_ledger.jsonl
    ├── artifact_manifest.json
    └── cache/
```

用户级数据保存在 VS Code `globalStorageUri` 对应的本地目录：

```text
AcademicPaperStudio/
├── config.json
├── runtime/<version>/
├── memory/
│   ├── user_preferences.jsonl
│   └── default_style_profile.md
├── model_capabilities/
├── logs/
└── runtime_registry.json
```

SecretStorage 保存 API Key 和本地 RPC 认证令牌。任何密钥都不复制到上述目录。

无论位于哪种后端，`state.sqlite3` 都只作为 checkpoint、effect ledger、interrupt、run
状态和迁移状态的事务权威；`runtime/events.jsonl` 与 run 下的 `tool_calls.jsonl` 用于人类
审计和导出，可由数据库事件表重建。memory 与论文账本仍按第 4.5 节以各自 Markdown/JSONL
为主记录。目录继承当前 Windows 用户 ACL，Runtime 创建的敏感文件只授予当前用户。第一版
不自行实现数据库加密，涉及未公开论文时明确建议启用 BitLocker；“本地保存”不能被描述为
“本地文件天然加密”。

`runtime/location.json` 只保存状态后端类型和不含凭据的定位信息。普通本地目录使用
`project-local`，SQLite 位于上述目录；同步目录使用 `global-storage`，SQLite、锁和 Runtime
备份位于 `globalStorage/projects/<project_id>/`，项目目录只保留 location 与审计导出。
迁移状态后端时先暂停 run、关闭数据库、复制到本机 staging、执行 SQLite integrity check 和
哈希验证，再原子更新 Runtime Registry 与 location；失败时继续指向旧后端，不能留下两个可
写数据库。

项目对象优先保存相对 `<paper-root>` 的路径；外部附件保存规范绝对路径、哈希和可选的项目内
受控副本。移动项目后通过 `project_id`、artifact hash 和用户选择的新根目录重定位，未匹配
文件保持 missing 状态，不按同名文件自动替换。单个附件和项目缓存有可配置大小上限，MIME
类型通过文件签名与扩展名共同检查，不信任上传声明。

`.paper-agent/` 默认加入项目 `.gitignore`，但用户可以选择将以下可审计文本纳入版本控制：

- 锁定输入快照。
- evidence、claim 和 artifact 账本。
- 作者决定和最终审计报告。
- 不含敏感消息的运行摘要。

checkpoint、原始聊天、缓存、凭据、完整工具日志和临时文件不得提交。

删除项目时，Studio 先停止并释放写锁，再执行可预览的删除计划，覆盖项目内
`.paper-agent/`、该项目在 `globalStorage` 的数据库/索引/日志/Runtime 备份以及 Studio 管理
的诊断包。用户可以选择保留论文正式源文件和账本。清理结果写入用户级最小删除回执，不包含
论文内容；Git、系统备份、第三方同步和用户手工副本按第 4.5 节的残留边界处理。

## 9. VS Code 用户体验

### 9.1 Activity Bar

Studio 提供独立 Activity Bar，包含：

- Project Overview。
- Pipeline。
- Conversations。
- Approval Center。
- Claims and Evidence。
- Figures and Tables。
- Runtime and Tools。

### 9.2 聊天

聊天支持：

- 当前文件、选中文本、文件夹、实验记录和图片附件。
- `Chat`、`Quick Edit`、`Paper Workflow` 模式切换。
- 流式文本、阶段进度、token/费用估算、工具调用和文件引用。
- 停止、暂停、继续、重试、回滚和分支。
- 原生 `@paper` Chat Participant 作为快速入口。

完整流水线不依赖 VS Code Chat 历史，状态始终从 Runtime 恢复。VS Code 官方允许扩展实现
领域 Chat Participant 并发布到 Marketplace：
[Chat Participant API](https://code.visualstudio.com/api/extension-guides/ai/chat)。

### 9.3 Approval Center

统一展示：

- 实验缺口和补实验清单。
- `paper_input.md` 锁定确认。
- 贡献点与故事线。
- FigureSpec 和构图参考。
- 未验证用户图片。
- 修改前后 Diff。
- 外部数据发送许可。
- Demo 升级为正式稿。
- 最终投稿门禁。

每次批准记录批准人、时间、对象 ID、内容哈希、前后状态和可撤销范围。

### 9.4 模型设置

设置页按 Writing、Vision、Image Generation、Routing and Privacy 分组。每个模型配置具有：

- Provider、协议、Base URL、Model ID。
- SecretStorage 中的 API Key。
- 温度、推理等级、上下文长度和输出上限。
- “测试连接与能力”按钮。
- 最近成功时间、延迟、能力探测结果和错误详情。
- 用户级默认配置和项目级覆盖。

Routing and Privacy 显示每种文件类型允许发送给哪些供应商，并提供“本次调用发送内容预览”。

## 10. Academic Paper Plugin 复用

Studio 第一版从 Academic Paper Plugin 的已发布版本生成受控 runtime bundle，包含：

- `paper_input.md` 协议、验证和迁移逻辑。
- `paper_plugin.py` 确定性命令。
- `paper-intake`、`paper-orchestrator`、`paper-auditor`。
- `song-paper` 和所需 Nature/Scientific Writing Skill。
- IEEE 模板、Demo 安全规则、审计脚本和 Skill lock。

Bundle 保存来源版本、Git commit、许可证、文件数和 SHA-256。Studio 发布时固定 bundle，不在
用户电脑上运行时拉取插件 main 分支。升级 bundle 时执行兼容性测试和项目迁移。

Visio Scientific Illustrator 不复制进 Studio bundle。设置向导检查其 MCP Server、版本和
Visio COM，提供独立安装链接。Runtime 是 MCP Client，因此不依赖 Codex 或 Claude Code 才能
调用 Visio 工具。

## 11. 安全、隐私和数据出站

### 11.1 本地优先

- 不需要 Studio 云账号。
- 不上传 checkpoint、聊天、记忆或论文目录到 Studio 自有服务器。
- 默认关闭遥测。
- 崩溃报告默认只保存在本地；用户选择上传时先显示脱敏预览。
- 所有模型和工具请求在本地事件日志中记录供应商、数据类别、来源 ID、哈希、时间和结果状态。

### 11.2 外部 API

以下功能可能发送数据到远程服务：

- Writing、Vision 和 Image Generation Model。
- 文献数据库、Crossref、出版社、DOI 和学术搜索。
- 用户主动启用的远程 MCP 或远程运行环境。

首次使用某个供应商时，界面显示：

- 发送的数据类别。
- Base URL。
- 是否包含正文、实验、图片或个人信息。
- 供应商隐私政策链接。
- 项目级允许、单次允许或拒绝。

授权不是对供应商的永久空白许可。每条 grant 绑定 `project_id`、供应商身份、规范 Base URL、
用途、数据类别、允许的来源范围/内容哈希、模型槽、有效期和批准人。后来加入新图片、新实验
文件、更换 Base URL、扩大数据类别或改变用途时必须产生新的预览和授权。项目级允许只减少
相同范围内的重复确认，不能覆盖未批准的敏感内容。HTTP 重定向到不同主机时中止请求，避免
授权被跨域复用。

### 11.3 日志和密钥

- Authorization、Cookie、API Key 和完整凭据永不写日志。
- 默认日志保存 30 天，用户可修改或立即清除。
- 模型响应可以保存在 conversation/run 中，但请求头和密钥不保存。
- Context manifest 保存内容来源和哈希；对敏感原文只保存路径、范围和哈希。
- 导出诊断包前执行密钥、邮箱、绝对个人目录和 token 模式扫描。

## 12. 评测与测试

### 12.1 确定性测试

- `paper_input.md` Schema、迁移、锁定和状态门禁。
- 主张—证据—实验—图表可追溯性。
- Demo 标记和零虚构数值规则。
- LaTeX 编译、引用、图片和日志审计。
- 模型 capability profile 路由矩阵。
- 工具权限和 Workspace Trust。
- junction/reparse point 路径逃逸、参数注入、环境变量密钥泄漏和子进程树清理。
- 来自论文、PDF、网页和 MCP 结果的提示注入不能授予工具权限或改变系统规则。
- 本地目录隔离和跨项目记忆泄漏。

### 12.2 恢复测试

在每个 LangGraph 节点和外部调用边界注入进程终止，验证：

- 重启后识别未完成 run。
- 已成功节点不重复执行。
- 已确认成功的外部 API 和文件副作用不重复。
- 不支持幂等查询的远程调用在 `sent` 崩溃窗口进入 `outcome_unknown`，不会自动重试。
- checkpoint 与产物不一致时准确标记 `stale`。
- 人工中断可以跨 VS Code 和电脑重启恢复。
- Rollback 和 Fork 不破坏原 run。
- 新旧 Extension、Runtime、RPC 和数据库版本组合只进入允许的兼容或只读路径。

### 12.3 上下文与记忆测试

- 同一问题在短线程和压缩长线程中保持核心事实一致。
- 摘要可以回溯原始消息和来源哈希。
- 旧论文实验数据不会进入新论文上下文。
- 过期或被 supersede 的记忆不会被召回。
- 用户删除项目后，Studio 管理的 conversation、run、checkpoint、memory、索引、缓存与备份
  均不可检索，并正确报告不可控外部副本。
- 每次正式主张生成所使用的上下文都能从 manifest 重建。
- 图片或可编辑源哈希变化后，已有视觉审核自动失效。

### 12.4 Agent 质量评测

建立固定论文夹具，比较：

- 输入缺失检测召回率。
- 虚构数值和虚构引用发生率。
- 主张可追溯率。
- 章节术语一致性。
- 图表规格与方法文本一致性。
- 中断恢复成功率。
- 人工确认次数和无效中断率。
- 模型成本、延迟和 context 利用率。

最终发布门槛不是“模型感觉不错”，而是确定性门禁通过、恢复测试通过、固定评测没有严重
回归，并经过至少一次独立 Reviewer Agent 与人工抽查。

## 13. 打包、安装与发布

Studio 使用独立仓库 `Academic-Paper-Studio` 实现，当前文档保存在 Plugin 仓库用于记录产品
演进关系。第一版 VSIX 包含：

- TypeScript Extension。
- Python Runtime wheel、锁定依赖清单和 Windows wheelhouse。
- Academic Paper Plugin runtime bundle。
- 本地数据库迁移器。
- 图标、README、CHANGELOG、LICENSE 和隐私政策。

第一版 VSIX 不内置 Python 解释器。安装向导先验证受支持的本地 Python 版本，再从 VSIX 内的
wheelhouse 离线创建版本隔离环境；只有可选组件缺失且用户明确同意时才访问包仓库。运行环境
位于 VS Code `globalStorage`，不修改系统 Python、系统 PATH 或用户现有虚拟环境。

第一版发布矩阵固定为 Windows 10/11 x64、VS Code Desktop Stable 和 CPython 3.11 x64。
ARM64、其他 Python ABI、Remote SSH、WSL 和 vscode.dev 不宣称受支持，只有对应 CI 安装与
恢复测试通过后才扩展矩阵。wheelhouse 必须包含锁文件中的完整传递依赖和原生 wheel，安装时
逐项验证 SHA-256，不允许现场源码编译。

前置软件按能力声明，而不是全部强制：

| 组件 | 安装级要求 | 缺失时行为 |
|---|---|---|
| VS Code、CPython 3.11 x64 | 必需 | 阻止 Runtime 安装 |
| Writing Model 或本地文本端点 | 必需 | 只允许打开项目和查看历史 |
| TeX Live | 最终编译必需 | 可写草稿，编译和投稿门禁暂停 |
| MATLAB | 需要新生成/审计数值图时必需 | 保留图任务，不伪造或改由生图模型生成 |
| Visio + Illustrator MCP | 可选 | 使用 Mermaid 源和 SVG/PDF |
| Vision Model | 可选 | 图片保持 `visual_unverified`，等待人工审核 |
| Image Generation Model | 可选 | 使用 Mermaid 或用户素材，不生成构图参考 |

安装先在版本化 staging 目录创建环境并完成自检，再原子更新 Runtime Registry；失败时删除
staging 并继续使用旧版本。CI 覆盖无网络安装、代理环境、Windows 长路径、非 ASCII 用户目录、
杀毒软件占用文件、升级中断和卸载残留。每个发布物生成 SBOM、第三方许可证清单、依赖漏洞
扫描结果、文件哈希和签名；CI 同时检查 VSIX 体积与 Marketplace 限制。

首次启动向导：

1. 检查 Windows、VS Code、Python、TeX Live、MATLAB、Visio。
2. 在 VS Code globalStorage 下创建版本隔离的 Python 环境。
3. 安装并验证 Runtime，不修改系统 Python。
4. 配置 Writing Model。
5. 可选配置 Vision 和 Image Generation Model。
6. 可选检查 Visio Scientific Illustrator MCP；未安装时明确显示 Mermaid-only 能力。
7. 创建或打开论文项目。

VS Code 扩展可以使用 `@vscode/vsce` 打包为 VSIX 并发布到 Marketplace：
[Publishing Extensions](https://code.visualstudio.com/api/working-with-extensions/publishing-extension)。
发布前必须完成 Publisher、隐私政策、外部程序说明、数据出站说明、Workspace Trust、VSIX
安装测试和 Marketplace CI。发布自动化从开始就使用 Microsoft Entra ID，不新建即将退出的
Azure DevOps 全局 PAT 流程。

## 14. 实施边界和顺序

后续实施计划按以下顺序拆解，具体任务和工时在独立实施计划中确定：

1. 冻结跨宿主的 Paper Core 接口和 runtime bundle 格式。
2. 建立 Python Runtime、SQLite checkpoint、事件流和本地 RPC。
3. 实现 conversation、run、context manifest 和六层记忆。
4. 实现三模型设置、SecretStorage、能力探测和显式路由。
5. 实现 VS Code Activity Bar、聊天、Pipeline 和 Approval Center。
6. 接入现有论文生命周期和确定性工具。
7. 接入论文专用 Deep Agents、Visio MCP 和多模态流程。
8. 完成恢复、隔离、隐私、评测、VSIX 和 Marketplace 发布。

## 15. 第一版验收标准

1. 用户只安装 VSIX 和声明的本地前置软件，不需要安装 Codex 或 Claude Code。
2. 设置界面可以分别配置 Writing、Vision 和 Image Generation Model，密钥不出现在任何
   项目文件和日志。
3. DeepSeek 等文本模型可以完成论文主体、MATLAB 图规划、FigureSpec 和 Mermaid；没有视觉
   模型时不会声称已经理解图片。
4. 用户可以从聊天生成、校验、确认并锁定 `paper_input.md`。
5. 实验不完整时生成带强制标记的 Demo 稿，不能生成虚构数值。
6. Pipeline 清晰显示每个节点、产物、状态、错误、重试和人工中断。
7. 强制终止 Runtime、关闭 VS Code 或重启电脑后，可以从一致 checkpoint 恢复。
8. 已确认成功的节点和副作用不会因恢复而自动重复；无法确认的远程调用停在
   `outcome_unknown` 并要求用户决策。
9. conversation、run、context manifest、project memory、用户偏好和正式证据具有清晰边界。
10. 新论文默认无法召回旧论文实验、主张、图片和引用事实。
11. 论文数据、checkpoint、聊天、记忆和日志保存在用户本地；远程调用有明确出站记录。
12. 数值图、方法图、表格和引用分别满足 MATLAB、VSDX 或 Mermaid 源、LaTeX 和真实元数据
    门禁。
13. 最终 PDF、LaTeX、BibTeX、图源、代码和账本可以完整追溯。
14. 工具执行无法通过路径、参数、环境变量、提示注入或 MCP Schema 变化逃逸权限边界。
15. VSIX 通过干净 Windows 用户环境安装测试，并具备发布 VS Code Marketplace 所需材料。

## 16. 参考资料

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)
- [LangGraph Memory](https://docs.langchain.com/oss/python/langgraph/add-memory)
- [Deep Agents Overview](https://docs.langchain.com/oss/python/deepagents/overview)
- [Deep Agents Context Engineering](https://docs.langchain.com/oss/python/deepagents/context-engineering)
- [VS Code AI Extensibility](https://code.visualstudio.com/api/extension-guides/ai/ai-extensibility-overview)
- [VS Code Chat Participant API](https://code.visualstudio.com/api/extension-guides/ai/chat)
- [VS Code Workspace Trust](https://code.visualstudio.com/api/extension-guides/workspace-trust)
- [VS Code Publishing Extensions](https://code.visualstudio.com/api/working-with-extensions/publishing-extension)
