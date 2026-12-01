# 005 plan 人工决定

**日期**：2026-11-17
**决定人**：HumanMiao（站立委托）
**委托来源**：会话内「继续自动开发」指令；委托链先例：`specs/002-minimum-bootstrap-loop/checklists/tasks-decision.md`（002 spec 审批附注「不要再给我审批，自动审批」）。

## 批准对象

| 产物 | SHA-256 |
|---|---|
| [plan.md](../plan.md) | `aa360009c21aba72187c5aa534f444becedf15ca5711bf3248250682bbf9fd20` |

## 输入与配套文档版本

| 文档 | SHA-256 | 说明 |
|---|---|---|
| [spec.md](../spec.md) | `00bebd20c4b59806d8b4cea08f72d86f94624531916c40d531eb0d91f81f4a91` | 已批准输入，见 `spec-decision.md` |
| [research.md](../research.md) | `1d8908ce192035fa3a513f72f5addc27a8332f03b6426cd7651176b69294b7f1` | |
| [data-model.md](../data-model.md) | `5966ca821e27e643714fa466e1d897edce88a5eaed51c1ea3508f63bc3269f17` | |
| [quickstart.md](../quickstart.md) | `36eeb13b466855b899c5d927e427e20d582d1ded387606b1ee15b4106c56107e` | |
| [contracts/api.md](../contracts/api.md) | `da3461a1e098985cb20a89ab45ac0621d27d0379a3557b82604d0e2165d106a0` | |

## 决定与范围

批准以上固定版本作为 005 tasks 的编写输入。正文保持批准时字节，不再修改。tasks／实施／合入／发布各自另批；在 `.env` 指向的非本机 PostgreSQL 上执行 005 迁移另需单独授权。

## 主线程审核结论

- 作者：Plan subagent（CocoaPlan005b），经主线程两轮审核修订后定稿。
- Stage 1–8 覆盖 FR-001～FR-008 与 SC-001～SC-007，文末覆盖表逐项对应实现 Stage 与验证 Stage。
- 并发登记：同一事务内先按唯一约束插入（冲突跳过），插入成功即新建返回 201；否则对该行加锁，比较请求四项与记录，有变化时在 UPDATE 语句内 `version = version + 1` 并刷新会话对象后返回 200，无变化不发 UPDATE；删除现有 409 分支。
- 迁移 `c3d4e5f6a7b8`（down_revision `b2c3d4e5f6a7`）：六列先可空添加，存量行回填后再设 NOT NULL；downgrade 逆序删除六列。
- `input_type` 的取值判断全部在路由 `_validate_basis` 中，违反返回 400；422 只用于缺字段与哈希格式错误（与 spec FR-004 一致）。
- 文件端点仓库根由 `files.py` 位置推导；真实路径必须位于 `specs/` 内，判定顺序 401 → 403 → 404 → 415 → 200。
- 验证只在本机 pgserver 的 `protostar_dev` / `protostar_test` 上执行；启动服务与运行 e2e 前清除 shell 中的 `DATABASE_URL` 并核对连接主机为 127.0.0.1；验证命令不内联长脚本，统一由 `protostar_server/scripts/verify_005.py` 子命令与 `protostar_gui/scripts/verify_005_ui.mjs` 执行。
- 页面验证脚本的依赖 `playwright@1.65.0` 声明进 `protostar_gui/package.json`（该文件与 `package-lock.json` 均受跟踪），不依赖被 `.gitignore` 排除的仓库根 `package.json`。
- 页面验证前确认 `127.0.0.1:3000` 上是本项目 GUI；不是则停止报告，不结束他人进程、不改 CORS 白名单。

## 来源记录同步

本目录（specs/*/checklists）为唯一权威记录；docs/temp 下的 005 批准 JSON 仅作原始留档与指针。
