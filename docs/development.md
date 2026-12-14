# Protostar 研发说明

开始新 spec 或接手已有工作前，先读并执行本页，再看 [Agent 入口](../AGENTS.md) 和对应版本的 spec、plan、tasks。`dev` 是主干，主目录始终留在 `dev`。**给用户演示只打开 [http://127.0.0.1:3000](http://127.0.0.1:3000)**。分支端口只供研发自测，不把未合入的功能当作主干成果展示。

## 1. 一个 spec 一个工作目录

在主目录核对分支、未提交文件和已有工作目录。每个新 spec 从 `dev` 建立 `feature/NNN-slug` 分支，检出到 `worktrees/feature/NNN-slug`；编号补足三位，短名与 `specs/` 下目录一致。以下为首次创建示例，已有工作目录直接进入，不要重复创建或覆盖他人改动。

```bash
git branch --show-current
git status --short
git worktree list
git worktree add -b feature/006-versioned-approval-workflow worktrees/feature/006-versioned-approval-workflow dev
```

只有确实依赖尚未合入的版本，才记录依赖并明确指定上游分支作为起点。例如 007 依赖 006，可在主目录执行：

```bash
git worktree add -b feature/007-agent-development-loop worktrees/feature/007-agent-development-loop feature/006-versioned-approval-workflow
```

此后仅在对应工作目录修改、运行、检查和提交该 spec。先核对 `git branch --show-current` 与目标编号，再按 spec → plan → tasks 逐版审核、取得人工批准，按获批任务实施。不要把主目录中其他 spec 的草稿、配置或未提交改动带入分支。

## 2. 隔离配置与数据

仓库根 `.env` 是只读生产配置。禁止把它复制到分支、加载给开发服务或 pytest，禁止用它执行生产迁移、初始化、清表或重置账户。数据库连接和凭据只放在本机未跟踪的 env 文件里，不写进命令行、代码、日志或提交。使用干净的终端，避免现有环境变量覆盖文件设置。

- **开发与演示**：每个工作目录单独准备 `.env.local`，为 API 配置 `DATABASE_URL` 及所需本机密钥。各分支与 `dev` 不共用数据库；从空库开始，或经授权把脱敏备份恢复到独立库。确认目标后，按对应 spec 单独准备表结构和本地账户。启动服务本身不执行迁移或初始化。
- **清理型测试**：只有需要清表的测试才临时启动本机 PostgreSQL。每个工作目录使用自己的 `.env.test`，也可用 `PROTOSTAR_TEST_ENV_FILE` 指定本机测试配置文件路径。`TEST_DATABASE_URL` 使用 `postgresql+psycopg` 驱动，指向 `127.0.0.1` 或 `localhost` 上可丢弃的独立库，库名以 `protostar_test_` 开头；建库工具需要的 `TEST_ADMIN_DATABASE_URL` 只指向同一实例的 `postgres` 库。测试前确认实际目标和表结构，不能共用演示库、开发库或生产库，不能绕开[数据库校验](../protostar_server/test_database_env.py)。同库测试串行执行，结束后仅清理本轮创建的临时资源。

## 3. 启动 API 与界面

准备 Python 3.11+、uv、Node.js 和 npm。在各自工作目录根执行 `uv sync --all-packages`，在其 `protostar_gui/` 下执行 `npm ci`。API、GUI 和需要的 Worker 分开终端运行，均只连本机对应服务。下表是分配示例，GUI 端口由启动脚本根据分支决定，功能分支为 `3100 + 编号的十进制值`。

| 工作目录 | API 端口 | GUI 命令 | GUI 端口与用途 |
|---|---:|---|---|
| 主目录 `dev` | 8000 | `npm run dev` | 3000，唯一演示入口 |
| 006 工作目录 | 8006 | `npm run dev:spec` | 3106，分支自测 |
| 007 工作目录 | 8007 | `npm run dev:spec` | 3107，分支自测 |

以 006 为例，在其 `protostar_server/` 运行：

```bash
uv run --env-file ../.env.local python -m uvicorn app.main:app --host 127.0.0.1 --port 8006
```

Windows 的 psycopg 异步连接使用根 [README 的 SelectorEventLoop 启动方式](../README.md#安全启动)，将端口换成 `8006`。在同一工作目录的 `protostar_gui/` 单独打开 PowerShell，先指定本分支独立 API 的源地址，不带 `/api/v1`：

```powershell
$env:PROTOSTAR_BACKEND_ORIGIN = 'http://127.0.0.1:8006'
npm run dev:spec
```

007 同时把 API 端口和代理目标换成 `8007`。`dev` 使用独立终端和默认的 `8000` 后端，不继承分支变量。浏览器统一请求同源 `/api/v1`，由 Next.js 代理；禁止设置 `NEXT_PUBLIC_SERVER_URL` 绕过代理。不要另传 GUI 端口或直接运行 `next dev`。端口冲突先查明占用者，不替换他人的服务，也不把 3000 转发到功能分支。

## 4. 前端开发

先读 [PRODUCT.md](../PRODUCT.md)、[DESIGN.md](../DESIGN.md) 与仓内 [Modern Web Guidance 技能](../.agents/skills/modern-web-guidance/SKILL.md)，设计与评估按可用的 `impeccable` 流程执行。改 HTML、CSS 或客户端 JS 前，先在 `protostar_gui/` 用仓库安装的工具查询。每次用 2–5 个英文单词描述一个交互或平台能力，不写框架名；按结果描述选取相关 ID，读取全文。示例：

```bash
npm run web:guidance -- search "responsive data table" --skill-version 2026_12_03-43a3eefc
npm run web:guidance -- retrieve "<搜索返回的ID>"
```

无匹配时换一个具体说法再搜一次，必要时用 `npm run web:guidance -- list --categories` 查分类。仅在明确要求整体现代化或扫描旧模式时使用 `npm run web:scan`，逐项复核，不作为普通功能检查。

沿用 Next.js App Router、React、TypeScript 与现有组件，按指南处理浏览器兼容和降级。保留浅／深主题、窄屏可操作性、键盘焦点、减少动效及清晰的选中／禁用／错误状态。连接失败不能显示成空数据，审批结果以服务端为准。

## 5. 检查、提交与合入

1. 在功能工作目录检查 `git status --short`、`git diff --check` 和实际差异。按改动运行相关用例，例如在已准备独立测试库的 `protostar_server/` 运行 `uv run python -m pytest tests/test_versioned_workflow.py -q`。GUI 改动在 `protostar_gui/` 运行 `npm run build`，并在分支自测端口检查真实页面、主题、尺寸和交互。记录实际结果、失败原因及未验证项。
2. 只暂存并提交经授权的本 spec 文件。用 `git diff --cached` 核对提交范围，按 `git diff dev...HEAD` 审查待合入内容；上游尚未合入时先与明确的上游分支比较。每个分支单独审核，提交不代表批准合入。
3. **每次取得明确合入授权后**，才在干净的 `dev` 主目录合入对应分支，例如 `git merge feature/006-versioned-approval-workflow`。先合上游 006，再对照更新后的 `dev` 复核 007 的差异、依赖和相关检查，另获授权后再合 007。出现冲突或检查失败就停止并报告，不覆盖其他改动。
4. 合入后在 `dev` 复核受影响流程，只通过 3000 演示已合入结果。推送、生产迁移、部署、发布和关单仍需分别授权。
