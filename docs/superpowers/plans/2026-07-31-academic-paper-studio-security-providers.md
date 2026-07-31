# Academic Paper Studio M1 Security and Providers Implementation Plan

> 执行要求：按 TDD 顺序实施；每个任务先观察失败测试，再写最小实现。不得用环境变量、普通
> JSON、SQLite 或 VS Code setting 保存明文 API Key，也不得在 Security Host 不可用时降级为
> Runtime 直连供应商。

**目标：** 在 M0 本地 Runtime 基础上加入独立 Windows Security Host、Credential Manager
凭据代理、不可降级供应商通道策略、可回滚模型目录、Provider Account / Model Profile 非敏感
配置，以及可供 VS Code 设置界面使用的受认证本地接口。

**架构：** Security Host 使用 `.NET 8` 独立进程，Named Pipe 采用当前用户限制并由首次 stdin
bootstrap 建立安装身份。明文 Key 只从 Extension 密码输入框经受控管道进入 Host，再写入当前
Windows 用户 Credential Manager；Host 不提供取回明文操作。Python Runtime 只保存
`secret_id` 和非敏感 profile，通过短期 capability 请求 Host 执行经 policy 校验的 HTTPS。
Extension、Runtime 和 Host 对 provider/channel/model 使用同一版本化 JSON Schema。

**路线自测置信度：90/100。** 主要风险是 Authenticode 证书、生产清单签名密钥和离线
self-contained Host 的发布体积；M1 将完成可测试的签名/哈希门禁和开发构建，生产证书签名留作
M5 发布门禁，不能以跳过校验的开发开关进入正式包。

**技术栈：** TypeScript 5、VS Code Webview、Python 3.11、Pydantic 2、SQLite、.NET 8
`net8.0-windows`、Windows Credential Manager、Named Pipe、ECDSA P-256、JSON Schema、
Vitest、pytest、xUnit。

---

## Task 1：冻结 Provider、Policy、Catalog 和 Broker 协议

**文件：**

- Create: `Academic-Paper-Studio/protocol/provider-config.schema.json`
- Create: `Academic-Paper-Studio/protocol/channel-policy.schema.json`
- Create: `Academic-Paper-Studio/protocol/model-catalog.schema.json`
- Create: `Academic-Paper-Studio/protocol/security-host.schema.json`
- Create: `Academic-Paper-Studio/extension/tests/provider-contracts.test.ts`
- Create: `Academic-Paper-Studio/runtime/tests/test_provider_contracts.py`

- [ ] 先写双语言契约测试，覆盖精确字段、枚举、URL、版本、过期时间和额外字段拒绝。
- [ ] `access_channel` 固定为 `standard_api`、`coding_subscription`、`local_endpoint`、
  `custom_compatible`；第一版不接受 `official_oauth` 实例。
- [ ] `provider_account` 只允许 `provider_id/region/access_channel/protocol/policy_ref/secret_id/status`，
  不允许 `api_key/token/authorization/custom_headers` 字段。
- [ ] `model_profile` 保存精确 Model ID、别名、参数、能力声明/探测、质量成本标签和账号引用。
- [ ] Broker 请求定义 `put_secret/use_secret/rotate_secret/delete_secret/status`；协议中不存在
  `get_secret`。
- [ ] 运行 Vitest、pytest 与 JSON Schema 契约测试并提交。

## Task 2：实现内置供应商注册表与不可降级 Policy 引擎

**文件：**

- Create: `Academic-Paper-Studio/manifests/providers.json`
- Create: `Academic-Paper-Studio/manifests/policies/channel-policy-v1.json`
- Create: `Academic-Paper-Studio/manifests/catalogs/model-catalog-v1.json`
- Create: `Academic-Paper-Studio/runtime/src/academic_paper_runtime/providers/registry.py`
- Create: `Academic-Paper-Studio/runtime/src/academic_paper_runtime/providers/policy.py`
- Create: `Academic-Paper-Studio/runtime/tests/test_provider_registry.py`
- Create: `Academic-Paper-Studio/runtime/tests/test_channel_policy.py`

