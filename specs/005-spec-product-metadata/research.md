# Research: 005 产物登记、版本与生成来源

**Input**: `specs/005-spec-product-metadata/spec.md`（SHA-256 `00bebd20c4b59806d8b4cea08f72d86f94624531916c40d531eb0d91f81f4a91`）

本文件记录 plan 中每个设计选择的理由与被否决的方案。plan.md 无 NEEDS CLARIFICATION 项；以下决定均已在 plan 对应 Stage 落地。

---

## R1 并发登记与首次登记：INSERT … ON CONFLICT DO NOTHING + SELECT … FOR UPDATE

**现状问题（代码事实）**：`app/routers/artifacts.py` 的 `upsert_artifact` 先 `SELECT`，再在 Python 里赋值，最后 `commit`。同一行两个并发请求都读到 `version=N`，各自写 `N+1`，丢失一次递增；首次登记时两个请求都读到「不存在」，各自 `INSERT`，后者撞 `uq_artifacts_requirement_type`，进入现有 `except IntegrityError` 返回 409，而 FR-003 要求并发首次登记不返回 409。

**Decision**：单个事务内三步：

1. `INSERT … VALUES (…, version=1, created_by=当前用户, updated_by=当前用户, …) ON CONFLICT ON CONSTRAINT uq_artifacts_requirement_type DO NOTHING RETURNING *`。返回一行 ⇒ 本请求新建，响应 201；返回零行 ⇒ 行已存在，进入第 2 步。
2. `SELECT … WHERE requirement_id=? AND type=? FOR UPDATE` 取行锁，并在 Python 里逐项比较请求四项与记录。
3. 任一不同：`UPDATE … SET file_path, sha256, input_type, input_sha256, version = version + 1, updated_by, updated_at … WHERE id=? RETURNING *`；全部相同：不发 UPDATE。随后 `commit` 释放行锁。该行已在第 2 步的 SELECT 中进入会话 identity map，UPDATE 须带 `execution_options(populate_existing=True)`（或更新后用 populate_existing 的 SELECT 重读）再构造响应，否则 ORM 可能带出旧属性，响应体的 version/updated_by/sha256 会是旧值；plan Stage 1 的 pytest 对 PUT 响应体本身断言新值。

**Rationale**：
- PostgreSQL 中，对唯一索引上已有未提交冲突插入的 `ON CONFLICT DO NOTHING` 会等待该事务结束：创建者提交后，其余并发请求得到「冲突、不插入」；创建者回滚则轮到下一个请求成为创建者。因此「恰好一个新建」由数据库唯一索引保证，不依赖应用判断，也不会产生 409。
- 失败方的 `SELECT … FOR UPDATE` 在 READ COMMITTED（PostgreSQL 与本项目引擎的默认隔离级别；`app/database.py` 未改动隔离级别）下，会等待持锁事务提交后返回最新提交的行，所以比较与 `version = version + 1` 都基于最新记录。行锁让同一行的登记串行，`version = version + 1` 在 SQL 内计算，无读—改—写窗口。
- 「是否有变化」在持锁后判断：第 2 步读到的就是串行位置上的当前记录，所以「四项全同则不修改任何列」在并发下也成立（例如两个相同内容的请求，后者看到前者已写入的值，不再递增）。
- 201 / 200 的判定只看第 1 步 `RETURNING` 是否返回行，是 PostgreSQL 文档化行为，不依赖 `xmax` 之类内部列。
- 变化分支使用 Core 级 `UPDATE … RETURNING`（不走 ORM 属性赋值）：该语句会触发 `Artifact.updated_at` 列上的 `onupdate=_now`，所以 `updated_at` 自动刷新；无变化分支根本不发 UPDATE 语句，`onupdate` 因而不触发，`updated_at` 保持不变。这是「无变化不改任何列」的实现方式：靠不发语句，而不是靠 ORM 的脏检测。
- 单行锁、单事务，无多锁顺序，不引入死锁。

**Alternatives considered**：
- 单语句 `INSERT … ON CONFLICT DO UPDATE SET version = CASE WHEN … IS DISTINCT FROM … THEN version+1 …`：可行，但区分 201/200 需要依赖 `xmax = 0` 这类未文档化技巧；无变化时又要避免写 `updated_at`，条件表达式复杂。否决，换取可读性。
- 先 `SELECT … FOR UPDATE`，不存在则 `INSERT`，撞唯一约束则回滚重试：首次登记仍需靠异常与重试，路径比 ON CONFLICT 多一层。否决。
- `pg_advisory_xact_lock(hash(requirement_id,type))`：可串行化，但锁键由应用拼接，行锁已能满足。否决。
- SERIALIZABLE 隔离 + 失败重试：全局改变隔离级别，影响其他路由。否决。
- 在应用层 `asyncio.Lock`：只对单进程有效，且违反「数据库为权威」。否决。

