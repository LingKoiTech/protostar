"""
005 验证脚本：真实 HTTP、真实并发、本机数据库检查。

用法（仓库根）：.venv/Scripts/python.exe protostar_server/scripts/verify_005.py <子命令>
前置：E1 已执行（ADMIN_PASSWORD 等已导出）；导入 e2e_acceptance 时会检查 ADMIN_PASSWORD。

子命令：db-urls、create-test-db、models、count、schema、reset、
        concurrency、register、bump-spec、files
输出沿用 e2e_acceptance.py 的 PASS / FAIL 与末行 ALL PASS；任一检查失败退出码 1。

数据库安全：count / schema / models / reset 读取环境变量 DATABASE_URL，
主机不是 127.0.0.1 / localhost 时一律拒绝执行。
"""
import argparse
import asyncio
import hashlib
import json
import os
import pathlib
import random
import sys
from urllib.parse import urlparse

import httpx

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "protostar_server"))

import e2e_acceptance  # noqa: E402  (需要 ADMIN_PASSWORD；复用 PGDATA 与 cleanup_database)

BASE = e2e_acceptance.BASE
ADMIN_PASSWORD = e2e_acceptance.ADMIN_PASSWORD
LOCAL_HOSTS = ("127.0.0.1", "localhost")
SPEC_PATH = "specs/005-spec-product-metadata/spec.md"
PLAN_PATH = "specs/005-spec-product-metadata/plan.md"
TASKS_PATH = "specs/005-spec-product-metadata/tasks.md"
NEW_COLUMNS = ("version", "created_by", "updated_by", "sha256", "input_type", "input_sha256")

_failures = 0


def check(name: str, ok: bool, detail: str = "") -> None:
    global _failures
    suffix = f"  [{detail}]" if detail else ""
    if ok:
        print(f"PASS  {name}{suffix}", flush=True)
    else:
        _failures += 1
        print(f"FAIL  {name}{suffix}", flush=True)


def finish() -> None:
    if _failures:
        print(f"\n{_failures} CHECK(S) FAILED", flush=True)
        sys.exit(1)
    print("\nALL PASS", flush=True)


def _sync_url(url: str) -> str:
    return url.replace("postgresql+psycopg://", "postgresql://")


def _require_local_database_url() -> str:
    url = os.environ.get("DATABASE_URL")
    if not url:
        print("ERROR: DATABASE_URL not set", file=sys.stderr)
        sys.exit(1)
    host = urlparse(url).hostname or ""
    if host not in LOCAL_HOSTS:
        print(f"ERROR: DATABASE_URL 主机为 {host!r}，不是本机，拒绝执行", file=sys.stderr)
        sys.exit(1)
    return url


def _pg_handle():
    import pgserver

    return pgserver.get_server(e2e_acceptance.PGDATA, cleanup_mode=None)


# ── db-urls / create-test-db ─────────────────────────────────────────────────


def cmd_db_urls(_args) -> None:
    handle = _pg_handle()
    urls = {}
    for key, db in (("DEV_URL", "protostar_dev"), ("TEST_URL", "protostar_test")):
        uri = handle.get_uri(db).replace("postgresql://", "postgresql+psycopg://", 1)
        host = urlparse(uri).hostname
        if host != "127.0.0.1":
            print(f"ERROR: pgserver 主机为 {host!r}，不是 127.0.0.1", file=sys.stderr)
            sys.exit(1)
        urls[key] = uri
    # 输出供 bash eval 使用；Windows 文本模式默认写 \r\n，残留的 \r 会进入地址
    sys.stdout.reconfigure(newline="\n")
    for key, uri in urls.items():
        print(f"export {key}={uri}")


def cmd_create_test_db(_args) -> None:
    import psycopg

    handle = _pg_handle()
    uri = handle.get_uri()
    if urlparse(uri).hostname != "127.0.0.1":
        print("ERROR: pgserver 主机不是 127.0.0.1", file=sys.stderr)
        sys.exit(1)
    try:
        with psycopg.connect(uri, autocommit=True) as conn:
            conn.execute("CREATE DATABASE protostar_test")
        print("created")
    except psycopg.errors.DuplicateDatabase:
        print("exists")
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(1)