- [ ] 先从官方文档复核 DeepSeek、Qwen/百炼、GLM、Kimi、OpenAI、Anthropic、Gemini 的
  Standard API 规范 URL、认证方式和协议；Coding/Code 通道单独验证条款与端点。
- [ ] 注册表首批覆盖上述供应商，并预留 OpenRouter、硅基流动、MiniMax、火山方舟、百度千帆、
  腾讯混元、Ollama、LM Studio；每项必须有固定 provider ID、区域、协议和官方证据 URL。
- [ ] URL 使用标准解析器，保留有语义的路径和尾部 `/`；远程端点只允许 HTTPS，回环本地端点
  才允许 HTTP；禁止自动补猜 endpoint。
- [ ] 实现签名验证接口、最高已接受 policy 版本、`min_accepted_version`、撤销、过期与 fail-closed。
- [ ] Qwen/GLM Coding 第一版保持 `enabled=false`；Kimi Code 是否启用取决于实现时复核的官方
  条款，客户端身份固定且不可由用户编辑；DeepSeek 不虚构 Coding Plan。
- [ ] Model catalog 可回滚，但不能改变 endpoint、认证或 channel 权限；未知模型不能按名称推断能力。
- [ ] 运行策略矩阵测试并提交。

## Task 3：建立 .NET Security Host 与安装身份

**文件：**

- Create: `Academic-Paper-Studio/security-host/AcademicPaperSecurityHost.sln`
- Create: `Academic-Paper-Studio/security-host/src/AcademicPaperSecurityHost/*.cs`
- Create: `Academic-Paper-Studio/security-host/tests/AcademicPaperSecurityHost.Tests/*.cs`
- Create: `Academic-Paper-Studio/scripts/verify-security-host.ps1`

- [ ] 先写 xUnit 测试验证 bootstrap 精确字段、nonce 签名、安装 ID、公钥指纹和脱敏错误。
- [ ] Host 首次启动只从 stdin 读取 bootstrap；不从 argv、环境变量或磁盘读取 nonce/令牌。
- [ ] 使用 ECDSA P-256 生成安装密钥；私钥序列化后写入 Credential Manager 专用 namespace，
  stdout 只返回 installation ID、公钥和指纹。
- [ ] Named Pipe 使用 `PipeOptions.CurrentUserOnly`，协议版本化，限制消息尺寸、并发数和超时。
- [ ] Extension 保存并固定 installation ID、公钥指纹和 Host 二进制 SHA-256；Host 变更时重新验证，
  正式包要求 Authenticode 发布者匹配。
- [ ] 真实 Windows 集成脚本验证错误用户/错误 nonce/错误指纹均失败，Host 退出后无孤儿进程。
- [ ] 提交 Host 基础身份与管道。

## Task 4：实现 Credential Manager Broker

**文件：**

- Create: `Academic-Paper-Studio/security-host/src/AcademicPaperSecurityHost/Credentials/*.cs`
- Create: `Academic-Paper-Studio/security-host/src/AcademicPaperSecurityHost/Broker/*.cs`
- Create: `Academic-Paper-Studio/security-host/tests/AcademicPaperSecurityHost.Tests/Credentials/*.cs`
- Create: `Academic-Paper-Studio/security-host/tests/AcademicPaperSecurityHost.Tests/Broker/*.cs`

- [ ] 用接口和内存假实现先写测试，再用 `CredWriteW/CredReadW/CredDeleteW` P/Invoke 实现当前用户
  Credential Manager 后端。
- [ ] `put_secret` 返回随机 `secret_id`、不可逆指纹和状态，不回显 Key 末尾字符。
- [ ] secret namespace 绑定 provider、region、channel；跨区域、跨 channel 或目标主机变化必须
  新建 secret，不能复用。
- [ ] `rotate_secret` 原子替换并使旧句柄失效；`delete_secret` 清空内存缓存并标记 profile
  `credential_missing`；本地删除说明不能冒充供应商端吊销。
