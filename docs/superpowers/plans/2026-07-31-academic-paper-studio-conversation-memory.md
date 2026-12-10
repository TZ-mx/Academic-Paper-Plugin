# Academic Paper Studio M2 对话、路由、上下文与记忆实施计划

> 执行要求：按 TDD 顺序实施；所有论文、对话、记忆、checkpoint、出站记录和审计数据保存在
> 用户本地。Runtime 不得直接访问供应商 API，不得在模型调用失败时静默换模型，不得把聊天
> 摘要或记忆当成论文事实来源。

**目标：** 在 M1 三进程安全模型层之上，实现可在 VS Code 中使用的本地论文聊天、Auto 意图
路由、conversation/run/thread 显式隔离、上下文清单、六层记忆中的 M2 子集、SQLite FTS 本地
检索、LangGraph checkpoint 与基础恢复，并为 M3 `paper_input.md` 生命周期保留稳定接口。

**架构：** Extension 提供聊天 Webview、三模型选择器和打开文档上下文；Python Runtime 作为
对话、路由、上下文、记忆和 checkpoint 权威；Security Host 仍是唯一模型出站进程。原始聊天
和长期记忆以项目目录中的 JSONL/Markdown 为可审计主记录，SQLite 保存事务状态、对象索引、
run/checkpoint/effect/interrupt 和可重建 FTS。LangGraph 只编排状态和中断，不保存 API Key、
大文件或不可序列化对象。

**路线自测置信度：92/100。** 主要风险是 VS Code 打开且未保存文档的版本化编辑事务、
LangGraph SQLite saver 与项目状态库的并发边界，以及真实供应商结构化输出差异。M2 以明确
协议、独立连接、固定错误状态和可恢复 effect ledger 控制风险；不以自动重试或换模型兜底。

**依赖基线：** Python 3.11、LangGraph `>=1.2,<1.3`、
`langgraph-checkpoint-sqlite>=3,<4`、现有 FastAPI/Pydantic/SQLite；checkpoint 使用严格
msgpack 类型白名单。依据官方 Persistence 文档，持久 checkpointer 以 `thread_id` 组织状态，
并支持人工中断、历史状态和故障恢复；SQLite saver 只用于本地单项目轻量工作负载，不作为
团队云服务数据库。

## 2026-08-03 实施状态

Studio 的核心代码已经落在独立仓库 `Academic-Paper-Studio` 的 `codex/security-providers`
分支，最近两个提交为 `c484d96`（Run 恢复与探测字段安全）和 `08a85d7`（M2 文档）。本计划
仍然保留原始设计清单，但以下状态是当前实现的准确边界：

| 任务 | 状态 | 当前实现 | 尚未完成 |
|---|---|---|---|
| Task 1 协议 | 核心完成 | 对话、路由、上下文、记忆、Run 协议和 Extension 契约已落地 | 全量跨宿主 Schema 生成器仍需补齐 |
| Task 2 项目身份 | 核心完成 | Schema 3、`.paper-agent/project.json`、真实项目 ID、单写者租约 | 更完整的移动/复制冲突 UI |
| Task 3 对话 | 核心完成 | JSONL 主记录、SQLite 索引、消息哈希、对话分支和 Runtime API | 游标分页与损坏日志修复 UI |
| Task 4 记忆 | 核心完成 | project/user JSONL、候选/批准/冲突/tombstone、SQLite FTS5/BM25 | 独立记忆管理面板 |
| Task 5 上下文 | 部分完成 | Context Manifest、快照哈希、预算和排除原因 | 标题/行区间切片与更细粒度摘要失效机制 |
| Task 6 模型 effect | 核心完成 | Model Router、三种文本协议适配、prepared/sent/succeeded/outcome_unknown | 独立 response blob 归档和全故障注入矩阵 |
| Task 7 Auto 路由 | 核心完成 | 本地确定性规则、澄清结果和路由原因 | 用户批准后的可选出站分类器 |
| Task 8 LangGraph | 核心完成 | SQLite checkpointer、interrupt 基础、Run resume/retry/fork/cancel/recovery API | 完整节点级恢复 UI 与 Command resume 面板 |
| Task 9 Quick Edit | 核心完成 | 关闭文件原子 CAS、打开文档版本桥、effect 冲突 API | 聊天自动生成补丁、Diff/Approval Center |
| Task 10 VS Code | 部分完成 | Activity Bar、四种模式、三模型选择器、严格 CSP | 流式输出、Stop、Resume/Fork、Undo 控件 |
| Task 11 纵向验证 | 核心完成 | Foundation/Security/Conversation recovery 三类进程级脚本和文档 | 各崩溃窗口故障注入与完整 FTS 重建验证 |

