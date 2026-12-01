"""005 产物登记：版本、作者、创建依据与格式校验（US1、US2、FR-002～FR-005、SC-002/004/007）。"""
import uuid

import bcrypt
import pytest

from app.models import LocalUser

SHA_A = "a" * 64
SHA_B = "b" * 64
SHA_S = "5" * 64
NEW_FIELDS = ("version", "created_by", "updated_by", "sha256", "input_type", "input_sha256")


async def _bob_cookie(client, db) -> str:
    pw = "bobpw"
    db.add(LocalUser(username="bob", password_hash=bcrypt.hashpw(pw.encode(), bcrypt.gensalt()).decode()))
    await db.commit()
    res = await client.post("/api/v1/auth/login", json={"username": "bob", "password": pw})
    assert res.status_code == 200
    return f"ps_session={res.cookies.get('ps_session')}"


async def _put(client, cookie, art_type, body):
    return await client.put(f"/api/v1/artifacts/{art_type}", json=body, headers={"Cookie": cookie})


async def _get(client, cookie, art_type, req_id):
    return await client.get(
        f"/api/v1/artifacts/{art_type}", params={"requirement_id": req_id}, headers={"Cookie": cookie}
    )


# ── US1：版本与作者 ───────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_version_and_author_lifecycle(client, db, session_cookie, active_requirement):
    """SC-002：首次登记 v1；他人改 hash v2；相同内容不递增且 updated_at 不变；全量覆盖清空 sha256。"""
    req_id = active_requirement["id"]
    bob = await _bob_cookie(client, db)
    path = "specs/005/spec.md"

    r1 = await _put(client, session_cookie, "spec", {"requirement_id": req_id, "file_path": path, "sha256": SHA_A})
    assert r1.status_code == 201
    b1 = r1.json()
    assert b1["version"] == 1
    assert b1["created_by"] == "admin" and b1["updated_by"] == "admin"
    assert b1["sha256"] == SHA_A

    r2 = await _put(client, bob, "spec", {"requirement_id": req_id, "file_path": path, "sha256": SHA_B})
    assert r2.status_code == 200
    b2 = r2.json()
    assert b2["version"] == 2
    assert b2["created_by"] == "admin" and b2["updated_by"] == "bob"
    assert b2["sha256"] == SHA_B
    assert b2["updated_at"] != b1["updated_at"]

    r3 = await _put(client, bob, "spec", {"requirement_id": req_id, "file_path": path, "sha256": SHA_B})
    assert r3.status_code == 200
    b3 = r3.json()
    assert b3["version"] == 2
    assert b3["updated_by"] == "bob" and b3["sha256"] == SHA_B
    assert b3["updated_at"] == b2["updated_at"]

    r4 = await _put(client, session_cookie, "spec", {"requirement_id": req_id, "file_path": path})
    assert r4.status_code == 200
    b4 = r4.json()
    assert b4["version"] == 3
    assert b4["sha256"] is None
    assert b4["updated_by"] == "admin" and b4["created_by"] == "admin"
    assert b4["updated_at"] != b3["updated_at"]

    got = await _get(client, session_cookie, "spec", req_id)
    assert got.status_code == 200
    assert got.json() == b4


# ── FR-005：响应与 GET 字段 ───────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_responses_and_gets_include_new_fields(client, session_cookie, active_requirement):
    req_id = active_requirement["id"]
    put = await _put(client, session_cookie, "spec",
                     {"requirement_id": req_id, "file_path": "spec.md", "sha256": SHA_A})
    assert put.status_code == 201
    for field in NEW_FIELDS:
        assert field in put.json()

    one = await _get(client, session_cookie, "spec", req_id)
    assert one.status_code == 200
    for field in NEW_FIELDS:
        assert field in one.json()

    lst = await client.get("/api/v1/artifacts", params={"requirement_id": req_id},
                           headers={"Cookie": session_cookie})
    assert lst.status_code == 200
    rows = lst.json()
    assert len(rows) == 1
    for field in NEW_FIELDS:
        assert field in rows[0]