# ── models ───────────────────────────────────────────────────────────────────


def cmd_models(_args) -> None:
    _require_local_database_url()
    import typing

    from app.models.artifact import Artifact
    from app.schemas.artifacts import ArtifactResponse, ArtifactUpsert

    columns = set(Artifact.__table__.columns.keys())
    for col in NEW_COLUMNS:
        check(f"Artifact.__table__ 含列 {col}", col in columns)

    upsert_fields = ArtifactUpsert.model_fields
    for field in ("sha256", "input_type", "input_sha256"):
        check(f"ArtifactUpsert 含字段 {field}", field in upsert_fields)

    resp_fields = ArtifactResponse.model_fields
    for field in NEW_COLUMNS:
        check(f"ArtifactResponse 含字段 {field}", field in resp_fields)

    input_type = upsert_fields.get("input_type")
    if input_type is not None:
        annotation = input_type.annotation
        parts = (annotation, *typing.get_args(annotation))
        has_literal = any(typing.get_origin(p) is typing.Literal for p in parts)
        check("ArtifactUpsert.input_type 不是 Literal（400 路径可达）", not has_literal, repr(annotation))

    if _failures:
        finish()
    print("ok")


# ── count / schema / reset ───────────────────────────────────────────────────


def _connect():
    import psycopg

    return psycopg.connect(_sync_url(_require_local_database_url()), autocommit=True)


def cmd_count(_args) -> None:
    with _connect() as conn:
        n = conn.execute("SELECT count(*) FROM artifacts").fetchone()[0]
    print(f"artifacts rows: {n}")


def cmd_schema(args) -> None:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT column_name, data_type, udt_name, character_maximum_length, is_nullable "
            "FROM information_schema.columns WHERE table_name = 'artifacts'"
        ).fetchall()
        cols = {r[0]: r for r in rows}

        if args.absent:
            for col in NEW_COLUMNS:
                check(f"列 {col} 不存在", col not in cols)
        else:
            expect = {
                "version": ("integer", None, "NO"),
                "created_by": ("character varying", None, "NO"),
                "updated_by": ("character varying", None, "NO"),
                "sha256": ("character varying", 64, "YES"),
                "input_type": ("USER-DEFINED", None, "YES"),
                "input_sha256": ("character varying", 64, "YES"),
            }
            for col, (dtype, maxlen, nullable) in expect.items():
                row = cols.get(col)
                if row is None:
                    check(f"列 {col} 存在", False)
                    continue
                ok = row[1] == dtype and row[3] == maxlen and row[4] == nullable
                if col == "input_type":
                    ok = ok and row[2] == "artifact_type"
                check(
                    f"列 {col} 类型/可空性",
                    ok,
                    f"type={row[1]}/{row[2]} len={row[3]} nullable={row[4]}",
                )
            uq = conn.execute(
                "SELECT 1 FROM pg_constraint WHERE conname = 'uq_artifacts_requirement_type'"
            ).fetchone()
            check("uq_artifacts_requirement_type 仍在", uq is not None)

            if args.expect_backfilled is not None:
                n = conn.execute("SELECT count(*) FROM artifacts").fetchone()[0]
                check(f"artifacts 行数 == {args.expect_backfilled}", n == args.expect_backfilled, f"实际 {n}")
                bad = conn.execute(
                    "SELECT count(*) FROM artifacts WHERE NOT (version = 1 "
                    "AND created_by = 'unrecorded' AND updated_by = 'unrecorded' "
                    "AND sha256 IS NULL AND input_type IS NULL AND input_sha256 IS NULL)"
                ).fetchone()[0]
                check("存量行全部回填（version=1、unrecorded、其余为空）", bad == 0, f"不符行数 {bad}")
    finish()


