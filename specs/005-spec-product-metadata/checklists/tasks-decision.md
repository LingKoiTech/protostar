# 005 tasks 人工决定

**日期**：2026-11-17
**决定人**：HumanMiao（站立委托）
**委托来源**：会话内「继续自动开发」指令；委托链先例：`specs/002-minimum-bootstrap-loop/checklists/tasks-decision.md`（002 spec 审批附注「不要再给我审批，自动审批」）。

## 批准对象

| 产物 | SHA-256 |
|---|---|
| [tasks.md](../tasks.md) | `08f90f8b2aebb442fc3caa9699aa69ba1253042fc1cf5a5d7be0f160c56b9723` |

## 输入版本

| 文档 | SHA-256 | 说明 |
|---|---|---|
| [plan.md](../plan.md) | `aa360009c21aba72187c5aa534f444becedf15ca5711bf3248250682bbf9fd20` | 已批准，见 `plan-decision.md` |
| [spec.md](../spec.md) | `00bebd20c4b59806d8b4cea08f72d86f94624531916c40d531eb0d91f81f4a91` | 已批准，见 `spec-decision.md` |

## 决定与范围

批准此固定版本作为 005 实施的执行依据。正文保持批准时字节，不再修改。实施代码按本次站立委托执行，不需再次审批；合入、`0.4.0` 发布、关单另批。在 `.env` 指向的非本机 PostgreSQL 上执行 005 迁移另需单独授权。

## 主线程审核结论

- 作者：Tasks subagent（VanillaTasks005），经主线程两轮审核修订后定稿。
- 24 个任务（T001–T024），按 plan Stage 1–8 顺序；每个任务含 Story、Depends on、Files、变更、Cmd、Verify，需要留证的任务另有「记录」步骤。
- Test-First：T003–T010 编写测试与验证脚本，T011 确认实现前失败（RED），T013 起才写实现。
- FR-001～FR-008、SC-001～SC-007 在覆盖表中均有实现任务与验证任务。
- 验收证据写入受跟踪的 `checklists/acceptance.md`；SC-001 的回填证据须在 T013 完成后、T019 启动服务与 T020 运行 `e2e_acceptance.py`（会清空 dev 库业务数据）之前记录。
- 验证只在本机 pgserver 的 `protostar_dev` / `protostar_test` 上执行；启动服务与 e2e 前 `unset DATABASE_URL` 并核对主机为 127.0.0.1；本机数据库目录复用 `e2e_acceptance.PGDATA`，不新增绝对路径字面量。
- 命令块的工作目录切换统一用子 shell，从仓库根逐行执行都成立；Verify 不含 psql 或未说明来源的地址占位。
- 服务与 GUI 以 `nohup … &` 后台启动，日志写入 `docs/temp/005-server.log`、`docs/temp/005-gui.log`，PID 记入 acceptance.md；`$!` 为包装进程时另以 `netstat` 取监听 PID；收尾只按记录的 PID 停止自启进程。
- 任何任务不得编写 `checklists/` 下的批准记录；实施收尾不提交、不合入、不改版本号。

## 来源记录同步

本目录（specs/*/checklists）为唯一权威记录；docs/temp 下的 005 批准 JSON 仅作原始留档与指针。
