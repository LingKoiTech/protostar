# Tasks: spec／plan／tasks 产物登记、版本与生成来源

**Branch**: `005-spec-product-metadata` | **Date**: 2026-11-17
**Input**: `specs/005-spec-product-metadata/plan.md`（批准 SHA-256 `aa360009c21aba72187c5aa534f444becedf15ca5711bf3248250682bbf9fd20`）；`spec.md`（批准 SHA-256 `00bebd20c4b59806d8b4cea08f72d86f94624531916c40d531eb0d91f81f4a91`）
**Status**: 待审批。本文件是任务分解产物；不批准任何代码实施、合入或发布。任务只有在批准栏被人类填写后，才可作为启动运行的输入。

---

## 批准栏

| 字段 | 内容 |
|---|---|
| 批准人 | |
| 批准日期 | |
| 批准范围 | |
| 批准依据 | |

---

## 通用约束（适用于每个任务，原样取自已批准 plan）

- **库范围**：005 迁移与验证只在本机 pgserver 的 `protostar_dev` / `protostar_test` 上执行。`.env` 中 `DATABASE_URL` 指向的非本机 PostgreSQL（003/004 验收所用的库）**不执行** 005 迁移；对该库执行迁移，与提交、合入、发布并列，需 HumanMiao 单独授权。
- **DATABASE_URL**：启动服务（`bootstrap_server.py`）与运行 `e2e_acceptance.py` 前先 `unset DATABASE_URL`，并核对实际连接主机为 `127.0.0.1`；不满足立即停止并记录。不得把 `.env` 的 `DATABASE_URL` 载入 shell；E1 只载入 `ADMIN_PASSWORD`、`SECRET_KEY`、`WORKER_BEARER_TOKEN` 三个变量，取值不写入任何文件。后文 `$DEV_URL` / `$TEST_URL` 由 E2 的 `eval` 载入；新开 shell 须重新执行 E1–E3。
- **不内联长脚本**：数据库检查、并发与文件端点验证统一走 `protostar_server/scripts/verify_005.py` 子命令；页面验证走 `protostar_gui/scripts/verify_005_ui.mjs`。本机无 psql，数据库检查全部走 `.venv/Scripts/python.exe`。
- **页面验证**：只在 `http://127.0.0.1:3000` 上进行；验证前确认 3000 端口是本项目 `protostar_gui`，不是则停止并报告，不结束他人进程、不改 CORS 白名单、不换端口。
- **收尾**：不提交（不 `git add` / `git commit`）、不合入、不改版本号；提交、合入与 `0.4.0` 发布各自需要 HumanMiao 单独授权。
- **留证**：每个任务的 Cmd 输出（含 RED/GREEN、退出码、环境不可用/权限不足/产品缺陷的分别说明）记入 `specs/005-spec-product-metadata/checklists/acceptance.md`（T001 创建，之后只追加）。每条记录含输入条件、命令、退出码与结果（constitution IV）。需要留证的任务都有明确的「**记录**」步骤：用文件编辑工具把**真实命令输出原文**与退出码追加进 acceptance.md（不改写、不摘要成「通过」，不用程序化方式生成）；该步骤完成才算该任务完成。
- **批准记录不属于本批任务**：`specs/005-spec-product-metadata/checklists/` 下的批准文件（`spec-decision.md`、`plan-decision.md` 及今后的 `tasks-decision.md`）由主线程编写，任何任务都不得创建、修改或补写；任务只写 `acceptance.md`。
- **证据时效**：dev 库的存量行状态只在当时存在（T019 起的服务启动、T020 的 `e2e_acceptance.py` 会清空 artifacts 与 requirements），所以 SC-001 的回填证据必须在 T013 验证完成后、T020 之前立即记录（见 T013「记录」）。
- **单写者**：同一文件同时只有一个写入者；多个任务写同一文件时严格按 Depends on 顺序执行，不并行。
- **Test-First**：T003–T010 为验证资产，T011 确认其在实现之前失败（RED）；T013 起才写实现。
- **路径与工作目录**：每个 Cmd 块都保证「从仓库根逐行（或整块）执行」成立：需要切换目录时，要么用子 shell `( cd <目录> && … )` 包住单行，要么用多行子 shell 块（`(` 换行、第一行单独 `cd <目录>`、后续命令按该目录写相对路径、`)` 收尾）；不得在同一个 shell 里连续多行各自以 `cd <目录> && …` 开头（第二行会在已切换的目录里再 cd 而失败）。未写 `cd` 的命令均从仓库根执行；`verify_005.py` 在仓库根写 `.venv/Scripts/python.exe protostar_server/scripts/verify_005.py …`，在 `protostar_server/` 下写 `../.venv/Scripts/python.exe scripts/verify_005.py …`。

**验证环境 E1–E3**（T003 起各任务共用；E1 取值来自 `.env` 对应三行，不写入任何文件）：

```bash
# E1
export ADMIN_PASSWORD=... SECRET_KEY=... WORKER_BEARER_TOKEN=...
# E2
eval "$(.venv/Scripts/python.exe protostar_server/scripts/verify_005.py db-urls)"
# E3
.venv/Scripts/python.exe protostar_server/scripts/verify_005.py create-test-db
```

---

## Phase 1 — Stage 1：先写验证资产（Test-First，应先失败）

## T001 — 创建验收留证文件骨架

**Story**: Stage 1（留证约定）；constitution IV
**Depends on**: —
**Files**:
- `specs/005-spec-product-metadata/checklists/acceptance.md`（新建）

**变更**:
- 新建文件，写明标题、对应 spec/plan/tasks 路径，以及记录格式：每条含「任务编号、输入条件、命令、退出码、结果、分类（通过／环境依赖不可用／权限不足／产品缺陷）」。
- 记录格式还须含「记录时间（本机时间，取自 `date` 输出）」，供 T013 的回填证据与 T012 的 N 值对应当时的 dev 库状态。
- 不预填任何通过结论；不写批准人、批准日期等批准字段。本任务及后续任务不得触碰 `checklists/` 下其他文件。

**Cmd**:
```bash
ls specs/005-spec-product-metadata/checklists/
```

**Verify**: 输出含 `acceptance.md`；文件中没有任何已填的通过结论或批准栏内容。

---

## T002 — 声明 Playwright devDependency（`playwright@1.65.0`）

**Story**: Stage 1（Playwright 依赖）；SC-006、FR-007、FR-008 的验证前提
**Depends on**: T001
**Files**:
- `protostar_gui/package.json`（改）
- `protostar_gui/package-lock.json`（改，随 npm install 更新）

**变更**:
- 在 `protostar_gui/` 下用 npm 安装，使依赖随 `protostar_gui/package.json` 入库、`package-lock.json` 同步（本机已装 1.65.0，保持一致）；只安装 npm 包，不下载浏览器；不改 `next`、`react` 等既有依赖的声明版本。

**Cmd**:
```bash
(
cd protostar_gui
npm install --save-dev --save-exact playwright@1.65.0
npx playwright --version
git diff -- package.json
node_modules/.bin/tsc --noEmit
)
```

