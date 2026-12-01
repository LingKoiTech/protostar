# Data Model: 005 产物登记、版本与生成来源

**Input**: `specs/005-spec-product-metadata/spec.md`；现有模型 `protostar_server/app/models/artifact.py`

## Artifact（`artifacts` 表，变更）

每条需求每种类型一行（`uq_artifacts_requirement_type` 不变），该行即当前登记版本；不保留历史行（历史版本属 006）。

| 列 | 类型 | 可空 | 来源 | 说明 |
|---|---|---|---|---|
| id | UUID | 否 | 现有 | 主键 |
| requirement_id | UUID FK → requirements.id | 否 | 现有 | |
| type | enum `artifact_type`（spec/plan/tasks） | 否 | 现有 | |
| file_path | VARCHAR | 否 | 现有 | 仓库相对路径，原样保存 |
| created_at | timestamptz | 否 | 现有 | 首次登记时间 |
| updated_at | timestamptz | 否 | 现有 | 最近一次有变化的登记时间；无变化的登记不改 |
| **version** | INTEGER | 否 | 新增 | 新建 1；每次有变化的登记 +1 |
| **created_by** | VARCHAR | 否 | 新增 | 首次登记人用户名，之后不变；存量行 `unrecorded` |
| **updated_by** | VARCHAR | 否 | 新增 | 当前版本登记人用户名；存量行 `unrecorded` |
| **sha256** | VARCHAR(64) | 是 | 新增 | 调用方提供的文件内容哈希，64 位小写十六进制；省略 = 空 |
| **input_type** | enum `artifact_type` | 是 | 新增 | 创建依据的上一层类型 |
| **input_sha256** | VARCHAR(64) | 是 | 新增 | 上一层产物当时的哈希 |

迁移 `down_revision = "b2c3d4e5f6a7"`；六列顺序如上；存量行回填 `version=1, created_by=updated_by='unrecorded'`，`sha256 / input_type / input_sha256` 保持空。

## 登记状态转移（PUT /artifacts/{type}，全量登记）

请求元组 `R = (file_path, sha256, input_type, input_sha256)`，省略的可选字段按空值（`None`）计入；记录元组 `S` 为当前行对应四列。

| 当前状态 | 条件 | 结果 | 响应 |
|---|---|---|---|
| 无行 | — | 新建：version=1，created_by=updated_by=当前用户，四列取 R | 201 |
| 有行 | R ≠ S | version+1，updated_by=当前用户，四列取 R，updated_at 更新，created_by 不变 | 200 |
| 有行 | R = S | 不修改任何列（含 updated_at） | 200（现有记录） |

并发：同一行的登记经行锁串行（plan Stage 2 / research R1），首次登记的并发由唯一索引保证恰好一个新建。

## 创建依据校验矩阵（FR-004，违反 → 400，不写库）

| 登记类型 | input_type | input_sha256 | 结果 |
|---|---|---|---|
| spec | 空 | 空 | 通过 |
| spec | 任一非空 | — | 400 |
| plan | `spec` | 非空 | 通过 |
| plan | 空 | 空 | 通过 |
| plan | `plan`/`tasks` | — | 400 |
| tasks | `plan` | 非空 | 通过 |
| tasks | 空 | 空 | 通过 |
| tasks | `spec`/`tasks` | — | 400 |
| plan/tasks | 仅其一非空 | — | 400 |

`input_type` 取值不在 `spec/plan/tasks` 内（如 `"foo"`）同属「plan 只能 spec、tasks 只能 plan」的违反，返回 400（`ArtifactUpsert.input_type` 为 `str | None`，取值判断集中在校验矩阵）。`sha256`/`input_sha256` 非 64 位小写十六进制、缺少 `requirement_id`/`file_path`：请求形状错误，422（先于上表校验）。
