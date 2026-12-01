# Contract: 005 API 变更

所有端点前缀 `/api/v1`，依赖 `get_current_user`（`ps_session` cookie，缺失/无效 401）。

## PUT /artifacts/{artifact_type}（变更）

请求体（全量登记；省略的可选字段与 `null` 等价，视为空值）：

```json
{
  "requirement_id": "<uuid>",
  "file_path": "specs/005-spec-product-metadata/plan.md",
  "sha256": "<64 位小写十六进制，可选>",
  "input_type": "spec | plan | tasks，可选",
  "input_sha256": "<64 位小写十六进制，可选>"
}
```

| 状态码 | 条件 |
|---|---|
| 201 | 新建（该需求该类型原无行） |
| 200 | 行已存在；R≠S 时 version+1 并覆盖，R=S 时不改任何列 |
| 400 | `artifact_type` 不在 spec/plan/tasks；或违反 FR-004 创建依据规则，包括：spec 带 input 字段、plan 的 `input_type` 不是 `spec`、tasks 的不是 `plan`（含 `"foo"` 等任何非枚举值）、`input_type` 与 `input_sha256` 只给其一 |
| 404 | `requirement_id` 不存在 |
| 422 | 请求体形状错误，仅限：缺少 `requirement_id`/`file_path`、`sha256`/`input_sha256` 非 64 位小写十六进制 |
| 401 | 未登录 |

不再返回 409。

处理函数内的校验与执行次序：400（路径类型）→ 400（创建依据）→ 404（需求）→ 写入；请求体形状错误（422）由框架在进入处理函数之前给出。

## ArtifactResponse（变更，PUT 与两个 GET 共用）

```json
{
  "id": "<uuid>",
  "requirement_id": "<uuid>",
  "type": "spec | plan | tasks",
  "file_path": "…",
  "version": 1,
  "created_by": "admin",
  "updated_by": "admin",
  "sha256": "…或 null",
  "input_type": "spec | plan | tasks 或 null",
  "input_sha256": "…或 null",
  "created_at": "…",
  "updated_at": "…"
}
```

`GET /artifacts?requirement_id=`、`GET /artifacts/{artifact_type}?requirement_id=` 的路径、查询参数与状态码不变，响应带上述新字段。

## GET /files?path=<仓库相对路径>（新增）

| 状态码 | 条件 |
|---|---|
| 200 | `text/plain; charset=utf-8`，正文为文件原始字节 |
| 401 | 未登录 |
| 403 | `path` 按仓库根解析并展开符号链接与 `..` 后，真实路径不在仓库根下 `specs/` 内（含无法解析的路径，如含 NUL） |
| 404 | 越界检查通过，但文件不存在或不是普通文件 |
| 415 | 文件字节不是合法 UTF-8；不返回任何正文 |
| 422 | 缺少 `path` 查询参数 |

判定次序：401 → 403 → 404 → 415 → 200。仓库根由 `app/routers/files.py` 的文件位置推导，与启动时的工作目录无关。