**Verify**: `npm install` 退出码 0；`npx playwright --version` 输出 `Version 1.65.0`；`git diff -- package.json` 只在 `devDependencies` 增加一行 `"playwright": "1.65.0"`，`package-lock.json` 随之更新；`tsc --noEmit` 退出码仍为 0。

**记录**: 把四条命令的输出原文与退出码追加进 `checklists/acceptance.md`，标题「Stage 1 Playwright 依赖」。

---

## T003 — `verify_005.py`：环境与基础子命令（db-urls、create-test-db、count、reset）

**Story**: Stage 1（验证环境 E2/E3）；SC-001、SC-003 的支撑
**Depends on**: T001
**Files**:
- `protostar_server/scripts/verify_005.py`（新建）

**变更**:
- 命令行子命令脚手架；输出沿用 `e2e_acceptance.py` 的 `PASS  <名称>` / `FAIL  <名称>` 与末行 `ALL PASS`，任一检查失败退出码 1；用 `httpx` 与同步 `psycopg`（均已在 `.venv`）；不新增依赖、不写绝对路径字面量：pgserver 数据目录不在新脚本里重复定义，统一复用 `e2e_acceptance.PGDATA`（`e2e_acceptance.py` 第 24 行已定义，`bootstrap_server.py` 第 18 行同值）。`verify_005.py` 在仓库根下经 `sys.path` 引入 `e2e_acceptance`（`reset` 已需要它）；该模块导入时会检查环境变量 `ADMIN_PASSWORD`（其第 29–31 行，缺失即退出码 1），所以 `verify_005.py` 的所有子命令（含 `db-urls`、`create-test-db`）都以 E1 已执行为前提。
- `db-urls`：不读 `DATABASE_URL`；以 `pgserver.get_server(e2e_acceptance.PGDATA, cleanup_mode=None)` 取本机 pgserver 地址，向 stdout 只打印两行 `export DEV_URL=…/protostar_dev`、`export TEST_URL=…/protostar_test`（scheme 为 `postgresql+psycopg://`）；主机不是 `127.0.0.1` 时以退出码 1 结束、不打印 export 行。
- `create-test-db`：连本机 pgserver 的 `postgres` 库执行 `CREATE DATABASE protostar_test`；输出 `created`，已存在（`DuplicateDatabase`）输出 `exists`；其他错误如实报错、退出码 1。
- `count`：读 `DATABASE_URL`，打印 `artifacts rows: N`。
- `reset`：仅当 `DATABASE_URL` 主机为 `127.0.0.1`/`localhost` 时，复用 `e2e_acceptance.cleanup_database()` 清空 dev 库业务表（仓库根下 `sys.path` 引入，不复制清理逻辑）。

**Cmd**（**前置：E1 已执行**——`ADMIN_PASSWORD` 等三个变量已导出，否则导入 `e2e_acceptance` 即以退出码 1 结束；`reset` 在此不运行，留到 T021，避免清掉 T012 要记录的存量行）:
```bash
.venv/Scripts/python.exe protostar_server/scripts/verify_005.py db-urls
eval "$(.venv/Scripts/python.exe protostar_server/scripts/verify_005.py db-urls)"
echo "$DEV_URL" "$TEST_URL"
.venv/Scripts/python.exe protostar_server/scripts/verify_005.py create-test-db
```

**Verify**: `db-urls` 只向 stdout 打印两行 `export DEV_URL=postgresql+psycopg://…/protostar_dev` 与 `export TEST_URL=postgresql+psycopg://…/protostar_test`，两个地址的主机都是 `127.0.0.1`；`echo` 与之一致；`create-test-db` 输出 `created` 或 `exists`。`count`、`reset` 的真实运行分别在 T012、T021 验证。

---

## T004 — `verify_005.py`：schema 与 models 子命令

**Story**: Stage 1；FR-001、SC-001（schema）；FR-002、FR-005（models）
**Depends on**: T003
**Files**:
- `protostar_server/scripts/verify_005.py`（改）

**变更**:
- `schema [--expect-backfilled N 或 --absent]`：查 `information_schema.columns`：六列存在及类型、`version/created_by/updated_by` NOT NULL、其余可空、`uq_artifacts_requirement_type` 仍在；`--expect-backfilled N` 要求有 N 行且全部 `version=1`、`created_by=updated_by='unrecorded'`、`sha256/input_type/input_sha256` 为空；`--absent` 要求六列都不存在（downgrade 后）。
- `models`：导入 `app.models.artifact` 与 `app.schemas.artifacts`，断言 `Artifact.__table__` 含六个新列、`ArtifactUpsert.model_fields` 含 `sha256/input_type/input_sha256`、`ArtifactResponse.model_fields` 含六个新字段、`ArtifactUpsert.model_fields["input_type"].annotation` 不是 `Literal`；输出 `ok`（需要 `DATABASE_URL` 仅为满足 `app.database` 导入）。

**Cmd**（T014 之前模型尚无新列，本命令应失败，作为该子命令能检出缺失的 RED 证据）:
```bash
( cd protostar_server && DATABASE_URL=$DEV_URL ../.venv/Scripts/python.exe scripts/verify_005.py models )
```

**Verify**: T014 之前运行：退出码 1、输出指出新列/字段缺失（RED，留证）；`schema` 的真实运行在 T013 验证（`--expect-backfilled N` / `--absent`）；`models` 的 GREEN 在 T014。

---

## T005 — `verify_005.py`：concurrency 子命令（SC-003）

**Story**: Stage 1；FR-003、SC-003
**Depends on**: T004
**Files**:
- `protostar_server/scripts/verify_005.py`（改）

**变更**（真实 HTTP 到 `127.0.0.1:8000`，`httpx.AsyncClient` + `asyncio.gather`，5 个请求用同一个 `asyncio.Event` 同时放行，每个请求自带独立的随机 64 位小写十六进制 sha256；各请求使用同一登录 cookie）：
1. 取（无则创建）需求；`spec` 先登记一次（201 或 200 均可），读取起始 `version=v0`；`gather` 5 个 spec 登记 → 断言 5 个都是 200、`GET` 回读 `version == v0 + 5`。
2. 断言 `plan` 对该需求尚未登记（`GET /artifacts/plan` 为 404；否则打印「前置条件不满足：请先 reset」并以退出码 2 结束）；`gather` 5 个 plan 登记 → 断言状态码集合为 1 个 201 + 4 个 200、无 409、回读 `version == 5`。
3. 输出五个状态码与两个最终版本号；PASS 文案：`已存在行 5 个并发登记全部 200`、`已存在行 version == 起始值 + 5`、`首次并发登记状态码为 1×201 + 4×200，无 409`、`首次并发登记最终 version == 5`。

**Cmd**: 无可在实现前独立运行的命令（需运行中的 server 与已实现的 PUT）；真实运行在 T021。

**Verify**: 子命令名、步骤、PASS 文案、退出码约定（失败 1，前置不满足 2）与上述 plan Stage 1 描述逐项一致（人工对照）；真实运行验证见 T021。

---

## T006 — `verify_005.py`：register、bump-spec、files 子命令