当前 M2 的产品可用范围是：本地项目对话、真实 Chat 调用、记忆与上下文基础设施、可审计
模型 effect，以及 Runtime 重启后的消息/checkpoint 恢复。Quick Edit 和 Paper Workflow
在聊天提交中仍返回 `dispatch_required`，不会把“识别出意图”误报为“已经修改文件”或“已经
执行论文流水线”。论文领域的 `paper_input.md`、实验完备性审查、Demo 稿、主张—证据账本、
文献和 LaTeX 属于 M3/M4。

---

## Task 1：冻结 M2 协议和安全不变量

**文件：**

- Create: `Academic-Paper-Studio/protocol/conversation.schema.json`
- Create: `Academic-Paper-Studio/protocol/intent-routing.schema.json`
- Create: `Academic-Paper-Studio/protocol/context-manifest.schema.json`
- Create: `Academic-Paper-Studio/protocol/memory.schema.json`
- Create: `Academic-Paper-Studio/protocol/run-state.schema.json`
- Create: `Academic-Paper-Studio/runtime/tests/test_m2_contracts.py`
- Create: `Academic-Paper-Studio/extension/tests/m2-contracts.test.ts`

- [ ] 固定 `project_id/conversation_id/thread_id/run_id` 的职责和不可混用规则。
- [ ] 路由输出固定为 `intent/mode/target_files/confidence/reason/requested_effects/decision_source`。
- [ ] 模式固定为 `auto/chat/quick_edit/paper_workflow/clarification_required`；澄清是显式结果，
  不是静默降级。
- [ ] Context manifest 记录片段来源、不可变快照、哈希、token 估算、权威级别、选用原因、
  出站状态、模型和 prompt/schema 版本。
- [ ] Memory 固定 scope、status、source、confidence、冲突、supersedes、有效期和 tombstone 字段。
- [ ] Run 状态和合法转换固定；completed/cancelled 不可修改，只能 Fork。
- [ ] 所有 Schema 禁止额外字段、明文凭据、任意绝对出站 URL 和未登记工具参数。

## Task 2：Schema 3、项目身份和单写者边界

**文件：**

- Modify: `Academic-Paper-Studio/runtime/src/academic_paper_runtime/database.py`
- Create: `Academic-Paper-Studio/runtime/src/academic_paper_runtime/projects/models.py`
- Create: `Academic-Paper-Studio/runtime/src/academic_paper_runtime/projects/service.py`
- Create: `Academic-Paper-Studio/runtime/tests/test_projects.py`
- Modify: `Academic-Paper-Studio/runtime/src/academic_paper_runtime/app.py`

- [ ] 迁移到 Schema 3，增加 projects、project_locks、conversations、messages、runs、run_events、
  interrupts、effects、effect_attempts、context_manifests、memories、memory_sources 和 FTS 表。
- [ ] `.paper-agent/project.json` 原子创建随机 UUID、origin ID、marker nonce 和状态存储模式。
- [ ] 项目根路径解析、Windows 大小写归一化并限制为本地文件系统；UNC/网络盘明确拒绝。
- [ ] 实现带租约和心跳的单写者锁；第二个写 Runtime 返回冲突，不共享写权限。
- [ ] 同一 project ID 出现在不同路径时进入 `project_identity_conflict`，不自动判断移动或复制。
- [ ] SQLite 只保存事实/记忆主记录的对象 ID、版本和哈希，不复制成另一份可变事实。

## Task 3：对话主记录、分支和本地事件流

**文件：**

- Create: `Academic-Paper-Studio/runtime/src/academic_paper_runtime/conversations/models.py`
- Create: `Academic-Paper-Studio/runtime/src/academic_paper_runtime/conversations/service.py`
- Create: `Academic-Paper-Studio/runtime/tests/test_conversations.py`
- Modify: `Academic-Paper-Studio/runtime/src/academic_paper_runtime/app.py`

