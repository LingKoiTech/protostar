# Feature Specification: spec／plan／tasks 产物登记、版本与生成来源

**Feature Branch**: `005-spec-product-metadata`

**Created**: 2026-11-17

**Status**: Draft

**Input**: PRD §15.1 第 558 行（005 / 0.4.0：spec／plan／tasks 文件登记、版本与生成来源；可发布成果「页面能显示三份产物的当前版本、作者和创建依据」）、PRD 第 212 行（保留 Markdown 产物，内容版本、哈希、提交者登记到 server；文件是可阅读交付物，数据库提供版本索引）、004 spec、现有 artifacts 代码。

---

## 现状（代码事实，2026-11-17 核对）

| 对象 | 现状 |
|---|---|
| `artifacts` 表（`protostar_server/app/models/artifact.py`） | 列：id、requirement_id、type（enum `artifact_type`：spec/plan/tasks）、file_path、created_at、updated_at；唯一约束 `uq_artifacts_requirement_type`（requirement_id, type），每条需求每种类型只有一行 |
| `ArtifactUpsert` / `ArtifactResponse`（`app/schemas/artifacts.py`） | 请求：requirement_id、file_path；响应：id、requirement_id、type、file_path、created_at、updated_at |
| 路由（`app/routers/artifacts.py`） | `PUT /api/v1/artifacts/{artifact_type}`（新建或原地覆盖 file_path）、`GET /api/v1/artifacts?requirement_id=`、`GET /api/v1/artifacts/{artifact_type}?requirement_id=`；三个端点都依赖 `get_current_user`（`ps_session` cookie，缺失返回 401） |
| 文件读取 | 没有读取文件正文的端点（routers 只有 approvals、artifacts、auth、health、requirements、runs、worker） |
| 需求详情页（`protostar_gui/app/requirements/[id]/page.tsx`） | server component，在 server 端 fetch `GET /requirements/{id}`，请求不带浏览器 `ps_session` cookie；该端点依赖 `get_current_user`，按代码推断会得到 401 并显示「需求未找到 (401)」 |
| 迁移 | Alembic head 为 `b2c3d4e5f6a7`（004） |
| CORS | `allow_origins` 只含 `http://localhost:3000`、`http://127.0.0.1:3000` |

现有模型没有版本号、作者、哈希与创建依据字段，均由本 spec 新增。

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 登记产物时记录版本、作者与哈希（Priority: P1）

作为操作者，我登记或更新某条需求的 spec／plan／tasks 时，系统记录该产物的当前版本号、首次登记人、当前版本登记人和文件内容 SHA-256，以便之后判断产物是哪一版、由谁登记。

**Why this priority**: PRD 第 558 行的可发布成果要求显示「当前版本、作者」；没有这些字段，页面无数据可显示。

**Independent Test**: 对同一需求同一类型连续调用 `PUT /artifacts/{type}`，检查响应中的 version、created_by、updated_by、sha256 按规则变化。

**Acceptance Scenarios**:

1. **Given** 某需求尚无 spec 登记，**When** 操作者 alice 以 sha256=A 登记 spec，**Then** 响应 version=1、created_by=alice、updated_by=alice、sha256=A。
2. **Given** 上一场景的记录，**When** 操作者 bob 以 sha256=B 再次登记，**Then** 响应 version=2、created_by=alice、updated_by=bob、sha256=B。
3. **Given** 上一场景的记录，**When** bob 以完全相同的 file_path 与 sha256 再次登记，**Then** version 仍为 2，记录各列不变。

---

### User Story 2 - 登记创建依据（Priority: P1）

作为操作者，我登记 plan 或 tasks 时，同时登记它依据的上一层产物（plan 依据 spec，tasks 依据 plan）及该上一层产物当时的 SHA-256，以便查看每份产物的创建依据。

**Why this priority**: PRD 第 558 行要求显示「创建依据」，PRD §15.1 标题要求「生成来源」。

**Independent Test**: 以合法与不合法的 input_type 组合调用 `PUT /artifacts/{type}`，合法组合可原样读回，不合法组合返回 400 且记录不变。

**Acceptance Scenarios**:

1. **Given** 某需求已登记 spec（sha256=S），**When** 登记 plan 时传 input_type=spec、input_sha256=S，**Then** 响应与随后 GET 都返回这两个值。
2. **Given** 任意需求，**When** 登记 spec 时传入任何 input 字段，**Then** 返回 400，不写入。
3. **Given** 任意需求，**When** 登记 tasks 时传 input_type=spec，**Then** 返回 400，不写入。
4. **Given** 任意需求，**When** 只传 input_type 不传 input_sha256（或相反），**Then** 返回 400，不写入。

---

### User Story 3 - 在需求详情页查看三份产物（Priority: P1）

作为已登录的操作者，我打开需求详情页，在「产物版本」区块看到 spec、plan、tasks 三行：版本号、SHA、作者、首次登记人、更新时间和创建依据；未登记的类型显示「未登记」。