**Story**: Stage 1；SC-005（files）；SC-006、US3（register、bump-spec）
**Depends on**: T005
**Files**:
- `protostar_server/scripts/verify_005.py`（改）

**变更**:
- `register`：登录；取（无则创建）需求；以磁盘文件的真实 SHA-256 登记 spec（`specs/005-spec-product-metadata/spec.md`），再登记 plan（`plan.md`，`input_type=spec`、`input_sha256=` spec 的哈希）；打印需求 ID 与两条登记的 JSON。
- `bump-spec`：以一个新的随机 sha256 重新登记 spec，使 plan 的依据过期（US3 场景 2）。
- `files`：SC-005 的真实 HTTP 版：200 且正文哈希等于磁盘文件、无 cookie 401、`params={"path": "specs/../.env"}` 与 `protostar_server/app/main.py` 403、不存在文件 404。

**Cmd**: 无可在实现前独立运行的命令（需运行中的 server）；真实运行在 T022（files）与 T023（register、bump-spec）。

**Verify**: 子命令名与行为与 plan Stage 1 表逐项一致（人工对照）；`files` 的 `PASS` 行覆盖 200+哈希、401、两条 403、404；真实运行验证见 T022、T023。

---

## T007 — 页面验证脚本 `verify_005_ui.mjs`

**Story**: Stage 1；FR-007、FR-008、SC-006、US3
**Depends on**: T002
**Files**:
- `protostar_gui/scripts/verify_005_ui.mjs`（新建）

**变更**（Node ESM，`import { chromium } from 'playwright'`，依赖来自 `protostar_gui/package.json` 的 devDependencies；不依赖不入库的仓库根 `package.json`）:
- 用 `import.meta.url` 定位自身目录，仓库根为其上两级；据此读取 `specs/005-spec-product-metadata/spec.md`，并把截图写到仓库根下 `docs/temp/ui-shots/`（`docs/temp/` 已被 `.gitignore` 忽略）。
- 参数：`<需求ID> <phase>`，`phase` 为 `initial` 或 `after-bump`；`ADMIN_PASSWORD` 取自环境变量。`chromium.launch()` 无头；输出 `PASS  <名称>` / `FAIL  <名称>`、末行 `ALL PASS`，失败退出码 1。
- 流程：(1) `page.goto('http://127.0.0.1:3000/login')`，填入 `admin` 与 `ADMIN_PASSWORD`，提交，等待跳转；origin 固定 `127.0.0.1:3000`。(2) `page.goto('http://127.0.0.1:3000/requirements/<需求ID>')`，等待「产物版本」区块出现。(3) `page.evaluate` 在页面内 `fetch('http://127.0.0.1:8000/api/v1/artifacts?requirement_id=<需求ID>', { credentials: 'include' })` 取得 API JSON，同一次 `evaluate` 读取三行表格文本，逐字段比较。
- `initial` 判据：(a) 需求字段（ID、编号、标题、范围、类型、优先级、状态、创建时间）正常显示，页面不含「需求未找到」；(b) spec、plan 行的版本、SHA 前 12 位、作者（`updated_by`）、首次登记人（`created_by`）、更新时间（`updated_at` 原样）、创建依据与 API JSON 逐字段一致，tasks 行文本为「未登记」，plan 行创建依据为 `spec <input_sha256 前 12 位>` 且不含「依据版本已更新」；(c) 点击 spec 行，`<pre>` 文本经页内 `crypto.subtle.digest('SHA-256', new TextEncoder().encode(text))` 得到的哈希等于 Node 端对磁盘 spec.md 计算的 SHA-256；(d) 截图 `docs/temp/ui-shots/005-initial.png`（仅留证，不作判据）。
- `after-bump` 判据：刷新后 plan 行创建依据旁出现「依据版本已更新」，spec 行版本比 `initial` 大 1；截图 `docs/temp/ui-shots/005-after-bump.png`。
- 若 chromium 缺失（`chromium.launch` 报可执行文件不存在），按环境依赖不可用单独记录并退出非 0，不得改用模拟页面输出。

**Cmd**: 无可在实现前独立运行的命令（需运行中的 server、GUI 与已登记数据）；真实运行在 T023。

**Verify**: 脚本不含绝对路径字面量、不依赖仓库根 `package.json`；参数、判据、截图路径与 plan 8.5 逐项一致（人工对照）；真实运行验证见 T023。

---

## T008 — `test_artifact_metadata.py`（一）：US1 版本与作者、响应与 GET 字段、旧调用方式、404

**Story**: Stage 1；US1、FR-003、FR-005、SC-002、SC-007
**Depends on**: T003
**Files**:
- `protostar_server/tests/test_artifact_metadata.py`（新建）

**变更**（复用 `conftest.py` 的 `client`、`session_cookie`、`active_requirement`、`db` 夹具；第二操作者 bob 在测试内通过 `db` 夹具插入 `LocalUser` 后用 `/auth/login` 取 cookie）:
1. US1 / SC-002：alice 以 sha256=A 首次登记 → 201、`version=1`、`created_by=updated_by=alice`；bob 以 B 再登记 → 200、`version=2`、`created_by=alice`、`updated_by=bob`、`sha256=B`；bob 以同样 `file_path`/`sha256` 再登记 → 200、`version=2`，且 `updated_at` 与上一响应逐字相同；随后只带 `file_path` 再登记 → 200、`sha256` 为 null、`version=3`。每个 PUT 都断言**响应体本身**的 `version`、`updated_by`、`sha256`、`updated_at` 等于新值（不只断言随后 `GET` 回读），以覆盖 identity map 带出旧属性的风险。
2. FR-005：`GET /artifacts?requirement_id=` 与 `GET /artifacts/{type}` 响应含六个新字段。
3. SC-007：只带 `requirement_id`、`file_path` 的 PUT 首次 201、相同请求再次 200 且 version 不变。
4. 404：需求不存在 → 404；类型非法 → 400（现有行为不回归）。

**Cmd**: 同 T011 的 RED 命令（本任务不单独运行，避免在测试库未迁移时产生与 RED 无关的失败）。

**Verify**: 文件可被 pytest 收集；用例覆盖上述 4 组且每个 PUT 断言响应体；RED 结果见 T011。

---

## T009 — `test_artifact_metadata.py`（二）：US2 创建依据与格式校验（400 / 422）

**Story**: Stage 1；US2、FR-002、FR-004、SC-004
**Depends on**: T008
**Files**:
- `protostar_server/tests/test_artifact_metadata.py`（改）

**变更**:
1. US2 / SC-004：spec 已登记（sha256=S）后，plan 带 `input_type=spec`、`input_sha256=S` → 成功并经 `GET /artifacts/plan` 原样读回；以下各例均返回 400，且 `GET` 回读记录与请求前逐字段一致：spec 带 input 字段、tasks 带 `input_type=spec`、plan 带 `input_type="plan"`、plan 带 `input_type="foo"`（非枚举值同样属于违反）、只带 `input_type` 不带 `input_sha256`（及相反）。
2. 格式与缺字段（422）：`sha256` 为 63 位、含大写、带尾随 `\n`，`input_sha256` 同类错误，以及缺少 `requirement_id` 或 `file_path`，各返回 422。`input_type` 的任何取值问题都不在此列，一律 400。