- [ ] 原始消息追加写入 `.paper-agent/conversations/<conversation_id>/messages.jsonl`，刷新并哈希后
  再提交 SQLite 索引。
- [ ] 用户消息、助手消息、工具/进度事件和中断事件使用判别联合；内容与 metadata 有尺寸上限。
- [ ] 编辑或重发历史消息创建新的 conversation 和 thread，原消息、run_ref 与产物不变。
- [ ] conversation 可引用不可变 run_ref；一个 workflow run 拥有独立 thread。
- [ ] 提供创建、列表、读取、追加、Fork API；分页游标稳定且不暴露任意文件路径。
- [ ] Runtime 重启后从权威 JSONL 校验/修复 SQLite 索引；损坏行停止写入并报告精确位置。

## Task 4：记忆主记录、冲突和 SQLite FTS 检索

**文件：**

- Create: `Academic-Paper-Studio/runtime/src/academic_paper_runtime/memory/models.py`
- Create: `Academic-Paper-Studio/runtime/src/academic_paper_runtime/memory/service.py`
- Create: `Academic-Paper-Studio/runtime/tests/test_memory.py`
- Modify: `Academic-Paper-Studio/runtime/src/academic_paper_runtime/app.py`

- [ ] 实现 thread、run、project、user 四个可变范围；程序性记忆只读，证据和正式产物不进入
  memory API。
- [ ] Agent 只创建 candidate；项目内来源明确的作者决定可登记为可撤销 active，跨项目 user
  偏好必须用户确认。
- [ ] 冲突记录同时进入 `pending_conflict`，用户解析后新记录 active、旧记录 superseded，
  不能 last-write-wins。
- [ ] “忘记”先写 tombstone 并立即退出检索，再清理主记录派生索引；不得宣称法证级擦除。
- [ ] 默认 SQLite FTS5/BM25，并强制 namespace、project、status、有效期过滤；FTS 可重建且
  不能覆盖主记录。
- [ ] 新论文默认不能召回其他项目实验、主张、图片、引用和项目记忆。

## Task 5：Context Builder、不可变快照与预算

**文件：**

- Create: `Academic-Paper-Studio/runtime/src/academic_paper_runtime/context/models.py`
- Create: `Academic-Paper-Studio/runtime/src/academic_paper_runtime/context/builder.py`
- Create: `Academic-Paper-Studio/runtime/tests/test_context_builder.py`

- [ ] 按安全规则、锁定输入、原始证据、显式文件、近期消息、记忆、Skill、检索片段排序。
- [ ] 长文件按标题、对象 ID、行区间和内容哈希切片；不按固定字符盲切。
- [ ] token 预算预留输出与安全余量；超预算时生成“排除原因”，不静默截断关键证据。
- [ ] 历史摘要只替代模型上下文，不删除消息原文；来源哈希变化后标记 stale。
- [ ] 每次调用先写 `context_manifest.json` 和本地不可变片段快照，再允许产生出站 effect。
- [ ] API Key、secret_id、capability、控制令牌和 Security Host 管道材料禁止进入 manifest。

## Task 6：请求级模型路由和出站 effect ledger

**文件：**

- Create: `Academic-Paper-Studio/runtime/src/academic_paper_runtime/models/router.py`
- Create: `Academic-Paper-Studio/runtime/src/academic_paper_runtime/models/chat.py`
- Create: `Academic-Paper-Studio/runtime/src/academic_paper_runtime/effects/service.py`
- Create: `Academic-Paper-Studio/runtime/tests/test_model_router.py`
- Create: `Academic-Paper-Studio/runtime/tests/test_effects.py`

- [ ] conversation 绑定 Text/Vision/Image 选择；run 创建时锁定 profile ID、capability hash 和参数。
- [ ] Auto 只在用户已配置、已探测、能力匹配且 `auto_eligible` 的同槽 Profile 中选择。
- [ ] 每次模型请求先持久化稳定 effect ID、规范请求哈希、context manifest 和 `prepared` 状态。
- [ ] `sent` 后崩溃且无法证明结果时进入 `outcome_unknown`，必须人工决定，不能自动重试。
- [ ] 远程响应先写不可变 blob 并校验哈希，再把 attempt/effect 标记 succeeded 并提交消息。
- [ ] 供应商失败只提供“同配置重试、修改配置、取消”；不切换模型、账号、URL 或通道。