---

## R2 「四项全部相同」的比较语义

PUT 是全量登记（FR-002）：请求中省略的 `sha256`、`input_type`、`input_sha256` 与显式 `null` 等价，都规范化为 `None`。比较在持锁后进行：`(file_path, sha256, input_type, input_sha256)` 的请求元组与记录元组 `!=`。`file_path` 按字符串原样比较，不做大小写、斜杠或前缀规范化（规范化会改变 002–004 调用方已登记的值，且超出 spec）。

---

## R3 创建依据校验（FR-004）的位置与返回码

**Decision**：校验写成路由模块内的纯函数 `_validate_basis(artifact_type, body)`，在访问数据库之前执行，违反时 `raise HTTPException(400)`。

**Rationale**：规则依赖路径参数 `artifact_type`，Pydantic 请求模型看不到路径参数，放进模型 validator 会得到 422，而 spec 要求 400。放在数据库访问之前保证「不修改记录」。校验次序固定：路径类型非法 400（现有）→ 依据规则 400 → 需求不存在 404。

规则：spec 不得带 `input_type` 与 `input_sha256`；plan 的 `input_type` 只能是 `spec`；tasks 的只能是 `plan`；两个 input 字段必须同时给出或同时省略。

**input_type 取值非法**（如 `"foo"`）：返回 **400**。spec FR-004 写明「plan 的 input_type 只能为 spec；tasks 的只能为 plan；违反任一条返回 400」，`"foo"` 属于对该条的违反，不得走 422。做法：`ArtifactUpsert.input_type` 声明为宽松的 `str | None`，所有 `input_type` 取值判断（含非枚举值）集中在 `_validate_basis` 返回 400；`ArtifactResponse.input_type` 仍为 `Literal["spec","plan","tasks"] | None`（库内只会存 `spec`/`plan`/`None`）。422 只保留给缺字段（`requirement_id`/`file_path`）与 `sha256`/`input_sha256` 格式错误（FR-002 与 Edge Cases 明确规定）。

**Alternatives considered**：把 `input_type` 声明为 `Literal` 让 Pydantic 拦截非枚举值——会使 `"foo"` 得到 422，与 FR-004 的 400 不符，否决。

---

## R4 迁移：先加可空列，回填，再设 NOT NULL；不设 server_default

**Decision**：添加顺序 `version`、`created_by`、`updated_by`、`sha256`、`input_type`、`input_sha256`，三个 NOT NULL 列先以 `nullable=True` 添加，`UPDATE artifacts SET version = 1, created_by = 'unrecorded', updated_by = 'unrecorded'` 回填后，再 `alter_column(nullable=False)`。不设 `server_default`。

**Rationale**：
- 直接加 `NOT NULL` 无默认值会在有存量行时失败；加 `server_default` 虽然可行，但会让此后绕过应用的 INSERT 悄悄得到 `version=1 / unrecorded`，掩盖遗漏；应用层 INSERT 总是显式给出值。
- 004 迁移用 `server_default` 是因为枚举列要有业务默认值；本次的 `created_by`/`updated_by` 没有合理业务默认值，`unrecorded` 只代表存量。
- `input_type` 复用已存在的 `artifact_type` 枚举（`sa.Enum(..., name='artifact_type', create_type=False)`），与初始迁移（9205120d3abe 第 95 行同写法）一致，downgrade 不删除该枚举类型（`artifacts.type` 仍在使用）。
- 不新增 CHECK 约束：spec 的 FR-001 未列约束，sha256 格式由请求模型保证（FR-002）；增加约束会让存量/外部写入的失败路径超出 spec。

**downgrade**：按添加的逆序 `drop_column` 六列。

---

## R5 文件端点（FR-006）：仓库根与真实路径判定

**Decision**：
- `REPO_ROOT = Path(__file__).resolve().parents[3]`（`app/routers/files.py` → `routers`[0] → `app`[1] → `protostar_server`[2] → 仓库根[3]；同 `worker.py:31` 用 `parents[2]` 定位 `protostar_server` 的做法）。`SPECS_ROOT = (REPO_ROOT / "specs").resolve()`，两者在模块加载时计算，不依赖工作目录，不含写死的绝对路径。
- 判定：`target = (REPO_ROOT / path).resolve(strict=False)`；`target.is_relative_to(SPECS_ROOT)` 为假（含 `resolve` 抛 `OSError`/`ValueError`，如 NUL 字符）一律 403。
- `resolve` 展开符号链接与 `..`，因此 `specs/../.env`、`specs` 内指向仓库外的符号链接、绝对路径输入（`REPO_ROOT / "C:/…"` 会整体替换为绝对路径）都落到 `SPECS_ROOT` 之外，得 403。Windows 上 `Path` 比较大小写不敏感。
- 先判 403 再判存在性：越界请求不论目标是否存在都得 403，不泄露仓库外文件是否存在。
- 判定次序固定：401（`get_current_user` 依赖，在处理函数之前）→ 403（越界）→ 404（不存在，或存在但不是普通文件，含目录与 `SPECS_ROOT` 自身）→ 415（`bytes.decode("utf-8")` 失败）→ 200。
- 成功时返回原始字节（`Response(content=data, media_type="text/plain; charset=utf-8")`），不经解码再编码，使 BOM、CRLF 原样保留，SC-005 的 SHA-256 比对成立；解码仅用于判定 415。
- 处理函数用同步 `def`（FastAPI 在线程池执行），文件读取不阻塞事件循环；`get_current_user` 依赖仍为异步依赖。