**Cmd**: 同 T011 的 RED 命令。

**Verify**: 文件可被 pytest 收集；400 各例都断言回读记录不变；422 各例覆盖 63 位、大写、尾随换行、`input_sha256` 同类错误与缺字段；RED 结果见 T011。

---

## T010 — `test_files_endpoint.py`：`GET /files` 全分支（SC-005）

**Story**: Stage 1；US4、FR-006、SC-005
**Depends on**: T003
**Files**:
- `protostar_server/tests/test_files_endpoint.py`（新建）

**变更**:
- 对 `GET /api/v1/files`：未登录 401；已登录读 `specs/005-spec-product-metadata/spec.md` → 200，`sha256(response.content)` 等于磁盘文件 SHA-256；`specs/../.env`、`protostar_server/app/main.py`、绝对路径 → 403；`specs/` 下不存在的文件 → 404；指向目录 → 404；缺 `path` → 422。
- 用 `monkeypatch` 把 `app.routers.files.REPO_ROOT` / `SPECS_ROOT` 指到 `tmp_path`：非 UTF-8 文件 → 415 且响应体不含部分内容；`tmp_path/specs` 内指向 `tmp_path` 外文件的符号链接 → 403（`os.symlink` 在本机无权限时 `pytest.skip` 并在输出中可见，不算通过）。
- 因此 T016 的 `files.py` 必须在调用时读取模块级 `REPO_ROOT` / `SPECS_ROOT`。

**Cmd**: 同 T011 的 RED 命令。

**Verify**: 文件可被 pytest 收集；覆盖上述全部分支；RED 结果见 T011（此时 `/files` 返回 404 等）。

---

## T011 — RED：确认新增测试在实现之前失败，基线未破坏

**Story**: Stage 1（验证 RED）；constitution IV Test-First
**Depends on**: T008、T009、T010
**Files**: 无变更（RED 输出记入 `checklists/acceptance.md`）

**变更**: 无。测试库须先迁到当时的 head（此时仍是 `b2c3d4e5f6a7`），再运行测试。

**Cmd**:
```bash
(
cd protostar_server
DATABASE_URL=$TEST_URL ../.venv/Scripts/python.exe -m alembic upgrade head
DATABASE_URL=$TEST_URL ../.venv/Scripts/python.exe -m pytest tests/test_artifact_metadata.py tests/test_files_endpoint.py -q
DATABASE_URL=$TEST_URL ../.venv/Scripts/python.exe -m pytest tests/test_constraints.py -q
)
```

**Verify**: `alembic upgrade head` 退出码 0；第二条新增测试失败（响应无 `version` 字段、`/files` 返回 404 等），退出码非 0；第三条既有用例（`test_constraints.py`，6 个测试函数）仍通过，证明基线未破坏。此后不得修改实现之前就让这些测试通过。

**记录**: 把上述三条命令的完整输出原文与各自退出码追加进 `checklists/acceptance.md`，标题「Stage 1 RED」；须出现新增测试的失败汇总行（`failed`）与 `test_constraints.py` 的通过汇总行。

---

## Phase 2 — Stage 2：迁移前基线与存量行快照

## T012 — dev 库迁移前基线与存量行数 N

**Story**: Stage 2；SC-001（存量回填的前提）
**Depends on**: T003（须在 T013 之前完成）
**Files**: 无变更（记录 N 到 `checklists/acceptance.md`）

**变更**:
- 把 dev 库升到 `b2c3d4e5f6a7`，记录 `count` 的 N（后续 T013 用）。2026-11-17 探测到 dev 库 alembic 版本为 `9205120d3abe`、artifacts 3 行，若实际不同以输出为准。
- N=0 时，先用 e2e 流程之外的方式造一行存量数据——在本任务用旧代码 `PUT /artifacts/spec` 登记（启动服务用 T019 的 Cmd：`unset DATABASE_URL`，`nohup … bootstrap_server.py > docs/temp/005-server.log 2>&1 &` 后 `echo $!` 记录 PID，从日志核对 `DATABASE_URL=` 主机为 `127.0.0.1` 与 `uvicorn on http://127.0.0.1:8000`；此时仓库 head 仍是 `b2c3d4e5f6a7`，服务端为旧代码）——再重新 `count`；否则 SC-001 的回填无法被验证。造行用的服务进程在 T013 之前按记录的 PID 停止，PID 与停止结果一并记入 acceptance.md 的「Stage 2 迁移前基线」。

**Cmd**（在 `protostar_server/` 下）:
```bash
(
cd protostar_server
DATABASE_URL=$DEV_URL ../.venv/Scripts/python.exe -m alembic upgrade b2c3d4e5f6a7
DATABASE_URL=$DEV_URL ../.venv/Scripts/python.exe -m alembic current
DATABASE_URL=$DEV_URL ../.venv/Scripts/python.exe scripts/verify_005.py count
)
```

**Verify**: `upgrade` 退出码 0；`current` 输出 `b2c3d4e5f6a7 (head)`；`count` 输出 `artifacts rows: N`，N ≥ 1。

**记录**: 立即把三条命令输出原文、退出码、`date` 输出的时间与 N 追加进 `checklists/acceptance.md`，标题「Stage 2 迁移前基线」（若 N=0 经造行后重新 `count`，两次输出都记录）。

---

## Phase 3 — Stage 3：Alembic 迁移（FR-001）

## T013 — 迁移 `c3d4e5f6a7b8_add_artifact_version_metadata.py`

**Story**: Stage 3；FR-001、SC-001
**Depends on**: T004、T011、T012
**Files**:
- `protostar_server/alembic/versions/c3d4e5f6a7b8_add_artifact_version_metadata.py`（新建；`revision = "c3d4e5f6a7b8"`，`down_revision = "b2c3d4e5f6a7"`；文件头格式同 `b2c3d4e5f6a7_add_requirement_type_priority.py`）

**变更**:
- **upgrade** 顺序：
  1. `add_column('artifacts', 'version', Integer, nullable=True)`
  2. `add_column('artifacts', 'created_by', String, nullable=True)`
  3. `add_column('artifacts', 'updated_by', String, nullable=True)`
  4. `add_column('artifacts', 'sha256', String(64), nullable=True)`
  5. `add_column('artifacts', 'input_type', sa.Enum('spec','plan','tasks', name='artifact_type', create_type=False), nullable=True)`（复用现有枚举，写法同初始迁移 `9205120d3abe`）
  6. `add_column('artifacts', 'input_sha256', String(64), nullable=True)`
  7. 回填：`UPDATE artifacts SET version = 1, created_by = 'unrecorded', updated_by = 'unrecorded'`
  8. `alter_column` 将 `version`、`created_by`、`updated_by` 设为 `nullable=False`（回填之后）。不设 `server_default`，不新增 CHECK。
- **downgrade**：按逆序 `drop_column` 六列（`input_sha256`、`input_type`、`sha256`、`updated_by`、`created_by`、`version`）；不删除 `artifact_type` 枚举（`artifacts.type` 仍在使用）。

