# Academic Paper Plugin 端到端逻辑与风险审计

> 审计日期：2026-08-12
>
> 审计基线：`academic-paper-plugin 0.2.3`，运行代码对应提交 `4523851`；当前源码分支 `codex/academic-paper-studio-plan`，提交 `d922da7`
>
> 审计范围：插件清单、Skills、确定性控制器、Schemas、模板、安装与发布链、自动化测试，以及当前 Academic Paper Studio 设计文档
>
> 审计方式：静态契约审查、状态机追踪、官方测试运行、临时目录反例复现；除本报告外未修改插件实现

> 修复状态（2026-08-12）：本报告作为 0.2.3 风险基线保留。其 P0/P1 修复已在 0.3.0
> 实施，包括适用范围与最小实验门禁、严格表格/Schema 校验、外部证据哈希、增量 relock、
> Demo/Submission 隔离与转正归档、最终审计 attestation、账本深校验、阶段内容门禁、
> citation/terminology/section-contract/Discussion/compliance/assembly 阶段和项目级进程锁。
> 回归套件扩展为 63 项，并通过 package verifier 与 release build；Studio 的 namespace、
> SQLite 投影和可选绘图 policy 冲突仍属于后续 Studio 集成工作，不在 0.3.0 CLI 核心范围内。

## 1. 结论摘要

当前版本具有正确的总体方向：先标准化输入、锁定事实、建立证据与主张账本，再进行写作、编译、独立审计和交付；Demo 模式也明确禁止虚构数值。问题在于，这些约束有相当一部分只存在于 Skill 文本中，没有进入确定性控制器。当前的 `pass` 不能证明论文已经满足有实验理工科论文的投稿条件。

**总体结论：当前版本不应作为可信的 submission-ready 门禁发布。** 它可以继续用于受人工监督的原型流程，但在下列 P0 问题修复前，不应声称能够自动阻止空论文、无实验论文、Demo 稿、证据漂移稿或空交付物进入最终交付。

合并去重后，本次审计得到：

- 10 个 P0 发布阻断问题；
- 18 个 P1 高风险流程或契约问题；
- 8 个 P2 打包、兼容性与可维护性问题；
- 9 个需要在 Academic Paper Studio 落地前统一的设计冲突。

最严重的五个事实是：

1. 零方法、零实验、零主张、零字节 PDF 的项目可以得到 submission audit `pass` 并推进到 `delivery=passed`。
2. Demo 审计既不能阻止正文中的伪造数值，又能被正式 `final_review` 当成 pass；同时控制器自己生成的 Demo manifest 会反过来永久阻断投稿审计。
3. 原始实验结果、配置或生成脚本在相同路径下被替换后，运行状态仍保持 `passed`。
4. 实验完备性审查和作者确认可以被空 backlog 绕过；按当前文档顺序认真写入确认记录，反而可能造成哈希失配而无法锁定。
5. 多数阶段只检查规范路径上的文件是否存在并计算哈希，不验证内容是否为空、结构是否正确、证据关系是否闭环。

## 2. 基线与验证结果

### 2.1 代码基线

本机安装缓存、远端 `v0.2.3` 标签和源码仓库中的插件运行代码一致。当前分支相对 `v0.2.3` 只增加了 Studio 设计与计划文档，尚未修复本报告列出的控制器问题。因此，以下结论同时适用于已安装的 0.2.3 和当前分支中的插件代码。

### 2.2 自动化测试

官方测试命令：

```text
python -m unittest discover -s tests -v
```

结果为 **58 项全部通过**，耗时约 66.6 秒。测试通过说明已有正常夹具、基础锁定、部分状态失效、安装器和少量审计路径没有回归，但现有测试未覆盖关键对抗性场景，因此不能作为硬门禁正确性的证据。

### 2.3 已复现的关键反例

复现均在系统临时目录进行，没有污染源码仓库。

| 反例 | 实际结果 | 预期结果 |
|---|---|---|
| 所有业务表为空，`recommendations=[]`，所有阶段产物为空文件，`main.pdf` 为 0 字节 | `audit=pass`，`delivery=passed` | 输入或最迟 submission gate 阻断 |
| 修改已登记的 `results/main.json` 内容，但不改变路径字符串 | `input_changed=false`，`evidence_ledger=passed` | 从 evidence 及全部依赖阶段开始 stale |
| draft profile 运行 Demo audit，然后直接调用 final-review gate | Demo audit `pass`，final-review gate 接受 | profile 不匹配必须拒绝 |
| 运行 `demo-init` 后检查投稿 Demo 标记 | `.paper-plugin/demo_manifest.json` 被识别为投稿残留 | 历史 Demo 决策应可保留并完成转正 |
| 解析内置 `paper_input.template.md` | 实验表解析为 0 行 | 应解析出 `EXP-MAIN-001` 占位实验 |
| 本机执行 doctor | MATLAB 可执行文件存在且输出帮助，但被标为 unavailable | 能力探测应成功或给出可解释的阶段性警告 |

空项目反例的最终输出摘要为：

```json
{
  "audit": "pass",
  "delivery": "passed",
  "experiments": 0,
  "claims": 0,
  "pdf_bytes": 0
}
```

原始证据内容漂移反例的输出摘要为：

```json
{
  "raw_changed": true,
  "input_changed": false,
  "evidence_stage": "passed"
}
```

## 3. P0：发布阻断问题

### P0-01：没有有实验理工科的适用范围门禁，空项目可完成交付

证据位置：

- `plugins/academic-paper-plugin/scripts/paper_plugin.py:379-407`：找不到业务表和合法空表都返回 `[]`；
- `plugins/academic-paper-plugin/scripts/paper_plugin.py:776-795`：submission 只遍历已有实验和主张，零对象时自然通过；
- `plugins/academic-paper-plugin/scripts/paper_plugin.py:1411-1425`：阶段产物只要求是文件；
- `plugins/academic-paper-plugin/scripts/paper_plugin.py:1716-1745`：最终审计对多个核心账本只检查存在；
- `plugins/academic-paper-plugin/scripts/paper_plugin.py:1801-1813`：空 `artifacts` 数组不报错；
- `plugins/academic-paper-plugin/schemas/paper-input.schema.json:74-133`：核心数组没有 `minItems`。

