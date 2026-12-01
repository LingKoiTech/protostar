# 005 验收留证（acceptance）

**对应产物**：`specs/005-spec-product-metadata/spec.md`、`plan.md`、`tasks.md`
**写入规则**：本文件由 T001 创建，之后只追加；不写批准人、批准日期等批准字段，不预填通过结论。输出中的机密取值（`ADMIN_PASSWORD`、`SECRET_KEY`、`WORKER_BEARER_TOKEN`）不得出现在本文件。

## 记录格式

每条记录含：

- 任务编号
- 输入条件
- 命令
- 退出码
- 结果（真实输出原文）
- 分类：通过／环境依赖不可用／权限不足／产品缺陷
- 记录时间（本机时间，取自 `date` 输出；供 T013 的回填证据与 T012 的 N 值对应当时的 dev 库状态）

---

## Stage 1 Playwright 依赖（T002）

- 任务编号：T002
- 输入条件：`protostar_gui/` 下，无浏览器下载；基线 `tsc --noEmit` 退出码 0
- 记录时间：Tue Nov 17 18:40:18 CST 2026
- 分类：通过（注：`git diff -- package.json` 除新增 `"playwright": "1.65.0"` 外，还出现 npm 对 devDependencies 键按字母序重排——`typescript` 从首位移到末位、`@types/node` 移到首位；版本声明本身未变。这与 tasks「只增加一行」的字面描述有出入，如实记录）

命令与输出：

```
$ (cd protostar_gui && npm install --save-dev --save-exact playwright@1.65.0)
added 2 packages in 2s
exit=0

$ (cd protostar_gui && npx playwright --version)
Version 1.65.0
exit=0

$ (cd protostar_gui && git diff -- package.json)
-    "typescript": "^5",
+    "@types/node": "^20",
     "@types/react": "^18",
     "@types/react-dom": "^18",
-    "@types/node": "^20"
+    "playwright": "1.65.0",
+    "typescript": "^5"
exit=0

$ (cd protostar_gui && node_modules/.bin/tsc --noEmit)
(无输出)
exit=0
```

`git diff --stat`：`protostar_gui/package-lock.json | 30 +++`、`protostar_gui/package.json | 5 +--`（lock 新增 `playwright`、`playwright-core` 1.65.0 条目）。

## Stage 1 verify_005.py 环境子命令（T003）

- 任务编号：T003
- 输入条件：E1 已导出（未载入 `.env` 的 `DATABASE_URL`，shell 中 `DATABASE_URL` 为 unset）；本机 pgserver（`C:/protostar-pgdata`）；pgserver 首次连接时因 `could not open file "./log": sharing violation` 恢复约 33 秒，第一次调用 `pgserver.get_server` 10 秒超时（环境依赖不可用类的瞬时现象），等 `database system is ready` 后重试成功
- 记录时间：Tue Nov 17 18:44:58 CST 2026
- 分类：通过

```
$ .venv/Scripts/python.exe protostar_server/scripts/verify_005.py db-urls
export DEV_URL=postgresql+psycopg://postgres:@127.0.0.1:49217/protostar_dev
export TEST_URL=postgresql+psycopg://postgres:@127.0.0.1:49217/protostar_test
exit=0

$ eval "$(... db-urls)"; echo "$DEV_URL" "$TEST_URL"
postgresql+psycopg://postgres:@127.0.0.1:49217/protostar_dev postgresql+psycopg://postgres:@127.0.0.1:49217/protostar_test

$ .venv/Scripts/python.exe protostar_server/scripts/verify_005.py create-test-db
created
exit=0
```

两个地址主机均为 `127.0.0.1`（pgserver 本机，无密码）。`count`、`reset` 按 tasks 留到 T012、T021 真实运行，本阶段未运行。

## Stage 1 models RED（T004）

- 任务编号：T004
- 输入条件：`DATABASE_URL=$DEV_URL`（主机 127.0.0.1，库 protostar_dev）；T014 之前模型尚无新列
- 命令：`( cd protostar_server && DATABASE_URL=$DEV_URL ../.venv/Scripts/python.exe scripts/verify_005.py models )`
- 记录时间：Tue Nov 17 18:45:00 CST 2026
- 分类：RED（预期失败；子命令能检出缺失）

```
FAIL  Artifact.__table__ 含列 version
FAIL  Artifact.__table__ 含列 created_by
FAIL  Artifact.__table__ 含列 updated_by
FAIL  Artifact.__table__ 含列 sha256
FAIL  Artifact.__table__ 含列 input_type
FAIL  Artifact.__table__ 含列 input_sha256
FAIL  ArtifactUpsert 含字段 sha256
FAIL  ArtifactUpsert 含字段 input_type
FAIL  ArtifactUpsert 含字段 input_sha256
FAIL  ArtifactResponse 含字段 version
FAIL  ArtifactResponse 含字段 created_by
FAIL  ArtifactResponse 含字段 updated_by
FAIL  ArtifactResponse 含字段 sha256
FAIL  ArtifactResponse 含字段 input_type
FAIL  ArtifactResponse 含字段 input_sha256

15 CHECK(S) FAILED
exit=1
```

## Stage 1 RED（T011）

- 任务编号：T011
- 输入条件：`DATABASE_URL=$TEST_URL`，运行前核对为 `postgresql+psycopg://…@127.0.0.1:49217/protostar_test`（主机 127.0.0.1、库 protostar_test）；`protostar_test` 刚创建，`alembic upgrade head` 从空库迁到当时的 head `b2c3d4e5f6a7`；每条命令都显式写 `DATABASE_URL=$TEST_URL`
- 记录时间：Tue Nov 17 18:47:16 CST 2026（三条命令结束时刻）

### 命令一：`DATABASE_URL=$TEST_URL ../.venv/Scripts/python.exe -m alembic upgrade head`（在 protostar_server/ 下）

```
INFO  [alembic.runtime.migration] Context impl PostgresqlImpl.
INFO  [alembic.runtime.migration] Will assume transactional DDL.
INFO  [alembic.runtime.migration] Running upgrade  -> 9205120d3abe, initial_schema
INFO  [alembic.runtime.migration] Running upgrade 9205120d3abe -> a1b2c3d4e5f6, add_requirement_number
INFO  [alembic.runtime.migration] Running upgrade a1b2c3d4e5f6 -> b2c3d4e5f6a7, add_requirement_type_priority
exit=0
```

分类：通过。

### 命令二：`DATABASE_URL=$TEST_URL ../.venv/Scripts/python.exe -m pytest tests/test_artifact_metadata.py tests/test_files_endpoint.py -q`

分类：RED（预期失败，退出码非 0）。末尾汇总（失败摘要行按原文，长参数 ID 未改；`+  where` 续行省略以控制篇幅，完整输出在 `docs/temp/t011-2.log`）：

```
FFF.FFFFFFFFFFFFF..FFFFF.FFF                                             [100%]
FAILED tests/test_artifact_metadata.py::test_version_and_author_lifecycle - KeyError: 'version'
FAILED tests/test_artifact_metadata.py::test_responses_and_gets_include_new_fields - AssertionError: assert 'version' in {...}
FAILED tests/test_artifact_metadata.py::test_legacy_call_shape_still_works - KeyError: 'version'
FAILED tests/test_artifact_metadata.py::test_plan_basis_roundtrip - KeyError: 'input_type'
FAILED tests/test_artifact_metadata.py::test_invalid_basis_returns_400_and_keeps_record[spec-basis0] - assert 200 == 400
FAILED tests/test_artifact_metadata.py::test_invalid_basis_returns_400_and_keeps_record[tasks-basis1] - assert 200 == 400
FAILED tests/test_artifact_metadata.py::test_invalid_basis_returns_400_and_keeps_record[plan-basis2] - assert 200 == 400
FAILED tests/test_artifact_metadata.py::test_invalid_basis_returns_400_and_keeps_record[plan-basis3] - assert 200 == 400
FAILED tests/test_artifact_metadata.py::test_invalid_basis_returns_400_and_keeps_record[plan-basis4] - assert 200 == 400
FAILED tests/test_artifact_metadata.py::test_invalid_basis_returns_400_and_keeps_record[plan-basis5] - assert 200 == 400
FAILED tests/test_artifact_metadata.py::test_malformed_sha256_returns_422[<63 位>] - assert 201 == 422
FAILED tests/test_artifact_metadata.py::test_malformed_sha256_returns_422[<64 位大写>] - assert 201 == 422
FAILED tests/test_artifact_metadata.py::test_malformed_sha256_returns_422[<64 位带尾随 \n>] - assert 201 == 422
FAILED tests/test_artifact_metadata.py::test_malformed_input_sha256_returns_422[<63 位>] - assert 201 == 422
FAILED tests/test_artifact_metadata.py::test_malformed_input_sha256_returns_422[<64 位大写>] - assert 201 == 422
FAILED tests/test_artifact_metadata.py::test_malformed_input_sha256_returns_422[<64 位带尾随 \n>] - assert 201 == 422
FAILED tests/test_files_endpoint.py::test_unauthenticated_returns_401 - assert 404 == 401
FAILED tests/test_files_endpoint.py::test_reads_spec_with_identical_bytes - assert 404 == 200
FAILED tests/test_files_endpoint.py::test_outside_specs_returns_403[specs/../.env] - assert 404 == 403
FAILED tests/test_files_endpoint.py::test_outside_specs_returns_403[protostar_server/app/main.py] - assert 404 == 403
FAILED tests/test_files_endpoint.py::test_outside_specs_returns_403[<绝对路径>] - assert 404 == 403
FAILED tests/test_files_endpoint.py::test_missing_path_param_returns_422 - assert 404 == 422
FAILED tests/test_files_endpoint.py::test_non_utf8_returns_415_without_body - ModuleNotFoundError: No module named 'app.routers.files'
FAILED tests/test_files_endpoint.py::test_symlink_escaping_specs_returns_403 - ModuleNotFoundError: No module named 'app.routers.files'
24 failed, 4 passed in 18.10s
exit=1
```

（上面 `<63 位>` 等为我对参数 ID 的缩写占位；原文是 63/64 个 `a`/`A` 的完整字符串。4 个通过的用例：`test_unknown_requirement_404_and_bad_type_400`、`test_missing_required_fields_return_422[requirement_id]`、`[file_path]`（现行 FastAPI 即 422）、`test_missing_file_and_directory_return_404`（`/files` 尚不存在，404 与期望一致，实现前即通过，属于不区分用例；它们不构成实现前已满足新行为的证据）。）

### 命令三：`DATABASE_URL=$TEST_URL ../.venv/Scripts/python.exe -m pytest tests/test_constraints.py -q`

分类：**与 tasks 预期不符（基线已有失败，非 005 引起）**。原文：

```
..F...                                                                   [100%]
FAILED tests/test_constraints.py::test_second_active_requirement_returns_409 - assert 201 == 409
 +  where 201 = <Response [201 Created]>.status_code
1 failed, 5 passed in 4.84s
exit=1
```

说明：该失败来自 003 已批准的偏离（`specs/003-native-requirement-number/spec.md` 记载：003 迁移移除了 `uq_requirements_project_active`，允许同项目多条 active 需求，创建第二条不再 409），而 `tests/test_constraints.py::test_second_active_requirement_returns_409` 仍断言 409。该用例与 005 无关、在 005 实现之前就失败；未修改该文件（不在 T011 的 Files 内）。其余 5 个用例通过。