**Cmd**（接 T012 的 N；在 `protostar_server/` 下）:
```bash
(
cd protostar_server
DATABASE_URL=$DEV_URL ../.venv/Scripts/python.exe -m alembic upgrade head
DATABASE_URL=$DEV_URL ../.venv/Scripts/python.exe scripts/verify_005.py schema --expect-backfilled N
DATABASE_URL=$DEV_URL ../.venv/Scripts/python.exe -m alembic downgrade b2c3d4e5f6a7
DATABASE_URL=$DEV_URL ../.venv/Scripts/python.exe scripts/verify_005.py schema --absent
DATABASE_URL=$DEV_URL ../.venv/Scripts/python.exe -m alembic upgrade head
DATABASE_URL=$DEV_URL ../.venv/Scripts/python.exe scripts/verify_005.py schema --expect-backfilled N
DATABASE_URL=$TEST_URL ../.venv/Scripts/python.exe -m alembic upgrade head
)
```

**Verify**: 每条 alembic 命令退出码 0；每次 `schema` 输出全部 `PASS` 与 `ALL PASS`；`current` 为 `c3d4e5f6a7b8 (head)`；测试库同步到 head。→ SC-001。

**记录（SC-001 回填证据，须在本任务验证完成后立即执行，且先于 T019/T020）**: 回填证据只存在于 dev 库当时的存量行状态；T019 之后服务启动与 T020 的 `e2e_acceptance.py` 会清空 artifacts 与 requirements，之后无法重现。所以在进入 T014 之前，把以下内容追加进 `checklists/acceptance.md`，标题「Stage 3 迁移与回填（SC-001）」：
1. 两次 `schema --expect-backfilled N` 与一次 `schema --absent` 的完整输出原文与退出码；
2. 当时使用的 N 值（T012 记录）与 `date` 输出的时间；
3. 全部 alembic 命令（含 `current` 的 `c3d4e5f6a7b8 (head)`）的输出与退出码。
此记录完成前不得启动 server（T019）或运行 `e2e_acceptance.py`（T020）。

---

## Phase 4 — Stage 4：ORM 模型与 Pydantic Schema（FR-002、FR-005）

## T014 — `models/artifact.py` 与 `schemas/artifacts.py`

**Story**: Stage 4；FR-002、FR-005
**Depends on**: T013
**Files**:
- `protostar_server/app/models/artifact.py`（改）
- `protostar_server/app/schemas/artifacts.py`（改）

**变更**:
- `models/artifact.py` 新增映射列：`version: Mapped[int]`（Integer，NOT NULL）、`created_by: Mapped[str]`、`updated_by: Mapped[str]`（String，NOT NULL）、`sha256: Mapped[str | None]`（String(64)）、`input_type: Mapped[str | None]`（`Enum("spec","plan","tasks", name="artifact_type", create_type=False)`，沿用 `requirement.py` 对已存在枚举的 `create_type=False` 写法）、`input_sha256: Mapped[str | None]`（String(64)）。不给 `version/created_by/updated_by` 设 Python 默认值，强制所有写入显式给出。`UniqueConstraint` 不动。
- `schemas/artifacts.py`：
  - 定义 `Sha256 = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]`。
  - `ArtifactUpsert` 新增 `sha256: Sha256 | None = None`、`input_type: str | None = None`、`input_sha256: Sha256 | None = None`（省略与 `null` 等价，FR-002 全量登记）。`input_type` 故意声明为宽松的 `str`，其全部取值判断放在 T015 的 `_validate_basis` 返回 400（FR-004），不用 `Literal`。
  - `ArtifactResponse` 新增 `version: int`、`created_by: str`、`updated_by: str`、`sha256: str | None`、`input_type: Literal["spec","plan","tasks"] | None`、`input_sha256: str | None`。

**Cmd**:
```bash
( cd protostar_server && DATABASE_URL=$DEV_URL ../.venv/Scripts/python.exe scripts/verify_005.py models )
```

**Verify**: 输出 `ok`，退出码 0（T004 时同一命令为 RED）。

**记录**: 把 T004 的 RED 输出（退出码 1）与本任务的 GREEN 输出（`ok`，退出码 0）追加进 `checklists/acceptance.md`，标题「Stage 4 models」。

---

## Phase 5 — Stage 5：登记路由（FR-002 ～ FR-005）

## T015 — `routers/artifacts.py`：`upsert_artifact` 全量登记、并发安全

**Story**: Stage 5；US1、US2、FR-002～FR-005、SC-002、SC-004、SC-007（PUT/GET 部分）
**Depends on**: T014
**Files**:
- `protostar_server/app/routers/artifacts.py`（改 `upsert_artifact`；两个 `GET` 函数体不动）

**变更**（保留 `_VALID_TYPES`、`get_current_user` 依赖与 201 的 `JSONResponse` 形态）:
1. 路径类型非法 → 400（现有）。
2. 新增纯函数 `_validate_basis(artifact_type, body)`，在数据库访问之前执行，违反即 `HTTPException(400)`：spec 带任一 input 字段；plan 的 `input_type` 不等于 `spec`、tasks 的不等于 `plan`（含 `"foo"` 等任何非枚举值）；`input_type` 与 `input_sha256` 一有一无。放在路由内而非 Pydantic validator（规则依赖路径参数）。
3. 需求存在性：不存在 → 404（现有）。
4. 新建尝试（同一事务）：`pg_insert(Artifact).values(requirement_id, type, file_path, sha256, input_type, input_sha256, version=1, created_by=user.username, updated_by=user.username).on_conflict_do_nothing(constraint="uq_artifacts_requirement_type").returning(Artifact)`。返回一行 ⇒ 本请求新建 ⇒ `commit`，响应 **201**；返回零行 ⇒ 行已存在 ⇒ 第 5 步。判定 201/200 只依据 `RETURNING` 是否返回行。删除 `except IntegrityError → 409` 分支。
5. 行锁与比较：`select(Artifact).where(requirement_id, type).with_for_update().execution_options(populate_existing=True)`。
6. 变化判定与写入：把请求 `(file_path, sha256, input_type, input_sha256)`（省略字段已是 `None`）与持锁读到的记录四元组比较。
   - 任一不同 ⇒ `update(Artifact).where(Artifact.id == row.id).values(file_path=…, sha256=…, input_type=…, input_sha256=…, version=Artifact.version + 1, updated_by=user.username).returning(Artifact)`；`version` 在 SQL 内自增，`created_by` 不出现在 `values` 中；`updated_at` 由列上的 `onupdate=_now` 自动刷新。该行已在第 5 步进入 identity map，所以这条 UPDATE 必须带 `.execution_options(populate_existing=True)`（或 UPDATE 之后用带 `populate_existing=True` 的 SELECT 重读该行），再用刷新后的对象构造响应；`commit` 之后响应体的 `version`、`updated_by`、`sha256`、`updated_at` 都必须是新值；响应 **200**。
   - 全部相同 ⇒ 不发任何 UPDATE（`updated_at` 与所有列保持不变）；`commit`（释放行锁），响应 **200** 与现有记录。
