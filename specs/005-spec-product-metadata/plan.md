# Implementation Plan: spec／plan／tasks 产物登记、版本与生成来源

**Branch**: `005-spec-product-metadata` | **Date**: 2026-11-17 | **Spec**: [spec.md](spec.md)

**Input**: `specs/005-spec-product-metadata/spec.md`（批准 SHA-256 `00bebd20c4b59806d8b4cea08f72d86f94624531916c40d531eb0d91f81f4a91`）

**Status**: 待 HumanMiao 审批。本文件是规划产物，不批准任何 tasks、实施、合入或发布。

---

## 批准栏

| 字段 | 内容 |
|---|---|
| 批准人 | |
| 批准日期 | |
| 批准范围 | |
| 批准依据 | |

---

## Summary

在 `artifacts` 表登记每份产物的版本、首次登记人、当前登记人、文件 SHA-256 与创建依据；`PUT /artifacts/{type}` 改为全量登记，并发安全（行锁串行 + 唯一索引保证恰好一次新建）；新增只读的 `GET /files`（限 `specs/`）；需求详情页改为浏览器携带 cookie 取数，并新增「产物版本」区块。产物哈希绑定审批、版本历史属 006，本计划不涉及。

设计依据、被否决方案见 [research.md](research.md)；数据与状态转移见 [data-model.md](data-model.md)；API 契约见 [contracts/api.md](contracts/api.md)。

## Technical Context

**Language/Version**: 服务端 Python 3.11（`.venv` 为 3.11.15）；GUI TypeScript 5 / React 18 / Next.js 14.2.29

**Primary Dependencies**: FastAPI 0.162、Pydantic 2.14、SQLAlchemy 2.1（async）、psycopg3、Alembic；GUI 无新增依赖。**不新增任何依赖**。

**Storage**: PostgreSQL；变更限 `artifacts` 表；Markdown 文件仍在仓库 `specs/` 下，是可阅读交付物，数据库只做版本索引

**Testing**: pytest + pytest-asyncio（`protostar_server/tests`，真实 PostgreSQL，`TRUNCATE` 隔离）；仓库内验证脚本 `protostar_server/scripts/verify_005.py`（真实 HTTP、真实并发）；`tsc --noEmit`；实际浏览器：Playwright chromium 脚本 `protostar_gui/scripts/verify_005_ui.mjs`（`playwright` 1.65.0 由 Stage 1 声明进 `protostar_gui/package.json` 的 devDependencies；仓库根 `package.json` 被 `.gitignore` 排除、不入库，验证脚本不依赖它；origin `http://127.0.0.1:3000`）

**Target Platform**: 本机 Windows，单操作者，服务绑定 `127.0.0.1:8000`，GUI `127.0.0.1:3000`

**Project Type**: web-service（`protostar_server`）+ web-app（`protostar_gui`）

**Performance Goals**: 无量化指标；单行登记为一次事务内至多 3 条 SQL

**Constraints**: 唯一约束 `uq_artifacts_requirement_type` 不变；不扩大 CORS 白名单；不写绝对路径；server 不读文件算哈希；配色只用 `globals.css` 变量；005 迁移只在本机 pgserver 的 `protostar_dev` / `protostar_test` 上执行与验证，`.env` 中 `DATABASE_URL` 指向的非本机 PostgreSQL（003/004 验收所用的库）不执行 005 迁移，对该库执行迁移与提交、合入、发布并列，需 HumanMiao 单独授权

**Scale/Scope**: 单项目单操作者；`artifacts` 每需求至多 3 行

无 NEEDS CLARIFICATION 项。

## Constitution Check

*GATE: Phase 0 前通过；Phase 1 设计后复核（结果同下，无变化）。*

| 原则 | 结论 |
|---|---|
| I 独立产品与单一权威 | 通过。变更限 `protostar_server`（版本业务数据的唯一权威）与 `protostar_gui`；不引入其他项目源码或私有服务；artifact 版本只在 `artifacts` 表一处保存 |
| II 版本绑定与逐层批准 | 通过。本 plan 基于已批准的固定 spec SHA；批准栏留空；不写 tasks；006 的哈希绑定审批不在本计划内 |
| III 数据边界与来源 | 通过。`GET /files` 仅登录可用，限定仓库根 `specs/`（真实路径判定防 `..` 与符号链接），不返回仓库其他内容；server 不接触私人资料；仓库内文件与计划不含个人绝对路径 |
| IV 真实验证与失败处理 | 通过。Test-First（Stage 1 先写测试并确认失败）；数据库、HTTP 并发、实际浏览器均用真实能力；失败不吞：越界 403、非 UTF-8 415、依据非法 400 均显式返回 |
| V 可观察执行与完整交付 | 通过。可演示成果为详情页「产物版本」区块；未实现项（历史版本、审批绑定）不以文字代替，已写入 spec Out of Scope |

**Complexity Tracking**: 无违反项，无需填写。

## Project Structure

### Documentation (this feature)

```text
specs/005-spec-product-metadata/
├── spec.md              # 已批准，只读
├── checklists/          # 已批准记录，只读
├── plan.md              # 本文件
├── research.md          # Phase 0
├── data-model.md        # Phase 1
├── quickstart.md        # Phase 1
├── contracts/api.md     # Phase 1
└── tasks.md             # 未生成（待 plan 批准后由 Tasks 阶段生成）
```

### Source Code (repository root)