### （补充：完整输出原文，来源 docs/temp/t011-2.log）

命令二的完整输出原文（含上文省略的 `+  where` 续行、完整失败详情与 pytest-asyncio 提示行；已核对不含机密取值；与日志逐行比对，仅有一处差异：日志第 372 行是只含 4 个空格的空白行，此处为空行）：

```
C:\Users\miao\Projects\LingKoiTech\protostar\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_fixture_loop_scope" is unset.
The event loop scope for asynchronous fixtures will default to the fixture scope. Future versions of pytest-asyncio will default the loop scope for asynchronous fixtures to "function" scope. Set the default fixture loop scope explicitly in order to avoid unexpected behavior in the future. Valid fixture loop scopes are: "function", "class", "module", "package", "session". Set it to "fixture-scope" to keep the current behavior.

  warnings.warn(PytestDeprecationWarning(_DEFAULT_FIXTURE_LOOP_SCOPE_UNSET))
FFF.FFFFFFFFFFFFF..FFFFF.FFF                                             [100%]
================================== FAILURES ===================================
______________________ test_version_and_author_lifecycle ______________________

client = <httpx.AsyncClient object at 0x000002F0FBC8B0D0>
db = <sqlalchemy.ext.asyncio.session.AsyncSession object at 0x000002F0FAFC3310>
session_cookie = 'ps_session=af0ee54e-f245-4fda-84c4-9c44b569b0a7'
active_requirement = {'id': '1542363b-ab87-436a-90b5-ac1951c7d056', 'title': 'test req', 'scope': 'scope', 'status': 'active', ...}

    @pytest.mark.asyncio
    async def test_version_and_author_lifecycle(client, db, session_cookie, active_requirement):
        """SC-002：首次登记 v1；他人改 hash v2；相同内容不递增且 updated_at 不变；全量覆盖清空 sha256。"""
        req_id = active_requirement["id"]
        bob = await _bob_cookie(client, db)
        path = "specs/005/spec.md"
    
        r1 = await _put(client, session_cookie, "spec", {"requirement_id": req_id, "file_path": path, "sha256": SHA_A})
        assert r1.status_code == 201
        b1 = r1.json()
>       assert b1["version"] == 1
               ^^^^^^^^^^^^^
E       KeyError: 'version'

tests\test_artifact_metadata.py:47: KeyError
_________________ test_responses_and_gets_include_new_fields __________________

client = <httpx.AsyncClient object at 0x000002F0FBD3FFD0>
session_cookie = 'ps_session=8cdff7c1-327f-4f59-9a73-3f2546ef46c7'
active_requirement = {'id': '4e9f0722-ba1f-4182-a2d1-2c2ee0bdacaa', 'title': 'test req', 'scope': 'scope', 'status': 'active', ...}

    @pytest.mark.asyncio
    async def test_responses_and_gets_include_new_fields(client, session_cookie, active_requirement):
        req_id = active_requirement["id"]
        put = await _put(client, session_cookie, "spec",
                         {"requirement_id": req_id, "file_path": "spec.md", "sha256": SHA_A})
        assert put.status_code == 201
        for field in NEW_FIELDS:
>           assert field in put.json()
E           AssertionError: assert 'version' in {'id': 'becf10b2-a4a2-4f94-ba2a-bbe09c5357b6', 'requirement_id': '4e9f0722-ba1f-4182-a2d1-2c2ee0bdacaa', 'type': 'spec', 'file_path': 'spec.md', ...}
E            +  where {'id': 'becf10b2-a4a2-4f94-ba2a-bbe09c5357b6', 'requirement_id': '4e9f0722-ba1f-4182-a2d1-2c2ee0bdacaa', 'type': 'spec', 'file_path': 'spec.md', ...} = json()
E            +    where json = <Response [201 Created]>.json

tests\test_artifact_metadata.py:89: AssertionError
_____________________ test_legacy_call_shape_still_works ______________________

client = <httpx.AsyncClient object at 0x000002F0FADF9790>
session_cookie = 'ps_session=4f0c4abb-09b6-4edb-b23e-029819cff081'
active_requirement = {'id': '87635ad6-fa44-44dd-bcc6-1b8e435c9700', 'title': 'test req', 'scope': 'scope', 'status': 'active', ...}

    @pytest.mark.asyncio
    async def test_legacy_call_shape_still_works(client, session_cookie, active_requirement):
        body = {"requirement_id": active_requirement["id"], "file_path": "specs/old/spec.md"}
        first = await _put(client, session_cookie, "spec", body)
        assert first.status_code == 201
        second = await _put(client, session_cookie, "spec", body)
        assert second.status_code == 200
>       assert second.json()["version"] == first.json()["version"] == 1
               ^^^^^^^^^^^^^^^^^^^^^^^^
E       KeyError: 'version'

tests\test_artifact_metadata.py:115: KeyError
__________________________ test_plan_basis_roundtrip __________________________

client = <httpx.AsyncClient object at 0x000002F0FBE14110>
session_cookie = 'ps_session=949de566-d5e2-4fe9-94c9-67fb71103da6'
active_requirement = {'id': '1ec4c093-93be-436a-9e27-a7bd08829e32', 'title': 'test req', 'scope': 'scope', 'status': 'active', ...}

    @pytest.mark.asyncio
    async def test_plan_basis_roundtrip(client, session_cookie, active_requirement):
        """SC-004：plan 以 spec 为依据，原样读回。"""
        req_id = active_requirement["id"]
        spec = await _put(client, session_cookie, "spec",
                          {"requirement_id": req_id, "file_path": "spec.md", "sha256": SHA_S})
        assert spec.status_code == 201
        plan = await _put(client, session_cookie, "plan", {
            "requirement_id": req_id, "file_path": "plan.md", "sha256": SHA_A,
            "input_type": "spec", "input_sha256": SHA_S,
        })
        assert plan.status_code == 201
>       assert plan.json()["input_type"] == "spec" and plan.json()["input_sha256"] == SHA_S
               ^^^^^^^^^^^^^^^^^^^^^^^^^
E       KeyError: 'input_type'

tests\test_artifact_metadata.py:147: KeyError
________ test_invalid_basis_returns_400_and_keeps_record[spec-basis0] _________

client = <httpx.AsyncClient object at 0x000002F0FBF034D0>
session_cookie = 'ps_session=12c1e976-edac-4a2b-b92b-0f668cf3fef7'
active_requirement = {'id': 'd760f853-477d-4f81-8c0a-cca376ff3719', 'title': 'test req', 'scope': 'scope', 'status': 'active', ...}
art_type = 'spec'
basis = {'input_type': 'spec', 'input_sha256': '5555555555555555555555555555555555555555555555555555555555555555'}

    @pytest.mark.asyncio
    @pytest.mark.parametrize("art_type,basis", _BAD_BASIS)
    async def test_invalid_basis_returns_400_and_keeps_record(
        client, session_cookie, active_requirement, art_type, basis
    ):
        req_id = active_requirement["id"]
        seed = await _put(client, session_cookie, art_type,
                          {"requirement_id": req_id, "file_path": f"{art_type}.md", "sha256": SHA_A})
        assert seed.status_code == 201
        before = (await _get(client, session_cookie, art_type, req_id)).json()
    
        bad = await _put(client, session_cookie, art_type, {
            "requirement_id": req_id, "file_path": f"{art_type}-changed.md", "sha256": SHA_B, **basis,
        })
>       assert bad.status_code == 400
E       assert 200 == 400
E        +  where 200 = <Response [200 OK]>.status_code

tests\test_artifact_metadata.py:184: AssertionError
________ test_invalid_basis_returns_400_and_keeps_record[tasks-basis1] ________

client = <httpx.AsyncClient object at 0x000002F0FBDA0B50>
session_cookie = 'ps_session=0942377c-6781-4f03-9ea2-5e6acbda7f96'
active_requirement = {'id': '9c941641-2b40-415b-9002-484fb3b1dcd8', 'title': 'test req', 'scope': 'scope', 'status': 'active', ...}
art_type = 'tasks'
basis = {'input_type': 'spec', 'input_sha256': '5555555555555555555555555555555555555555555555555555555555555555'}

    @pytest.mark.asyncio
    @pytest.mark.parametrize("art_type,basis", _BAD_BASIS)
    async def test_invalid_basis_returns_400_and_keeps_record(
        client, session_cookie, active_requirement, art_type, basis
    ):
        req_id = active_requirement["id"]
        seed = await _put(client, session_cookie, art_type,
                          {"requirement_id": req_id, "file_path": f"{art_type}.md", "sha256": SHA_A})
        assert seed.status_code == 201
        before = (await _get(client, session_cookie, art_type, req_id)).json()
    
        bad = await _put(client, session_cookie, art_type, {
            "requirement_id": req_id, "file_path": f"{art_type}-changed.md", "sha256": SHA_B, **basis,
        })
>       assert bad.status_code == 400
E       assert 200 == 400
E        +  where 200 = <Response [200 OK]>.status_code

tests\test_artifact_metadata.py:184: AssertionError
________ test_invalid_basis_returns_400_and_keeps_record[plan-basis2] _________

client = <httpx.AsyncClient object at 0x000002F0FBED9F90>
session_cookie = 'ps_session=97b95e55-fb02-4b72-8bb7-30817b7879b2'
active_requirement = {'id': '01ee39a0-d113-42b8-99ab-603e6a09c332', 'title': 'test req', 'scope': 'scope', 'status': 'active', ...}
art_type = 'plan'
basis = {'input_type': 'plan', 'input_sha256': '5555555555555555555555555555555555555555555555555555555555555555'}

    @pytest.mark.asyncio
    @pytest.mark.parametrize("art_type,basis", _BAD_BASIS)
    async def test_invalid_basis_returns_400_and_keeps_record(
        client, session_cookie, active_requirement, art_type, basis
    ):
        req_id = active_requirement["id"]
        seed = await _put(client, session_cookie, art_type,
                          {"requirement_id": req_id, "file_path": f"{art_type}.md", "sha256": SHA_A})
        assert seed.status_code == 201
        before = (await _get(client, session_cookie, art_type, req_id)).json()
    
        bad = await _put(client, session_cookie, art_type, {
            "requirement_id": req_id, "file_path": f"{art_type}-changed.md", "sha256": SHA_B, **basis,
        })
>       assert bad.status_code == 400
E       assert 200 == 400
E        +  where 200 = <Response [200 OK]>.status_code

tests\test_artifact_metadata.py:184: AssertionError
________ test_invalid_basis_returns_400_and_keeps_record[plan-basis3] _________

client = <httpx.AsyncClient object at 0x000002F0FBEE4090>
session_cookie = 'ps_session=01f73017-9adf-4fca-9d7a-415fe4a3d19f'
active_requirement = {'id': '9c44c309-e609-4c76-9274-8708d75b9907', 'title': 'test req', 'scope': 'scope', 'status': 'active', ...}
art_type = 'plan'
basis = {'input_type': 'foo', 'input_sha256': '5555555555555555555555555555555555555555555555555555555555555555'}

    @pytest.mark.asyncio
    @pytest.mark.parametrize("art_type,basis", _BAD_BASIS)
    async def test_invalid_basis_returns_400_and_keeps_record(
        client, session_cookie, active_requirement, art_type, basis
    ):
        req_id = active_requirement["id"]
        seed = await _put(client, session_cookie, art_type,
                          {"requirement_id": req_id, "file_path": f"{art_type}.md", "sha256": SHA_A})
        assert seed.status_code == 201
        before = (await _get(client, session_cookie, art_type, req_id)).json()
    
        bad = await _put(client, session_cookie, art_type, {
            "requirement_id": req_id, "file_path": f"{art_type}-changed.md", "sha256": SHA_B, **basis,
        })
>       assert bad.status_code == 400
E       assert 200 == 400
E        +  where 200 = <Response [200 OK]>.status_code

tests\test_artifact_metadata.py:184: AssertionError
________ test_invalid_basis_returns_400_and_keeps_record[plan-basis4] _________

client = <httpx.AsyncClient object at 0x000002F0FBEE7050>
session_cookie = 'ps_session=65fadd6e-25ac-4c1e-91df-0ddbe9d271f5'
active_requirement = {'id': '49a5ccc7-c138-436c-abd4-617f500e5758', 'title': 'test req', 'scope': 'scope', 'status': 'active', ...}
art_type = 'plan', basis = {'input_type': 'spec'}

    @pytest.mark.asyncio
    @pytest.mark.parametrize("art_type,basis", _BAD_BASIS)
    async def test_invalid_basis_returns_400_and_keeps_record(
        client, session_cookie, active_requirement, art_type, basis
    ):
        req_id = active_requirement["id"]
        seed = await _put(client, session_cookie, art_type,
                          {"requirement_id": req_id, "file_path": f"{art_type}.md", "sha256": SHA_A})
        assert seed.status_code == 201
        before = (await _get(client, session_cookie, art_type, req_id)).json()
    
        bad = await _put(client, session_cookie, art_type, {
            "requirement_id": req_id, "file_path": f"{art_type}-changed.md", "sha256": SHA_B, **basis,
        })
>       assert bad.status_code == 400
E       assert 200 == 400
E        +  where 200 = <Response [200 OK]>.status_code

tests\test_artifact_metadata.py:184: AssertionError
________ test_invalid_basis_returns_400_and_keeps_record[plan-basis5] _________

client = <httpx.AsyncClient object at 0x000002F0FBE29B50>
session_cookie = 'ps_session=e917f306-a8b7-432d-a7e9-dee20919f226'
active_requirement = {'id': '185e5562-33dc-44e3-873d-8fe2fe073c69', 'title': 'test req', 'scope': 'scope', 'status': 'active', ...}
art_type = 'plan'
basis = {'input_sha256': '5555555555555555555555555555555555555555555555555555555555555555'}

    @pytest.mark.asyncio
    @pytest.mark.parametrize("art_type,basis", _BAD_BASIS)
    async def test_invalid_basis_returns_400_and_keeps_record(
        client, session_cookie, active_requirement, art_type, basis
    ):
        req_id = active_requirement["id"]
        seed = await _put(client, session_cookie, art_type,
                          {"requirement_id": req_id, "file_path": f"{art_type}.md", "sha256": SHA_A})
        assert seed.status_code == 201
        before = (await _get(client, session_cookie, art_type, req_id)).json()
    
        bad = await _put(client, session_cookie, art_type, {
            "requirement_id": req_id, "file_path": f"{art_type}-changed.md", "sha256": SHA_B, **basis,
        })
>       assert bad.status_code == 400
E       assert 200 == 400
E        +  where 200 = <Response [200 OK]>.status_code

tests\test_artifact_metadata.py:184: AssertionError
_ test_malformed_sha256_returns_422[aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa] _

client = <httpx.AsyncClient object at 0x000002F0FBEEFC90>
session_cookie = 'ps_session=f165c477-1330-486c-9fac-1a3a9765cb28'
active_requirement = {'id': '95e45016-34d8-4ef7-830c-ca5f5bcb4001', 'title': 'test req', 'scope': 'scope', 'status': 'active', ...}
bad_sha = 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'

    @pytest.mark.asyncio
    @pytest.mark.parametrize("bad_sha", _BAD_SHAS)
    async def test_malformed_sha256_returns_422(client, session_cookie, active_requirement, bad_sha):
        req_id = active_requirement["id"]
        res = await _put(client, session_cookie, "spec",
                         {"requirement_id": req_id, "file_path": "spec.md", "sha256": bad_sha})
>       assert res.status_code == 422
E       assert 201 == 422
E        +  where 201 = <Response [201 Created]>.status_code

tests\test_artifact_metadata.py:205: AssertionError
_ test_malformed_sha256_returns_422[AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA] _

client = <httpx.AsyncClient object at 0x000002F0FBEE7390>
session_cookie = 'ps_session=02f6927a-f549-4d14-9717-6699d3b74169'
active_requirement = {'id': '57116794-d01f-4d96-a450-8bf8a5c83549', 'title': 'test req', 'scope': 'scope', 'status': 'active', ...}
bad_sha = 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'

    @pytest.mark.asyncio
    @pytest.mark.parametrize("bad_sha", _BAD_SHAS)
    async def test_malformed_sha256_returns_422(client, session_cookie, active_requirement, bad_sha):
        req_id = active_requirement["id"]
        res = await _put(client, session_cookie, "spec",
                         {"requirement_id": req_id, "file_path": "spec.md", "sha256": bad_sha})
>       assert res.status_code == 422
E       assert 201 == 422
E        +  where 201 = <Response [201 Created]>.status_code

tests\test_artifact_metadata.py:205: AssertionError
_ test_malformed_sha256_returns_422[aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\n] _

client = <httpx.AsyncClient object at 0x000002F0FBEE4D90>
session_cookie = 'ps_session=a2c1cfae-b2fc-4914-b764-36cf8463d09f'
active_requirement = {'id': '578b61f6-4322-4d3d-bad0-24f37045a84a', 'title': 'test req', 'scope': 'scope', 'status': 'active', ...}
bad_sha = 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\n'

    @pytest.mark.asyncio
    @pytest.mark.parametrize("bad_sha", _BAD_SHAS)
    async def test_malformed_sha256_returns_422(client, session_cookie, active_requirement, bad_sha):
        req_id = active_requirement["id"]
        res = await _put(client, session_cookie, "spec",
                         {"requirement_id": req_id, "file_path": "spec.md", "sha256": bad_sha})
>       assert res.status_code == 422
E       assert 201 == 422
E        +  where 201 = <Response [201 Created]>.status_code

tests\test_artifact_metadata.py:205: AssertionError
_ test_malformed_input_sha256_returns_422[aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa] _

client = <httpx.AsyncClient object at 0x000002F0FBF03750>
session_cookie = 'ps_session=69ea9d3e-307b-4251-8740-66276b8b2276'
active_requirement = {'id': '90d51130-fb01-44bd-90bc-1b839a5e22f3', 'title': 'test req', 'scope': 'scope', 'status': 'active', ...}
bad_sha = 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'

    @pytest.mark.asyncio
    @pytest.mark.parametrize("bad_sha", _BAD_SHAS)
    async def test_malformed_input_sha256_returns_422(client, session_cookie, active_requirement, bad_sha):
        req_id = active_requirement["id"]
        res = await _put(client, session_cookie, "plan", {
            "requirement_id": req_id, "file_path": "plan.md",
            "input_type": "spec", "input_sha256": bad_sha,
        })
>       assert res.status_code == 422
E       assert 201 == 422
E        +  where 201 = <Response [201 Created]>.status_code

tests\test_artifact_metadata.py:216: AssertionError
_ test_malformed_input_sha256_returns_422[AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA] _

client = <httpx.AsyncClient object at 0x000002F0FBDA7E50>
session_cookie = 'ps_session=98aa5135-db4c-48c1-ab25-70b7546d7a61'
active_requirement = {'id': 'c073b2c2-4ed1-402a-b443-dcea9c2b0106', 'title': 'test req', 'scope': 'scope', 'status': 'active', ...}
bad_sha = 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'

    @pytest.mark.asyncio
    @pytest.mark.parametrize("bad_sha", _BAD_SHAS)
    async def test_malformed_input_sha256_returns_422(client, session_cookie, active_requirement, bad_sha):
        req_id = active_requirement["id"]
        res = await _put(client, session_cookie, "plan", {
            "requirement_id": req_id, "file_path": "plan.md",
            "input_type": "spec", "input_sha256": bad_sha,
        })
>       assert res.status_code == 422
E       assert 201 == 422
E        +  where 201 = <Response [201 Created]>.status_code

tests\test_artifact_metadata.py:216: AssertionError
_ test_malformed_input_sha256_returns_422[aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\n] _

client = <httpx.AsyncClient object at 0x000002F0FBEF0E50>
session_cookie = 'ps_session=bc826194-3927-4e2a-b851-7df8afb62265'
active_requirement = {'id': 'b6a43f2d-bed1-4f59-885b-1087c5ef0a72', 'title': 'test req', 'scope': 'scope', 'status': 'active', ...}
bad_sha = 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\n'

    @pytest.mark.asyncio
    @pytest.mark.parametrize("bad_sha", _BAD_SHAS)
    async def test_malformed_input_sha256_returns_422(client, session_cookie, active_requirement, bad_sha):
        req_id = active_requirement["id"]
        res = await _put(client, session_cookie, "plan", {
            "requirement_id": req_id, "file_path": "plan.md",
            "input_type": "spec", "input_sha256": bad_sha,
        })
>       assert res.status_code == 422
E       assert 201 == 422
E        +  where 201 = <Response [201 Created]>.status_code

tests\test_artifact_metadata.py:216: AssertionError
______________________ test_unauthenticated_returns_401 _______________________

client = <httpx.AsyncClient object at 0x000002F0FBEF0410>
seeded = {'project_id': UUID('bd2aa040-2bc6-4ba4-b6ea-ae8f481496a9'), 'user_id': UUID('bb4a29b6-fbe5-452b-b750-c39b41e99aea'), 'password': 'testpw'}

    @pytest.mark.asyncio
    async def test_unauthenticated_returns_401(client, seeded):
        from app.main import app

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as bare:
            res = await bare.get("/api/v1/files", params={"path": SPEC_REL})
>       assert res.status_code == 401
E       assert 404 == 401
E        +  where 404 = <Response [404 Not Found]>.status_code

tests\test_files_endpoint.py:23: AssertionError
____________________ test_reads_spec_with_identical_bytes _____________________

client = <httpx.AsyncClient object at 0x000002F0FBEABF90>
session_cookie = 'ps_session=ce90eb8b-1142-459e-9f10-903c5d89b3c0'

    @pytest.mark.asyncio
    async def test_reads_spec_with_identical_bytes(client, session_cookie):
        res = await _get(client, session_cookie, SPEC_REL)
>       assert res.status_code == 200
E       assert 404 == 200
E        +  where 404 = <Response [404 Not Found]>.status_code

tests\test_files_endpoint.py:29: AssertionError
________________ test_outside_specs_returns_403[specs/../.env] ________________

client = <httpx.AsyncClient object at 0x000002F0FBDA61D0>
session_cookie = 'ps_session=b209a72d-daa9-4026-befb-a557b55aa01a'
path = 'specs/../.env'

    @pytest.mark.asyncio
    @pytest.mark.parametrize("path", [
        "specs/../.env",
        "protostar_server/app/main.py",
        str(pathlib.Path(__file__).resolve()),
    ])
    async def test_outside_specs_returns_403(client, session_cookie, path):
        res = await _get(client, session_cookie, path)
>       assert res.status_code == 403
E       assert 404 == 403
E        +  where 404 = <Response [404 Not Found]>.status_code

tests\test_files_endpoint.py:43: AssertionError
________ test_outside_specs_returns_403[protostar_server/app/main.py] _________

client = <httpx.AsyncClient object at 0x000002F0FBEE62D0>
session_cookie = 'ps_session=c83b6cce-fb74-42b6-a17a-561484ea28a5'
path = 'protostar_server/app/main.py'

    @pytest.mark.asyncio
    @pytest.mark.parametrize("path", [
        "specs/../.env",
        "protostar_server/app/main.py",
        str(pathlib.Path(__file__).resolve()),
    ])
    async def test_outside_specs_returns_403(client, session_cookie, path):
        res = await _get(client, session_cookie, path)
>       assert res.status_code == 403
E       assert 404 == 403
E        +  where 404 = <Response [404 Not Found]>.status_code

tests\test_files_endpoint.py:43: AssertionError
_ test_outside_specs_returns_403[C:\\Users\\miao\\Projects\\LingKoiTech\\protostar\\protostar_server\\tests\\test_files_endpoint.py] _

client = <httpx.AsyncClient object at 0x000002F0FBDA5E90>
session_cookie = 'ps_session=a770a6a4-9e09-440a-bfd7-f3933d4097e3'
path = 'C:\\Users\\miao\\Projects\\LingKoiTech\\protostar\\protostar_server\\tests\\test_files_endpoint.py'

    @pytest.mark.asyncio
    @pytest.mark.parametrize("path", [
        "specs/../.env",
        "protostar_server/app/main.py",
        str(pathlib.Path(__file__).resolve()),
    ])
    async def test_outside_specs_returns_403(client, session_cookie, path):
        res = await _get(client, session_cookie, path)
>       assert res.status_code == 403
E       assert 404 == 403
E        +  where 404 = <Response [404 Not Found]>.status_code

tests\test_files_endpoint.py:43: AssertionError
_____________________ test_missing_path_param_returns_422 _____________________

client = <httpx.AsyncClient object at 0x000002F0FBF1A790>
session_cookie = 'ps_session=dad48443-91b0-4942-aba7-efd5b6be49c2'

    @pytest.mark.asyncio
    async def test_missing_path_param_returns_422(client, session_cookie):
        res = await client.get("/api/v1/files", headers={"Cookie": session_cookie})
>       assert res.status_code == 422
E       assert 404 == 422
E        +  where 404 = <Response [404 Not Found]>.status_code

tests\test_files_endpoint.py:57: AssertionError
___________________ test_non_utf8_returns_415_without_body ____________________

client = <httpx.AsyncClient object at 0x000002F0FBEC2150>
session_cookie = 'ps_session=921945da-7495-46c0-846c-54bc4212ebb0'
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x000002F0FBF37CD0>
tmp_path = WindowsPath('C:/Users/miao/AppData/Local/Temp/pytest-of-miao/pytest-7/test_non_utf8_returns_415_with0')

    @pytest.mark.asyncio
    async def test_non_utf8_returns_415_without_body(client, session_cookie, monkeypatch, tmp_path):
>       import app.routers.files as files_mod
E       ModuleNotFoundError: No module named 'app.routers.files'

tests\test_files_endpoint.py:62: ModuleNotFoundError
___________________ test_symlink_escaping_specs_returns_403 ___________________

client = <httpx.AsyncClient object at 0x000002F0FBEEDC10>
session_cookie = 'ps_session=782fdcab-6bd2-4948-aa96-c47e3276c3a3'
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x000002F0FBEEF890>
tmp_path = WindowsPath('C:/Users/miao/AppData/Local/Temp/pytest-of-miao/pytest-7/test_symlink_escaping_specs_re0')

    @pytest.mark.asyncio
    async def test_symlink_escaping_specs_returns_403(client, session_cookie, monkeypatch, tmp_path):
>       import app.routers.files as files_mod
E       ModuleNotFoundError: No module named 'app.routers.files'

tests\test_files_endpoint.py:77: ModuleNotFoundError
=========================== short test summary info ===========================
FAILED tests/test_artifact_metadata.py::test_version_and_author_lifecycle - KeyError: 'version'
FAILED tests/test_artifact_metadata.py::test_responses_and_gets_include_new_fields - AssertionError: assert 'version' in {'id': 'becf10b2-a4a2-4f94-ba2a-bbe09c5357b6', 'requirement_id': '4e9f0722-ba1f-4182-a2d1-2c2ee0bdacaa', 'type': 'spec', 'file_path': 'spec.md', ...}
 +  where {'id': 'becf10b2-a4a2-4f94-ba2a-bbe09c5357b6', 'requirement_id': '4e9f0722-ba1f-4182-a2d1-2c2ee0bdacaa', 'type': 'spec', 'file_path': 'spec.md', ...} = json()
 +    where json = <Response [201 Created]>.json
FAILED tests/test_artifact_metadata.py::test_legacy_call_shape_still_works - KeyError: 'version'
FAILED tests/test_artifact_metadata.py::test_plan_basis_roundtrip - KeyError: 'input_type'
FAILED tests/test_artifact_metadata.py::test_invalid_basis_returns_400_and_keeps_record[spec-basis0] - assert 200 == 400
 +  where 200 = <Response [200 OK]>.status_code
FAILED tests/test_artifact_metadata.py::test_invalid_basis_returns_400_and_keeps_record[tasks-basis1] - assert 200 == 400
 +  where 200 = <Response [200 OK]>.status_code
FAILED tests/test_artifact_metadata.py::test_invalid_basis_returns_400_and_keeps_record[plan-basis2] - assert 200 == 400
 +  where 200 = <Response [200 OK]>.status_code
FAILED tests/test_artifact_metadata.py::test_invalid_basis_returns_400_and_keeps_record[plan-basis3] - assert 200 == 400
 +  where 200 = <Response [200 OK]>.status_code
FAILED tests/test_artifact_metadata.py::test_invalid_basis_returns_400_and_keeps_record[plan-basis4] - assert 200 == 400
 +  where 200 = <Response [200 OK]>.status_code
FAILED tests/test_artifact_metadata.py::test_invalid_basis_returns_400_and_keeps_record[plan-basis5] - assert 200 == 400
 +  where 200 = <Response [200 OK]>.status_code
FAILED tests/test_artifact_metadata.py::test_malformed_sha256_returns_422[aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa] - assert 201 == 422
 +  where 201 = <Response [201 Created]>.status_code
FAILED tests/test_artifact_metadata.py::test_malformed_sha256_returns_422[AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA] - assert 201 == 422
 +  where 201 = <Response [201 Created]>.status_code
FAILED tests/test_artifact_metadata.py::test_malformed_sha256_returns_422[aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\n] - assert 201 == 422
 +  where 201 = <Response [201 Created]>.status_code
FAILED tests/test_artifact_metadata.py::test_malformed_input_sha256_returns_422[aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa] - assert 201 == 422
 +  where 201 = <Response [201 Created]>.status_code
FAILED tests/test_artifact_metadata.py::test_malformed_input_sha256_returns_422[AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA] - assert 201 == 422
 +  where 201 = <Response [201 Created]>.status_code
FAILED tests/test_artifact_metadata.py::test_malformed_input_sha256_returns_422[aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\n] - assert 201 == 422
 +  where 201 = <Response [201 Created]>.status_code
FAILED tests/test_files_endpoint.py::test_unauthenticated_returns_401 - assert 404 == 401
 +  where 404 = <Response [404 Not Found]>.status_code
FAILED tests/test_files_endpoint.py::test_reads_spec_with_identical_bytes - assert 404 == 200
 +  where 404 = <Response [404 Not Found]>.status_code
FAILED tests/test_files_endpoint.py::test_outside_specs_returns_403[specs/../.env] - assert 404 == 403
 +  where 404 = <Response [404 Not Found]>.status_code
FAILED tests/test_files_endpoint.py::test_outside_specs_returns_403[protostar_server/app/main.py] - assert 404 == 403
 +  where 404 = <Response [404 Not Found]>.status_code
FAILED tests/test_files_endpoint.py::test_outside_specs_returns_403[C:\\Users\\miao\\Projects\\LingKoiTech\\protostar\\protostar_server\\tests\\test_files_endpoint.py] - assert 404 == 403
 +  where 404 = <Response [404 Not Found]>.status_code
FAILED tests/test_files_endpoint.py::test_missing_path_param_returns_422 - assert 404 == 422
 +  where 404 = <Response [404 Not Found]>.status_code
FAILED tests/test_files_endpoint.py::test_non_utf8_returns_415_without_body - ModuleNotFoundError: No module named 'app.routers.files'
FAILED tests/test_files_endpoint.py::test_symlink_escaping_specs_returns_403 - ModuleNotFoundError: No module named 'app.routers.files'
24 failed, 4 passed in 18.10s
exit=1
```