影响：纯文科论文、纯观点稿、没有实验的综述、空论文和失败初始化项目都可能进入同一流水线，并最终获得错误的投稿就绪结论。

修复要求：

- 在 intake 前新增确定性的 `ScopeEligibility` 节点；
- 首版只接受 `empirical`、`computational`、`simulation`、`systems`、`hardware` 或 `hybrid-validation`；
- 至少要求一个 active 方法、一个 active 指标、一个 active main experiment 和一个可证伪 claim；
- submission 至少要求一个 verified main experiment、一个 verified claim，以及完整的 claim—experiment—metric—raw evidence 闭环；
- 对纯文科、纯叙述综述和没有可复核验证的项目返回 `unsupported_scope`，不要强行创建伪 `EXP-*`。

### P0-02：Schemas 未接入运行时，多数阶段没有语义门禁

证据位置：

- `plugins/academic-paper-plugin/scripts/paper_plugin.py:1-12,981-1018`：没有加载 JSON Schema，只使用不完整的手写校验；
- `plugins/academic-paper-plugin/scripts/paper_plugin.py:1471-1489`：阶段专用 gate 只有 LaTeX 和 final review；
- `plugins/academic-paper-plugin/scripts/paper_plugin.py:1542-1554`：其他阶段只要规范文件存在即可 passed；
- `plugins/academic-paper-plugin/schemas/*.schema.json`：大量 required 字段没有 `type`，数组没有最小数量，交叉引用没有语义约束。

影响：空 JSONL、空章节、任意 Markdown、`delivery_manifest.json={}`、错误类型和未闭环关系都可成为正式产物。Schema 目前只是装饰文件，producer 和 consumer 可以各自漂移。

修复要求：

1. 建立唯一的 Markdown → canonical JSON 适配器；
2. 先运行 Draft 2020-12 Schema，再运行跨对象业务规则；
3. 每个阶段拥有独立 output schema、确定性 validator 和 reviewer gate；
4. run-state 记录 validator version、skill-lock hash、输入 hash、输出 hash、review result 和 finding IDs；
5. delivery 必须枚举每个交付文件、类型、来源和内容哈希，并实时重算。

### P0-03：原始实验证据内容不在锁和状态指纹中

证据位置：

- `plugins/academic-paper-plugin/scripts/paper_plugin.py:1257-1291`：component hash 只哈希 Markdown 表格内容和路径字符串；
- `plugins/academic-paper-plugin/scripts/paper_plugin.py:1448-1468`：status 只复核阶段产物自身；
- `plugins/academic-paper-plugin/scripts/paper_plugin.py:1716-1745`：最终审计不解析 evidence、claim、citation ledger；
- `plugins/academic-paper-plugin/scripts/paper_plugin.py:2109-2125`：只对部分 MATLAB 路径做浅层检查。

影响：结果 CSV/JSON、配置、checkpoint、计算脚本或 MATLAB 文件可在审计后被同路径替换，论文状态仍保持通过；最终论文数值与真正 raw evidence 可能脱钩。

修复要求：

- 锁定时生成 `external_input_manifest.json`，记录规范路径、SHA-256、size、对象类型和来源；
- 对远程资源保存稳定版本标识和已下载内容 hash，不能只保存 URL；
- status、advance、audit 都重算证据 hash；
- 任一原始证据变化时，沿依赖 DAG 从 evidence ledger 开始传递失效；
- audit 逐行解析 ledger，验证 `EVD → EXP → MET → CLM → manuscript/artifact` 双向闭环。

### P0-04：实验完备性和作者确认既可绕过，又存在哈希死锁

证据位置：

- `plugins/academic-paper-plugin/skills/experiment-readiness-review/references/review-contract.md:11-17`：先更新输入并按该版本写 backlog；
- `plugins/academic-paper-plugin/skills/paper-intake/SKILL.md:135-164`：readiness 后再要求作者总确认；
- `plugins/academic-paper-plugin/skills/paper-intake/references/paper-input-protocol.md:117-118`：确认必须写入表格；
- `plugins/academic-paper-plugin/scripts/paper_plugin.py:859-866`：backlog hash 必须等于当前输入 hash；
- `plugins/academic-paper-plugin/scripts/paper_plugin.py:995-1016`：空 recommendations 可以通过；
- `plugins/academic-paper-plugin/scripts/paper_plugin.py:1204-1219`：`--confirm` 只是一个布尔参数；
- `plugins/academic-paper-plugin/scripts/paper_plugin.py:94-114`：run-state 中没有 readiness 和逐项决策阶段。

影响：

- 手改 `readiness_level=draft_ready` 并创建当前 hash 的空 backlog，即可跳过专业审查；
- Markdown 第 13/14 节与外部 backlog 可以互相矛盾，validator 只信外部 JSON；
- 如果按文档要求在 readiness 之后写入确认表，输入 hash 改变，旧 backlog 立即失配；
- 系统无法证明是谁、在何时、针对哪个 snapshot 接受或拒绝了哪项实验。

修复要求：增加原子 `readiness-commit` 事务，将逐项决定、主张收缩、总确认、gap matrix、backlog、final decision report、confirmation ledger、lock 和 run-state 一次提交；决定必须绑定 `decided_by`、`decided_at`、`object_id`、`content_hash`、理由、影响和 supersedes。

### P0-05：Demo 生命周期的安全承诺与实现相反

证据位置：

- `plugins/academic-paper-plugin/scripts/paper_plugin.py:1942-2013`：只检测 JSON 数值类型，字符串数值不识别，`{}` 也能通过；
- `plugins/academic-paper-plugin/scripts/paper_plugin.py:2076-2089`：Demo audit 不扫描正文、表格、图注或 MATLAB 文件；
- `plugins/academic-paper-plugin/scripts/paper_plugin.py:1644-1670`：Demo 与 submission 共用 `final_audit_report.md`；
- `plugins/academic-paper-plugin/scripts/paper_plugin.py:1482-1489`：final review 只搜索报告中的 pass 文本；
- `plugins/academic-paper-plugin/scripts/paper_plugin.py:1504-1555`：advance 不核对 state profile；
- `plugins/academic-paper-plugin/scripts/paper_plugin.py:2016-2038,2041-2067`：控制器生成的 Demo manifest 自带 watermark，投稿扫描又把该 manifest 判为残留 Demo 标记；
- `plugins/academic-paper-plugin/assets/demo-watermark.tex`：水印资产没有接入初始化和编译链。