**Alternatives considered**：
- `os.path.commonpath` / 字符串前缀比较：对符号链接与大小写处理脆弱。否决。
- 用工作目录相对路径：README 的启动方式是 `cd protostar_server` 后运行 uvicorn，工作目录不是仓库根。否决（spec 也明令不依赖）。
- 对 `specs/` 做白名单扩展名：spec 未要求，且 `checklists/` 之外的 `.md` 以外文件无需阻止；范围只由「位于 specs/ 内」界定。否决。
- 文件大小上限：spec 未规定，`specs/` 内为 Markdown 交付物，不引入。

---

## R6 详情页拆分与取数（FR-007 / FR-008）

**Decision**：
- `protostar_gui/app/requirements/[id]/page.tsx` 改为 `'use client'`，用 `useParams` 取 `id`，在 `useEffect` 里 `fetch(\`${SERVER_URL}/requirements/${id}\`, { credentials: 'include' })`（与 `app/approvals/page.tsx` 同方式）。失败仍显示 `需求未找到 (<status>)`，现有字段表格 JSX 不改。Next 14.2 客户端页面的 `params` 为普通对象，用 `useParams` 可避免依赖 Promise 形式的 props。
- 新增 `protostar_gui/app/requirements/[id]/ArtifactVersions.tsx`（client 组件，prop `requirementId`），自己 `fetch(\`${SERVER_URL}/artifacts?requirement_id=…\`, { credentials: 'include' })`；详情页只在 `req` 加载成功后渲染它。拆成独立组件使「产物版本」区块的取数、渲染、原文弹出自成一体，详情页文件只负责需求字段。
- 「依据版本已更新」：对某行 `art`，若 `art.input_type` 非空，取同需求的 `byType[art.input_type]`，当 `byType[...]?.sha256 !== art.input_sha256` 时标注（上一层未登记、或其 sha256 为空，都视为不同，因为依据哈希无法对上）。依据规则 FR-004 保证 `input_type` 恰为紧邻上一层。
- 原文显示：点击已登记行，用 `fetch(\`${SERVER_URL}/files?path=${encodeURIComponent(file_path)}\`, { credentials: 'include' })` 取 `res.text()`，以 React 文本放入 `<pre>`（`white-space: pre-wrap`，`--font-mono`），不渲染 Markdown、不使用 `dangerouslySetInnerHTML`，因此文件内容不会被当作 HTML 执行。非 200 显示 `无法打开原文 (<status>)`。快速连续点击时忽略过期响应。
- 更新时间直接显示 API 返回的 ISO 字符串（与现有 `created_at` 一致），便于与 API 响应逐字比对（SC-006）。

---

## R7 页面验证的 origin：必须是 `http://127.0.0.1:3000`

**事实**：登录 cookie 为 `SameSite=Strict`（`app/routers/auth.py`）；GUI 的 `SERVER_URL` 缺省为 `http://127.0.0.1:8000/api/v1`；CORS 白名单含 `http://localhost:3000` 与 `http://127.0.0.1:3000`。

**Decision**：页面验证在 `http://127.0.0.1:3000` 上进行。该 origin 与 API 同为 `127.0.0.1`，属同站点，浏览器会随请求发送 Strict cookie。[INFERENCE] 若用 `http://localhost:3000`，页面与 API 属不同站点，Strict cookie 按浏览器规则不会随跨站 fetch 发送，页面会得到 401；本次不用该 origin，也不扩大 CORS 白名单、不改 `SERVER_URL`。

---

## R8 测试数据库隔离

`tests/conftest.py` 的 `clean_tables` 在每个测试前 `TRUNCATE` 业务表，`e2e_acceptance.py` 的 `cleanup_database` 也只允许本机库。因此 pytest 在独立的本机库 `protostar_test`（同一个本机 pgserver 实例）上运行，不碰 `protostar_dev` 的数据；`.env` 中 `DATABASE_URL` 若指向非本机库，不得用于本次验证。API/并发/GUI 的脚本验证在 `protostar_dev` 上进行，脚本插入的测试需求用 `status='closed'`（`uq_requirements_project_active` 只约束 active 需求，不与现有 active 需求冲突）并在结束时清除。