**Why this priority**: 这是 005 的可发布成果本身。

**Independent Test**: 登录后为一条需求登记 spec 与 plan（plan 带依据），打开该需求详情页，区块内三行的值与 `GET /artifacts?requirement_id=` 返回一致，tasks 行显示「未登记」。

**Acceptance Scenarios**:

1. **Given** 已登录且需求已登记 spec 与 plan，**When** 打开该需求详情页，**Then** 页面显示需求字段与「产物版本」区块，spec、plan 两行显示 API 返回的版本、SHA 前 12 位、作者与创建依据，tasks 行显示「未登记」。
2. **Given** plan 的 input_sha256 与该需求当前 spec 的 sha256 不同，**When** 打开详情页，**Then** plan 行的创建依据旁标注「依据版本已更新」。
3. **Given** 产物未登记 sha256，**When** 打开详情页，**Then** SHA 列显示「—」。

---

### User Story 4 - 打开产物原文（Priority: P2）

作为已登录的操作者，我在「产物版本」区块点击某份产物，看到该产物 Markdown 文件的正文。

**Why this priority**: 帮助核对版本信息与实际文件；版本信息本身已在 US3 可见，所以次于 P1。

**Independent Test**: 登录后调用 `GET /files?path=specs/005-spec-product-metadata/spec.md`，返回正文与磁盘文件字节一致；越界路径返回 403。

**Acceptance Scenarios**:

1. **Given** 已登录，**When** 请求 specs/ 下存在的文件，**Then** 返回 200 与文件正文。
2. **Given** 未登录，**When** 请求任意路径，**Then** 返回 401。
3. **Given** 已登录，**When** 请求的路径解析后位于 specs/ 目录之外（含 `..` 与仓库内其他目录），**Then** 返回 403。
4. **Given** 已登录，**When** 请求 specs/ 下不存在的文件，**Then** 返回 404。

---

### Edge Cases

- 迁移时 artifacts 已有存量行：version 回填 1，created_by 与 updated_by 回填 `unrecorded`，sha256、input_type、input_sha256 保持空值。
- 同一需求同一类型的并发登记：每个与当时记录不同的登记都使 version 恰好加 1，不丢失、不重复；同时发生的首次登记中只有一个新建记录，其余按更新处理，不出现 409。
- 002–004 已有的调用方只传 requirement_id 与 file_path：仍然成功，按全量登记处理；若记录原有 sha256 或创建依据，这些列被清空且 version 加 1；与记录完全一致时不修改。
- sha256 或 input_sha256 不是 64 位小写十六进制：请求校验失败，返回 422。
- 文件不是 UTF-8 文本：返回 415，不返回部分内容。

---

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: `artifacts` 表 MUST 新增列：`version` INTEGER NOT NULL；`created_by` VARCHAR NOT NULL（首次登记人用户名，登记后不再改变）；`updated_by` VARCHAR NOT NULL（当前版本登记人用户名）；`sha256` VARCHAR(64) NULL；`input_type` 使用现有 `artifact_type` 枚举，NULL；`input_sha256` VARCHAR(64) NULL。存量行按 Edge Cases 回填后再设 NOT NULL。唯一约束 `uq_artifacts_requirement_type` 保持不变，每条需求每种类型只保留当前版本一行。
- **FR-002**: `PUT /artifacts/{artifact_type}` 请求体 MUST 新增可选字段 `sha256`、`input_type`、`input_sha256`；`sha256` 与 `input_sha256` 提供时 MUST 为 64 位小写十六进制。PUT 是全量登记：请求中省略的 `sha256`、`input_type`、`input_sha256` 一律视为空值，登记后记录中对应列为空。
- **FR-003**: 版本规则 MUST 为：新建时 version=1，created_by 与 updated_by 均为当前用户，返回 201；已存在时，把请求中的 file_path、sha256、input_type、input_sha256（省略字段按 FR-002 视为空值）与记录逐项比较，任一不同则 version 加 1、updated_by 设为当前用户、用请求值覆盖这四列、created_by 不变，返回 200；四项全部相同时不修改任何列（含 updated_at），返回 200 与现有记录。同一需求同一类型的并发登记 MUST 串行处理：每个与当时记录不同的登记恰好使 version 加 1；并发的首次登记中恰好一个新建记录，其余按已存在记录处理，不返回 409。
- **FR-004**: 创建依据规则 MUST 为：spec 不得携带 input 字段；plan 的 input_type 只能为 spec；tasks 的 input_type 只能为 plan；input_type 与 input_sha256 必须同时提供或同时省略。违反任一条返回 400，不修改记录。
- **FR-005**: `ArtifactResponse` MUST 新增 `version`、`created_by`、`updated_by`、`sha256`、`input_type`、`input_sha256`；`GET /artifacts` 与 `GET /artifacts/{artifact_type}` 返回这些字段，查询参数保持不变。
- **FR-006**: 系统 MUST 新增 `GET /api/v1/files?path=<仓库相对路径>`：依赖 `get_current_user`（未登录 401）；path 按仓库根目录解析，解析后的真实路径必须位于仓库根下 `specs/` 目录内，否则 403；文件不存在 404；非 UTF-8 文本 415；成功返回 `text/plain; charset=utf-8` 正文。仓库根目录由 server 源码文件位置推导，不依赖启动时的工作目录，不写入绝对路径。
- **FR-007**: 需求详情页 MUST 新增「产物版本」区块，以 client 组件实现，浏览器携带会话 cookie 调用 `GET /artifacts?requirement_id=`；固定显示 spec、plan、tasks 三行，列为：类型、版本、SHA（前 12 位，空值显示「—」）、作者（updated_by）、首次登记人（created_by）、更新时间（updated_at）、创建依据（input_type 与 input_sha256 前 12 位；与该需求当前上一层产物的 sha256 不同时标注「依据版本已更新」；无依据显示「—」）；未登记的类型整行显示「未登记」。点击已登记行通过 FR-006 端点打开 file_path 对应正文。配色只使用 `globals.css` 中的 CSS 变量。
- **FR-008**: 需求详情页的需求数据 MUST 由浏览器携带会话 cookie 获取（与 `app/approvals/page.tsx` 的方式相同），使已登录操作者能打开详情页；现有字段（ID、编号、标题、范围、类型、优先级、状态、创建时间）显示不变。