影响：Demo 中可以写貌似真实的数字并获得 pass；draft profile 的 Demo pass 可以被正式 final review 接受；真实结果到达后又没有合法的 `demo-finalize` 路径，保留审计历史会永远阻断 submission。

修复要求：

- Demo 和 submission 使用不同报告路径和不同 stage outputs；
- 审计报告输出机器可读 attestation，包含 profile、state revision、受审文件 hash、时间和审计器版本；
- Demo audit 强制校验 Schema、当前 input hash、水印、每个未完成 EXP 的双向占位覆盖；
- 扫描所有 Demo 可交付文本，任何定量陈述必须映射 verified evidence，否则只能使用精确 `TBD: EXP-*`；
- 新增 `results-import` 和 `demo-finalize`，将每个 Demo item 标记 resolved 并保留真实证据 hash、替换时间和作者确认；
- submission 允许保留已关闭的历史 Demo ledger，但禁止未 resolved item 和正文 Demo 标记。

### P0-06：最终审计合同不可满足，报告没有 freshness 证明

证据位置：

- `plugins/academic-paper-plugin/skills/paper-auditor/SKILL.md:19-29`：要求 citation ledger、terminology ledger、section contracts、independent review；
- `plugins/academic-paper-plugin/skills/paper-orchestrator/references/stage-contracts.md:27-47`：没有阶段负责生成前三个账本；
- `plugins/academic-paper-plugin/skills/paper-orchestrator/SKILL.md:174-181`：先运行 auditor，再取得 independent reviewer，形成循环；
- `plugins/academic-paper-plugin/scripts/paper_plugin.py:1482-1489`：只检查报告内固定文本，不证明报告审的是当前文件。

影响：完整流程要么永远缺件，要么依赖临时手工创建的空文件；旧 pass 报告可以为之后被修改的 `main.tex`、`ref.bib` 或 PDF 背书。

修复要求：增加 ledger/contract 生成阶段；拆分 `preflight_audit`、`independent_review`、`author_action_plan`、`post_correction_audit`；所有报告不可变、带 revision 和 stable finding ID；final review 实时核对 attestation 与当前输入、源码、PDF、BibTeX 和图表 hash。

### P0-07：真实结果替换会清空所有进度，增量恢复合同不成立

证据位置：

- `plugins/academic-paper-plugin/skills/paper-orchestrator/references/stage-contracts.md:23-25`：承诺结果变化只失效相关阶段；
- `plugins/academic-paper-plugin/scripts/paper_plugin.py:1380-1408`：status 可以计算部分 changed components；
- `plugins/academic-paper-plugin/scripts/paper_plugin.py:1305-1355,2258-2269`：再次 lock 会无条件重新创建 run-state，将所有下游设为 pending。

影响：实验运行期间并行写 Method 的核心卖点无法兑现；每次真实结果更新都会丢失本应保留的 Method、审查结论、skill version 和历史状态。

修复要求：实现 preserving relock。以旧 state revision 为基础比较新旧输入、外部文件和 stage outputs，仅失效依赖闭包，继承未受影响节点的输出 hash 和审计记录；重复 lock 必须幂等，snapshot 必须版本化。

### P0-08：`artifact_manifest` 同时充当冻结计划和可变交付清单

证据位置：

- `plugins/academic-paper-plugin/skills/paper-orchestrator/references/stage-contracts.md:81-105`；
- `plugins/academic-paper-plugin/scripts/paper_plugin.py:120-123,1428-1468`；
- `plugins/academic-paper-plugin/skills/paper-orchestrator/SKILL.md:154-172,188-198`。

影响：figure plan 通过时 manifest 被哈希冻结，但实际生成 VSDX、MATLAB 图、exports 和 LaTeX 映射又必须修改它；合法补全会使 figure plan 及全部下游 stale。Demo 规划阶段还可能因尚未存在 `.vsdx` 或 `.m` 而无法满足正式 manifest。

修复要求：拆成不可变的 `artifact_plan.json` 和版本化的 `artifact_manifest.json`。分别使用 `planned`、`built`、`reviewed`、`final` 状态，并让 export/hash 更新追加 revision，而不是覆盖规划产物。

### P0-09：两个核心写作 Skills 的强制资源没有打包

证据位置：

- `plugins/academic-paper-plugin/skills/nature-writing/manifest.yaml:7-16`；
- `plugins/academic-paper-plugin/skills/nature-polishing/manifest.yaml:7-16`；
- 插件中不存在 `skills/_shared/core/reader-workflow.md`、`paper-type-taxonomy.md`、`ethics.md`、`terminology-ledger.md`。

影响：两项核心写作能力按自己的 routing protocol 启动时必须读取不存在的文件，可能直接中断；若执行者忽略缺失，则伦理、术语和共享工作流边界被静默绕过。

修复要求：完整打包 `_shared`，或将外部技能裁剪为自包含的 plugin-safe fork；发布 CI 必须解析 manifest 中每个 always-load 和 on-demand 路径，并在真实安装缓存上验证。

### P0-10：状态更新无锁，锁定过程不是跨文件事务

证据位置：

- `plugins/academic-paper-plugin/scripts/paper_plugin.py:1163-1166,1294-1302`：所有进程共用固定 `.tmp` 路径；
- `plugins/academic-paper-plugin/scripts/paper_plugin.py:1222-1249`：paper input、locked hash、snapshot 分多次写入；
- `plugins/academic-paper-plugin/scripts/paper_plugin.py:1380-1455,1504-1555`：status、invalidate、advance 都是无锁 read-modify-write。

影响：两个代理或两个宿主并行推进时会丢更新、覆盖状态、复活已 stale 节点或留下半锁项目。进程在中间崩溃时，可能出现 input 显示 locked 但 snapshot/run-state 不存在。

修复要求：项目级跨进程写锁、state revision + compare-and-swap、唯一临时文件、journal/恢复事务和命令幂等；Studio 的 SQLite 单写者设计不能直接包裹旧 JSON 状态后就认为问题解决。

## 4. P1：高风险流程与契约问题

### P1-01：内置初始化模板的实验表无法被解析