```text
protostar_server/
├── alembic/versions/c3d4e5f6a7b8_add_artifact_version_metadata.py   # 新建（Stage 3）
├── app/models/artifact.py                                           # 改（Stage 4）
├── app/schemas/artifacts.py                                         # 改（Stage 4）
├── app/routers/artifacts.py                                         # 改（Stage 5）
├── app/routers/files.py                                             # 新建（Stage 6）
├── app/main.py                                                      # 改：注册 files 路由（Stage 6）
├── scripts/verify_005.py                                            # 新建（Stage 1）
└── tests/
    ├── test_artifact_metadata.py                                    # 新建（Stage 1）
    └── test_files_endpoint.py                                       # 新建（Stage 1）
protostar_gui/
├── package.json                                                     # 改：devDependencies 增加 playwright 1.65.0（Stage 1）
├── package-lock.json                                                # 改：随 npm install 更新（Stage 1）
└── scripts/verify_005_ui.mjs                                        # 新建（Stage 1，Stage 8.5 运行）
protostar_gui/app/requirements/[id]/
├── page.tsx                                                         # 改：client 取数（Stage 7）
└── ArtifactVersions.tsx                                             # 新建（Stage 7）
```

**Structure Decision**: 沿用现有 server / gui 两个模块的目录；每个路由一个文件；服务端验证脚本放 `protostar_server/scripts/`（已有 `healthcheck_task.py` 先例）；页面验证脚本放 `protostar_gui/scripts/`，其 `playwright` 依赖声明在 `protostar_gui/package.json`，随仓库入库（仓库根 `package.json` 不入库，不能依赖）。不改 CLI、worker、MCP、skills 模块（它们不调用本次变更的端点：已核对仓库内除 server 与 GUI 外无 artifacts 调用方，`e2e_acceptance.py` 为只带 requirement_id/file_path 的现有调用方，见 SC-007）。

---

## 验证环境（各 Stage 共用）

事实：`.env` 中 `DATABASE_URL` 指向非本机库，**不得**用于本次验证；本机 pgserver 数据目录为 `C:/protostar-pgdata`，端口由 pgserver 分配；`protostar_dev` 是本机一次性验收库（`e2e_acceptance.py` 本身就会清空它）；`tests/conftest.py` 在每个测试前 `TRUNCATE` 业务表，所以 pytest 只能连独立库 `protostar_test`。本机无 psql，数据库检查全部走 `../.venv/Scripts/python.exe`。

在仓库根执行（bash）：

```bash
# E1 从 .env 只载入三个安全变量，不载入 DATABASE_URL
export ADMIN_PASSWORD=... SECRET_KEY=... WORKER_BEARER_TOKEN=...   # 取值来自 .env 对应三行，不写入任何文件

# E2 本机 pgserver 的两个库地址（verify_005.py db-urls 以 cleanup_mode=None 取地址，不接管进程生命周期；不读 DATABASE_URL）
eval "$(.venv/Scripts/python.exe protostar_server/scripts/verify_005.py db-urls)"

# E3 一次性创建测试库（已存在则忽略）
.venv/Scripts/python.exe protostar_server/scripts/verify_005.py create-test-db
```

预期：E2 的 `db-urls` 只向 stdout 打印两行 `export DEV_URL=postgresql+psycopg://…/protostar_dev` 与 `export TEST_URL=postgresql+psycopg://…/protostar_test`，两个地址的主机必须是 `127.0.0.1`（脚本自检，不满足以退出码 1 结束且不打印 export 行）；`eval` 后 `echo "$DEV_URL" "$TEST_URL"` 与之一致。E3 输出 `created` 或 `exists`。后文 `DATABASE_URL=$DEV_URL` 指 dev 库，`DATABASE_URL=$TEST_URL` 指测试库。

`verify_005.py` 位于 `protostar_server/scripts/`：从仓库根调用写 `.venv/Scripts/python.exe protostar_server/scripts/verify_005.py …`，从 `protostar_server/` 调用写 `../.venv/Scripts/python.exe scripts/verify_005.py …`。

**留证**：各 Stage 的 RED/GREEN 命令输出、迁移往返与 `schema` 输出、`concurrency` 脚本输出、`files` 输出、页面比较结果与截图路径，实施阶段都记入 `specs/005-spec-product-metadata/checklists/acceptance.md`（该文件在实施阶段创建，本 plan 阶段不存在）；每条记录含输入条件、命令、退出码与结果，环境不可用、权限不足与产品缺陷分别说明（constitution IV）。

---

## Stage 1: 先写验证资产（Test-First，应先失败）

**文件**（均新建，先于实现提交到工作区）：
- `protostar_server/tests/test_artifact_metadata.py`
- `protostar_server/tests/test_files_endpoint.py`
- `protostar_server/scripts/verify_005.py`
- `protostar_gui/scripts/verify_005_ui.mjs`（Playwright 页面验证脚本，Stage 8.5 使用，内容见 8.5）
- `protostar_gui/package.json`、`protostar_gui/package-lock.json`（改：声明 `playwright` devDependency，见下「Playwright 依赖」）

**Playwright 依赖**（Stage 1 的一步）：在 `protostar_gui/` 下用 npm 安装，使依赖随 `protostar_gui/package.json` 入库、`package-lock.json` 同步更新（本机已装版本为 1.65.0，保持一致）：

```bash
cd protostar_gui && npm install --save-dev --save-exact playwright@1.65.0
npx playwright --version
git diff -- package.json
```

预期：`npm install` 退出码 0；`npx playwright --version` 输出 `Version 1.65.0`；`git diff -- package.json` 只在 `devDependencies` 增加一行 `"playwright": "1.65.0"`，`package-lock.json` 随之更新；此命令只安装 npm 包，不下载浏览器（chromium 文件缺失时 Stage 8.5 按「环境依赖不可用」单独记录）。该改动不改变 `next`、`react` 等既有依赖的声明版本；`npm install` 后再跑 `node_modules/.bin/tsc --noEmit` 退出码仍为 0。

**变更内容**：