### （补充：完整输出原文，来源 docs/temp/t011-3.log）

命令三的完整输出原文（含 pytest-asyncio 提示行）：

```
C:\Users\miao\Projects\LingKoiTech\protostar\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_fixture_loop_scope" is unset.
The event loop scope for asynchronous fixtures will default to the fixture scope. Future versions of pytest-asyncio will default the loop scope for asynchronous fixtures to "function" scope. Set the default fixture loop scope explicitly in order to avoid unexpected behavior in the future. Valid fixture loop scopes are: "function", "class", "module", "package", "session". Set it to "fixture-scope" to keep the current behavior.

  warnings.warn(PytestDeprecationWarning(_DEFAULT_FIXTURE_LOOP_SCOPE_UNSET))
..F...                                                                   [100%]
================================== FAILURES ===================================
_________________ test_second_active_requirement_returns_409 __________________

client = <httpx.AsyncClient object at 0x000001E42E6FF190>
session_cookie = 'ps_session=818d9882-fa15-422f-8ef3-befc98d14082'
active_requirement = {'id': '7f25cd48-4594-4278-82ed-81e7ba940569', 'title': 'test req', 'scope': 'scope', 'status': 'active', ...}

    @pytest.mark.asyncio
    async def test_second_active_requirement_returns_409(client, session_cookie, active_requirement):
        """FR-002：同 project 第二条 active 需求 → 409。"""
        r = await client.post("/api/v1/requirements",
                              json={"title": "second req", "scope": "scope"},
                              headers={"Cookie": session_cookie})
>       assert r.status_code == 409
E       assert 201 == 409
E        +  where 201 = <Response [201 Created]>.status_code

tests\test_constraints.py:51: AssertionError
=========================== short test summary info ===========================
FAILED tests/test_constraints.py::test_second_active_requirement_returns_409 - assert 201 == 409
 +  where 201 = <Response [201 Created]>.status_code
1 failed, 5 passed in 4.84s
exit=1
```

