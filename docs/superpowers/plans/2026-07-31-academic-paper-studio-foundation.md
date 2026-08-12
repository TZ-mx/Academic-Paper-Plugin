# Academic Paper Studio Foundation Implementation Plan

**状态：已于 2026-07-31 完成。** 实际实现补充了受认证优雅关闭、一次性启动 nonce、Windows
venv 启动器兼容和协议一致性测试；验收记录见 Studio 仓库 `doc/修改记录.md`。

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 建立独立 `Academic-Paper-Studio` 仓库，并交付一个可以由 VS Code Extension 启动、通过本地令牌认证、写入 SQLite 状态并安全恢复的 Python Runtime 最小纵向切片。

**Architecture:** 第一阶段只实现 Extension—Runtime 边界，不提前实现模型调用或论文工作流。Extension 通过 stdin 向 Runtime 传递一次性 bootstrap JSON，Runtime 只监听随机的 `127.0.0.1` 端口并输出一条可验证的 readiness 事件；所有持久状态进入用户指定的数据目录。Security Host、Credential Broker 和 provider policy 在第二阶段接入，第一阶段预留稳定协议但不使用临时明文密钥方案代替。

**Tech Stack:** VS Code Extension API、TypeScript 5、Node.js 24、Vitest、Python 3.11、FastAPI、Uvicorn、Pydantic 2、SQLite、pytest。

---

## 总体里程碑

| 里程碑 | 可独立验收结果 | 后续计划文件 |
|---|---|---|
| M0 Foundation | Extension 启动受认证 Runtime，健康检查和 SQLite 恢复通过 | 本文件 |
| M1 Security and Providers | Security Host、Credential Manager、不可降级 policy、DeepSeek/Qwen/GLM/Kimi 账号配置 | `academic-paper-studio-security-providers.md` |
| M2 Conversation and Memory | 对话、Context Builder、六层记忆、模型槽和 Auto 路由 | `academic-paper-studio-conversation-memory.md` |
| M3 Paper Workflow | LangGraph checkpoint、paper_input、证据/主张账本、Demo 与补实验流程 | `academic-paper-studio-paper-workflow.md` |
| M4 Tools and Multimodal | 文献、LaTeX、MATLAB、Mermaid、Visio MCP、视觉和生图流程 | `academic-paper-studio-tools-multimodal.md` |
| M5 Release | Activity Bar 完整界面、VSIX、离线安装、隐私材料和 Marketplace CI | `academic-paper-studio-release.md` |

每个后续里程碑开始前单独写详细计划并执行 TDD。M0 不加入模型供应商 SDK、LangGraph、任意 shell、Credential Manager 或论文 Skill，以免在基础进程边界尚未验证时扩大攻击面。

## 文件边界

```text
Academic-Paper-Studio/
├── .gitignore
├── README.md
├── package.json
├── protocol/
│   └── runtime-events.schema.json
├── extension/
│   ├── package.json
│   ├── tsconfig.json
│   ├── src/
│   │   ├── extension.ts
│   │   └── runtime/
│   │       ├── bootstrap.ts
│   │       ├── client.ts
│   │       └── manager.ts
│   └── tests/
│       ├── bootstrap.test.ts
│       └── client.test.ts
├── runtime/
│   ├── pyproject.toml
│   ├── src/academic_paper_runtime/
│   │   ├── __init__.py
│   │   ├── __main__.py
│   │   ├── app.py
│   │   ├── bootstrap.py
│   │   └── database.py
│   └── tests/
│       ├── test_app.py
│       ├── test_bootstrap.py
│       └── test_database.py
└── doc/
    ├── 修改记录.md
    ├── 项目概述.md
    ├── 架构设计.md
    ├── 代码架构及接口.md
    └── bug查找.md
```

## Task 1: 建立独立仓库和可重复构建骨架

**Files:**
- Create: `Academic-Paper-Studio/.gitignore`
- Create: `Academic-Paper-Studio/package.json`
- Create: `Academic-Paper-Studio/extension/package.json`
- Create: `Academic-Paper-Studio/extension/tsconfig.json`
- Create: `Academic-Paper-Studio/runtime/pyproject.toml`
- Create: `Academic-Paper-Studio/runtime/src/academic_paper_runtime/__init__.py`

- [ ] **Step 1: 初始化独立仓库和隔离分支**

Run:

```powershell
New-Item -ItemType Directory -Path E:\code\pythoncoda\twolink\自动论文\Academic-Paper-Studio
git init -b main E:\code\pythoncoda\twolink\自动论文\Academic-Paper-Studio
git -C E:\code\pythoncoda\twolink\自动论文\Academic-Paper-Studio switch -c codex/foundation
```

Expected: `HEAD` 位于 `codex/foundation`，不在 `main` 上实施。

- [ ] **Step 2: 写入根构建配置**

`package.json` 固定以下脚本：

```json
{
  "name": "academic-paper-studio",
  "version": "0.1.0-dev.1",
  "private": true,
  "workspaces": ["extension"],
  "scripts": {
    "build": "npm run build --workspace extension",
    "test": "npm run test --workspace extension",
    "typecheck": "npm run typecheck --workspace extension"
  },
  "engines": {
    "node": ">=22 <25"
  }
}
```

Extension 使用 CommonJS 输出，入口为 `dist/extension.js`，测试使用 Vitest。Runtime 的
`pyproject.toml` 声明 Python `>=3.11,<3.12`、FastAPI、Uvicorn 和 Pydantic，并在 `test` extra
中声明 pytest、httpx。

- [ ] **Step 3: 安装依赖并验证空骨架**

Run:

```powershell
npm install
python -m venv .venv
.\.venv\Scripts\python -m pip install --upgrade pip
.\.venv\Scripts\python -m pip install -e ".\runtime[test]"
```

Expected: npm 和 pip 均成功，`.venv` 与 `node_modules` 被 `.gitignore` 排除。

- [ ] **Step 4: 提交构建骨架**

```powershell
git add .gitignore package.json package-lock.json extension runtime
git commit -m "build: scaffold Studio extension and runtime"
```

## Task 2: 定义 bootstrap 和 readiness 协议

**Files:**
- Create: `protocol/runtime-events.schema.json`
- Create: `runtime/tests/test_bootstrap.py`
- Create: `runtime/src/academic_paper_runtime/bootstrap.py`
- Create: `extension/tests/bootstrap.test.ts`
- Create: `extension/src/runtime/bootstrap.ts`

- [ ] **Step 1: 写 Python bootstrap 失败测试**

```python
def test_bootstrap_accepts_loopback_and_existing_data_directory(tmp_path: Path) -> None:
    payload = json.dumps(
        {
            "protocol_version": 1,
            "install_token": "a" * 43,
            "host": "127.0.0.1",
            "port": 0,
            "data_dir": str(tmp_path),
        }
    )

    config = parse_bootstrap_line(payload)

    assert config.host == "127.0.0.1"
    assert config.port == 0
    assert config.data_dir == tmp_path.resolve()


@pytest.mark.parametrize("host", ["0.0.0.0", "::", "192.168.1.10"])
def test_bootstrap_rejects_non_loopback_hosts(tmp_path: Path, host: str) -> None:
    payload = json.dumps(
        {
            "protocol_version": 1,
            "install_token": "a" * 43,
            "host": host,
            "port": 0,
            "data_dir": str(tmp_path),
        }
    )

    with pytest.raises(ValueError, match="loopback"):
        parse_bootstrap_line(payload)
```

- [ ] **Step 2: 运行 Python 测试并确认缺少模块**

Run: `.\.venv\Scripts\python -m pytest runtime/tests/test_bootstrap.py -q`

Expected: collection 失败，`academic_paper_runtime.bootstrap` 不存在。

- [ ] **Step 3: 实现不可变 BootstrapConfig**

`bootstrap.py` 使用 Pydantic `BaseModel(frozen=True)`，字段为：

```python
protocol_version: Literal[1]
install_token: str = Field(min_length=43, max_length=128)
host: Literal["127.0.0.1"]
port: int = Field(ge=0, le=65535)
data_dir: Path
```

`parse_bootstrap_line()` 必须拒绝多余字段、空行、非 JSON、非回环地址和不存在的数据目录；不得
从环境变量或命令行读取 token。

- [ ] **Step 4: 运行 Python 测试并确认通过**

Run: `.\.venv\Scripts\python -m pytest runtime/tests/test_bootstrap.py -q`

Expected: 全部通过。

- [ ] **Step 5: 写 TypeScript readiness 失败测试**

```typescript
it('parses a versioned readiness event', () => {
  const event = parseRuntimeEvent(
    '{"type":"runtime_ready","protocolVersion":1,"host":"127.0.0.1","port":43125,"pid":700}'
  );

  expect(event).toEqual({
    type: 'runtime_ready',
    protocolVersion: 1,
    host: '127.0.0.1',
    port: 43125,
    pid: 700,
  });
});

it('rejects readiness events with a remote host', () => {
  expect(() =>
    parseRuntimeEvent(
      '{"type":"runtime_ready","protocolVersion":1,"host":"0.0.0.0","port":43125,"pid":700}'
    )
  ).toThrow('loopback');
});
```