def cmd_reset(_args) -> None:
    _require_local_database_url()
    e2e_acceptance.cleanup_database()


# ── HTTP 工具 ────────────────────────────────────────────────────────────────


def _rand_sha() -> str:
    return "".join(random.choice("0123456789abcdef") for _ in range(64))


def _file_sha(rel: str) -> str:
    return hashlib.sha256((REPO / rel).read_bytes()).hexdigest()


async def _login(client: httpx.AsyncClient) -> None:
    res = await client.post("/auth/login", json={"username": "admin", "password": ADMIN_PASSWORD})
    if res.status_code != 200:
        print(f"ERROR: 登录失败 {res.status_code}", file=sys.stderr)
        sys.exit(1)


async def _get_or_create_requirement(client: httpx.AsyncClient) -> str:
    res = await client.get("/requirements")
    res.raise_for_status()
    reqs = res.json()
    if reqs:
        return reqs[0]["id"]
    res = await client.post("/requirements", json={"title": "005 verify", "scope": "005 verification"})
    res.raise_for_status()
    return res.json()["id"]


async def _put(client: httpx.AsyncClient, art_type: str, body: dict) -> httpx.Response:
    return await client.put(f"/artifacts/{art_type}", json=body)


# ── concurrency ──────────────────────────────────────────────────────────────


async def _concurrent_puts(client: httpx.AsyncClient, art_type: str, req_id: str, path: str):
    gate = asyncio.Event()

    async def one() -> httpx.Response:
        await gate.wait()
        return await _put(
            client,
            art_type,
            {"requirement_id": req_id, "file_path": path, "sha256": _rand_sha()},
        )

    tasks = [asyncio.create_task(one()) for _ in range(5)]
    await asyncio.sleep(0.2)
    gate.set()
    return await asyncio.gather(*tasks)


async def _concurrency() -> None:
    async with httpx.AsyncClient(base_url=BASE, timeout=30.0) as client:
        await _login(client)
        req_id = await _get_or_create_requirement(client)

        res = await _put(client, "spec", {"requirement_id": req_id, "file_path": SPEC_PATH})
        if res.status_code not in (200, 201):
            print(f"ERROR: spec 初始登记失败 {res.status_code} {res.text}", file=sys.stderr)
            sys.exit(1)
        v0 = res.json()["version"]

        results = await _concurrent_puts(client, "spec", req_id, SPEC_PATH)
        codes = [r.status_code for r in results]
        print(f"spec 并发状态码: {codes}", flush=True)
        check("已存在行 5 个并发登记全部 200", all(c == 200 for c in codes), str(codes))
        got = await client.get("/artifacts/spec", params={"requirement_id": req_id})
        v_spec = got.json().get("version") if got.status_code == 200 else None
        check("已存在行 version == 起始值 + 5", v_spec == v0 + 5, f"起始 {v0}，最终 {v_spec}")

        pre = await client.get("/artifacts/plan", params={"requirement_id": req_id})
        if pre.status_code != 404:
            print("前置条件不满足：请先 reset", file=sys.stderr)
            sys.exit(2)

        results = await _concurrent_puts(client, "plan", req_id, PLAN_PATH)
        codes = sorted(r.status_code for r in results)
        print(f"plan 并发状态码: {codes}", flush=True)
        check("首次并发登记状态码为 1×201 + 4×200，无 409", codes == [200, 200, 200, 200, 201], str(codes))
        got = await client.get("/artifacts/plan", params={"requirement_id": req_id})
        v_plan = got.json().get("version") if got.status_code == 200 else None
        check("首次并发登记最终 version == 5", v_plan == 5, f"最终 {v_plan}")
        print(f"最终版本: spec={v_spec} plan={v_plan}", flush=True)
    finish()


def cmd_concurrency(_args) -> None:
    asyncio.run(_concurrency())


# ── register / bump-spec ─────────────────────────────────────────────────────