# ── SC-007：旧调用方式 ────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_legacy_call_shape_still_works(client, session_cookie, active_requirement):
    body = {"requirement_id": active_requirement["id"], "file_path": "specs/old/spec.md"}
    first = await _put(client, session_cookie, "spec", body)
    assert first.status_code == 201
    second = await _put(client, session_cookie, "spec", body)
    assert second.status_code == 200
    assert second.json()["version"] == first.json()["version"] == 1
    assert second.json()["sha256"] is None


@pytest.mark.asyncio
async def test_legacy_calls_for_all_three_types_omit_basis(client, session_cookie, active_requirement):
    """SC-007：002–004 的旧调用对 spec/plan/tasks 都只发 requirement_id + file_path，必须仍 201 且依据为 null。"""
    for art_type in ("spec", "plan", "tasks"):
        res = await _put(client, session_cookie, art_type, {
            "requirement_id": active_requirement["id"], "file_path": f"specs/old/{art_type}.md",
        })
        assert res.status_code == 201, art_type
        body = res.json()
        assert body["input_type"] is None, art_type
        assert body["input_sha256"] is None, art_type


# ── 404 / 400（路径类型） ─────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_unknown_requirement_404_and_bad_type_400(client, session_cookie, active_requirement):
    missing = await _put(client, session_cookie, "spec",
                         {"requirement_id": str(uuid.uuid4()), "file_path": "spec.md"})
    assert missing.status_code == 404
    bad_type = await _put(client, session_cookie, "notes",
                          {"requirement_id": active_requirement["id"], "file_path": "x.md"})
    assert bad_type.status_code == 400


# ── US2：创建依据 ─────────────────────────────────────────────────────────────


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
    assert plan.json()["input_type"] == "spec" and plan.json()["input_sha256"] == SHA_S
    got = await _get(client, session_cookie, "plan", req_id)
    assert got.status_code == 200
    assert got.json()["input_type"] == "spec" and got.json()["input_sha256"] == SHA_S

    tasks = await _put(client, session_cookie, "tasks", {
        "requirement_id": req_id, "file_path": "tasks.md",
        "input_type": "plan", "input_sha256": SHA_A,
    })
    assert tasks.status_code == 201
    assert tasks.json()["input_type"] == "plan" and tasks.json()["input_sha256"] == SHA_A


_BAD_BASIS = [
    ("spec", {"input_type": "spec", "input_sha256": SHA_S}),
    ("tasks", {"input_type": "spec", "input_sha256": SHA_S}),
    ("plan", {"input_type": "plan", "input_sha256": SHA_S}),
    ("plan", {"input_type": "foo", "input_sha256": SHA_S}),
    ("plan", {"input_type": "spec"}),
    ("plan", {"input_sha256": SHA_S}),
]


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
    assert bad.status_code == 400

    after = (await _get(client, session_cookie, art_type, req_id)).json()
    assert after == before


# ── 422：形状与格式 ───────────────────────────────────────────────────────────

_BAD_SHAS = [
    "a" * 63,
    "A" * 64,
    "a" * 64 + "\n",
]


@pytest.mark.asyncio
@pytest.mark.parametrize("bad_sha", _BAD_SHAS)
async def test_malformed_sha256_returns_422(client, session_cookie, active_requirement, bad_sha):
    req_id = active_requirement["id"]
    res = await _put(client, session_cookie, "spec",
                     {"requirement_id": req_id, "file_path": "spec.md", "sha256": bad_sha})
    assert res.status_code == 422


@pytest.mark.asyncio
@pytest.mark.parametrize("bad_sha", _BAD_SHAS)
async def test_malformed_input_sha256_returns_422(client, session_cookie, active_requirement, bad_sha):
    req_id = active_requirement["id"]
    res = await _put(client, session_cookie, "plan", {
        "requirement_id": req_id, "file_path": "plan.md",
        "input_type": "spec", "input_sha256": bad_sha,
    })
    assert res.status_code == 422


@pytest.mark.asyncio
@pytest.mark.parametrize("missing", ["requirement_id", "file_path"])
async def test_missing_required_fields_return_422(client, session_cookie, active_requirement, missing):
    body = {"requirement_id": active_requirement["id"], "file_path": "spec.md"}
    del body[missing]
    res = await _put(client, session_cookie, "spec", body)
    assert res.status_code == 422