`test_artifact_metadata.py`（复用 `conftest.py` 的 `client`、`session_cookie`、`active_requirement`、`db` 夹具；第二操作者 bob 在测试内通过 `db` 夹具插入 `LocalUser` 后用 `/auth/login` 取 cookie）：
1. US1 / SC-002：alice 以 sha256=A 首次登记 → 201、`version=1`、`created_by=updated_by=alice`；bob 以 B 再登记 → 200、`version=2`、`created_by=alice`、`updated_by=bob`、`sha256=B`；bob 以同样 `file_path`/`sha256` 再登记 → 200、`version=2`，且 `updated_at` 与上一响应逐字相同；随后只带 `file_path` 再登记 → 200、`sha256` 为 null、`version=3`。上述每个 PUT 都断言**响应体本身**的 `version`、`updated_by`、`sha256`、`updated_at` 等于新值（不只断言随后 `GET` 回读），以覆盖 Stage 5 第 6 步 identity map 带出旧属性的风险。
2. US2 / SC-004：spec 已登记（sha256=S）后，plan 带 `input_type=spec`、`input_sha256=S` → 成功并经 `GET /artifacts/plan` 原样读回；以下各例均返回 400，且 `GET` 回读记录与请求前逐字段一致：spec 带 input 字段、tasks 带 `input_type=spec`、plan 带 `input_type="plan"`、plan 带 `input_type="foo"`（非枚举值同样属于「input_type 只能为 spec/plan」的违反）、只带 `input_type` 不带 `input_sha256`（及相反）。
3. 格式与缺字段（422）：`sha256` 为 63 位、含大写、带尾随 `\n`，`input_sha256` 同类错误，以及缺少 `requirement_id` 或 `file_path`，各返回 422。`input_type` 的任何取值问题都不在此列，一律 400（见第 2 条）。
4. FR-005：`GET /artifacts?requirement_id=` 与 `GET /artifacts/{type}` 响应含六个新字段。
5. SC-007：只带 `requirement_id`、`file_path` 的 PUT 首次 201、相同请求再次 200 且 version 不变。
6. 404：需求不存在 → 404；类型非法 → 400（现有行为不回归）。

`test_files_endpoint.py`：对 `GET /api/v1/files` 的 SC-005 全部分支：
- 未登录 401；已登录读 `specs/005-spec-product-metadata/spec.md` → 200，`sha256(response.content)` 等于磁盘文件 SHA-256；`specs/../.env`、`protostar_server/app/main.py`、绝对路径 → 403；`specs/` 下不存在的文件 → 404；指向目录 → 404；缺 `path` → 422。
- 用 `monkeypatch` 把 `app.routers.files.REPO_ROOT` / `SPECS_ROOT` 指到 `tmp_path`：非 UTF-8 文件 → 415 且响应体不含部分内容；`tmp_path/specs` 内指向 `tmp_path` 外文件的符号链接 → 403（`os.symlink` 在本机无权限时 `pytest.skip` 并在输出中可见，不算通过）。
- 因此 `files.py` 必须在调用时读取模块级 `REPO_ROOT` / `SPECS_ROOT`（见 Stage 6）。

`verify_005.py`（命令行子命令；输出沿用 `e2e_acceptance.py` 的 `PASS  <名称>` / `FAIL  <名称>` 与末行 `ALL PASS`，任一检查失败退出码 1；用 `httpx` 与同步 `psycopg`，均已在 `.venv`）：

| 子命令 | 作用 |
|---|---|
| `db-urls` | 不读 `DATABASE_URL`；以 `pgserver.get_server(Path('C:/protostar-pgdata'), cleanup_mode=None)` 取本机 pgserver 地址，向 stdout 只打印两行 `export DEV_URL=…/protostar_dev`、`export TEST_URL=…/protostar_test`（scheme 为 `postgresql+psycopg://`）；主机不是 `127.0.0.1` 时以退出码 1 结束、不打印 export 行；供 `eval "$(…/verify_005.py db-urls)"` 载入 |
| `create-test-db` | 连本机 pgserver 的 `postgres` 库执行 `CREATE DATABASE protostar_test`；输出 `created`，已存在（`DuplicateDatabase`）输出 `exists`；其他错误如实报错、退出码 1 |
| `models` | 导入 `app.models.artifact` 与 `app.schemas.artifacts`，断言六个新列/字段存在、`ArtifactUpsert.input_type` 不是 `Literal`；输出 `ok`（Stage 4 验证用，需要 `DATABASE_URL` 仅为满足 `app.database` 导入） |
| `count` | 读 `DATABASE_URL`，打印 `artifacts rows: N` |
| `schema [--expect-backfilled N \| --absent]` | 查 `information_schema.columns`：六列存在及类型、`version/created_by/updated_by` NOT NULL、其余可空、`uq_artifacts_requirement_type` 仍在；`--expect-backfilled N` 要求有 N 行且全部 `version=1`、`created_by=updated_by='unrecorded'`、`sha256/input_type/input_sha256` 为空；`--absent` 要求六列都不存在（downgrade 后） |
| `reset` | 仅当 `DATABASE_URL` 主机为 `127.0.0.1`/`localhost` 时，复用 `e2e_acceptance.cleanup_database()` 清空 dev 库业务表（仓库根下 `sys.path` 引入，不复制清理逻辑） |
| `concurrency` | SC-003（见下） |
| `register` | 登录；取（无则创建）需求；以磁盘文件的真实 SHA-256 登记 spec（`specs/005-spec-product-metadata/spec.md`），再登记 plan（`plan.md`，`input_type=spec`、`input_sha256=` spec 的哈希）；打印需求 ID 与两条登记的 JSON；供 SC-006 页面核对 |
| `bump-spec` | 以一个新的随机 sha256 重新登记 spec，使 plan 的依据过期（US3 场景 2） |
| `files` | SC-005 的真实 HTTP 版：200 且正文哈希等于磁盘文件、无 cookie 401、`params={"path": "specs/../.env"}` 与 `protostar_server/app/main.py` 403、不存在文件 404 |