## Task 7：Auto 意图路由和结构化澄清

**文件：**

- Create: `Academic-Paper-Studio/runtime/src/academic_paper_runtime/routing/models.py`
- Create: `Academic-Paper-Studio/runtime/src/academic_paper_runtime/routing/service.py`
- Create: `Academic-Paper-Studio/runtime/tests/test_intent_routing.py`
- Modify: `Academic-Paper-Studio/runtime/src/academic_paper_runtime/app.py`

- [ ] 手动模式最高优先；明确编辑动词且目标唯一为 quick_edit；只读解释为 chat；明确论文生成、
  run_ref 或唯一恢复目标为 paper_workflow。
- [ ] 多目标、无目标、多个可恢复 run、受保护文件或请求权限扩大时输出结构化澄清/审批。
- [ ] 只有本地规则不能唯一判定、用户已批准最小出站且 Text Profile 探测通过 structured_output
  时才调用分类模型。
- [ ] 分类调用只包含当前消息和无正文界面状态，不包含附件、选区全文、文件正文或历史片段。
- [ ] 规则与分类冲突、Schema 无效或置信度不足时 clarification_required，不猜测。
- [ ] 路由结果记录来源、理由、目标和 requested_effects；路由不能自行执行工具或获得权限。

## Task 8：LangGraph 对话图、checkpoint、中断与恢复

**文件：**

- Modify: `Academic-Paper-Studio/runtime/pyproject.toml`
- Create: `Academic-Paper-Studio/runtime/src/academic_paper_runtime/workflows/checkpoint.py`
- Create: `Academic-Paper-Studio/runtime/src/academic_paper_runtime/workflows/conversation_graph.py`
- Create: `Academic-Paper-Studio/runtime/src/academic_paper_runtime/runs/service.py`
- Create: `Academic-Paper-Studio/runtime/tests/test_workflow_recovery.py`

- [ ] 使用持久 `SqliteSaver` 和严格 serializer，thread ID 必填；不使用 InMemorySaver 运行真实任务。
- [ ] 实现 route → context → approval/clarification → model call → persist response 的基础对话图。
- [ ] 节点开始、外部调用后、产物哈希后、中断前和节点完成时均形成可定位 checkpoint。
- [ ] 中断 payload 只含 JSON 可序列化引用和选项；用同一 thread ID 与 `Command(resume=...)` 恢复。
- [ ] 实现 Resume、Retry Node、Fork、Cancel；completed/cancelled 只能 Fork。
- [ ] 启动扫描未结束 run、未认领 response blob 和 outcome_unknown effect，并返回恢复摘要。
- [ ] 保存 graph/runtime/protocol 版本；无迁移器的旧状态只读，不强行在新图恢复。

## Task 9：Quick Edit 持久化事务和 VS Code 版本桥

**文件：**

- Create: `Academic-Paper-Studio/runtime/src/academic_paper_runtime/editing/service.py`
- Create: `Academic-Paper-Studio/runtime/tests/test_editing.py`
- Create: `Academic-Paper-Studio/extension/src/editing/versionedEditBridge.ts`
- Create: `Academic-Paper-Studio/extension/tests/versioned-edit-bridge.test.ts`

- [ ] 关闭文件写入记录规范路径、基线哈希、补丁哈希和目标哈希，staging 刷新校验后 CAS 替换。
- [ ] 打开文档记录 URI、document version、dirty 状态和 buffer/disk 基线，通过 VS Code
  WorkspaceEdit 只应用到匹配版本。
- [ ] buffer applied 不等于成功；保存事件和最终磁盘哈希验证后才将 effect 标记 succeeded。
- [ ] 版本冲突、用户修改或 dirty buffer 不覆盖；进入 conflict/abandoned 并显示 Diff。
- [ ] 锁定 `paper_input.md`、正式产物、批量修改、删除和项目外写入进入 Approval Center。