- [ ] Broker 公共协议不实现明文读取；错误、日志和测试输出经过 canary 扫描。
- [ ] 使用一次性 canary secret 做真实 Credential Manager 写入、使用、轮换和删除测试，测试结束只
  删除本任务创建的精确 target name。
- [ ] 提交凭据代理。

## Task 5：实现短期 Runtime Capability 与受控 Provider HTTPS

**文件：**

- Create: `Academic-Paper-Studio/security-host/src/AcademicPaperSecurityHost/Capabilities/*.cs`
- Create: `Academic-Paper-Studio/security-host/src/AcademicPaperSecurityHost/Providers/*.cs`
- Create: `Academic-Paper-Studio/security-host/tests/AcademicPaperSecurityHost.Tests/Providers/*.cs`
- Create: `Academic-Paper-Studio/runtime/src/academic_paper_runtime/security_host.py`
- Create: `Academic-Paper-Studio/runtime/tests/test_security_host_client.py`

- [ ] Extension 请求 Host 签发短期 capability，绑定当前用户、Runtime 实例/PID、二进制哈希、项目、
  协议版本和允许操作；过期、伪造或绑定不匹配时拒绝。
- [ ] Runtime 只发送 capability、`secret_id`、provider account、`effect_id` 与已授权请求体。
- [ ] Host 按 policy 解析规范 URL，在最终网络层注入认证头；拒绝远程 HTTP、跨主机重定向、证书
  错误、未知 endpoint 和未批准 task class。
- [ ] 支持连接/读取超时、取消与流式背压；Host 不自行重试模型请求，同一 `effect_id` 重复提交
  返回明确冲突或可认领结果。
- [ ] 响应返回 Runtime 前删除 Set-Cookie 和认证材料；日志只记录 provider/channel/model、状态、
  延迟与内容哈希。
- [ ] 用本机假 HTTPS Server 测试认证头只存在于 Host—Provider 边界，并验证 Runtime/Extension
  进程环境、argv、SQLite、日志和异常无 canary。
- [ ] 提交受控出站链路。

## Task 6：实现非敏感 Provider Account、Profile 与模型槽持久化

**文件：**

- Modify: `Academic-Paper-Studio/runtime/src/academic_paper_runtime/database.py`
- Create: `Academic-Paper-Studio/runtime/src/academic_paper_runtime/providers/models.py`
- Create: `Academic-Paper-Studio/runtime/src/academic_paper_runtime/providers/service.py`
- Create: `Academic-Paper-Studio/runtime/tests/test_provider_service.py`
- Modify: `Academic-Paper-Studio/runtime/src/academic_paper_runtime/app.py`
- Create: `Academic-Paper-Studio/extension/src/providers/client.ts`
- Create: `Academic-Paper-Studio/extension/tests/provider-client.test.ts`

- [ ] 先写 Schema 2 迁移测试，增加 provider accounts、model profiles、model slots、policy acceptance、
  catalog revisions 和 capability probe 记录；任何敏感字段均禁止进入表结构和写入 DTO。
- [ ] 实现账号/profile CRUD、精确 model ID、三槽能力校验和状态机。
- [ ] Writing 必须是 text 能力；Vision 必须探测 `vision_input`；Image 必须探测
  `image_generation`，纯文本模型不能进入视觉槽。
- [ ] Coding profile 不允许进入后台 workflow 候选，除非有效 policy 同时允许 background、batch
  和目标 task class。
- [ ] Runtime API 只返回 `secret_id` 和 credential status，不返回 Key；删除被活动 run 引用的对象
  返回冲突并要求安全 checkpoint。
- [ ] 提交本地配置模型。

## Task 7：实现 VS Code 模型设置界面

**文件：**