`concurrency` 的流程（真实 HTTP 到 `127.0.0.1:8000`，`httpx.AsyncClient` + `asyncio.gather`，5 个请求用同一个 `asyncio.Event` 同时放行，每个请求自带独立的随机 64 位小写十六进制 sha256；各请求使用同一登录 cookie）：
1. 取（无则创建）需求；`spec` 先登记一次（201 或 200 均可），读取起始 `version=v0`；`gather` 5 个 spec 登记 → 断言 5 个都是 200、`GET` 回读 `version == v0 + 5`。
2. 断言 `plan` 对该需求尚未登记（`GET /artifacts/plan` 为 404；否则打印「前置条件不满足：请先 reset」并以退出码 2 结束）；`gather` 5 个 plan 登记 → 断言状态码集合为 1 个 201 + 4 个 200、无 409、回读 `version == 5`。
3. 输出五个状态码与两个最终版本号。

**验证（RED）**：在 Stage 3–6 的实现之前执行：

```bash
cd protostar_server && DATABASE_URL=$TEST_URL ../.venv/Scripts/python.exe -m pytest tests/test_artifact_metadata.py tests/test_files_endpoint.py -q
```

预期：新增测试失败（响应无 `version` 字段、`/files` 返回 404 等），退出码非 0；既有用例（`pytest tests/test_constraints.py -q`，该文件含 6 个测试函数，2026-11-17 `rg "def test_"` 计数）仍通过，证明基线未破坏。把 RED 输出保存留证。运行 RED 命令之前，测试库须先迁到当时的 head（此时仍是 `b2c3d4e5f6a7`）：`DATABASE_URL=$TEST_URL ../.venv/Scripts/python.exe -m alembic upgrade head`；`protostar_test` 在 Stage 3 之后再次执行同一命令升到 `c3d4e5f6a7b8`。

---

## Stage 2: 迁移前基线与存量行快照

**目的**：SC-001 要求「迁移前已有的行被回填」，所以必须在应用 005 迁移**之前**取得存量行数。

**文件**：无变更。

**命令**（dev 库，在 `protostar_server/` 下）：

```bash
cd protostar_server
DATABASE_URL=$DEV_URL ../.venv/Scripts/python.exe -m alembic upgrade b2c3d4e5f6a7
DATABASE_URL=$DEV_URL ../.venv/Scripts/python.exe -m alembic current
DATABASE_URL=$DEV_URL ../.venv/Scripts/python.exe scripts/verify_005.py count
```

**预期**：upgrade 退出码 0；`current` 输出 `b2c3d4e5f6a7 (head)`；`count` 输出 `artifacts rows: N`（记录 N；2026-11-17 探测到 dev 库 alembic 版本为 `9205120d3abe`、artifacts 3 行，若实际不同以输出为准；N=0 时先用 e2e 流程之外的方式造一行存量数据——例如在本阶段用旧代码 `PUT /artifacts/spec` 登记——再继续，否则 SC-001 的回填无法被验证）。

---

## Stage 3: Alembic 迁移（FR-001）

**文件**: `protostar_server/alembic/versions/c3d4e5f6a7b8_add_artifact_version_metadata.py`（新建；`revision = "c3d4e5f6a7b8"`，`down_revision = "b2c3d4e5f6a7"`；文件头格式同 `b2c3d4e5f6a7_add_requirement_type_priority.py`）

**upgrade 顺序**（选择与理由见 research R4）：
1. `add_column('artifacts', 'version', Integer, nullable=True)`
2. `add_column('artifacts', 'created_by', String, nullable=True)`
3. `add_column('artifacts', 'updated_by', String, nullable=True)`
4. `add_column('artifacts', 'sha256', String(64), nullable=True)`
5. `add_column('artifacts', 'input_type', sa.Enum('spec','plan','tasks', name='artifact_type', create_type=False), nullable=True)`（复用现有枚举，写法同初始迁移 `9205120d3abe` 第 95 行）
6. `add_column('artifacts', 'input_sha256', String(64), nullable=True)`
7. 回填：`UPDATE artifacts SET version = 1, created_by = 'unrecorded', updated_by = 'unrecorded'`
8. `alter_column` 将 `version`、`created_by`、`updated_by` 设为 `nullable=False`（回填之后）。不设 `server_default`，不新增 CHECK。

**downgrade**：按逆序 `drop_column` 六列（`input_sha256`、`input_type`、`sha256`、`updated_by`、`created_by`、`version`）；不删除 `artifact_type` 枚举（`artifacts.type` 仍在使用）。

**验证**（接 Stage 2 的 N）：

```bash
cd protostar_server
DATABASE_URL=$DEV_URL ../.venv/Scripts/python.exe -m alembic upgrade head          # 退出码 0
DATABASE_URL=$DEV_URL ../.venv/Scripts/python.exe scripts/verify_005.py schema --expect-backfilled N
DATABASE_URL=$DEV_URL ../.venv/Scripts/python.exe -m alembic downgrade b2c3d4e5f6a7 # 退出码 0
DATABASE_URL=$DEV_URL ../.venv/Scripts/python.exe scripts/verify_005.py schema --absent
DATABASE_URL=$DEV_URL ../.venv/Scripts/python.exe -m alembic upgrade head          # 往返后再次退出码 0
DATABASE_URL=$DEV_URL ../.venv/Scripts/python.exe scripts/verify_005.py schema --expect-backfilled N
DATABASE_URL=$TEST_URL ../.venv/Scripts/python.exe -m alembic upgrade head          # 测试库同步到 head
```

**预期**：每次 `schema` 输出全部 `PASS` 与 `ALL PASS`；`current` 为 `c3d4e5f6a7b8 (head)`。→ SC-001。

---

## Stage 4: ORM 模型与 Pydantic Schema（FR-002、FR-005）

**文件**:
- `protostar_server/app/models/artifact.py`
- `protostar_server/app/schemas/artifacts.py`

**变更**:

`models/artifact.py` 新增映射列：`version: Mapped[int]`（Integer，NOT NULL）、`created_by: Mapped[str]`、`updated_by: Mapped[str]`（String，NOT NULL）、`sha256: Mapped[str | None]`（String(64)）、`input_type: Mapped[str | None]`（`Enum("spec","plan","tasks", name="artifact_type", create_type=False)`，沿用 `requirement.py` 对已存在枚举的 `create_type=False` 写法）、`input_sha256: Mapped[str | None]`（String(64)）。不给 `version/created_by/updated_by` 设 Python 默认值，强制所有写入显式给出。`UniqueConstraint` 不动。

`schemas/artifacts.py`：
- 定义 `Sha256 = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]`。
- `ArtifactUpsert` 新增 `sha256: Sha256 | None = None`、`input_type: str | None = None`、`input_sha256: Sha256 | None = None`（省略与 `null` 等价，FR-002 全量登记）。`sha256`/`input_sha256` 格式错误由 Pydantic 返回 422；`input_type` 故意声明为宽松的 `str`，其全部取值判断（含非枚举值如 `"foo"`）放在 Stage 5 的 `_validate_basis` 返回 400，因为 FR-004 规定「plan 的 input_type 只能为 spec；tasks 的只能为 plan，违反任一条返回 400」。
- `ArtifactResponse` 新增 `version: int`、`created_by: str`、`updated_by: str`、`sha256: str | None`、`input_type: Literal["spec","plan","tasks"] | None`、`input_sha256: str | None`。

**验证**:

```bash
cd protostar_server && DATABASE_URL=$DEV_URL ../.venv/Scripts/python.exe scripts/verify_005.py models
```

预期：`models` 子命令断言 `Artifact.__table__` 含六个新列、`ArtifactUpsert.model_fields` 含 `sha256/input_type/input_sha256`、`ArtifactResponse.model_fields` 含六个新字段、`ArtifactUpsert.model_fields["input_type"].annotation` 不是 `Literal`（即 400 路径可达），输出 `ok`，退出码 0。

---

## Stage 5: 登记路由（FR-002 ～ FR-005）

**文件**: `protostar_server/app/routers/artifacts.py`（改 `upsert_artifact`；`GET` 两个端点只受 Schema 变更影响，函数体不动）

**`upsert_artifact` 新流程**（选择与理由见 research R1–R3；保留 `_VALID_TYPES`、`get_current_user` 依赖与 201 的 `JSONResponse` 形态）：

1. **路径类型**非法 → 400（现有）。
2. **创建依据校验 `_validate_basis(artifact_type, body)`**（FR-004）：纯函数，数据库访问之前执行，违反即 `HTTPException(400)`：spec 带任一 input 字段 → 400；plan 的 `input_type` 不等于 `spec`、tasks 的不等于 `plan`（含 `"foo"` 等任何非枚举值，因 `ArtifactUpsert.input_type` 为 `str | None`，到此才判断）→ 400；`input_type` 与 `input_sha256` 一有一无 → 400。放在路由内而非 Pydantic validator，因为规则依赖路径参数，validator 只会产生 422。此后写入库的 `input_type` 只可能是 `spec`/`plan`/`None`，与 `artifact_type` 枚举兼容。
3. **需求存在性**：`select(Requirement)` 不存在 → 404（现有）。
4. **新建尝试**（同一个事务，会话内）：

   `pg_insert(Artifact).values(requirement_id, type, file_path, sha256, input_type, input_sha256, version=1, created_by=user.username, updated_by=user.username).on_conflict_do_nothing(constraint="uq_artifacts_requirement_type").returning(Artifact)`

   - 返回一行 ⇒ **本请求新建** ⇒ `commit`，响应 **201**。
   - 返回零行 ⇒ 行已存在（含并发首次登记中落败的请求）⇒ 第 5 步。
   - 判定 201/200 只依据 `RETURNING` 是否返回行，不依赖任何内部列。并发的首次登记中，数据库唯一索引保证只有一个插入成功，其余请求在 `ON CONFLICT` 处等待该事务结束后得到「冲突」，因此**不再出现 `IntegrityError`，`except IntegrityError → 409` 分支随之删除**。
5. **行锁与比较**：`select(Artifact).where(requirement_id, type).with_for_update().execution_options(populate_existing=True)`。持锁期间同一行的其他登记在此处排队（READ COMMITTED 下取到的是排在前面的事务提交后的最新行）；`populate_existing` 防止会话身份映射返回过期属性。
6. **变化判定与写入**：把请求 `(file_path, sha256, input_type, input_sha256)`（省略字段已是 `None`）与持锁读到的记录四元组比较。
   - 任一不同 ⇒ `update(Artifact).where(Artifact.id == row.id).values(file_path=…, sha256=…, input_type=…, input_sha256=…, version=Artifact.version + 1, updated_by=user.username).returning(Artifact)`；`version` 在 SQL 内自增，`created_by` 不出现在 `values` 中；`updated_at` 由列上的 `onupdate=_now` 在该 UPDATE 语句上自动刷新。该行已在本会话第 5 步的 `SELECT … FOR UPDATE` 中进入 identity map，ORM 的 `update().returning(Artifact)` 默认可能沿用旧属性而不刷新，所以这条 UPDATE 必须带 `.execution_options(populate_existing=True)` 执行（或 UPDATE 之后用带 `populate_existing=True` 的 SELECT 重读该行），再用刷新后的对象构造响应；`commit` 之后响应体的 `version`、`updated_by`、`sha256`、`updated_at` 都必须是新值。`commit`，响应 **200**。
   - 全部相同 ⇒ **不发任何 UPDATE**（所以 `onupdate` 不会触发，`updated_at` 和所有列保持不变）；`commit`（释放行锁），响应 **200** 与现有记录。
7. 200 响应走 `response_model=ArtifactResponse`；201 保持现有 `JSONResponse(..., status_code=201)`，响应体同一模型（含新字段）。

**验证**:

```bash
cd protostar_server && DATABASE_URL=$TEST_URL ../.venv/Scripts/python.exe -m pytest tests/test_artifact_metadata.py -q
cd protostar_server && DATABASE_URL=$TEST_URL ../.venv/Scripts/python.exe -m pytest tests -q --ignore=tests/test_files_endpoint.py
```

预期：Stage 1 中的 `test_artifact_metadata.py` 全部通过（RED → GREEN）；既有测试在内的整套（排除尚未实现的 files 测试）全部通过，退出码 0，其中既有用例对 `PUT /artifacts/*` 接受 `200/201` 的断言继续成立。→ US1、US2、SC-002、SC-004、FR-005 的非并发部分、SC-007 的 PUT/GET 部分。

---

## Stage 6: 文件端点（FR-006）

**文件**:
- `protostar_server/app/routers/files.py`（新建）
- `protostar_server/app/main.py`（`from app.routers import …` 增加 `files`；`app.include_router(files.router, prefix="/api/v1")`）

**`files.py` 设计**（理由见 research R5）：
- 模块级常量：`REPO_ROOT = Path(__file__).resolve().parents[3]`（`files.py` → `routers`（0）→ `app`（1）→ `protostar_server`（2）→ 仓库根（3），与 `worker.py:31` 用 `parents[2]` 定位 `protostar_server` 同一方式）；`SPECS_ROOT = (REPO_ROOT / "specs").resolve()`。处理函数在调用时引用这两个模块全局名（供 Stage 1 的 `monkeypatch` 测试替换）。不依赖工作目录，不含绝对路径字面量。
- 路由 `GET /files`，查询参数 `path: str`（必填，缺失 422），依赖 `get_current_user`（未登录 401，在处理函数之前由依赖给出）。
- 判定顺序：
  1. **403**：`target = (REPO_ROOT / path).resolve()`；`target` 不是 `SPECS_ROOT` 自身的子路径（`target.is_relative_to(SPECS_ROOT)` 为假或 `target == SPECS_ROOT`），或 `resolve` 抛 `OSError`/`ValueError`（如 NUL 字符）。`resolve()` 展开 `..` 与符号链接，所以 `specs/../.env`、`protostar_server/app/main.py`、绝对路径、指向 `specs/` 外的符号链接都得 403；先判越界后判存在，越界路径不泄露目标是否存在。
  2. **404**：`target.is_file()` 为假（不存在或为目录）。
  3. **415**：`data = target.read_bytes()`；`data.decode("utf-8")` 抛 `UnicodeDecodeError`，返回 415，不带部分内容。
  4. **200**：`Response(content=data, media_type="text/plain; charset=utf-8")`——回送原始字节，BOM 与换行不被改写，正文哈希与磁盘一致。
- 处理函数用同步 `def`（FastAPI 放入线程池），文件读取不阻塞事件循环。

**验证**:

```bash
cd protostar_server && DATABASE_URL=$TEST_URL ../.venv/Scripts/python.exe -m pytest tests/test_files_endpoint.py -q
cd protostar_server && DATABASE_URL=$TEST_URL ../.venv/Scripts/python.exe -m pytest tests -q
```

预期：`test_files_endpoint.py` 通过（若本机无符号链接权限，该用例以 `SKIPPED` 显示并在汇总行出现 `1 skipped`，需在验收记录中如实写明）；整套测试退出码 0。→ US4、SC-005（ASGI + 真实 PostgreSQL 版）。

---

## Stage 7: GUI（FR-007、FR-008）

**文件**:
- `protostar_gui/app/requirements/[id]/page.tsx`（改）
- `protostar_gui/app/requirements/[id]/ArtifactVersions.tsx`（新建）

**`page.tsx`**（理由见 research R6）：改为 `'use client'`；用 `next/navigation` 的 `useParams()` 取 `id`；`useEffect` 内 `fetch(`${SERVER_URL}/requirements/${id}`, { credentials: 'include' })`（与 `app/approvals/page.tsx` 同一方式，`SERVER_URL` 来自 `lib/api`）；`useState` 保存 `req` / `status`，失败显示 `需求未找到 (<status>)`，加载中显示占位；现有字段表格（ID、编号、标题、范围、类型、优先级、状态、创建时间）与 `TYPE_LABELS`/`PRIORITY_CLASS` 原样保留；表格之后渲染 `<ArtifactVersions requirementId={req.id} />`。

**`ArtifactVersions.tsx`**（`'use client'`，prop `requirementId: string`）：
- 挂载时 `fetch(`${SERVER_URL}/artifacts?requirement_id=${requirementId}`, { credentials: 'include' })`；非 2xx 显示 `产物加载失败 (<status>)`。
- 固定 `['spec','plan','tasks']` 三行，按 `type` 从返回数组取记录；列：类型、版本、SHA（`sha256` 前 12 位，空显示「—」）、作者（`updated_by`）、首次登记人（`created_by`）、更新时间（`updated_at` 原样 ISO 字符串，便于与 API 响应逐字比对）、创建依据；无记录的类型整行显示「未登记」。
- 创建依据列：`input_type` 为空显示「—」；否则显示 `<input_type> <input_sha256 前 12 位>`，并当 `byType[art.input_type]?.sha256 !== art.input_sha256`（上一层未登记或哈希不同均算不同）时在旁追加「依据版本已更新」。
- 点击已登记行（类型单元格用 `<button type="button">` 保证键盘可达，行 `onClick` 同样触发）：`fetch(`${SERVER_URL}/files?path=${encodeURIComponent(file_path)}`, { credentials: 'include' })`，`res.text()` 以 React 文本放入 `<pre>`（`white-space: pre-wrap`，`font-family: var(--font-mono)`）；不渲染 Markdown、不使用 `dangerouslySetInnerHTML`；非 200 显示 `无法打开原文 (<status>)`；连续点击时丢弃过期响应。
- 样式只用 `globals.css` 中已有的 CSS 变量（`--text`、`--text-muted`、`--border`、`--surface-inset`、`--font-mono`、`--accent-dark`、`--error` 等）与现有 `badge`、`table`、`nm-card` 类，不写字面颜色值。