## Stage 2 迁移前基线（T012）

- 任务编号：T012
- 输入条件：`DATABASE_URL=$DEV_URL`（运行前核对：主机 127.0.0.1、库 protostar_dev）；dev 库迁移前版本为 `9205120d3abe`（`alembic upgrade b2c3d4e5f6a7` 输出的第一条升级即从该版本起）
- 记录时间：Tue Nov 17 18:53:45 CST 2026
- 分类：通过；N=3（N≥1，不需要造行，未启动 server）

```
$ (cd protostar_server && DATABASE_URL=$DEV_URL ../.venv/Scripts/python.exe -m alembic upgrade b2c3d4e5f6a7)
INFO  [alembic.runtime.migration] Context impl PostgresqlImpl.
INFO  [alembic.runtime.migration] Will assume transactional DDL.
INFO  [alembic.runtime.migration] Running upgrade 9205120d3abe -> a1b2c3d4e5f6, add_requirement_number
INFO  [alembic.runtime.migration] Running upgrade a1b2c3d4e5f6 -> b2c3d4e5f6a7, add_requirement_type_priority
exit=0

$ (cd protostar_server && DATABASE_URL=$DEV_URL ../.venv/Scripts/python.exe -m alembic current)
INFO  [alembic.runtime.migration] Context impl PostgresqlImpl.
INFO  [alembic.runtime.migration] Will assume transactional DDL.
b2c3d4e5f6a7 (head)
exit=0

$ (cd protostar_server && DATABASE_URL=$DEV_URL ../.venv/Scripts/python.exe scripts/verify_005.py count)
artifacts rows: 3
exit=0
```