- [ ] **Step 6: 运行 TypeScript 测试并确认缺少实现**

Run: `npm test -- --run extension/tests/bootstrap.test.ts`

Expected: FAIL，`parseRuntimeEvent` 尚不存在。

- [ ] **Step 7: 实现 TypeScript 协议解析器和 JSON Schema**

`bootstrap.ts` 导出 `RuntimeReadyEvent`、`RuntimeFatalEvent` 和 `parseRuntimeEvent()`。解析器逐字段
检查类型、协议版本、端口、PID 和回环 host，不使用不受控的 `as RuntimeReadyEvent` 断言。
Schema 使用 `oneOf` 描述 `runtime_ready` 与 `runtime_fatal`，并设置
`additionalProperties: false`。

- [ ] **Step 8: 运行双语言协议测试并提交**

Run:

```powershell
npm test -- --run extension/tests/bootstrap.test.ts
.\.venv\Scripts\python -m pytest runtime/tests/test_bootstrap.py -q
```

Expected: 全部通过。

```powershell
git add protocol extension/src/runtime/bootstrap.ts extension/tests/bootstrap.test.ts runtime
git commit -m "feat: define authenticated runtime bootstrap protocol"
```

## Task 3: 实现 SQLite Runtime 状态权威

**Files:**
- Create: `runtime/tests/test_database.py`
- Create: `runtime/src/academic_paper_runtime/database.py`

- [ ] **Step 1: 写数据库迁移和恢复失败测试**

```python
def test_database_migrates_once_and_restores_runtime_record(tmp_path: Path) -> None:
    database_path = tmp_path / "state.sqlite3"
    first = RuntimeDatabase.open(database_path)
    first.register_runtime("instance-1", 43125, 700)
    first.close()

    second = RuntimeDatabase.open(database_path)

    assert second.schema_version() == 1
    assert second.get_runtime("instance-1") == RuntimeRecord(
        instance_id="instance-1",
        port=43125,
        pid=700,
        status="ready",
    )
```

- [ ] **Step 2: 运行测试并确认缺少数据库类**

Run: `.\.venv\Scripts\python -m pytest runtime/tests/test_database.py -q`

Expected: FAIL，`RuntimeDatabase` 尚不存在。

- [ ] **Step 3: 实现事务迁移和运行实例表**

第一版数据库只创建：

```sql
CREATE TABLE schema_version(version INTEGER NOT NULL);
CREATE TABLE runtime_instances(
    instance_id TEXT PRIMARY KEY,
    port INTEGER NOT NULL,
    pid INTEGER NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('starting', 'ready', 'stopped', 'failed')),
    updated_at TEXT NOT NULL
);
```

`RuntimeDatabase.open()` 设置 `journal_mode=WAL`、`foreign_keys=ON`、`busy_timeout=5000`，迁移在
`BEGIN IMMEDIATE` 中执行。不得捕获数据库异常后创建第二个状态文件。

- [ ] **Step 4: 运行数据库与 bootstrap 测试**

Run: `.\.venv\Scripts\python -m pytest runtime/tests/test_database.py runtime/tests/test_bootstrap.py -q`

Expected: 全部通过。

- [ ] **Step 5: 提交数据库权威**

```powershell
git add runtime
git commit -m "feat: add transactional runtime state database"
```

## Task 4: 实现受认证健康检查和 Runtime 入口

**Files:**
- Create: `runtime/tests/test_app.py`
- Create: `runtime/src/academic_paper_runtime/app.py`
- Create: `runtime/src/academic_paper_runtime/__main__.py`

- [ ] **Step 1: 写健康检查失败测试**

```python
def test_health_requires_exact_install_token(tmp_path: Path) -> None:
    app = create_app(RuntimeContext.for_test(tmp_path, install_token="x" * 43))
    client = TestClient(app)

    assert client.get("/v1/health").status_code == 401
    assert client.get(
        "/v1/health", headers={"X-APS-Install-Token": "y" * 43}
    ).status_code == 401

    response = client.get(
        "/v1/health", headers={"X-APS-Install-Token": "x" * 43}
    )
    assert response.status_code == 200
    assert response.json()["status"] == "ready"
    assert response.json()["protocol_version"] == 1
```