**验证 A（类型检查）**:

```bash
cd protostar_gui && node_modules/.bin/tsc --noEmit
```

预期退出码 0、无输出（基线 2026-11-17 实测同为退出码 0）。

**验证 B（实际浏览器；前提见 Stage 8）**：页面只能在 `http://127.0.0.1:3000` 上验证（research R7：登录 cookie 是 `SameSite=Strict`，GUI 的 `SERVER_URL` 缺省为 `http://127.0.0.1:8000/api/v1`，只有同为 `127.0.0.1` 才是同站点；不扩大 CORS 白名单、不改 `SERVER_URL`）。步骤与预期放在 Stage 8 的 SC-006 验收中执行，因为它依赖运行中的 server 与已登记数据。

---

## Stage 8: 端到端验收（SC-001 ～ SC-007）

**前提**：先 `tsc`、pytest 全绿；执行「验证环境」E1–E3；Stage 3 已把 dev 库迁到 head。

**8.1 启动 server**（使用仓库已有脚本；它会再次执行 `alembic upgrade head` 与 seed，且监听 `127.0.0.1:8000`）：

`bootstrap_server.py` 用 `os.environ.setdefault("DATABASE_URL", db_uri)`，shell 里若已有 `DATABASE_URL`（例如从 `.env` 导出的非本机库）就会直接使用它，005 迁移与 seed 会落到那个库。所以先 `unset`：

```bash
unset DATABASE_URL
.venv/Scripts/python.exe bootstrap_server.py        # 后台常驻；日志出现 "uvicorn on http://127.0.0.1:8000"
```

预期：bootstrap 输出中的 `DATABASE_URL=` 行，其主机**必须是 `127.0.0.1`**（库名 `protostar_dev`）；不满足则**立即停止**（结束本次启动的进程），不继续 8.2 之后的步骤，并在 `acceptance.md` 记录。日志出现 `uvicorn on http://127.0.0.1:8000` 后，`GET http://127.0.0.1:8000/api/v1/health` 返回 200、`db` 为 `ok`。

**8.2 SC-007（002–004 调用方式不回归）**：

```bash
unset DATABASE_URL
.venv/Scripts/python.exe e2e_acceptance.py
```

（`e2e_acceptance.py` 的 `_database_uri()` 同样优先读环境变量 `DATABASE_URL`，所以这里也先 `unset`，使其走本机 pgserver 句柄；它自身只允许对本机库执行清理。）预期：末行 `ALL PASS`，其中 `PUT /artifacts/{spec,plan,tasks} → 201` 三项 `PASS`（该脚本只带 `requirement_id` 与 `file_path`，且会清空并重建 dev 库业务数据）。再由 Stage 5 pytest 中的 GET 字段断言补足「GET 响应包含新字段」。

**8.3 SC-003 并发（真实并发脚本）**：

```bash
cd protostar_server && DATABASE_URL=$DEV_URL ../.venv/Scripts/python.exe scripts/verify_005.py reset
cd protostar_server && ../.venv/Scripts/python.exe scripts/verify_005.py concurrency
```

预期：`reset` 输出各表 `cleared …`；`concurrency` 输出 `PASS  已存在行 5 个并发登记全部 200`、`PASS  已存在行 version == 起始值 + 5`、`PASS  首次并发登记状态码为 1×201 + 4×200，无 409`、`PASS  首次并发登记最终 version == 5` 与 `ALL PASS`，退出码 0。（并发脚本依赖 `reset` 后 plan 尚未登记；重复运行会因前置条件不满足以退出码 2 结束，需再次 `reset`。）

**8.4 SC-005（真实 HTTP）**：

```bash
cd protostar_server && ../.venv/Scripts/python.exe scripts/verify_005.py files
```

预期：`PASS` 行覆盖 200 且正文 SHA-256 等于磁盘文件、无 cookie 401、`specs/../.env` 与 `protostar_server/app/main.py` 为 403、不存在的 specs 文件为 404；末行 `ALL PASS`。

**8.5 SC-006（实际浏览器）**：

**前置检查（页面服务归属）**：先确认 `127.0.0.1:3000` 上监听的是本项目 GUI，再复用；不是则停止并报告：

```bash
netstat -ano | grep ":3000 " | grep LISTENING     # 记录监听进程 PID（写入 acceptance.md）
curl -s http://127.0.0.1:3000/ | grep -o "<title>[^<]*</title>"   # 预期含 Protostar（layout.tsx 的 metadata.title = 'Protostar'）
```

预期：有且仅有来自本项目 `protostar_gui` 的监听（`<title>Protostar</title>`，进程命令行可用 `ps`/`tasklist` 核对工作目录为本仓 `protostar_gui`）。若 3000 无监听，则 `cd protostar_gui && npm run dev` 自行启动并记录该 PID（收尾时只停止它）；若监听的不是本项目 GUI（标题不符或工作目录不符），**停止并报告**，不自行结束他人进程，不改 CORS 白名单，不换端口。

**准备数据**：

```bash
cd protostar_server && ../.venv/Scripts/python.exe scripts/verify_005.py register    # 输出需求 ID 与 spec/plan 的登记 JSON；记下需求 ID
```

**页面验证脚本**：`protostar_gui/scripts/verify_005_ui.mjs`（Stage 1 新建，Node ESM，`import { chromium } from 'playwright'`，依赖来自 `protostar_gui/package.json` 的 devDependencies，从 `protostar_gui/node_modules` 解析；不依赖不入库的仓库根 `package.json`）。脚本用 `import.meta.url` 定位自身目录，仓库根为其上两级，据此读取 `specs/005-spec-product-metadata/spec.md` 并把截图写到仓库根下 `docs/temp/ui-shots/`，不依赖工作目录之外的相对路径。运行（在 `protostar_gui/` 下；`ADMIN_PASSWORD` 取自 E1 已导出的环境变量；第二个参数 `<phase>` 为 `initial` 或 `after-bump`；`bump-spec` 在仓库根调用）：