## Task 10：VS Code 聊天面板与三模型选择器

**文件：**

- Create: `Academic-Paper-Studio/extension/src/chat/chatPanel.ts`
- Create: `Academic-Paper-Studio/extension/src/chat/chatClient.ts`
- Create: `Academic-Paper-Studio/extension/src/chat/chatView.ts`
- Create: `Academic-Paper-Studio/extension/tests/chat-panel.test.ts`
- Modify: `Academic-Paper-Studio/extension/src/extension.ts`
- Modify: `Academic-Paper-Studio/extension/src/studio.ts`
- Modify: `Academic-Paper-Studio/extension/package.json`

- [ ] Activity Bar/命令打开聊天；默认模式 Auto，可手选 Chat、Quick Edit、Paper Workflow。
- [ ] 输入区常驻 Text/Chat、Vision、Image 选择器；只列出已配置并通过相应探测的 Profile。
- [ ] 显示 `Auto → 模式`、理由、目标、模型 Profile、context/outbound 摘要和 run_ref。
- [ ] 支持流式事件协议、停止生成、结构化澄清、审批、Resume/Fork/Cancel 和 Diff/Undo 入口。
- [ ] Webview 使用严格 CSP，无远程脚本，不直连供应商，不保存 API Key，不接收 capability。
- [ ] 无 Vision 时图片标记 visual_unverified；无 Image 时明确显示 Mermaid/用户素材路线。

## Task 11：M2 纵向验证、隐私审计和文档

**文件：**

- Create: `Academic-Paper-Studio/scripts/verify-conversation-recovery.mjs`
- Create: `Academic-Paper-Studio/scripts/verify-conversation-recovery.ps1`
- Modify: `Academic-Paper-Studio/README.md`
- Modify: `Academic-Paper-Studio/doc/修改记录.md`
- Modify: `Academic-Paper-Studio/doc/项目概述.md`
- Modify: `Academic-Paper-Studio/doc/架构设计.md`
- Modify: `Academic-Paper-Studio/doc/代码架构及接口.md`
- Modify: `Academic-Paper-Studio/doc/bug查找.md`

- [ ] 验证 Extension → Runtime → Security Host → 假供应商 → 本地消息/manifest/checkpoint 完整链路。
- [ ] 在 `sent`、response blob、消息主记录和 checkpoint 各崩溃窗口注入故障，验证认领或
  outcome_unknown，且不重复远程副作用。
- [ ] 验证 conversation Fork、run Fork、interrupt/resume、Runtime 重启和 SQLite FTS 重建。
- [ ] canary 扫描项目文件、JSONL、SQLite、checkpoint、manifest、日志、argv、环境和 Webview
  状态，确保无 API Key、capability 和安装令牌。
- [ ] 运行 TypeScript、Python、.NET、项目 Python linter、三条真实集成验证与 `git diff --check`。
- [ ] 文档明确本地保存与远程出站的边界，以及 M2 尚不具备完整论文生命周期。

## M2 完成定义

1. VS Code 能创建和恢复本地 conversation，Auto 能可解释地选择 Chat、Quick Edit 或 Paper
   Workflow；不确定时结构化澄清。
2. 每次模型调用都有可重建的 context manifest、不可变输入快照、出站记录、effect 与响应哈希。
3. 原始消息不因摘要消失；项目记忆不跨论文，冲突不静默覆盖，删除后立即退出检索。
4. LangGraph 使用持久 checkpoint；中断与重启后可 Resume/Fork，未知远程结果不自动重试。
5. Quick Edit 不覆盖 dirty buffer、旧 document version、锁定输入、正式产物或项目外文件。
6. API Key、secret、capability 和本地认证材料不进入论文目录、SQLite 业务表、checkpoint、
   context manifest、聊天、日志和 Webview 状态。
7. 完整测试和真实恢复验证通过，文档与实现一致后再进入 M3 `paper_input.md` 与论文状态机。

## 官方实现依据

- LangGraph Persistence: https://docs.langchain.com/oss/python/langgraph/persistence
- LangGraph Interrupts: https://docs.langchain.com/oss/python/langgraph/interrupts
- LangGraph SQLite Saver: https://reference.langchain.com/python/langgraph.checkpoint.sqlite/