`plugins/academic-paper-plugin/assets/paper_input.template.md:63-65` 的实验表头有 21 列，分隔行只有 20 列。`_parse_tables` 因列数不一致而忽略整个表，初始化后 `EXP-MAIN-001` 实际不存在。当前测试只确认 planning profile 没有 readiness-level 错误，没有断言模板可完整解析。

修复：补齐分隔列；新增 round-trip 测试，断言模板中的所有固定表、表头和占位对象均被解析，且错误表头与空表必须返回不同错误。

### P1-02：表头、必填单元格和引用类型不受约束

`paper_plugin.py:379-407,492-607` 只读取第一张匹配表，并把所有 ID 放进一个全局集合。把实验的指标填成 `CLM-*`、把支持主张填成 `MTH-*`，只要 ID 存在就不会被判 dangling；缺列、影子表、空单元格和错误 cardinality 也可能通过。

修复：为每张表建立严格 header contract、status-dependent required fields 和 typed reference rules；例如实验指标只能指向 `MET-*`，贡献必须至少关联一个 active `CLM-*`，verified claim 必须至少关联一个 verified `EXP-*` 或 verified citation。

### P1-03：路径验证允许目录、假远程地址和隐蔽项目外路径冒充证据

`paper_plugin.py:623-721` 将任何 `http://`、`https://`、`doi:` 字符串视为可访问证据；verified experiment 可把 `.` 目录填进配置、原始结果和脚本字段。`../outside/result.csv` 解析到项目外后也不产生 external warning，因为告警只检查原字符串是否为绝对路径。

修复：按字段要求 readable regular file、允许格式和非空内容；远程证据必须实际验证并 pin 内容 hash；对 resolve 后路径统一执行 root containment；项目外证据必须显式授权并创建本地 snapshot。

### P1-04：Unknown 和 metadata 没有阶段语义

`paper_plugin.py:433-479,724-744` 不验证 `project_id` 格式、`paper_type`、正数篇幅、`paper_root` 与实际根一致性；unknown 只有全局 yes/no。允许 Demo 的 venue、template、统计计划等未知项可能一路残留到 submission。

修复：Unknown 改为 `blocking_profiles`、`allowed_until_stage`、`resolution_required_by` 和显式 waiver；submission 必须解决所有影响 venue、template、method、experiment、claim、compliance 和 delivery 的未知项。

### P1-05：保留历史对象与 submission 的全 verified 规则冲突

`paper-intake/SKILL.md:99` 要求 retired ID 保留历史，但实验和主张状态没有 `retired`、`superseded`、`withdrawn` 或 `excluded`；`paper_plugin.py:776-795` 又要求所有登记实验和主张均 verified。失败 pilot、撤回主张和废弃方案只能被删除或错误标为 verified。

修复：增加 `active_scope` 和历史状态，记录原因、作者、时间、替代对象；submission 只验证 active objects，同时审计历史对象没有进入正式稿。

### P1-06：引文验证过晚且默认检索范围不适合工程与计算机论文

claim ledger 在 story 前要求 formal claim 有证据，但 citation verification 到 Related Work 才发生，形成依赖环。`nature-citation` 又在一般论文引文任务中默认限制 Nature/CNS 家族，容易漏掉 IEEE、ACM 和领域核心会议；当前流程也没有稳定的 BibTeX + citation ledger producer，甚至要求把部分验证状态 mentally 记录。

修复：在 story 前新增 `literature_evidence` 和 `citation_verification`；Related Work 只组织已验证文献。引文策略支持 general/domain/venue 范围，直接输出 `ref.bib` 和 citation ledger，至少记录 `CID`、`CLM`、support grade、URL、verified_at 和 metadata hash。

### P1-07：缺少 manuscript assembly，存在多套正文真源

当前流程从独立 `sections/*.tex` 跳到 `manuscript_pre_review.tex`、`manuscript_corrected.tex`，最终又要求根目录 `main.tex`；模板入口则是 `template/main.tex`。没有阶段说明谁负责组装、同步和回写。审稿后修改 Method 时，旧 section source 可能仍然保留，下一次组装会复活旧内容。

修复：增加明确的 `manuscript_assembly` stage；所有科学修正回写唯一版本化 section source；根 `main.tex` 或 template entry 只能有一个 canonical source，其他合成文件均为派生 build artifact。

### P1-08：Demo 没有独立 DAG 和阶段合同

Experiments 合同允许 `TBD: EXP-*`，但 Abstract、Title 和 Conclusion 合同要求 completed body 和 final results；orchestrator 又要求 Demo 继续完整结构。这会迫使执行者把带占位符的产物标成正式 stage passed，或使 Demo 流程卡住。

修复：定义 profile-specific DAG。结果相关的正式 stages 在 Demo 中保持 pending，或者输出独立 `*_demo` 产物；Demo passed 状态不能继承为 submission passed。

### P1-09：固定生命周期缺少 Discussion 和投稿合规节点

当前 stage order 没有独立 Discussion、Limitations、Data/Code Availability、Ethics、COI、Author Contributions 和 Supplement。不同理工科 venue 的强制章节无法用固定十个正文节点表达。

修复：由 venue-aware `section_contracts.json` 动态生成正文与合规节点；明确 Results-only 与 Results+Discussion 模式，不再把 limitations 临时塞进 Experiments。

### P1-10：orchestrator 与 song-paper 都自称总控，方法图规则冲突

`paper-orchestrator/SKILL.md:50-70,144-172` 将自身置于 song-paper 之前并强制正式方法图为 VSDX；`song-paper/SKILL.md:8-14` 又称自己是最高控制器，其参考规则允许 Mermaid PNG 直接入稿。

修复：明确 standalone mode 与 plugin mode。Plugin 内仅由 orchestrator 或统一 Paper Core policy 控制；Mermaid 是构图参考还是正式可编辑源，必须由一个明确的项目/venue policy 决定。

### P1-11：nature-figure 的 Python/R 阻断门禁与 MATLAB 结果图冲突

`nature-figure/manifest.yaml:7-29` 要求未选 Python/R 时暂停询问，而插件又强制实验数值图使用 MATLAB。普通 figure planning 很容易错误触发 Python/R 选择，造成无意义中断或违反 MATLAB 边界。

修复：增加 `plugin_mode=planning_only`，不选择绘图 backend；实验数值图直接路由 MATLAB，nature-figure 只负责不含实验数值的布局和可视证据规划。

### P1-12：scientific-writing 未做 plugin-safe 裁剪