7. 200 响应走 `response_model=ArtifactResponse`；201 保持 `JSONResponse(..., status_code=201)`，响应体同一模型（含新字段）。

**Cmd**:
```bash
(
cd protostar_server
DATABASE_URL=$TEST_URL ../.venv/Scripts/python.exe -m pytest tests/test_artifact_metadata.py -q
DATABASE_URL=$TEST_URL ../.venv/Scripts/python.exe -m pytest tests -q --ignore=tests/test_files_endpoint.py
)
```

**Verify**: `test_artifact_metadata.py` 全部通过（RED → GREEN）；既有测试在内的整套（排除尚未实现的 files 测试）全部通过，退出码 0，其中既有用例对 `PUT /artifacts/*` 接受 `200/201` 的断言继续成立。

**记录**: 把两条 pytest 命令的完整输出原文与退出码追加进 `checklists/acceptance.md`，标题「Stage 5 GREEN」，与 T011 的 RED 记录对应。

---

## Phase 6 — Stage 6：文件端点（FR-006）

## T016 — `routers/files.py` 与 `main.py` 注册

**Story**: Stage 6；US4、FR-006、SC-005（ASGI + 真实 PostgreSQL 版）
**Depends on**: T010、T015
**Files**:
- `protostar_server/app/routers/files.py`（新建）
- `protostar_server/app/main.py`（`from app.routers import …` 增加 `files`；`app.include_router(files.router, prefix="/api/v1")`）

**变更**:
- 模块级常量：`REPO_ROOT = Path(__file__).resolve().parents[3]`（`files.py` → `routers`（0）→ `app`（1）→ `protostar_server`（2）→ 仓库根（3），与 `worker.py:31` 用 `parents[2]` 定位 `protostar_server` 同一方式）；`SPECS_ROOT = (REPO_ROOT / "specs").resolve()`。处理函数在调用时引用这两个模块全局名（供 T010 的 `monkeypatch` 测试替换）。不依赖工作目录，不含绝对路径字面量。
- 路由 `GET /files`，查询参数 `path: str`（必填，缺失 422），依赖 `get_current_user`（未登录 401）。处理函数用同步 `def`。
- 判定顺序：
  1. **403**：`target = (REPO_ROOT / path).resolve()`；`target` 不是 `SPECS_ROOT` 自身的子路径（`target.is_relative_to(SPECS_ROOT)` 为假或 `target == SPECS_ROOT`），或 `resolve` 抛 `OSError`/`ValueError`（如 NUL 字符）。先判越界后判存在，越界路径不泄露目标是否存在。
  2. **404**：`target.is_file()` 为假（不存在或为目录）。
  3. **415**：`data = target.read_bytes()`；`data.decode("utf-8")` 抛 `UnicodeDecodeError`，返回 415，不带部分内容。
  4. **200**：`Response(content=data, media_type="text/plain; charset=utf-8")`——回送原始字节，BOM 与换行不被改写。

**Cmd**:
```bash
(
cd protostar_server
DATABASE_URL=$TEST_URL ../.venv/Scripts/python.exe -m pytest tests/test_files_endpoint.py -q
DATABASE_URL=$TEST_URL ../.venv/Scripts/python.exe -m pytest tests -q
)
```

**Verify**: `test_files_endpoint.py` 通过（若本机无符号链接权限，该用例以 `SKIPPED` 显示并在汇总行出现 `1 skipped`，须在 acceptance.md 如实写明）；整套测试退出码 0。

**记录**: 把两条 pytest 命令的完整输出原文与退出码追加进 `checklists/acceptance.md`，标题「Stage 6 GREEN」；汇总行里的 `skipped` 数量与原因如实记录。

---

## Phase 7 — Stage 7：GUI（FR-007、FR-008）

## T017 — `ArtifactVersions.tsx`：「产物版本」区块

**Story**: Stage 7；US3、US4、FR-007
**Depends on**: T015
**Files**:
- `protostar_gui/app/requirements/[id]/ArtifactVersions.tsx`（新建）

**变更**（`'use client'`，prop `requirementId: string`）:
- 挂载时 `fetch(`${SERVER_URL}/artifacts?requirement_id=${requirementId}`, { credentials: 'include' })`（`SERVER_URL` 来自 `lib/api`）；非 2xx 显示 `产物加载失败 (<status>)`。
- 固定 `['spec','plan','tasks']` 三行，按 `type` 从返回数组取记录；列：类型、版本、SHA（`sha256` 前 12 位，空显示「—」）、作者（`updated_by`）、首次登记人（`created_by`）、更新时间（`updated_at` 原样 ISO 字符串）、创建依据；无记录的类型整行显示「未登记」。
- 创建依据列：`input_type` 为空显示「—」；否则显示 `<input_type> <input_sha256 前 12 位>`，并当 `byType[art.input_type]?.sha256 !== art.input_sha256`（上一层未登记或哈希不同均算不同）时在旁追加「依据版本已更新」。
- 点击已登记行（类型单元格用 `<button type="button">` 保证键盘可达，行 `onClick` 同样触发）：`fetch(`${SERVER_URL}/files?path=${encodeURIComponent(file_path)}`, { credentials: 'include' })`，`res.text()` 以 React 文本放入 `<pre>`（`white-space: pre-wrap`，`font-family: var(--font-mono)`）；不渲染 Markdown、不使用 `dangerouslySetInnerHTML`；非 200 显示 `无法打开原文 (<status>)`；连续点击时丢弃过期响应。
- 样式只用 `globals.css` 中已有的 CSS 变量（`--text`、`--text-muted`、`--border`、`--surface-inset`、`--font-mono`、`--accent-dark`、`--error` 等）与现有 `badge`、`table`、`nm-card` 类，不写字面颜色值。

**Cmd**:
```bash
( cd protostar_gui && node_modules/.bin/tsc --noEmit )
```

**Verify**: 退出码 0、无输出。页面行为在 T023 验证。

**记录**: 把 `tsc --noEmit` 的命令与退出码追加进 `checklists/acceptance.md`，标题「Stage 7 tsc」（T018 完成后一并记录，注明两次均为退出码 0）。

---

## T018 — `requirements/[id]/page.tsx`：client 取数并挂载区块

**Story**: Stage 7；US3、FR-007、FR-008
**Depends on**: T017
**Files**:
- `protostar_gui/app/requirements/[id]/page.tsx`（改）

**变更**:
- 改为 `'use client'`；用 `next/navigation` 的 `useParams()` 取 `id`；`useEffect` 内 `fetch(`${SERVER_URL}/requirements/${id}`, { credentials: 'include' })`（与 `app/approvals/page.tsx` 同一方式）；`useState` 保存 `req` / `status`，失败显示 `需求未找到 (<status>)`，加载中显示占位。
- 现有字段表格（ID、编号、标题、范围、类型、优先级、状态、创建时间）与 `TYPE_LABELS`/`PRIORITY_CLASS` 原样保留；表格之后渲染 `<ArtifactVersions requirementId={req.id} />`。

**Cmd**:
```bash
( cd protostar_gui && node_modules/.bin/tsc --noEmit )
```