## Stage 3 迁移与回填（SC-001）

- 任务编号：T013
- 输入条件：dev 库 `DATABASE_URL=$DEV_URL`（127.0.0.1 / protostar_dev）、测试库 `DATABASE_URL=$TEST_URL`（127.0.0.1 / protostar_test）；T012 记录的 N=3（迁移前 dev 库 artifacts 3 行，版本 `b2c3d4e5f6a7`）；迁移文件 `c3d4e5f6a7b8_add_artifact_version_metadata.py`
- 命令：均在 `protostar_server/` 下，每条显式写 `DATABASE_URL=$DEV_URL` 或 `$TEST_URL`；以下为各命令原文输出与退出码（`$ …` 行为命令说明）
- 记录时间：Tue Nov 17 18:54:14 CST 2026（全部命令结束时刻；此时 dev 库 artifacts 仍为 3 行，未启动 server、未运行 e2e_acceptance.py）
- 分类：通过

```
$ alembic upgrade head (DEV)
INFO  [alembic.runtime.migration] Context impl PostgresqlImpl.
INFO  [alembic.runtime.migration] Will assume transactional DDL.
INFO  [alembic.runtime.migration] Running upgrade b2c3d4e5f6a7 -> c3d4e5f6a7b8, add_artifact_version_metadata
exit=0

$ alembic current (DEV)
INFO  [alembic.runtime.migration] Context impl PostgresqlImpl.
INFO  [alembic.runtime.migration] Will assume transactional DDL.
c3d4e5f6a7b8 (head)
exit=0

$ schema --expect-backfilled 3
PASS  列 version 类型/可空性  [type=integer/int4 len=None nullable=NO]
PASS  列 created_by 类型/可空性  [type=character varying/varchar len=None nullable=NO]
PASS  列 updated_by 类型/可空性  [type=character varying/varchar len=None nullable=NO]
PASS  列 sha256 类型/可空性  [type=character varying/varchar len=64 nullable=YES]
PASS  列 input_type 类型/可空性  [type=USER-DEFINED/artifact_type len=None nullable=YES]
PASS  列 input_sha256 类型/可空性  [type=character varying/varchar len=64 nullable=YES]
PASS  uq_artifacts_requirement_type 仍在
PASS  artifacts 行数 == 3  [实际 3]
PASS  存量行全部回填（version=1、unrecorded、其余为空）  [不符行数 0]

ALL PASS
exit=0

$ alembic downgrade b2c3d4e5f6a7 (DEV)
INFO  [alembic.runtime.migration] Context impl PostgresqlImpl.
INFO  [alembic.runtime.migration] Will assume transactional DDL.
INFO  [alembic.runtime.migration] Running downgrade c3d4e5f6a7b8 -> b2c3d4e5f6a7, add_artifact_version_metadata
exit=0

$ schema --absent
PASS  列 version 不存在
PASS  列 created_by 不存在
PASS  列 updated_by 不存在
PASS  列 sha256 不存在
PASS  列 input_type 不存在
PASS  列 input_sha256 不存在

ALL PASS
exit=0

$ alembic upgrade head (DEV) round trip
INFO  [alembic.runtime.migration] Context impl PostgresqlImpl.
INFO  [alembic.runtime.migration] Will assume transactional DDL.
INFO  [alembic.runtime.migration] Running upgrade b2c3d4e5f6a7 -> c3d4e5f6a7b8, add_artifact_version_metadata
exit=0

$ alembic current (DEV)
INFO  [alembic.runtime.migration] Context impl PostgresqlImpl.
INFO  [alembic.runtime.migration] Will assume transactional DDL.
c3d4e5f6a7b8 (head)
exit=0

$ schema --expect-backfilled 3 (after round trip)
PASS  列 version 类型/可空性  [type=integer/int4 len=None nullable=NO]
PASS  列 created_by 类型/可空性  [type=character varying/varchar len=None nullable=NO]
PASS  列 updated_by 类型/可空性  [type=character varying/varchar len=None nullable=NO]
PASS  列 sha256 类型/可空性  [type=character varying/varchar len=64 nullable=YES]
PASS  列 input_type 类型/可空性  [type=USER-DEFINED/artifact_type len=None nullable=YES]
PASS  列 input_sha256 类型/可空性  [type=character varying/varchar len=64 nullable=YES]
PASS  uq_artifacts_requirement_type 仍在
PASS  artifacts 行数 == 3  [实际 3]
PASS  存量行全部回填（version=1、unrecorded、其余为空）  [不符行数 0]

ALL PASS
exit=0

$ alembic upgrade head (TEST)
INFO  [alembic.runtime.migration] Context impl PostgresqlImpl.
INFO  [alembic.runtime.migration] Will assume transactional DDL.
INFO  [alembic.runtime.migration] Running upgrade b2c3d4e5f6a7 -> c3d4e5f6a7b8, add_artifact_version_metadata
exit=0

$ alembic current (TEST)
INFO  [alembic.runtime.migration] Context impl PostgresqlImpl.
INFO  [alembic.runtime.migration] Will assume transactional DDL.
c3d4e5f6a7b8 (head)
exit=0

Tue Nov 17 18:54:14 CST 2026
```

## Stage 4 models（T014）

- 任务编号：T014
- 输入条件：`DATABASE_URL=$DEV_URL`（主机 127.0.0.1:49217，库 protostar_dev，仅用于满足 `app.database` 导入）；模型与 Schema 已按 tasks 修改
- 命令：`( cd protostar_server && DATABASE_URL=$DEV_URL ../.venv/Scripts/python.exe scripts/verify_005.py models )`
- RED 对照：见上文「Stage 1 models RED（T004）」（退出码 1，15 项 FAIL）
- 记录时间：Tue Nov 17 19:20:35 CST 2026
- 分类：通过（GREEN）

```
PASS  Artifact.__table__ 含列 version
PASS  Artifact.__table__ 含列 created_by
PASS  Artifact.__table__ 含列 updated_by
PASS  Artifact.__table__ 含列 sha256
PASS  Artifact.__table__ 含列 input_type
PASS  Artifact.__table__ 含列 input_sha256
PASS  ArtifactUpsert 含字段 sha256
PASS  ArtifactUpsert 含字段 input_type
PASS  ArtifactUpsert 含字段 input_sha256
PASS  ArtifactResponse 含字段 version
PASS  ArtifactResponse 含字段 created_by
PASS  ArtifactResponse 含字段 updated_by
PASS  ArtifactResponse 含字段 sha256
PASS  ArtifactResponse 含字段 input_type
PASS  ArtifactResponse 含字段 input_sha256
PASS  ArtifactUpsert.input_type 不是 Literal（400 路径可达）  [str | None]
ok
exit=0
```

## Stage 5 GREEN（T015）

### 5.0 主线程在实施阶段补充的回归用例（补充决定 B）

- 任务编号：T015（前置）
- 说明：这是主线程在实施阶段补充的回归用例 `tests/test_artifact_metadata.py::test_legacy_calls_for_all_three_types_omit_basis`：对同一需求依次登记 spec、plan、tasks，三者都只带 `requirement_id` 与 `file_path`，断言首次均返回 201、`input_type` 与 `input_sha256` 为 null（对应 002–004 的 `e2e_acceptance.py` 调用方式，SC-007）。
- 输入条件：`DATABASE_URL=$TEST_URL`（主机 127.0.0.1:49217，库 protostar_test，head `c3d4e5f6a7b8`）；T014 已完成、T015 尚未实现（`upsert_artifact` 仍是旧代码）
- 命令：`( cd protostar_server && DATABASE_URL=$TEST_URL ../.venv/Scripts/python.exe -m pytest tests/test_artifact_metadata.py -q -k test_legacy_calls_for_all_three_types_omit_basis )`
- 退出码：1
- 记录时间：Tue Nov 17 19:21:42 CST 2026
- 分类：与补充决定 B 预期不同：主线程预期「当前代码下会通过」，实际失败（409）。原因：T013 迁移已把 `version/created_by/updated_by` 设为 NOT NULL 且不带 server_default，旧 `upsert_artifact` 不写这三列，INSERT 触发 IntegrityError，被旧代码的 `except IntegrityError → 409` 捕获。这是 T013 之后、T015 之前的中间状态，不是回归；该用例在 T015 之后转为通过（见 5.1），继续作为防回归用例。

```
F                                                                        [100%]
================================== FAILURES ===================================
______________ test_legacy_calls_for_all_three_types_omit_basis _______________
tests\test_artifact_metadata.py:126: in test_legacy_calls_for_all_three_types_omit_basis
    assert res.status_code == 201, art_type
E   AssertionError: spec
E   assert 409 == 201
E    +  where 409 = <Response [409 Conflict]>.status_code
=========================== short test summary info ===========================
FAILED tests/test_artifact_metadata.py::test_legacy_calls_for_all_three_types_omit_basis - AssertionError: spec
assert 409 == 201
 +  where 409 = <Response [409 Conflict]>.status_code
1 failed, 19 deselected in 1.09s
exit=1
```

（输出中省略 pytest-asyncio 的一条 `PytestDeprecationWarning` 提示行，其余为原文。）

同一状态下（T014 完成、T015 未实现）整个 `tests/test_artifact_metadata.py` 的运行结果：`11 failed, 9 passed in 11.77s`，exit=1，失败项均为 `assert 409 == 201`（原因同上）。

### 5.1 test_artifact_metadata.py

- 输入条件：`DATABASE_URL=$TEST_URL`（127.0.0.1:49217/protostar_test）；T015 已实现（`_validate_basis`、`INSERT … ON CONFLICT DO NOTHING RETURNING`、`SELECT … FOR UPDATE`、带 `populate_existing` 的 UPDATE、已删除 409 分支）
- 命令：`( cd protostar_server && DATABASE_URL=$TEST_URL ../.venv/Scripts/python.exe -m pytest tests/test_artifact_metadata.py -q )`
- 退出码：0
- 记录时间：Tue Nov 17 19:22:19 CST 2026
- 分类：通过（RED → GREEN）