该外部 Skill 强制图形摘要、AI 图和图数配额，并引用未打包的 `research-lookup`、`scientific-schematics`、`generate-image` 和 `venue-templates`。虽然 song-paper 文本声明忽略冲突，但直接触发或上下文裁剪时仍可能绕过 MATLAB/VSDX 和零虚构边界。

修复：fork 为自包含的 plugin-safe subset，删除强制生图、图数配额和未提供依赖；加入 `CLM/EXP/EVD/TBD` 契约。通用写作和润色输出必须附 change ledger，推断只能落为 unknown 或 author-claim。

### P1-13：前期实验审查过度绑定 Nature reviewer

`experiment-readiness-review/SKILL.md:12-19` 强制调用固定三份 Nature-style review。IEEE/ACM、系统、硬件和工程论文更需要检查数据泄漏、baseline 复现、公平预算、延迟、能耗、复杂度、部署、硬件误差和跨域设置，单一 Nature 维度可能漏检。

修复：建立通用 experimental-rigor core，再按 CS/ML、systems、hardware、通信/感知、生医、材料等加载 domain adapter；三 Reviewer 套件放在后期独立审稿，前期 readiness 使用一份结构化 coverage matrix。

### P1-14：审稿到修正之间缺少作者科学决策门禁

当前 corrector 可以直接处理 reviewer finding，但没有 stable finding ID，也没有区分语言修正与科学变更。新增实验、替换 baseline、修改统计口径、删除或扩大主张不应自动执行。

修复：新增 `reviewer_findings.jsonl` 和 `author_action_plan.json`。纯语言、格式和无事实变化的修正可以自动；涉及实验、数值、方法、主张或范围的 action 必须由作者批准并回流 intake/readiness。

### P1-15：LaTeX 与全稿数值审计存在明显 false pass

`paper_plugin.py:1748-1778` 只匹配少数 LaTeX 错误，标准 `! Missing $ inserted.` 等错误可能漏过；不验证编译退出码、引擎、源码与 PDF hash、PDF 魔数和非空。数值追踪只检查 Abstract 的裸数字集合，同值碰撞可伪装来源，正文、表格和图注完全不审。

修复：保存真实编译命令、退出码、engine、source hash、output hash；阻断所有 TeX `^!` 错误并解析 bibliography/rerun 状态；验证 PDF 格式和本次构建来源。定量语句、表格和图注使用显式 machine tag 或结构化 mapping，而不是裸数字集合差。

### P1-16：doctor 把末期能力全局前置，MATLAB 探测还有 false negative

`paper_plugin.py:1612-1641` 把 Node、LaTeX、MATLAB、Visio 和 Visio plugin 全部设为 required，导致 intake 阶段也会被末期工具阻断。本机 `D:\matlab\bin\matlab.exe -help` 能输出正常帮助，但返回码为 -1，doctor 因此标记 unavailable。

修复：doctor 按 `required_now`、`required_later` 和 `optional` 输出；根据当前 stage、artifact plan 和 venue engine 延迟门禁；探测命令要适配真实工具行为并捕获 timeout/OSError。

### P1-17：Skill 文档中的 CLI 路径依赖当前工作目录

多个控制 Skill 使用 `python ../../scripts/paper_plugin.py`。从普通论文项目目录执行时会解析到项目外错误位置；只有 intake 有一句模糊的必要时解析提示。

修复：由宿主暴露插件根或在 Skill 启动时解析 `SKILL.md` 的绝对目录；所有示例调用使用已解析的绝对脚本路径，并增加任意 cwd 集成测试。

### P1-18：Demo 水印与模板占位内容没有确定性接线

`demo-watermark.tex` 没有被 `demo-init`、assembly 或编译阶段注入；因此 manifest 有水印字符串不等于 PDF 真有水印。内置 IEEE 模板仍包含大量 instructional prose，审计也没有系统验证它们全部被删除。

修复：Demo 编译必须注入并验证可见水印；submission audit 对 TeX 和渲染 PDF 同时检查。模板 instructional tokens 应有固定机器标记和清零 gate。

## 5. P2：打包、兼容性与可维护性问题

### P2-01：IEEE 模板示例图会污染论文

`assets/latex-templates/ieee-journal/fig1.png` 实际是 Academic Paper Plugin GitHub 仓库页面截图，包含仓库名、用户名、提交号和目录信息，而 README 与 caption 将其描述为普通位置示例。默认编译会把它直接嵌入论文。

修复：替换为明显标注 `NON-SUBMISSION PLACEHOLDER` 的中性矢量占位框；发布测试增加视觉/OCR 检查，禁止真实用户名、仓库和 commit 信息。

### P2-02：实际安装缓存缺少许可证与第三方声明

源码仓库顶层有 LICENSE、THIRD_PARTY_NOTICES 和 licenses，但 Codex 实际缓存的插件子树没有这些文件。包内又捆绑 Apache-2.0 Skills 与 IEEEtran 相关资产。

修复：许可证和归属文件必须进入 plugin subtree；发布验证目标应是最终 archive 和真实安装缓存，而不是只验证仓库根。

### P2-03：nature-figure 删除资源后仍保留活跃引用

`nature-figure/references/demos.md` 已被 runtime subset 删除，但 `SKILL.md`、`common-patterns.md`、`tutorials.md`、`stance.md` 和 Python backend fragment 仍引用它。触发 worked examples 路线会读不到文件。

修复：恢复资源或删除全部引用；CI 扫描 Markdown link、manifest path 和反引号资源路径的完整性。

### P2-04：安装缓存产生 pyc 并泄露旧开发路径

缓存中存在 `scripts/__pycache__/paper_plugin.cpython-311.pyc`，字节码包含旧产品名和开发机绝对路径。源码 release 清理 pyc，但安装后运行又会重新生成，当前验收不检查最终缓存。

修复：使用 `-B` 或 `PYTHONDONTWRITEBYTECODE`，或把 bytecode 放到宿主管理的缓存；安装后扫描 pyc、绝对路径和旧 identity。

### P2-05：CI 没有验证 Codex ingestion、Schema 实例和真实归档

当前两份 manifest 名称与版本一致，且基础格式有效；但 CI 主要验证 Claude manifest，Schema 只检查 JSON 可解析，资源完整性和最终安装缓存均未覆盖。