**Verify**: 退出码 0、无输出。页面在实际浏览器中的行为见 T023（SC-006）。

---

## Phase 8 — Stage 8：端到端验收（SC-001 ～ SC-007）

## T019 — 8.1 启动 server 并核对库主机

**Story**: Stage 8.1；SC-007、SC-003、SC-005、SC-006 的前提
**Depends on**: T016、T018（并要求 `tsc`、pytest 全绿，E1–E3 已执行，T013 已把 dev 库迁到 head）
**Files**: 无变更

**变更**: `bootstrap_server.py` 用 `os.environ.setdefault("DATABASE_URL", db_uri)`，shell 里若已有 `DATABASE_URL` 就会直接使用它，所以先 `unset`。服务用 `nohup` 放后台、输出重定向到 `docs/temp/005-server.log`（`docs/temp/` 已被 `.gitignore` 忽略，不使用 `/tmp`），并立即记录 PID；前台运行会占住终端且拿不到 PID。T024 按记录的 PID 停止，只停自己启动的进程。

**Cmd**:
```bash
unset DATABASE_URL
mkdir -p docs/temp
nohup .venv/Scripts/python.exe bootstrap_server.py > docs/temp/005-server.log 2>&1 &
echo $!                                              # 记录该 PID
```
就绪判据（从日志读取，轮询至出现或超时；超时按失败记录，不重试他法）：
```bash
grep "DATABASE_URL=" docs/temp/005-server.log
grep "uvicorn on http://127.0.0.1:8000" docs/temp/005-server.log
curl -s http://127.0.0.1:8000/api/v1/health
```

**Verify**: 日志中的 `DATABASE_URL=` 行主机**必须是 `127.0.0.1`**（库名 `protostar_dev`），不满足则立即停止（按记录的 PID 结束本次启动的进程）、不继续 T020 之后的步骤，并在 acceptance.md 记录；日志出现 `uvicorn on http://127.0.0.1:8000`，health 返回 200、`db` 为 `ok`。

**记录**: 前置确认 T013 的回填证据已写入 acceptance.md；把 `echo $!` 得到的 PID、日志中的 `DATABASE_URL=` 主机行与 `uvicorn on …` 行、health 响应追加进 `checklists/acceptance.md`，标题「Stage 8.1 启动」。主机不是 `127.0.0.1` 时记录该事实并停止。若 `$!` 是 shell 包装进程而非实际监听进程，则另用 `netstat -ano | grep ":8000 " | grep LISTENING` 取监听 PID，一并记录，T024 据此停止。

---

## T020 — 8.2 SC-007：002–004 调用方式不回归（`e2e_acceptance.py`）

**Story**: Stage 8.2；SC-007
**Depends on**: T019
**Files**: 无变更

**变更**: `e2e_acceptance.py` 的 `_database_uri()` 优先读环境变量 `DATABASE_URL`，所以先 `unset`，使其走本机 pgserver 句柄；它只允许对本机库执行清理，会清空并重建 dev 库业务数据。**运行后 dev 库中迁移时的存量行已被清空，SC-001 以 T013 已记录的回填证据为准**，不得在本任务之后重新声称回填已被验证。开始前核对 acceptance.md 已含 T013「Stage 3 迁移与回填（SC-001）」记录，缺失则停止。

**Cmd**:
```bash
unset DATABASE_URL
.venv/Scripts/python.exe e2e_acceptance.py
```

**Verify**: 末行 `ALL PASS`，其中 `PUT /artifacts/{spec,plan,tasks} → 201` 三项 `PASS`（该脚本只带 `requirement_id` 与 `file_path`）。「GET 响应包含新字段」由 T008 的 pytest 断言补足。

**记录**: 把 `e2e_acceptance.py` 的完整输出原文与退出码追加进 `checklists/acceptance.md`，标题「Stage 8.2 SC-007」，并注明「本次运行已清空 dev 库存量行，SC-001 以 Stage 3 记录为准」。

---

## T021 — 8.3 SC-003：真实并发

**Story**: Stage 8.3；FR-003、SC-003
**Depends on**: T020、T005
**Files**: 无变更

**变更**: 先 `reset` 清空 dev 库业务表（`concurrency` 要求 plan 尚未登记；重复运行会因前置不满足以退出码 2 结束，需再次 `reset`）。

**Cmd**:
```bash
(
cd protostar_server
DATABASE_URL=$DEV_URL ../.venv/Scripts/python.exe scripts/verify_005.py reset
../.venv/Scripts/python.exe scripts/verify_005.py concurrency
)
```

**Verify**: `reset` 输出各表 `cleared …`；`concurrency` 输出 `PASS  已存在行 5 个并发登记全部 200`、`PASS  已存在行 version == 起始值 + 5`、`PASS  首次并发登记状态码为 1×201 + 4×200，无 409`、`PASS  首次并发登记最终 version == 5` 与 `ALL PASS`，退出码 0。

**记录**: 把 `reset` 与 `concurrency` 的完整输出原文（含五个状态码与两个最终版本号）与退出码追加进 `checklists/acceptance.md`，标题「Stage 8.3 SC-003 并发」。

---

## T022 — 8.4 SC-005：文件端点真实 HTTP

**Story**: Stage 8.4；US4、FR-006、SC-005
**Depends on**: T019、T006
**Files**: 无变更

**Cmd**:
```bash
( cd protostar_server && ../.venv/Scripts/python.exe scripts/verify_005.py files )
```

**Verify**: `PASS` 行覆盖：200 且正文 SHA-256 等于磁盘文件、无 cookie 401、`specs/../.env` 与 `protostar_server/app/main.py` 为 403、不存在的 specs 文件为 404；末行 `ALL PASS`。

**记录**: 把 `files` 的完整输出原文与退出码追加进 `checklists/acceptance.md`，标题「Stage 8.4 SC-005 文件端点」。

---

## T023 — 8.5 SC-006：实际浏览器验证页面

**Story**: Stage 8.5；US3、US4、FR-007、FR-008、SC-006
**Depends on**: T018、T021、T022、T006、T007
**Files**:
- `docs/temp/ui-shots/005-initial.png`、`005-after-bump.png`（脚本生成，已被 `.gitignore` 忽略，仅留证）

**变更**:
- **前置检查（页面服务归属）**：确认 `127.0.0.1:3000` 上监听的是本项目 GUI 再复用；3000 无监听时用 `mkdir -p docs/temp` 后执行 `( cd protostar_gui && nohup npm run dev > ../docs/temp/005-gui.log 2>&1 & echo $! )` 放后台启动（日志在已被 `.gitignore` 忽略的 `docs/temp/`，不使用 `/tmp`），记录输出的 PID 并等待日志出现可访问提示、`curl` 取得标题后再继续（收尾按该 PID 只停止它；`$!` 是包装进程时另以 `netstat -ano | grep ":3000 " | grep LISTENING` 取监听 PID 一并记录）；监听的不是本项目 GUI（标题或工作目录不符）则**停止并报告**，不结束他人进程，不改 CORS 白名单，不换端口。
- 准备数据（`register`，记下需求 ID），再按 `initial` → `bump-spec` → `after-bump` 运行页面脚本；`ADMIN_PASSWORD` 取自 E1 已导出的环境变量。
- chromium 缺失按环境依赖不可用单独记录，不得改用模拟页面输出。