- [ ] **Step 2: 运行测试并确认路由缺失**

Run: `.\.venv\Scripts\python -m pytest runtime/tests/test_app.py -q`

Expected: FAIL，`create_app` 或路由不存在。

- [ ] **Step 3: 实现固定时间 token 比较和健康响应**

`app.py` 使用 `secrets.compare_digest()` 验证 `X-APS-Install-Token`，401 响应不说明 token 是否
缺失或长度错误。健康响应只包含协议、状态、实例 ID、PID、Runtime 版本和数据库 Schema
版本，不返回路径、token、环境变量或用户信息。

- [ ] **Step 4: 实现 stdin bootstrap 和随机回环端口**

`__main__.py` 只从 stdin 读取一行 bootstrap JSON，先打开 SQLite，再创建监听
`127.0.0.1:0` 的 socket。服务就绪后 stdout 只输出一行 `runtime_ready` JSON；日志写 stderr。
bootstrap 失败时 stdout 输出一行不含原始输入的 `runtime_fatal` JSON 并以非零状态退出。

- [ ] **Step 5: 运行全部 Runtime 测试并提交**

Run: `.\.venv\Scripts\python -m pytest runtime/tests -q`

Expected: 全部通过，无 warning。

```powershell
git add runtime
git commit -m "feat: serve authenticated loopback runtime health"
```

## Task 5: 实现 Extension Runtime Client 和生命周期管理

**Files:**
- Create: `extension/tests/client.test.ts`
- Create: `extension/src/runtime/client.ts`
- Create: `extension/src/runtime/manager.ts`

- [ ] **Step 1: 写 Client 认证失败测试**

```typescript
it('sends the install token only in the authentication header', async () => {
  const requests: Array<{ url: string; headers: Record<string, string> }> = [];
  const fetcher: typeof fetch = async (input, init) => {
    requests.push({
      url: String(input),
      headers: init?.headers as Record<string, string>,
    });
    return new Response(
      JSON.stringify({ status: 'ready', protocol_version: 1, schema_version: 1 }),
      { status: 200, headers: { 'content-type': 'application/json' } }
    );
  };

  await new RuntimeClient('127.0.0.1', 43125, 's'.repeat(43), fetcher).health();

  expect(requests[0].url).toBe('http://127.0.0.1:43125/v1/health');
  expect(requests[0].url).not.toContain('s'.repeat(43));
  expect(requests[0].headers['X-APS-Install-Token']).toBe('s'.repeat(43));
});
```

- [ ] **Step 2: 运行测试并确认 Client 缺失**

Run: `npm test -- --run extension/tests/client.test.ts`

Expected: FAIL，`RuntimeClient` 不存在。

- [ ] **Step 3: 实现严格回环 Client**

`RuntimeClient` 构造函数拒绝非 `127.0.0.1`、非法端口和短 token。`health()` 使用两秒
`AbortSignal.timeout()`，拒绝 redirect，检查 HTTP 200、JSON content type 和协议版本；错误不
包含 token。

- [ ] **Step 4: 写 Manager 进程测试并实现**

用注入的 `spawn` 函数验证：

- Python 命令行只包含 `-m academic_paper_runtime`，不包含 token。
- 子进程环境来自明确白名单，不继承模型 API Key。
- bootstrap JSON 只写 stdin 一次并立即关闭 stdin。
- stdout 第一条有效事件必须是 readiness；超时、fatal、提前退出均终止进程并返回脱敏错误。

`RuntimeManager.start()` 返回 `{ client, process, event }`，`stop()` 先请求正常终止，超时后只
终止它创建的进程树。

- [ ] **Step 5: 运行 Extension 测试和类型检查并提交**

Run:

```powershell
npm test -- --run
npm run typecheck
```

Expected: 全部通过。

```powershell
git add extension
git commit -m "feat: manage authenticated local runtime from VS Code"
```

## Task 6: 接通 VS Code 命令和纵向集成测试

**Files:**
- Create: `extension/tests/extension.test.ts`
- Create: `extension/src/extension.ts`
- Modify: `extension/package.json`
- Create: `scripts/verify-foundation.ps1`
- Create: `README.md`

- [ ] **Step 1: 写 Extension 激活失败测试**

测试通过注入的 VS Code facade 验证激活时注册：

```text
academicPaperStudio.startRuntime
academicPaperStudio.showRuntimeStatus
academicPaperStudio.stopRuntime
```