- Create: `Academic-Paper-Studio/extension/src/providers/settingsPanel.ts`
- Create: `Academic-Paper-Studio/extension/src/providers/settingsState.ts`
- Create: `Academic-Paper-Studio/extension/src/providers/settingsView.ts`
- Create: `Academic-Paper-Studio/extension/tests/provider-settings.test.ts`
- Modify: `Academic-Paper-Studio/extension/src/extension.ts`
- Modify: `Academic-Paper-Studio/extension/package.json`

- [ ] 注册 `Academic Paper Studio: Configure Models`，以 Webview 向导展示 Provider Accounts、
  Writing/Text、Vision、Image、Routing and Privacy。
- [ ] 普通流程只选择供应商、通道、区域、协议；官方 Base URL 只读显示。高级自定义端点使用独立
  provider 身份，不覆盖官方配置。
- [ ] API Key 只存在于密码输入控件和单次 `put_secret` 消息；保存后立即清空 DOM、Extension
  状态和消息对象，界面只显示状态与不可逆指纹。
- [ ] CSP 禁止远程脚本、内联任意脚本和网络请求；Webview 不直接调用供应商。
- [ ] 展示 DeepSeek、Qwen、GLM、Kimi、OpenAI、Anthropic、Gemini 等内置项；Coding 通道同时
  展示允许用途和禁用原因。
- [ ] 提供刷新模型、固定合成输入的连接/能力测试、精确 Model ID 手填与三模型槽分配；探测前
  显示调用次数、计费和预算确认。
- [ ] 导出只包含非敏感 profile 模板；canary 测试覆盖 Webview 状态、日志、错误、剪贴板和导出。
- [ ] 提交设置界面。

## Task 8：M1 集成、安全审计和文档

**文件：**

- Modify: `Academic-Paper-Studio/README.md`
- Modify: `Academic-Paper-Studio/doc/修改记录.md`
- Modify: `Academic-Paper-Studio/doc/项目概述.md`
- Modify: `Academic-Paper-Studio/doc/架构设计.md`
- Modify: `Academic-Paper-Studio/doc/代码架构及接口.md`
- Modify: `Academic-Paper-Studio/doc/bug查找.md`

- [ ] 执行 TypeScript、Python、.NET 全量测试、项目 Python linter、构建和 `git diff --check`。
- [ ] 执行真实 Extension—Runtime—Security Host—假 HTTPS Provider 纵向测试。
- [ ] 执行 canary 泄漏审计：配置、SQLite、日志、checkpoint、argv、环境、stdout/stderr、导出和
  诊断文件全部不得包含明文。
- [ ] 验证 provider × region × channel × protocol 矩阵；任何失败必须 fail closed，不能切换 URL、
  Key、协议或供应商重试。
- [ ] 更新安装前置条件、Credential Manager 说明、数据出站说明、轮换/删除边界和 M1 已知限制。
- [ ] 分离功能提交、协议提交和文档提交，工作树干净后冻结 M1 接口。

## M1 完成定义

1. 明文 Key 只进入受控密码框、单次管道消息、Security Host 瞬时内存和 Windows Credential
   Manager；Runtime、Extension 普通状态和项目目录均无法取回。
2. Security Host 身份、Named Pipe 当前用户限制、短期 Runtime capability 和 Host 二进制哈希
   校验通过；正式发布仍由 M5 Authenticode 门禁负责。
3. 内置 URL、认证方式和 Coding 使用边界由有效 channel policy 决定；过期、撤销、降级或签名
   失败时远程调用关闭。
4. DeepSeek、Qwen、GLM、Kimi 的 Standard API account/profile 可配置；OpenAI、Anthropic、
   Gemini 和本地端点沿同一 Schema；Coding 通道遵守各自 policy，不能当普通 API 使用。
5. Writing、Vision、Image 三槽只能接受能力匹配且完成探测的 profile；未配置视觉/生图时保留
   人工审核与 Mermaid 路线。
6. 任何供应商失败都不静默切换模型、URL、协议、通道或 Key。
7. 单元、契约、Windows 集成、canary 泄漏和纵向测试全部通过，文档与代码接口一致。