async def _register() -> None:
    async with httpx.AsyncClient(base_url=BASE, timeout=30.0) as client:
        await _login(client)
        req_id = await _get_or_create_requirement(client)
        spec_sha = _file_sha(SPEC_PATH)
        spec = await _put(
            client, "spec", {"requirement_id": req_id, "file_path": SPEC_PATH, "sha256": spec_sha}
        )
        plan = await _put(
            client,
            "plan",
            {
                "requirement_id": req_id,
                "file_path": PLAN_PATH,
                "sha256": _file_sha(PLAN_PATH),
                "input_type": "spec",
                "input_sha256": spec_sha,
            },
        )
        print(f"requirement_id: {req_id}")
        print(f"spec {spec.status_code}: {json.dumps(spec.json(), ensure_ascii=False)}")
        print(f"plan {plan.status_code}: {json.dumps(plan.json(), ensure_ascii=False)}")
        if spec.status_code not in (200, 201) or plan.status_code not in (200, 201):
            sys.exit(1)


def cmd_register(_args) -> None:
    asyncio.run(_register())


async def _bump_spec() -> None:
    async with httpx.AsyncClient(base_url=BASE, timeout=30.0) as client:
        await _login(client)
        req_id = await _get_or_create_requirement(client)
        res = await _put(
            client,
            "spec",
            {"requirement_id": req_id, "file_path": SPEC_PATH, "sha256": _rand_sha()},
        )
        print(f"requirement_id: {req_id}")
        print(f"spec {res.status_code}: {json.dumps(res.json(), ensure_ascii=False)}")
        if res.status_code not in (200, 201):
            sys.exit(1)


def cmd_bump_spec(_args) -> None:
    asyncio.run(_bump_spec())


# ── files ────────────────────────────────────────────────────────────────────


async def _files() -> None:
    async with httpx.AsyncClient(base_url=BASE, timeout=30.0) as client:
        await _login(client)
        res = await client.get("/files", params={"path": SPEC_PATH})
        disk_sha = _file_sha(SPEC_PATH)
        body_sha = hashlib.sha256(res.content).hexdigest()
        check("200 且正文 SHA-256 等于磁盘文件", res.status_code == 200 and body_sha == disk_sha, f"status={res.status_code}")

        for path in ("specs/../.env", "protostar_server/app/main.py"):
            res = await client.get("/files", params={"path": path})
            check(f"{path} → 403", res.status_code == 403, f"status={res.status_code}")

        res = await client.get("/files", params={"path": "specs/005-spec-product-metadata/no-such-file.md"})
        check("不存在的 specs 文件 → 404", res.status_code == 404, f"status={res.status_code}")

    async with httpx.AsyncClient(base_url=BASE, timeout=30.0) as anon:
        res = await anon.get("/files", params={"path": SPEC_PATH})
        check("无 cookie → 401", res.status_code == 401, f"status={res.status_code}")
    finish()


def cmd_files(_args) -> None:
    asyncio.run(_files())


# ── main ─────────────────────────────────────────────────────────────────────


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("db-urls").set_defaults(func=cmd_db_urls)
    sub.add_parser("create-test-db").set_defaults(func=cmd_create_test_db)
    sub.add_parser("models").set_defaults(func=cmd_models)
    sub.add_parser("count").set_defaults(func=cmd_count)
    schema = sub.add_parser("schema")
    group = schema.add_mutually_exclusive_group()
    group.add_argument("--expect-backfilled", type=int, metavar="N")
    group.add_argument("--absent", action="store_true")
    schema.set_defaults(func=cmd_schema)
    sub.add_parser("reset").set_defaults(func=cmd_reset)
    sub.add_parser("concurrency").set_defaults(func=cmd_concurrency)
    sub.add_parser("register").set_defaults(func=cmd_register)
    sub.add_parser("bump-spec").set_defaults(func=cmd_bump_spec)
    sub.add_parser("files").set_defaults(func=cmd_files)
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