```
....................                                                     [100%]
20 passed in 11.70s
exit=0
```

（省略 pytest-asyncio 的 `PytestDeprecationWarning` 提示行。）

### 5.2 整套（排除 test_files_endpoint.py）

- 输入条件：同上
- 命令：`( cd protostar_server && DATABASE_URL=$TEST_URL ../.venv/Scripts/python.exe -m pytest tests -q --ignore=tests/test_files_endpoint.py )`
- 退出码：1
- 记录时间：Tue Nov 17 19:22:38 CST 2026
- 分类：产品缺陷（005 之前已存在，非 005 引入）。唯一失败用例 `tests/test_constraints.py::test_second_active_requirement_returns_409`：003 移除了 `uq_requirements_project_active`，该测试未更新；不在 005 Files 内，不修改。与 tasks Verify「整套退出码 0」的差异：退出码为 1，仅由此 1 个既有用例造成，其余 25 项全部通过（含既有用例对 `PUT /artifacts/*` 接受 200/201 的断言）。

```
......................F...                                               [100%]
================================== FAILURES ===================================
_________________ test_second_active_requirement_returns_409 __________________

client = <httpx.AsyncClient object at 0x000002101E9C89D0>
session_cookie = 'ps_session=9eb8a6b6-ef5d-472a-8d4e-d187b9a20571'
active_requirement = {'id': '7c8b82ba-31b9-424c-9a4a-f09357672a50', 'title': 'test req', 'scope': 'scope', 'status': 'active', ...}

    @pytest.mark.asyncio
    async def test_second_active_requirement_returns_409(client, session_cookie, active_requirement):
        """FR-002：同 project 第二条 active 需求 → 409。"""
        r = await client.post("/api/v1/requirements",
                              json={"title": "second req", "scope": "scope"},
                              headers={"Cookie": session_cookie})
>       assert r.status_code == 409
E       assert 201 == 409
E        +  where 201 = <Response [201 Created]>.status_code

tests\test_constraints.py:51: AssertionError
=========================== short test summary info ===========================
FAILED tests/test_constraints.py::test_second_active_requirement_returns_409 - assert 201 == 409
 +  where 201 = <Response [201 Created]>.status_code
1 failed, 25 passed in 17.44s
exit=1
```

（省略 pytest-asyncio 的 `PytestDeprecationWarning` 提示行。）

### （补充：完整输出原文，来源 docs/temp/t015_pre.txt）

5.0 的完整输出原文（首行为该文件写入时的 `date` 输出；已核对不含机密取值）：

```
Tue Nov 17 19:21:42 CST 2026
C:\Users\miao\Projects\LingKoiTech\protostar\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_fixture_loop_scope" is unset.
The event loop scope for asynchronous fixtures will default to the fixture scope. Future versions of pytest-asyncio will default the loop scope for asynchronous fixtures to "function" scope. Set the default fixture loop scope explicitly in order to avoid unexpected behavior in the future. Valid fixture loop scopes are: "function", "class", "module", "package", "session". Set it to "fixture-scope" to keep the current behavior.

  warnings.warn(PytestDeprecationWarning(_DEFAULT_FIXTURE_LOOP_SCOPE_UNSET))
F                                                                        [100%]
================================== FAILURES ===================================
______________ test_legacy_calls_for_all_three_types_omit_basis _______________
tests\test_artifact_metadata.py:126: in test_legacy_calls_for_all_three_types_omit_basis
    assert res.status_code == 201, art_type
E   AssertionError: spec
E   assert 409 == 201
E    +  where 409 = <Response [409 Conflict]>.status_code
=========================== short test summary info ===========================
FAILED tests/test_artifact_metadata.py::test_legacy_calls_for_all_three_types_omit_basis - AssertionError: spec
assert 409 == 201
 +  where 409 = <Response [409 Conflict]>.status_code
1 failed, 19 deselected in 1.09s
exit=1
```

### （补充：5.1 的完整输出原文，来源：该次命令的终端输出）

5.1 的 pytest 输出无单独日志文件；以下为该次运行终端输出的完整原文（已核对不含机密取值；`date` 行为命令前打印）：

```
Tue Nov 17 19:22:19 CST 2026
C:\Users\miao\Projects\LingKoiTech\protostar\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_fixture_loop_scope" is unset.
The event loop scope for asynchronous fixtures will default to the fixture scope. Future versions of pytest-asyncio will default the loop scope for asynchronous fixtures to "function" scope. Set the default fixture loop scope explicitly in order to avoid unexpected behavior in the future. Valid fixture loop scopes are: "function", "class", "module", "package", "session". Set it to "fixture-scope" to keep the current behavior.

  warnings.warn(PytestDeprecationWarning(_DEFAULT_FIXTURE_LOOP_SCOPE_UNSET))
....................                                                     [100%]
20 passed in 11.70s
exit=0
```

### （补充：完整输出原文，来源 docs/temp/t015_full.txt）

5.2 的完整输出原文（已核对不含机密取值）：

```
C:\Users\miao\Projects\LingKoiTech\protostar\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_fixture_loop_scope" is unset.
The event loop scope for asynchronous fixtures will default to the fixture scope. Future versions of pytest-asyncio will default the loop scope for asynchronous fixtures to "function" scope. Set the default fixture loop scope explicitly in order to avoid unexpected behavior in the future. Valid fixture loop scopes are: "function", "class", "module", "package", "session". Set it to "fixture-scope" to keep the current behavior.

  warnings.warn(PytestDeprecationWarning(_DEFAULT_FIXTURE_LOOP_SCOPE_UNSET))
......................F...                                               [100%]
================================== FAILURES ===================================
_________________ test_second_active_requirement_returns_409 __________________

client = <httpx.AsyncClient object at 0x000002101E9C89D0>
session_cookie = 'ps_session=9eb8a6b6-ef5d-472a-8d4e-d187b9a20571'
active_requirement = {'id': '7c8b82ba-31b9-424c-9a4a-f09357672a50', 'title': 'test req', 'scope': 'scope', 'status': 'active', ...}

    @pytest.mark.asyncio
    async def test_second_active_requirement_returns_409(client, session_cookie, active_requirement):
        """FR-002：同 project 第二条 active 需求 → 409。"""
        r = await client.post("/api/v1/requirements",
                              json={"title": "second req", "scope": "scope"},
                              headers={"Cookie": session_cookie})
>       assert r.status_code == 409
E       assert 201 == 409
E        +  where 201 = <Response [201 Created]>.status_code

tests\test_constraints.py:51: AssertionError
=========================== short test summary info ===========================
FAILED tests/test_constraints.py::test_second_active_requirement_returns_409 - assert 201 == 409
 +  where 201 = <Response [201 Created]>.status_code
1 failed, 25 passed in 17.44s
exit=1
```

## Stage 6 GREEN（T016）

### 6.1 test_files_endpoint.py

- 任务编号：T016
- 输入条件：`DATABASE_URL=$TEST_URL`（127.0.0.1:49217/protostar_test）；`routers/files.py` 已新建并在 `main.py` 注册
- 命令：`( cd protostar_server && DATABASE_URL=$TEST_URL ../.venv/Scripts/python.exe -m pytest tests/test_files_endpoint.py -q -rs )`
- 退出码：0
- 记录时间：Tue Nov 17 19:23:17 CST 2026
- 分类：通过。`skipped` 数量：0，符号链接用例（`test_symlink_escaping_specs_returns_403`）在本机有符号链接权限，实际运行并通过，未跳过。

```
.........                                                                [100%]
9 passed in 4.44s
exit=0
```

（省略 pytest-asyncio 的 `PytestDeprecationWarning` 提示行。）

### 6.2 整套

- 命令：`( cd protostar_server && DATABASE_URL=$TEST_URL ../.venv/Scripts/python.exe -m pytest tests -q -rs )`
- 退出码：1
- 记录时间：Tue Nov 17 19:23:23 CST 2026
- 分类：产品缺陷（005 之前已存在，非 005 引入）。仅 `tests/test_constraints.py::test_second_active_requirement_returns_409` 失败（原因见 5.2），其余 34 项通过，0 skipped。与 tasks Verify「整套退出码 0」的差异同 5.2。

```
......................F............                                      [100%]
================================== FAILURES ===================================
_________________ test_second_active_requirement_returns_409 __________________

client = <httpx.AsyncClient object at 0x000001E434682FD0>
session_cookie = 'ps_session=857f8ff3-3b16-4fd1-81c0-48f1af8ceefc'
active_requirement = {'id': '50746235-cb4a-4d05-aa83-c8fa36a26cd6', 'title': 'test req', 'scope': 'scope', 'status': 'active', ...}

    @pytest.mark.asyncio
    async def test_second_active_requirement_returns_409(client, session_cookie, active_requirement):
        """FR-002：同 project 第二条 active 需求 → 409。"""
        r = await client.post("/api/v1/requirements",
                              json={"title": "second req", "scope": "scope"},
                              headers={"Cookie": session_cookie})
>       assert r.status_code == 409
E       assert 201 == 409
E        +  where 201 = <Response [201 Created]>.status_code

tests\test_constraints.py:51: AssertionError
1 failed, 34 passed in 22.29s
exit=1
```

（省略 pytest-asyncio 的 `PytestDeprecationWarning` 提示行。）

### （补充：完整输出原文，来源 docs/temp/t016_files.txt）

6.1 的完整输出原文（已核对不含机密取值）：

```
C:\Users\miao\Projects\LingKoiTech\protostar\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_fixture_loop_scope" is unset.
The event loop scope for asynchronous fixtures will default to the fixture scope. Future versions of pytest-asyncio will default the loop scope for asynchronous fixtures to "function" scope. Set the default fixture loop scope explicitly in order to avoid unexpected behavior in the future. Valid fixture loop scopes are: "function", "class", "module", "package", "session". Set it to "fixture-scope" to keep the current behavior.

  warnings.warn(PytestDeprecationWarning(_DEFAULT_FIXTURE_LOOP_SCOPE_UNSET))
.........                                                                [100%]
9 passed in 4.44s
exit=0
```

### （补充：完整输出原文，来源 docs/temp/t016_full.txt）

6.2 的完整输出原文（已核对不含机密取值）：