```bash
cd protostar_gui && node scripts/verify_005_ui.mjs <需求ID> initial
cd .. && .venv/Scripts/python.exe protostar_server/scripts/verify_005.py bump-spec
cd protostar_gui && node scripts/verify_005_ui.mjs <需求ID> after-bump
```

脚本流程（`chromium.launch()` 无头；`PASS  <名称>` / `FAIL  <名称>`、末行 `ALL PASS`，失败退出码 1，输出风格同 `verify_005.py`）：
1. `page.goto('http://127.0.0.1:3000/login')`，填入 `admin` 与 `ADMIN_PASSWORD`，提交，等待跳转；origin 固定为 `127.0.0.1:3000`（research R7）。
2. `page.goto('http://127.0.0.1:3000/requirements/<需求ID>')`，等待「产物版本」区块出现。
3. `page.evaluate` 在页面内 `fetch('http://127.0.0.1:8000/api/v1/artifacts?requirement_id=<需求ID>', { credentials: 'include' })` 取得 API JSON，同一次 `evaluate` 读取三行表格文本，逐字段比较。

`initial` 阶段预期：
1. 需求字段（ID、编号、标题、范围、类型、优先级、状态、创建时间）正常显示，页面不含「需求未找到」（FR-008）。
2. 三行：spec、plan 行的版本、SHA 前 12 位、作者（`updated_by`）、首次登记人（`created_by`）、更新时间（`updated_at` 原样）、创建依据与 API JSON 逐字段一致；tasks 行文本为「未登记」；plan 行创建依据为 `spec <input_sha256 前 12 位>`，且**不含**「依据版本已更新」。
3. 点击 spec 行：`<pre>` 文本经页内 `crypto.subtle.digest('SHA-256', new TextEncoder().encode(text))` 得到的哈希，等于脚本在 Node 端对磁盘 `specs/005-spec-product-metadata/spec.md` 计算的 SHA-256（`res.text()` 会去掉 UTF-8 BOM；该文件无 BOM，已用 `od` 核对文件头为 `# F`）。
4. 截图 `docs/temp/ui-shots/005-initial.png`（`docs/temp/` 已被 `.gitignore` 忽略，截图只作留证，不作为通过判据；判据是上面的数据比较）。

`after-bump` 阶段预期：刷新后 plan 行创建依据旁出现「依据版本已更新」，spec 行版本比 `initial` 大 1（US3 场景 2）；截图 `docs/temp/ui-shots/005-after-bump.png`。

若 Playwright 的 chromium 缺失（`chromium.launch` 报可执行文件不存在），按环境依赖不可用单独记录，不得改用模拟页面输出。

**8.6 收尾**：停止本阶段启动的 `bootstrap_server.py` 与 `npm run dev` 进程（仅停止自己启动的）；`git status --porcelain` 的变更限于本 plan「Source Code」列出的文件（及 `specs/005-spec-product-metadata/` 下文档）。005 迁移只在本机 pgserver 的 `protostar_dev` / `protostar_test` 上执行与验证；`.env` 中 `DATABASE_URL` 指向的非本机 PostgreSQL（003/004 验收所用的库）**不执行** 005 迁移，对该库执行迁移与提交、合入、发布并列，需 HumanMiao 单独授权。**不提交、不合入、不改版本号**——提交、合入与 `0.4.0` 发布各自需要 HumanMiao 单独授权。全部验收输出按「验证环境」中的留证约定记入 `specs/005-spec-product-metadata/checklists/acceptance.md`。

---

## FR/SC 覆盖

| 需求/标准 | 实现 Stage | 验证 Stage |
|---|---|---|
| FR-001 新增六列、存量回填后 NOT NULL、唯一约束不变 | Stage 3 | Stage 3（`schema`）、Stage 2 |
| FR-002 PUT 新增可选字段、64 位小写十六进制、全量登记（省略即空） | Stage 4（Schema）、Stage 5（省略视为 None 比较） | Stage 5（pytest 的 422 与「只带 file_path」用例） |
| FR-003 版本规则、201/200、无变化不改列、并发串行、并发首次登记无 409 | Stage 5（`ON CONFLICT DO NOTHING` + `FOR UPDATE` + `version = version + 1`） | Stage 5（pytest）、Stage 8.3（真实并发） |
| FR-004 创建依据规则、违反 400 | Stage 5（`_validate_basis`） | Stage 5（pytest） |
| FR-005 响应与两个 GET 含新字段 | Stage 4 | Stage 5（pytest）、Stage 8.5 |
| FR-006 `GET /files`（401/403/404/415/200，仓库根由源码位置推导） | Stage 6 | Stage 6（pytest，含 415 与符号链接）、Stage 8.4 |
| FR-007 「产物版本」区块与行为 | Stage 7（`ArtifactVersions.tsx`） | Stage 7（`tsc`）、Stage 8.5 |
| FR-008 详情页浏览器带 cookie 取需求 | Stage 7（`page.tsx`） | Stage 8.5 |
| SC-001 迁移与存量回填 | Stage 3 | Stage 2、Stage 3 |
| SC-002 版本 / 作者 / 无变化 / 只带 file_path | Stage 5 | Stage 5 |
| SC-003 并发（已存在行 + 并发首次） | Stage 5 | Stage 8.3 |
| SC-004 创建依据 | Stage 5 | Stage 5 |
| SC-005 文件端点 | Stage 6 | Stage 6、Stage 8.4 |
| SC-006 页面与 API 一致、原文一致 | Stage 7 | Stage 8.5 |
| SC-007 旧调用方式不回归 | Stage 5（不改变请求必填字段） | Stage 5（pytest）、Stage 8.2（`e2e_acceptance.py`） |