### Key Entities（变更）

- **Artifact**：一条需求下某一类型（spec/plan/tasks）的当前登记版本。新增 version（当前版本号）、created_by（首次登记人）、updated_by（当前版本登记人）、sha256（登记时文件内容哈希，由调用方提供）、input_type 与 input_sha256（创建依据：上一层产物类型及其当时的哈希）。新增 Alembic 迁移，down_revision 为 `b2c3d4e5f6a7`。

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `alembic upgrade head` 退出码 0；`information_schema.columns` 显示 artifacts 含 version、created_by、updated_by、sha256、input_type、input_sha256；迁移前已有的行 version=1、created_by=updated_by=`unrecorded`。
- **SC-002**: 同一需求同一类型：首次登记返回 201、version=1；更换 sha256 后再登记返回 200、version=2，created_by 不变、updated_by 为第二次登记的用户；相同内容再登记 version 仍为 2，updated_at 不变；之后只带 file_path 再登记，sha256 变为空且 version=3。
- **SC-003**: 对已存在的同一行同时发出 5 个 sha256 各不相同的登记请求（真实并发，非顺序调用），全部返回 200 后 version 恰好比起始值大 5；对尚未登记的需求类型同时发出 5 个 sha256 各不相同的登记请求，恰好 1 个返回 201、4 个返回 200，没有 409，最终 version=5。
- **SC-004**: plan 带 input_type=spec 与合法 input_sha256 登记成功并原样读回；spec 带 input 字段、tasks 带 input_type=spec、只传 input 字段之一，三种情况各返回 400，且数据库记录与请求前一致。
- **SC-005**: 已登录请求 `GET /files?path=specs/005-spec-product-metadata/spec.md` 返回 200，正文 SHA-256 与磁盘文件一致；未登录 401；`path=specs/../.env` 与 `path=protostar_server/app/main.py` 返回 403；specs/ 下不存在的文件返回 404。
- **SC-006**: 登录后打开已登记 spec 与 plan 的需求详情页，需求字段正常显示；「产物版本」区块三行的版本、SHA、作者、首次登记人、创建依据与 API 返回一致，tasks 行显示「未登记」；点击 spec 行显示的正文与磁盘文件一致。
- **SC-007**: 002–004 的已有调用方式（PUT 只带 requirement_id 与 file_path，`e2e_acceptance.py` 中的登记步骤）仍返回成功，GET 响应包含新字段。

---

## Assumptions

- 004 已验收（0.3.0）；本 spec 在 alembic `b2c3d4e5f6a7` 之后追加迁移。
- 单一默认项目、单操作者，服务只绑定 loopback。
- sha256 由调用方计算并提供；server 不读取文件计算哈希，也不校验登记值与磁盘文件是否一致（哈希绑定审批属 006）。
- 页面验证在 CORS 白名单内的 origin（`http://localhost:3000` 或 `http://127.0.0.1:3000`）上进行；本 spec 不扩大 CORS 白名单。

---

## Out of Scope

- 历史版本行、版本列表与版本差异（006）
- 文件哈希绑定审批、退回原因与新版本重审（006）
- 启动已批准 tasks（007）
- server 端自动计算或校验文件哈希
- 跨需求的创建依据；生成来源中的 agent、工具或运行记录引用
- 多项目、多组织（016–017）