```
C:\Users\miao\Projects\LingKoiTech\protostar\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_fixture_loop_scope" is unset.
The event loop scope for asynchronous fixtures will default to the fixture scope. Future versions of pytest-asyncio will default the loop scope for asynchronous fixtures to "function" scope. Set the default fixture loop scope explicitly in order to avoid unexpected behavior in the future. Valid fixture loop scopes are: "function", "class", "module", "package", "session". Set it to "fixture-scope" to keep the current behavior.

  warnings.warn(PytestDeprecationWarning(_DEFAULT_FIXTURE_LOOP_SCOPE_UNSET))
......................F............                                      [100%]
================================== FAILURES ===================================
_________________ test_second_active_requirement_returns_409 __________________

client = <httpx.AsyncClient object at 0x000001E434682FD0>
session_cookie = 'ps_session=857f8ff3-3b16-4fd1-81c0-48f1af8ceefc'
active_requirement = {'id': '50746235-cb4a-4d05-aa83-c8fa36a26cd6', 'title': 'test req', 'scope': 'scope', 'status': 'active', ...}

    @pytest.mark.asyncio
    async def test_second_active_requirement_returns_409(client, session_cookie, active_requirement):
        """FR-002：同 project 第二条 active 需求 → 409。"""
        r = await client.post("/api/v1/requirements",
                              json={"title": "second req", "scope": "scope"},
                              headers={"Cookie": session_cookie})
>       assert r.status_code == 409
E       assert 201 == 409
E        +  where 201 = <Response [201 Created]>.status_code

tests\test_constraints.py:51: AssertionError
1 failed, 34 passed in 22.29s
exit=1
```

## Stage 7 tsc（T017、T018）

- 任务编号：T017、T018
- 输入条件：`ArtifactVersions.tsx` 新建（T017）；`requirements/[id]/page.tsx` 改为 client 取数并挂载区块（T018）
- 命令：`( cd protostar_gui && node_modules/.bin/tsc --noEmit )`
- 分类：通过（两次均为退出码 0、无输出）

T017 完成后：

```
Tue Nov 17 19:24:20 CST 2026
exit=0
```

T018 完成后：

```
Tue Nov 17 19:24:49 CST 2026
exit=0
```

## Stage 8.1 启动（T019）

- 任务编号：T019
- 前置确认：上文「Stage 3 迁移与回填（SC-001）」节已存在（T013 的回填证据已入 acceptance.md）；`tsc`、pytest 状态见 Stage 5～7（pytest 仅 `test_second_active_requirement_returns_409` 这一个既有失败）；E1 已导出（只取 `ADMIN_PASSWORD`、`SECRET_KEY`、`WORKER_BEARER_TOKEN`，`.env` 的 `DATABASE_URL` 未载入）；启动前 `env | grep -c "^DATABASE_URL="` 为 0，并执行了 `unset DATABASE_URL`；启动前 `netstat -ano | grep -E ":(3000|8000) "` 无输出（两个端口都没有监听）。
- 命令：`unset DATABASE_URL; nohup .venv/Scripts/python.exe bootstrap_server.py > docs/temp/005-server.log 2>&1 &`，随后 `echo $!`
- 记录时间：Tue Nov 17 19:37:41 CST 2026（启动）；Tue Nov 17 19:38:15 CST 2026（核对）
- `echo $!` 得到的 PID：57800（`bootstrap_server.py` 进程，在 `tasklist` 中存在）
- 监听 PID（`netstat -ano | grep ":8000 " | grep LISTENING`）：35132（日志 `Started server process [35132]`，与 `$!` 不同，T024 同时按两个 PID 停止）
- 本机 pgserver 端口与此前不同（此前验证用 49217，本次日志显示 59002）：pgserver 在本机重新拉起了实例；这是 pgserver 句柄行为，不是连接了别的库。第一次调用 pgserver 没有出现需要重试的失败。
- 日志文件 `docs/temp/005-server.log` 被 `.gitignore` 忽略，是本机日志。日志中三个机密取值均未出现（`grep -c -F` 命中数 0、0、0）。
- 分类：通过

日志原文（`DATABASE_URL=` 行的用户信息 `postgres:` 为空密码，无机密）：

```
protostar_dev already exists
pgserver ready: postgresql://postgres:@127.0.0.1:59002/postgres
DATABASE_URL=postgresql+psycopg://postgres:@127.0.0.1:59002/protostar_dev
=== alembic upgrade head ===
INFO  [alembic.runtime.migration] Context impl PostgresqlImpl.
INFO  [alembic.runtime.migration] Will assume transactional DDL.
=== seed ===
seed ok
=== reset admin password ===
admin password reset
=== uvicorn on http://127.0.0.1:8000 ===
INFO:     Started server process [35132]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
```

核对：

- `DATABASE_URL=` 行主机 `127.0.0.1`、库 `protostar_dev`（满足 Verify）。
- `=== uvicorn on http://127.0.0.1:8000 ===` 行存在。
- `netstat -ano | grep ":8000 " | grep LISTENING` 输出：`TCP    127.0.0.1:8000         0.0.0.0:0              LISTENING       35132`
- `curl -s -w "\nHTTP %{http_code}\n" http://127.0.0.1:8000/api/v1/health` 输出：

```
{"status":"ok","db":"ok","worker_last_seen":"2026-11-14T01:31:49.667017+00:00"}
HTTP 200
```

## Stage 8.2 SC-007（T020）

- 任务编号：T020
- 输入条件：`unset DATABASE_URL`（走本机 pgserver 句柄，脚本自带对非本机库的拒绝清理保护）；T019 的 server 在 127.0.0.1:8000 运行；运行前已确认上文「Stage 3 迁移与回填（SC-001）」节存在
- 命令：`unset DATABASE_URL; .venv/Scripts/python.exe e2e_acceptance.py`（输出同时落 `docs/temp/005-e2e.log`，已核对不含三个机密取值，命中数均为 0）
- 退出码：0
- 记录时间：Tue Nov 17 19:38:56 CST 2026
- 分类：通过
- **本次运行已清空 dev 库存量行（artifacts、requirements 等业务表），SC-001 以 Stage 3 记录为准。**
- 脚本自己拉起的 worker（pid 17344）在运行结束后已不在 `tasklist` 中，无遗留。

输出原文：

```
E2E against http://127.0.0.1:8000/api/v1

=== [1/10] 清理 dev 库业务数据 ===
  cleared run_outputs
  cleared runs
  cleared approval_records
  cleared artifacts
  cleared requirements
  cleared worker_sessions
PASS  数据库可连接且已清空 002 表

=== [2/10] §6 登录（admin） ===
PASS  POST /auth/login → 200 且下发 ps_session  [status=200]

=== [3/10] §7 登记需求 ===
PASS  POST /requirements → 201  [status=201]
PASS  GET /requirements/{id} 回读 status=active  [status=200]

=== [4/10] §8.1 上传 spec / plan / tasks ===
PASS  PUT /artifacts/spec → 201  [status=201]
PASS  PUT /artifacts/plan → 201  [status=201]
PASS  PUT /artifacts/tasks → 201  [status=201]

=== [5/10] §8.3 越序批准拒绝 ===
PASS  spec/plan 未批准时批准 tasks → 403  [status=403]
PASS  批准不存在的 artifact → 404  [status=404]

=== [6/10] §8.2/§8.4 逐层批准 spec → plan → tasks ===
PASS  POST /approvals (spec) → 201  [status=201]
PASS  批准记录含 approver/decision/decided_at (spec)  [approver=admin]
PASS  POST /approvals (plan) → 201  [status=201]
PASS  批准记录含 approver/decision/decided_at (plan)  [approver=admin]
PASS  POST /approvals (tasks) → 201  [status=201]
PASS  批准记录含 approver/decision/decided_at (tasks)  [approver=admin]

=== [7/10] §9 创建 Run ===
PASS  无效 approval_id 启动 Run → 403  [status=403]
PASS  合法 tasks approval 启动 Run → 201  [status=201]
PASS  Run 初始 status=running  [status=running]

=== [8/10] §9 启动 worker 并等待 Run 结束 ===
  worker pid=17344
PASS  Run 在 30s 内离开 running  [status=completed]

=== [9/10] §10 校验运行结果 ===
PASS  Run status=completed 且 finished_at 已填充  [status=completed]
PASS  GET /runs/{id}/output → 200  [status=200]
PASS  stdout 含 '002 bootstrap healthcheck OK'  [stdout='002 bootstrap healthcheck OK']
PASS  exit_code == 0  [exit_code=0]
PASS  无 failure_reason  [failure_reason=None]

=== [10/10] T027 / SC-004 loopback 绑定验证 ===
PASS  GET /health → 200 且 db=ok  [status=200]
PASS  T027 端口 8000 仅监听 127.0.0.1  [listen=['127.0.0.1']]
PASS  T027 非 loopback 192.168.222.252:8000 不可达

ALL PASS
exit=0
```

`PUT /artifacts/{spec,plan,tasks} → 201` 三项均为 `PASS`（该脚本只带 `requirement_id` 与 `file_path`）。「GET 响应包含新字段」由 T008 的 pytest 断言补足。

## Stage 8.3 SC-003 并发（T021）

- 任务编号：T021
- 输入条件：T019 的 server 仍在运行；本机 pgserver 端口已变为 59002，所以 T021 前重新执行 E2：`eval "$(.venv/Scripts/python.exe protostar_server/scripts/verify_005.py db-urls)"`（0fb592c 之后该子命令输出 LF，实测 `$DEV_URL` 无 `\r`）；核对 `$DEV_URL` 主机 127.0.0.1、库 protostar_dev，`$TEST_URL` 主机 127.0.0.1、库 protostar_test；`unset DATABASE_URL`；`reset` 显式写 `DATABASE_URL=$DEV_URL`；`concurrency` 只走 HTTP，不连库
- 命令：`( cd protostar_server && DATABASE_URL=$DEV_URL ../.venv/Scripts/python.exe scripts/verify_005.py reset; ../.venv/Scripts/python.exe scripts/verify_005.py concurrency )`（输出同时落 `docs/temp/005-conc.log`，已核对不含机密取值）
- 退出码：`reset` 0；`concurrency` 0
- 记录时间：Tue Nov 17 19:39:32 CST 2026（该命令开始前的 `date`）
- 分类：通过

输出原文：

```
  cleared run_outputs
  cleared runs
  cleared approval_records
  cleared artifacts
  cleared requirements
  cleared worker_sessions
reset-exit=0
spec 并发状态码: [200, 200, 200, 200, 200]
PASS  已存在行 5 个并发登记全部 200  [[200, 200, 200, 200, 200]]
PASS  已存在行 version == 起始值 + 5  [起始 1，最终 6]
plan 并发状态码: [200, 200, 200, 200, 201]
PASS  首次并发登记状态码为 1×201 + 4×200，无 409  [[200, 200, 200, 200, 201]]
PASS  首次并发登记最终 version == 5  [最终 5]
最终版本: spec=6 plan=5

ALL PASS
concurrency-exit=0
```

（`reset-exit=0`、`concurrency-exit=0` 是命令包装里 `echo` 出来的退出码行。）

## Stage 8.4 SC-005 文件端点（T022）

- 任务编号：T022
- 输入条件：T019 的 server 仍在运行（真实 HTTP，127.0.0.1:8000）；脚本用 E1 导出的 `ADMIN_PASSWORD` 登录
- 命令：`( cd protostar_server && ../.venv/Scripts/python.exe scripts/verify_005.py files )`（输出同时落 `docs/temp/005-files.log`，已核对不含机密取值）
- 退出码：0
- 记录时间：Tue Nov 17 19:39:41 CST 2026
- 分类：通过

输出原文：

```
PASS  200 且正文 SHA-256 等于磁盘文件  [status=200]
PASS  specs/../.env → 403  [status=403]
PASS  protostar_server/app/main.py → 403  [status=403]
PASS  不存在的 specs 文件 → 404  [status=404]
PASS  无 cookie → 401  [status=401]

ALL PASS
exit=0
```