修复：固定 Codex manifest validator；运行 Schema positive/negative fixtures；验证 release archive、安装缓存、licenses、resource links、skill lock 和 bundle hash。

### P2-06：双宿主与平台命令约定不一致

插件宣称 Codex/Claude 双宿主，但部分文档只有 PowerShell 和 Windows 绝对路径，Nature Citation 子流程又使用 bash `/tmp` 示例。当前产品实际要求 Windows 10/11。

修复：明确首版是 Windows-only dual-host，或为每个命令提供宿主无关路径 API；不要在同一运行时混用隐式 POSIX 与 Windows 假设。

### P2-07：解析器和 run-state 对坏数据不封闭失败

Front Matter 使用简化手写解析，quoted scalar 交给 `json.loads`，Markdown 表格按裸 `|` 切分，不支持 escaped pipe；`run_state.json` 只检查顶层 stages 是否是对象。`claim_ids:null`、`items:null`、空 stages 等会触发未捕获的 TypeError/KeyError，而不是稳定错误码。

修复：使用成熟 YAML/Markdown parser，或明确并严格校验受限语法；为 run-state 建 Schema 和 migration；所有解析错误转为结构化 `PaperPluginError`。

### P2-08：Starter prompt 与技能名不一致

`paper-intake/agents/openai.yaml` 和 `paper-auditor/agents/openai.yaml` 使用 `Use -intake`、`Use -auditor`，不是实际 `$paper-intake`、`$paper-auditor`；部分含空格的 Markdown 链接也未正确转义。

修复：统一使用真实技能标识，并把 starter prompt 路由和所有本地链接纳入包验证。

## 6. Academic Paper Studio 设计冲突

Studio 的安全、单写者、审批中心和本地优先方向总体合理，但当前设计写的是复用 0.2.3 bundle。如果不先硬化 Paper Core，Studio 会把现有 false pass 和双真源问题固化到新的 SQLite/VS Code 外壳中。

### S-01：Studio 仍缺 ScopeEligibility

`docs/superpowers/specs/2026-07-31-academic-paper-studio-design.md:18-21,54-69,749-760` 仍以泛科研论文为对象。必须在 intent 之后、intake 之前增加适用范围节点，并把纯文科、纯叙述综述和无验证项目作为明确负向夹具。

### S-02：`.paper-agent` 与 `.paper-plugin` 都被描述为状态权威

Studio 设计以 Runtime/SQLite 和 `.paper-agent` 为唯一权威，旧控制器却在几十处硬编码 `.paper-plugin/run_state.json` 与账本路径。直接复用会出现双状态树、双审批记录和双恢复逻辑。

要求：冻结 Paper Core API 和单一 authoritative store；另一个目录只能是有版本和 hash 的只读投影，并提供显式迁移。

### S-03：Studio DAG 与旧线性 `advance` 不兼容

Studio 设计允许 Method 与 Experiments 在 Figure plan 后并行，旧 `STAGE_ORDER` 和 `advance` 强制所有前序节点 passed。Studio 应实现真正的 DAG controller 和依赖闭包，不能直接调用旧 advance 语义。

### S-04：Visio mandatory 与 Mermaid formal policy 冲突

Studio 允许未安装 Visio 时用 `.mmd + SVG/PDF` 正式交付，旧 orchestrator/auditor 强制 VSDX，doctor 也全局要求 Visio。必须将 formal source policy 参数化为项目/venue 决策，并由所有 controller、auditor 和 UI 使用同一值。

### S-05：阶段性能力设计与旧 doctor 冲突

Studio 把 LaTeX、MATLAB、Visio 设计为按阶段需要，旧 doctor 全部 hard required。M3 bundle 接入前必须替换 capability contract，不能原样包装。

### S-06：目录规范冲突

Studio 设计使用 `matlab/`，song-paper 固定 `matlabcode/`。应在协议层选定单一 canonical 目录并提供迁移/alias 规则，否则资产审计、编辑保护和交付映射会分裂。

### S-07：Approval Center 与 Plugin 确认表是两套事实

Studio 会记录 approver、时间、对象、hash 和状态，但旧插件只依赖未解析的 Markdown 确认表与布尔 `--confirm`。Studio Approval record 应成为 canonical decision，事务性投影到 paper input、readiness ledger 和 lock，不能反向维护两套可编辑真源。

### S-08：Studio bundle 完整性定义不足

Studio 计划保存 `skill_lock_hash`，但现有 skill lock 只覆盖 Skills，不覆盖控制器、Schemas、模板和 manifests。需要全 bundle manifest：Git commit、协议版本、每文件 hash、license/SBOM 和兼容矩阵。

### S-09：核心论文工作流实施计划尚缺失

Foundation 文档引用后续 paper workflow 和 tools/multimodal 计划，但仓库中尚无对应文档。当前 Studio 数据模型也缺 citation ledger、section contracts、readiness decision ledger 和版本化 audit reports。M3 前应先写可测试的 Paper Core 迁移计划，不能只依赖产品总设计。

## 7. 建议的新全流程

建议将正式 Paper Core 改为下列 DAG。方括号表示必须保留的人工门禁，Demo 和 submission 使用独立 profile 与产物，不再共享 pass。

```mermaid
flowchart TD
    A["ScopeEligibility"] --> B["Material inventory and hashes"]
    B --> C["Task, venue, and compliance intake"]
    C --> D["Method and analysis plan"]
    D --> E["Early prior-art and novelty sanity check"]
    E --> F["Experiment readiness proposal"]
    F --> G{"Author decisions"}
    G -->|accept or alternative| H["Register active experiments"]
    G -->|defer| I["Record deadline and blocked profiles"]
    G -->|reject| J["Scope reduction or stop submission"]
    H --> K["Atomic confirmation and lock"]
    I --> K
    J --> F
    K --> L["Evidence and citation verification"]
    L --> M["Claim ledger and story"]
    M --> N{"Author approves story and claim scope"}
    N --> O["Artifact plan and section contracts"]
    O --> P["Method"]
    O --> Q["Experiments or Demo outputs"]
    P --> R["Verified literature prose"]
    Q --> R
    R --> S["Introduction and remaining venue sections"]
    S --> T["Assembly"]
    T --> U["Preflight audit and compile"]
    U --> V["Independent review"]
    V --> W{"Author action plan"}
    W --> X["Corrections to canonical sources"]
    X --> Y["Post-correction audit attestation"]
    Y --> Z{"Final proof approval"}
    Z --> AA["Delivery manifest"]
```