测试还验证第一次启动生成 32-byte base64url token 并写入 `context.secrets`，后续启动复用同一
token；UI 永不显示 token。

- [ ] **Step 2: 运行测试并确认命令尚未注册**

Run: `npm test -- --run extension/tests/extension.test.ts`

Expected: FAIL，activation/command 注册实现缺失。

- [ ] **Step 3: 实现 Extension 激活和状态命令**

激活不自动启动 Runtime。用户执行 Start 后，Extension 检查 Workspace Trust，创建
`globalStorageUri/runtime`，启动 Runtime 并执行健康检查。状态只显示版本、PID、端口、Schema
版本和 `ready/stopped/failed`。Deactivate 在未允许后台继续的 M0 固定停止由当前 Extension
启动的 Runtime。

- [ ] **Step 4: 实现纵向验证脚本**

`verify-foundation.ps1` 使用仓库 `.venv` 启动 Runtime，向 stdin 写 bootstrap，解析 readiness，
分别验证无 token 得到 401、正确 token 得到 200、SQLite 文件存在，最后终止该脚本创建的 PID。
脚本不得扫描或终止其他 Python 进程。

- [ ] **Step 5: 运行完整验证**

Run:

```powershell
npm run typecheck
npm test -- --run
.\.venv\Scripts\python -m pytest runtime/tests -q
powershell -ExecutionPolicy Bypass -File .\scripts\verify-foundation.ps1
```

Expected: TypeScript、Python 和纵向验证全部通过。

- [ ] **Step 6: 提交最小纵向切片**

```powershell
git add extension scripts README.md
git commit -m "feat: expose Studio runtime lifecycle commands"
```

## Task 7: 同步项目文档并冻结 M0 接口

**Files:**
- Create: `doc/修改记录.md`
- Create: `doc/项目概述.md`
- Create: `doc/架构设计.md`
- Create: `doc/代码架构及接口.md`
- Create: `doc/bug查找.md`

- [ ] **Step 1: 写项目文档**

文档必须记录：M0 目标与非目标、三进程最终架构和当前只接通 Extension—Runtime 的事实、目录
职责、bootstrap/readiness/health 接口、每个 Python/TypeScript 文件的输入输出和使用示例、测试
命令、已知限制。`bug查找.md` 初始记录为“当前无已知未关闭 bug”，不得把未实现的 M1 功能记作
bug。

- [ ] **Step 2: 执行项目规则 linter**

Run from `E:\code\pythoncoda\twolink`:

```powershell
python tools\lint_project_rules.py `
  自动论文\Academic-Paper-Studio\runtime\src\academic_paper_runtime\__init__.py `
  自动论文\Academic-Paper-Studio\runtime\src\academic_paper_runtime\bootstrap.py `
  自动论文\Academic-Paper-Studio\runtime\src\academic_paper_runtime\database.py `
  自动论文\Academic-Paper-Studio\runtime\src\academic_paper_runtime\app.py `
  自动论文\Academic-Paper-Studio\runtime\src\academic_paper_runtime\__main__.py
```

Expected: 本次新增 Python 文件全部通过。

- [ ] **Step 3: 运行发布前 M0 验证**

```powershell
git diff --check
npm run typecheck
npm test -- --run
.\.venv\Scripts\python -m pytest runtime/tests -q
powershell -ExecutionPolicy Bypass -File .\scripts\verify-foundation.ps1
```

Expected: 全部通过，`git status --short` 只包含文档变更。

- [ ] **Step 4: 提交 M0 文档**

```powershell
git add doc
git commit -m "docs: document Studio foundation interfaces"
```

## 完成定义

M0 只有在以下条件全部成立时完成：

1. 新仓库位于 `E:\code\pythoncoda\twolink\自动论文\Academic-Paper-Studio`，实现分支为
   `codex/foundation`。
2. Runtime 只监听 `127.0.0.1` 随机端口，token 不出现在命令行、URL、日志和数据库。
3. 未认证健康检查返回 401，认证请求返回版本化响应。
4. SQLite Schema 迁移幂等，重启后能恢复 runtime record。
5. Extension 可以启动、检查和停止 Runtime，且不会覆盖未保存文档或调用模型。
6. TypeScript/Python 单元测试、类型检查、项目 linter 和纵向验证全部通过。
7. 未用临时文件、环境变量或普通配置文件模拟未来 Credential Broker。

用户已要求“先规划再执行”，本次选择 **Inline Execution**：计划提交后立即使用
`executing-plans` 在当前任务中按检查点执行，不再等待执行方式选择。