## Stage 8.5 SC-006 页面（T023）

- 任务编号：T023
- 记录人说明：T023 的命令由执行子代理 MochaImpl005B 运行，其输出写入 `docs/temp/005-*.log` 后该子代理因上游接口错误中断，未能写入本节；本节由主线程依据这些日志原文与随后的进程、端口核对补记。日志原文逐字照录。
- 前置检查（页面服务归属）：T019 启动前 3000 端口无监听（见 Stage 8.1）；GUI 由执行子代理以 `( cd protostar_gui && nohup npm run dev > ../docs/temp/005-gui.log 2>&1 & echo $! )` 自行启动。主线程于 Tue Nov 17 19:42:47 CST 2026 核对：
  - `netstat -ano` 中 3000 的监听 PID 为 21848（`0.0.0.0:3000`、`[::]:3000`）；
  - `curl -s http://127.0.0.1:3000/ | grep -o "<title>[^<]*</title>"` 输出 `<title>Protostar</title>`；
  - 进程链：21848 `node.exe …\protostar\protostar_gui\node_modules\next\dist\server\lib\start-server.js` ← 41684（next dev）← 9428 `cmd.exe /d /s /c next dev` ← 36696 `node … npm-cli.js run dev`（本次自启的 npm 进程，收尾按此进程树停止）。
- 输入条件：T019 的 server 在 127.0.0.1:8000 运行；页面 origin `http://127.0.0.1:3000`；`ADMIN_PASSWORD` 取自 E1 导出的环境变量
- 命令：
  1. `.venv/Scripts/python.exe protostar_server/scripts/verify_005.py register`（输出 `docs/temp/005-register.log`）
  2. `( cd protostar_gui && node scripts/verify_005_ui.mjs 8fb75207-d01b-43ad-aa85-3a326fd66868 initial )`（输出 `docs/temp/005-ui-initial.log`）
  3. `.venv/Scripts/python.exe protostar_server/scripts/verify_005.py bump-spec`（输出 `docs/temp/005-bump.log`）
  4. `( cd protostar_gui && node scripts/verify_005_ui.mjs 8fb75207-d01b-43ad-aa85-3a326fd66868 after-bump )`（输出 `docs/temp/005-ui-after.log`）
- 退出码：`initial` 0；`after-bump` 0（日志末行 `exit=0`）；`register`、`bump-spec` 输出含 `spec 200`、`plan 200` 登记结果
- 记录时间：日志文件时间 19:40（`docs/temp/005-ui-initial.log`、`005-ui-after.log`）；本节补记时间 Tue Nov 17 19:42:47 CST 2026
- 截图（仅留证，不作判据；`docs/temp/` 被 `.gitignore` 忽略）：`docs/temp/ui-shots/005-initial.png`、`docs/temp/ui-shots/005-after-bump.png`
- 说明：`register` 复用了 T021 并发验证留下的需求，所以 spec 版本从 6 变为 7、plan 从 5 变为 6；`after-bump` 的 spec 版本为 8，比 `initial` 的 7 大 1。
- 分类：通过

`register` 输出原文：

```
requirement_id: 8fb75207-d01b-43ad-aa85-3a326fd66868
spec 200: {"id": "b122f8f0-4d9b-4588-b633-fb0b9daca101", "requirement_id": "8fb75207-d01b-43ad-aa85-3a326fd66868", "type": "spec", "file_path": "specs/005-spec-product-metadata/spec.md", "version": 7, "created_by": "admin", "updated_by": "admin", "sha256": "00bebd20c4b59806d8b4cea08f72d86f94624531916c40d531eb0d91f81f4a91", "input_type": null, "input_sha256": null, "created_at": "2026-11-17T11:39:34.317245Z", "updated_at": "2026-11-17T11:40:38.000287Z"}
plan 200: {"id": "9b559a85-b049-419e-abf9-34249ab2c9c7", "requirement_id": "8fb75207-d01b-43ad-aa85-3a326fd66868", "type": "plan", "file_path": "specs/005-spec-product-metadata/plan.md", "version": 6, "created_by": "admin", "updated_by": "admin", "sha256": "aa360009c21aba72187c5aa534f444becedf15ca5711bf3248250682bbf9fd20", "input_type": "spec", "input_sha256": "00bebd20c4b59806d8b4cea08f72d86f94624531916c40d531eb0d91f81f4a91", "created_at": "2026-11-17T11:39:34.992552Z", "updated_at": "2026-11-17T11:40:38.012657Z"}
```

`initial` 输出原文：

```
PASS  API 取产物返回 200  [status=200]
PASS  页面不含「需求未找到」
PASS  spec 行存在且 API 有记录
PASS  spec 版本一致  [api=7]
PASS  spec SHA 前 12 位一致
PASS  spec 作者（updated_by）一致  [admin]
PASS  spec 首次登记人（created_by）一致  [admin]
PASS  spec 更新时间（updated_at 原样）一致  [2026-11-17T11:40:38.000287Z]
PASS  spec 创建依据一致  [—]
PASS  plan 行存在且 API 有记录
PASS  plan 版本一致  [api=6]
PASS  plan SHA 前 12 位一致
PASS  plan 作者（updated_by）一致  [admin]
PASS  plan 首次登记人（created_by）一致  [admin]
PASS  plan 更新时间（updated_at 原样）一致  [2026-11-17T11:40:38.012657Z]
PASS  plan 创建依据一致  [spec 00bebd20c4b5]
PASS  tasks 行显示「未登记」
PASS  plan 行不含「依据版本已更新」
PASS  spec 原文哈希与磁盘文件一致  [page=00bebd20c4b5 disk=00bebd20c4b5]
screenshot: C:\Users\miao\Projects\LingKoiTech\protostar\docs\temp\ui-shots\005-initial.png

ALL PASS
exit=0
```

`bump-spec` 输出原文：

```
requirement_id: 8fb75207-d01b-43ad-aa85-3a326fd66868
spec 200: {"id": "b122f8f0-4d9b-4588-b633-fb0b9daca101", "requirement_id": "8fb75207-d01b-43ad-aa85-3a326fd66868", "type": "spec", "file_path": "specs/005-spec-product-metadata/spec.md", "version": 8, "created_by": "admin", "updated_by": "admin", "sha256": "8b9b58d10f93197a0b7235f4a1ae27623276a597de1a52fadace4515c69a0dbd", "input_type": null, "input_sha256": null, "created_at": "2026-11-17T11:39:34.317245Z", "updated_at": "2026-11-17T11:40:57.201865Z"}
```

`after-bump` 输出原文：

```
PASS  API 取产物返回 200  [status=200]
PASS  页面不含「需求未找到」
PASS  spec 行存在且 API 有记录
PASS  spec 版本一致  [api=8]
PASS  spec SHA 前 12 位一致
PASS  spec 作者（updated_by）一致  [admin]
PASS  spec 首次登记人（created_by）一致  [admin]
PASS  spec 更新时间（updated_at 原样）一致  [2026-11-17T11:40:57.201865Z]
PASS  spec 创建依据一致  [—]
PASS  plan 行存在且 API 有记录
PASS  plan 版本一致  [api=6]
PASS  plan SHA 前 12 位一致
PASS  plan 作者（updated_by）一致  [admin]
PASS  plan 首次登记人（created_by）一致  [admin]
PASS  plan 更新时间（updated_at 原样）一致  [2026-11-17T11:40:38.012657Z]
PASS  plan 创建依据一致  [spec 00bebd20c4b5]
PASS  tasks 行显示「未登记」
PASS  plan 行出现「依据版本已更新」
spec 当前版本: 8（须比 initial 阶段大 1，由两次输出对照）
screenshot: C:\Users\miao\Projects\LingKoiTech\protostar\docs\temp\ui-shots\005-after-bump.png

ALL PASS
exit=0
```

## Stage 8.6 收尾（T024）

- 任务编号：T024
- 记录人说明：执行子代理中断后由主线程执行本任务。
- 记录时间：Tue Nov 17 19:46:44 CST 2026（停止进程）；Tue Nov 17 19:48:03 CST 2026（核对）
- 分类：通过

停止自启进程：只停止本次自启的两棵进程树——server（`bootstrap_server.py`，PID 57800，监听进程 35132）与 GUI（`npm run dev`，PID 36696，3000 监听进程 21848）。第一次用 bash 传 `taskkill //T //F` 参数被拒（`无效参数/选项`，未终止任何进程），改由 PowerShell 执行：

```
$ powershell -NoProfile -Command "taskkill /T /F /PID 57800; taskkill /T /F /PID 36696"
成功: 已终止 PID 20284 (属于 PID 57800 子进程)的进程。
成功: 已终止 PID 35132 (属于 PID 57800 子进程)的进程。
成功: 已终止 PID 57800 (属于 PID 40116 子进程)的进程。
成功: 已终止 PID 21848 (属于 PID 41684 子进程)的进程。
成功: 已终止 PID 41684 (属于 PID 9428 子进程)的进程。
成功: 已终止 PID 41384 (属于 PID 36696 子进程)的进程。
成功: 已终止 PID 9428 (属于 PID 36696 子进程)的进程。
成功: 已终止 PID 36696 (属于 PID 40116 子进程)的进程。

$ netstat -ano | grep -E ":8000 |:3000 |:3001 " | grep LISTENING || echo "none on 8000/3000/3001"
none on 8000/3000/3001
```

本机 pgserver 的 postgres 未被停止，仍在 `127.0.0.1:59002` 监听（PID 14540）。

本机库版本核对（E1 只载入三个变量，`unset DATABASE_URL`，E2 由 `db-urls` 生成地址；每条 alembic 命令显式写 `DATABASE_URL=$DEV_URL` / `$TEST_URL`）：

```
$ DEV_URL / TEST_URL 解析
127.0.0.1 59002 /protostar_dev
127.0.0.1 59002 /protostar_test
$ (cd protostar_server && DATABASE_URL=$DEV_URL ../.venv/Scripts/python.exe -m alembic current)
c3d4e5f6a7b8 (head)
$ (cd protostar_server && DATABASE_URL=$TEST_URL ../.venv/Scripts/python.exe -m alembic current)
c3d4e5f6a7b8 (head)
```

变更范围：

```
$ git status --porcelain
 M specs/005-spec-product-metadata/checklists/acceptance.md
?? .codegraph/
$ git status --porcelain -- specs/001-protostar-server-init-migration specs/002-minimum-bootstrap-loop specs/003-native-requirement-number specs/004-requirement-type-priority
（无输出）
```

`.codegraph/` 在 005 实施开始前已是未跟踪状态。实施代码已由主线程按路径分批提交（见各提交记录）；acceptance.md 已含 Stage 1～8.5 各节，Stage 1 RED、Stage 5、Stage 6 的完整输出原文已在对应节后补录。

已知问题与未做事项：

- `tests/test_constraints.py::test_second_active_requirement_returns_409` 在 005 之前已失败（003 移除了 `uq_requirements_project_active`，用例未随之更新），不在 005 范围，未修改；整套 pytest 结果为 `1 failed, 34 passed`。
- 符号链接越界用例在本机实际运行并通过，没有 skipped。
- 未合入、未改版本号、未发布；未对 `.env` 指向的非本机 PostgreSQL 执行 005 迁移。