### 7.1 状态与真源原则

- `paper_input`、readiness decision ledger、external input manifest、run DAG 和 approval ledger 必须有唯一权威；Markdown 可以是人类可读投影，但不能与 JSON/SQLite 各自可编辑。
- 每个节点都声明输入对象、输入 hash、输出 Schema、validator、review result 和失效依赖。
- 任何已确认决定的改变只能追加 superseding record，不允许静默覆盖。
- `artifact_plan` 是规划真源，`artifact_manifest` 是构建和交付真源。
- section sources 是正文真源，assembly、pre-review 和 PDF 都是派生产物。
- Demo 不是 submission 流水线中一组假 passed 节点，而是独立 profile；转正需要明确的 real-result intake。

### 7.2 active scope 原则

所有对象都需要 `active` 与历史状态。Submission gate 只要求 active 对象满足完整性，同时检查 retired/failed/superseded 对象没有进入正式稿。建议状态：

```text
experiment: planned | running | verified | failed | excluded | superseded
claim: candidate | author_claim | verified | narrowed | withdrawn | superseded
recommendation: proposed | accepted | alternative | deferred | rejected | resolved_by_scope_reduction
artifact: planned | built | reviewed | final | superseded
```

## 8. 改进后的人工干预节点

人工干预应少而关键，一次只展示当前依赖层的 blocking bundle。每个界面项必须显示稳定 ID、当前值、建议值、影响、截止 stage 和确认 hash。

### H0：适用范围确认

确认项目属于有可复核实验、计算、仿真、系统、硬件或混合验证的理工科论文。若没有验证性证据，明确返回当前版本不支持。

### H1：材料授权与数据边界

确认 paper root、纳入文件、项目外路径、原始数据和代码版本、版权、敏感数据、伦理约束、远程模型和文献服务的数据出站策略。产出带 hash 的 material manifest。

### H2：投稿与任务边界

确认 venue、track、官方模板、论文类型、研究问题、任务输入输出、适用范围和成功标准。暂时未知的信息必须声明允许到哪个 stage，而不是一个全局 yes/no。

### H3：方法与分析计划冻结

逐项确认 `MTH-*`、`MET-*`、数据 split、baseline 来源与公平性、seed/fold/重复次数、统计检验、多重比较、排除/异常值规则、硬件与软件环境，并标记 preregistered 或 retrospective。

### H4：候选贡献早期校准

在投入大规模补实验前，对候选 `CONTRIB-*` 做轻量 prior-art 和 novelty sanity check。作者确认哪些只是候选，避免为后来不成立的创新故事补实验。

### H5：补实验逐项决定

每个 `EXPREC-*` 展示关联贡献和主张、minimum/recommended/optional、理由、成本、验收条件、不做的影响和可替代证据。作者选择 accepted、alternative、deferred 或 rejected，并记录人、时间、理由和 hash。

拒绝 minimum 时必须选择：

1. 提供等价证据；
2. 收缩或撤回相关主张和贡献；
3. 停止 submission-ready 路线。

系统随后重算 gap matrix，不能简单永久阻断，也不能保留原强主张。

### H6：全局输入确认与原子锁定

展示从上一 snapshot 到当前的 semantic diff、所有未解决 unknown、冲突、项目外路径、active 实验，以及可进入正式 prose 的 claims。作者确认具体 hash 后，系统原子写入 readiness artifacts、confirmation、lock 和 run-state。

### H7：Demo 授权

确认哪些实验尚缺、哪些章节可写、允许的精确占位符、必须出现的水印，以及禁止生成的表、图、数值和定量结论。Demo 转正是另一个独立门禁。

### H8：图表路线确认

确认方法图使用 Visio 还是项目 policy 允许的 Mermaid formal source；确认构图参考、视觉审核者、实验数值图的 MATLAB 数据源、表格来源。任何生产路线切换都要新批准并 supersede 原决定。

### H9：故事线与贡献顺序确认

证据和 claim ledger 稳定后、Introduction 之前，作者批准最终贡献顺序、主张强度、适用边界和明确 limitations。

### H10：引文策略与核心定位确认

确认 domain、venue、年份和来源范围。普通背景引文可自动验证；涉及 first、best、outperform、research gap 及矛盾证据的核心定位必须由作者审核，并写入 citation ledger。

### H11：真实结果接收与 Demo 转正

确认选中的 run/checkpoint、raw hash、统计输出、排除项，以及与原分析计划的偏离。系统展示 changed components 和会失效的 DAG 节点，执行 preserving relock；不能只改 EXP 表后直接重写全文。

### H12：Reviewer action plan

每条 finding 有稳定 ID、严重度、受影响 claim/experiment/file 和建议动作。作者决定接受、拒绝、改写、补实验或收缩主张。只有纯语言和排版修正可自动执行，科学变更必须回流前置节点。

### H13：最终 proof 与交付

人工检查最终 PDF 可视页、主张与限制、引文、Data/Code Availability、伦理、利益冲突、作者贡献、artifact manifest 和 delivery manifest。生成交付包与实际提交/推送必须是两次独立确认。

共同规则：沉默不算确认；确认必须绑定稳定 ID 和内容 hash；批准基线变化后旧批准自动失效；历史决定只能 supersede，不能删除。

## 9. 修复路线图

### Milestone 0：立即止血，暂停 submission-ready 宣称

目标：先消除 false pass，不追求完整 Studio 集成。

1. 增加 scope/cardinality gate，空方法、空实验、空主张直接阻断；
2. 每阶段拒绝空文件，final PDF 校验格式和非空；
3. 分离 Demo 与 submission 报告和 profile；
4. 运行 Demo/backlog/artifact/delivery Schemas；
5. 修复内置模板实验表列数；
6. 打包 `_shared` 强制资源；
7. 将 README 和 UI 标注为当前 submission gate 尚未硬化，直到下面验收测试通过。

完成定义：空项目、空账本、空 PDF、Demo pass 冒充 submission、`demo_manifest={}` 五个反例全部稳定失败。

### Milestone 1：重建前期人工决定与锁定事务

目标：把最前期人工干预变成可审计的状态机。