**Cmd**:
```bash
netstat -ano | grep ":3000 " | grep LISTENING
curl -s http://127.0.0.1:3000/ | grep -o "<title>[^<]*</title>"
.venv/Scripts/python.exe protostar_server/scripts/verify_005.py register
( cd protostar_gui && node scripts/verify_005_ui.mjs <需求ID> initial )
.venv/Scripts/python.exe protostar_server/scripts/verify_005.py bump-spec
( cd protostar_gui && node scripts/verify_005_ui.mjs <需求ID> after-bump )
```

**Verify**: 监听进程来自本项目 `protostar_gui`，`<title>` 含 `Protostar`，PID 记入 acceptance.md；`register` 输出需求 ID 与 spec/plan 登记 JSON；`initial` 全部 `PASS`、末行 `ALL PASS`（需求字段正常显示且无「需求未找到」；spec、plan 行与 API 逐字段一致；tasks 行为「未登记」；plan 行创建依据不含「依据版本已更新」；点击 spec 行的正文哈希等于磁盘 spec.md）；`after-bump` 全部 `PASS`（plan 行出现「依据版本已更新」，spec 行版本比 `initial` 大 1）；截图路径记入 acceptance.md。

**记录**: 把 netstat/curl 的前置检查输出与监听 PID（自启 GUI 时含 `echo $!` 的 PID 与日志路径 `docs/temp/005-gui.log`；复用既有 GUI 时注明「复用，未自启」）、`register` 输出（需求 ID 与登记 JSON）、`initial` 与 `after-bump` 两次脚本的完整输出（逐字段比较结果、哈希比较结果）与退出码，以及两张截图路径 `docs/temp/ui-shots/005-initial.png`、`005-after-bump.png` 追加进 `checklists/acceptance.md`，标题「Stage 8.5 SC-006 页面」；chromium 缺失等环境问题单独标注。截图文件本身被 `.gitignore` 忽略，仅记录路径。

---

## T024 — 8.6 收尾：停止自启进程、核对变更范围、整理留证

**Story**: Stage 8.6；constitution II、IV
**Depends on**: T023
**Files**:
- `specs/005-spec-product-metadata/checklists/acceptance.md`（改：补齐全部留证与 N、PID）

**变更**:
- 按 acceptance.md 中 T019（及 T012 造行，若发生）与 T023 记录的 PID，停止本阶段自己启动的 `bootstrap_server.py` 与 `npm run dev` 进程（仅停止自己启动的，不按进程名批量结束）；停止后用 `netstat -ano | grep -E ":(8000|3000) " | grep LISTENING` 核对：自己启动的监听已消失；T023 复用的既有 GUI（若有）保持不动。停止的 PID 与核对输出记入 acceptance.md，并注明 `docs/temp/005-server.log`、`005-gui.log` 为被忽略的本机日志。
- 核对 `git status --porcelain` 的变更限于 plan「Source Code」列出的文件及 `specs/005-spec-product-metadata/` 下文档（含 `checklists/acceptance.md`）。
- 核对 acceptance.md 已含标题「Stage 1 Playwright 依赖」「Stage 1 RED」「Stage 2 迁移前基线」「Stage 3 迁移与回填（SC-001）」「Stage 4 models」「Stage 5 GREEN」「Stage 6 GREEN」「Stage 7 tsc」「Stage 8.1 启动」「Stage 8.2 SC-007」「Stage 8.3 SC-003 并发」「Stage 8.4 SC-005 文件端点」「Stage 8.5 SC-006 页面」各节，缺节只补记真实已发生的输出，不补造。如实标注 skipped（如符号链接用例）与环境依赖不可用项。
- 本任务只写 `acceptance.md`，不触碰 `checklists/` 下的批准文件。
- **不提交、不合入、不改版本号**；未对 `.env` 指向的非本机库执行 005 迁移。

**Cmd**:
```bash
git status --porcelain
```

**Verify**: 无遗留的自启进程；变更文件限于上述范围；acceptance.md 含每个任务的真实输出；明确写出「未提交、未合入、未改版本号，未对非本机库迁移」。

---

## 依赖与执行顺序

```mermaid
flowchart LR
  T001 --> T002 --> T007
  T001 --> T003 --> T004 --> T005 --> T006
  T003 --> T008 --> T009 --> T011
  T003 --> T010 --> T011
  T003 --> T012
  T004 --> T013
  T011 --> T013
  T012 --> T013
  T013 --> T014 --> T015
  T015 --> T016
  T015 --> T017 --> T018
  T016 --> T019
  T018 --> T019
  T019 --> T020 --> T021 --> T022 --> T023 --> T024
  T006 --> T022
  T005 --> T021
  T007 --> T023
```

其中 T011 是 RED 确认，T013 起才写实现。

- 严格串行（同文件单写者）：T003→T004→T005→T006（`verify_005.py`）；T008→T009（`test_artifact_metadata.py`）。
- 文件互不相交、可并行：T007（`verify_005_ui.mjs`）与 T003–T006、T008–T010 可并行；T010 与 T008/T009 可并行。T011 须等 T008–T010 全部完成。T012 只依赖 T003，但必须在 T013 之前完成。
- 不得颠倒：T011（RED）先于 T013 起的任何实现任务。

## FR/SC 覆盖

| 需求/标准 | 实现任务 | 验证任务 |
|---|---|---|
| FR-001 新增六列、存量回填后 NOT NULL、唯一约束不变 | T013 | T012、T013（`schema`） |
| FR-002 PUT 新增可选字段、64 位小写十六进制、全量登记 | T014、T015 | T009、T015 |
| FR-003 版本规则、201/200、无变化不改列、并发串行、无 409 | T015 | T008、T015、T021 |
| FR-004 创建依据规则、违反 400 | T015（`_validate_basis`） | T009、T015 |
| FR-005 响应与两个 GET 含新字段 | T014 | T008、T015、T023 |
| FR-006 `GET /files`（401/403/404/415/200，仓库根由源码位置推导） | T016 | T010、T016、T022 |
| FR-007 「产物版本」区块与行为 | T017 | T017（`tsc`）、T023 |
| FR-008 详情页浏览器带 cookie 取需求 | T018 | T018（`tsc`）、T023 |
| SC-001 迁移与存量回填 | T013 | T012、T013 |
| SC-002 版本 / 作者 / 无变化 / 只带 file_path | T015 | T008、T015 |
| SC-003 并发（已存在行 + 并发首次） | T015 | T005（脚本）、T021 |
| SC-004 创建依据 | T015 | T009、T015 |
| SC-005 文件端点 | T016 | T010、T016、T006（脚本）、T022 |
| SC-006 页面与 API 一致、原文一致 | T017、T018 | T007（脚本）、T023 |
| SC-007 旧调用方式不回归 | T015（不改变请求必填字段） | T008、T015、T020 |
