# Quickstart: 005 验证指南

本文件只列验证场景的入口与预期；命令的完整形式、前置环境变量与逐步预期见 [plan.md](plan.md) 的「验证环境」与 Stage 1–8，API 细节见 [contracts/api.md](contracts/api.md)，数据规则见 [data-model.md](data-model.md)。

## 前提

- 本机 pgserver（`C:/protostar-pgdata`）在运行；`DEV_URL`（`protostar_dev`）与 `TEST_URL`（`protostar_test`）按 plan「验证环境」E1–E3 建立。不使用 `.env` 里指向非本机库的 `DATABASE_URL`。
- 页面验证 origin 固定为 `http://127.0.0.1:3000`（登录 cookie 为 `SameSite=Strict`，与 API 同为 `127.0.0.1` 才同站点；不改 CORS 白名单）。

## 场景与对应入口

| 场景 | 入口 | 预期 |
|---|---|---|
| SC-001 迁移与回填 | plan Stage 2–3：`alembic upgrade b2c3d4e5f6a7` → `verify_005.py count` → `alembic upgrade head` → `verify_005.py schema --expect-backfilled N` | 六列存在、存量行 `version=1`、`created_by=updated_by=unrecorded`；downgrade 后 `schema --absent` 通过，再 upgrade 通过 |
| SC-002 / SC-004 / SC-007（API 语义） | `DATABASE_URL=$TEST_URL pytest tests/test_artifact_metadata.py` | 全部通过 |
| SC-003 并发 | `verify_005.py reset` 后 `verify_005.py concurrency` | 已存在行 5 并发全 200 且 version=起始+5；首次 5 并发为 1×201+4×200、无 409、version=5 |
| SC-005 文件端点 | `pytest tests/test_files_endpoint.py`；`verify_005.py files` | 200（正文哈希与磁盘一致）/401/403/404/415 符合契约 |
| SC-006 页面 | 先核对 `127.0.0.1:3000` 监听的是本项目 GUI（标题含 Protostar，记录 PID）；`verify_005.py register` → `cd protostar_gui && node scripts/verify_005_ui.mjs <需求ID> initial` → 仓库根 `verify_005.py bump-spec` → `cd protostar_gui && node scripts/verify_005_ui.mjs <需求ID> after-bump`（Playwright 1.65.0 chromium，依赖已声明在 `protostar_gui/package.json`，Stage 1 用 `npm install --save-dev --save-exact playwright@1.65.0` 安装，`npx playwright --version` 输出 `Version 1.65.0`；origin `http://127.0.0.1:3000`） | 三行数据与 API 一致、tasks「未登记」、点击 spec 行正文哈希一致、bump 后 plan 行出现「依据版本已更新」；截图在 `docs/temp/ui-shots/`，只作留证 |
| SC-007（旧调用方） | `.venv/Scripts/python.exe e2e_acceptance.py` | `ALL PASS` |
| 类型检查 | `cd protostar_gui && node_modules/.bin/tsc --noEmit` | 退出码 0 |

## 留证与环境注意

- 所有命令输出（RED/GREEN、迁移往返、并发、页面比较）记入 `specs/005-spec-product-metadata/checklists/acceptance.md`（实施阶段创建）。
- 运行 `bootstrap_server.py` 与 `e2e_acceptance.py` 之前先 `unset DATABASE_URL`，并核对 bootstrap 输出的 `DATABASE_URL=` 主机为 `127.0.0.1`，否则停止。005 迁移不在 `.env` 指向的非本机库上执行。
- 本地 `verify_005.py` 调用路径：仓库根 `.venv/Scripts/python.exe protostar_server/scripts/verify_005.py <子命令>`；`protostar_server/` 下 `../.venv/Scripts/python.exe scripts/verify_005.py <子命令>`。

## 清理

只停止本次验证启动的 `bootstrap_server.py` 与 `npm run dev`；脚本创建的数据都在 `protostar_dev` / `protostar_test` 本机库，不涉及其他库。不提交、不合入。