1. 增加 ScopeEligibility；
2. 建立 readiness proposal、decision ledger、scope reconciliation；
3. 实现 hash-bound confirmation 和原子 readiness-commit；
4. 消除 Markdown 第 13/14 节与外部 JSON 双真源；
5. 增加 active/retired/superseded 状态；
6. Unknown 增加 stage/profile 截止语义。

完成定义：空 backlog 不能绕过；逐项确认后可一次成功锁定；拒绝 minimum 后只有等价证据、主张收缩或停止投稿三条合法路径。

### Milestone 2：证据指纹与增量 DAG

目标：让真实结果替换和断点恢复兑现设计承诺。

1. external input manifest；
2. 完整输入和 stage dependency DAG；
3. preserving relock；
4. 原始文件变化的传递失效；
5. 项目级锁、CAS、journal 和 crash recovery；
6. 版本化 snapshots 与不可变 audit attestation。

完成定义：只修改实验结果会保留未受影响 Method；同路径替换 raw file 会准确使依赖节点 stale；并发 advance 不丢状态。

### Milestone 3：规范化产物与独立审计

目标：让每个 pass 都有可机器验证的含义。

1. canonical JSON/JSONL schemas；
2. citation、terminology、section contract producers；
3. artifact plan/manifest 分离；
4. manuscript assembly 单一真源；
5. preflight、independent review、author action、post-correction 分离；
6. 全稿数值、引用、LaTeX、图表和 delivery deep audit。

完成定义：任何空、坏类型、错误映射、陈旧报告或缺失来源都不能推进；报告可证明自己审查的是当前文件集合。

### Milestone 4：Studio Paper Core 适配

目标：在 hardened core 上接入 Studio，而不是把 0.2.3 原样打包。

1. 决定 `.paper-agent`/`.paper-plugin` 唯一权威和迁移；
2. 实现 Studio DAG controller；
3. 统一 Approval ledger；
4. 统一 Visio/Mermaid、MATLAB 目录和能力 policy；
5. 扩展 bundle manifest 覆盖 scripts/schemas/assets/manifests/licenses；
6. 补齐 paper workflow 与 multimodal 实施计划。

完成定义：CLI、Codex/Claude Skills 和 Studio UI 对同一项目给出相同状态、相同 gate 和相同 audit attestation。

## 10. 必须补充的测试矩阵

### 10.1 适用范围与输入协议

- 零方法、零指标、零实验、零主张；
- 纯文科、纯观点、纯叙述综述和纯理论无验证项目；
- 最小合法 empirical/computational/simulation/systems/hardware 项目；
- 模板所有表 round-trip、缺列、错列、重复表、影子表、escaped pipe；
- typed references、min/max cardinality、active/retired objects；
- null、number、boolean、string/list 混型和 additional properties。

### 10.2 readiness 与人工决定

- 空 recommendations 不得提升 readiness；
- 第 13/14 节与 canonical decision ledger 一致性；
- proposed/accepted/alternative/deferred/rejected/scope reduction；
- hash-bound confirmation、变更后 approval 失效；
- readiness-commit 中任一点崩溃后的恢复；
- 修改既有决定只能生成 superseding record。

### 10.3 Demo 与真实结果替换

- 空 manifest、缺 watermark、错 input hash、重复/漏 EXP item；
- 数字 JSON、数字字符串、百分比、科学计数、LaTeX 数字、表格和图注；
- PDF 可见水印；
- Demo/submission report 与 state profile 隔离；
- demo-finalize 保留历史且 submission 不自阻断；
- result-only update 保留 Method，变化 raw hash 传递失效。

### 10.4 证据、图表与交付

- 目录、假 URL、`..`、绝对外部路径、symlink/reparse point；
- raw/config/script 同路径换内容；
- 空/坏 JSONL、重复 EVD/CLM、错误单位和 scope；
- artifact kind、source/export hash、main.tex 引用和完备集合；
- 空 PDF、陈旧 PDF、错误 magic、错误编译退出码；
- `delivery_manifest={}`、漏文件、hash 不一致。

### 10.5 状态与并发

- 重复 lock 幂等；
- unknown/no-inference/backlog/conflict 变化的完整依赖闭包；
- 两进程 lock/status/advance race；
- 固定 tmp 冲突、崩溃窗口和 journal recovery；
- 损坏 run-state、旧 schema migration 和 CAS revision mismatch。

### 10.6 打包与宿主

- Codex/Claude manifest ingestion；
- 所有 always-load/on-demand/local link 存在；
- skill lock 与全 bundle manifest；
- release archive、真实安装缓存、license/SBOM；
- Windows 非 ASCII 路径、任意 cwd、长路径；
- doctor timeout、MATLAB false negative 和阶段条件能力。

## 11. 已有正确机制，应保留并扩展

以下设计方向正确，不建议重写时丢失：

- canonical input hash 会统一换行并排除自引用 lock metadata；
- lock 前会按指定 profile 重新运行 validation，阻断输入不能锁定；
- initialize state 会核对 `input_status`、current hash 与 `locked_hash`；
- passed stage 的规范产物会记录字节 hash，产物缺失或改变会使该阶段及线性下游失效；
- advance 会阻止跳过尚未通过的上游；
- submission 中 minimum 补实验被 deferred/rejected 时已有阻断意识；
- artifact audit 已具备源文件 hash、VSDX/.m 后缀和 export existence 的基础检查；
- submission 已递归检查主要文本格式中的 Demo marker；
- Skill lock 能稳定验证 Skills 文件集合；
- 双宿主 manifests 的 name/version 一致，现有 58 项测试为后续回归提供了基础。

这些机制的问题不是方向错误，而是覆盖面不足、缺少 profile/freshness 证明、缺少内容语义和外部证据指纹。

## 12. 建议的下一步

不要直接在当前 2300 多行 `paper_plugin.py` 上同时实现所有改动。建议下一轮先完成 Milestone 0 和 Milestone 1 的详细实施设计，冻结以下五个协议后再编码：

1. ScopeEligibility Schema；
2. canonical readiness decision ledger；
3. hash-bound approval/confirmation record；
4. profile-separated audit attestation；
5. stage output validator registry。

在这五项未冻结前继续开发 Studio M3，会把旧控制器的双真源和 false pass 带入新的 Runtime。优先级应是先硬化 Paper Core，再做 UI 与长任务编排。
