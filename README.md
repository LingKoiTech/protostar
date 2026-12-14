# 将明 · Protostar

Protostar 是泠鱼科技（LingKoiTech）的开源 AI 研发系统。`dev` 当前版本为 0.4.0（005），提供本地登录、需求编号、类型与优先级筛选、spec／plan／tasks 产物登记、审批和运行记录。006 与 007 在各自分支开发。

## 安全启动

研发前阅读并执行[研发说明](docs/development.md)。主目录保留在 `dev`，演示只使用 [http://127.0.0.1:3000](http://127.0.0.1:3000)。新 spec 在单独工作目录开发，经过审核与人工授权后合入 `dev`。

需要 Python 3.11+、uv、Node.js、npm 和已准备好对应表结构的独立开发数据库。根目录 `.env` 为只读生产配置。开发配置使用 `.env.local`，从空库或经授权的脱敏备份准备数据。以下命令不迁移数据库或初始化账户。

```bash
uv sync --all-packages
cd protostar_server
uv run --env-file ../.env.local python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Windows 的 psycopg 异步连接需要 SelectorEventLoop，最后一行使用：

```bash
uv run --env-file ../.env.local python -c "import asyncio, uvicorn; loop = asyncio.SelectorEventLoop(); asyncio.set_event_loop(loop); loop.run_until_complete(uvicorn.Server(uvicorn.Config('app.main:app', host='127.0.0.1', port=8000)).serve())"
```

另开终端，在 `protostar_gui/` 执行 `npm ci` 和 `npm run dev`。浏览器通过同源 `/api/v1` 请求本机 `8000`，功能分支自测按[独立端口说明](docs/development.md#3-启动-api-与界面)执行。

### 测试数据库必须独立

数据库测试会清空业务表。仅在此类测试中启动临时本机 PostgreSQL。使用 `.env.test` 或 `PROTOSTAR_TEST_ENV_FILE` 选择独立测试库，库名以 `protostar_test_` 开头，参见[配置示例](.env.test.example)。禁止使用生产连接运行测试。

## 文档导航

- [文档索引](docs/README.md)、[产品需求](docs/PRD.md)、[设计规范](DESIGN.md)、[005 验收记录](specs/005-spec-product-metadata/checklists/acceptance.md)
- [贡献指南](docs/contributing.md)、[安全策略](docs/security.md)、[公开来源](docs/sources/README.md)、[MIT 许可证](LICENSE)
