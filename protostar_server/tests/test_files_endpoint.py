"""005 GET /api/v1/files：全部分支（US4、FR-006、SC-005）。"""
import hashlib
import os
import pathlib

import pytest
from httpx import ASGITransport, AsyncClient

REPO = pathlib.Path(__file__).resolve().parents[2]
SPEC_REL = "specs/005-spec-product-metadata/spec.md"


async def _get(client, cookie, path):
    return await client.get("/api/v1/files", params={"path": path}, headers={"Cookie": cookie})


@pytest.mark.asyncio
async def test_unauthenticated_returns_401(client, seeded):
    from app.main import app

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as bare:
        res = await bare.get("/api/v1/files", params={"path": SPEC_REL})
    assert res.status_code == 401


@pytest.mark.asyncio
async def test_reads_spec_with_identical_bytes(client, session_cookie):
    res = await _get(client, session_cookie, SPEC_REL)
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("text/plain")
    disk = (REPO / SPEC_REL).read_bytes()
    assert hashlib.sha256(res.content).hexdigest() == hashlib.sha256(disk).hexdigest()


@pytest.mark.asyncio
@pytest.mark.parametrize("path", [
    "specs/../.env",
    "protostar_server/app/main.py",
    str(pathlib.Path(__file__).resolve()),
])
async def test_outside_specs_returns_403(client, session_cookie, path):
    res = await _get(client, session_cookie, path)
    assert res.status_code == 403


@pytest.mark.asyncio
async def test_missing_file_and_directory_return_404(client, session_cookie):
    missing = await _get(client, session_cookie, "specs/005-spec-product-metadata/no-such-file.md")
    assert missing.status_code == 404
    directory = await _get(client, session_cookie, "specs/005-spec-product-metadata")
    assert directory.status_code == 404


@pytest.mark.asyncio
async def test_missing_path_param_returns_422(client, session_cookie):
    res = await client.get("/api/v1/files", headers={"Cookie": session_cookie})
    assert res.status_code == 422


@pytest.mark.asyncio
async def test_non_utf8_returns_415_without_body(client, session_cookie, monkeypatch, tmp_path):
    import app.routers.files as files_mod

    specs = tmp_path / "specs"
    specs.mkdir()
    (specs / "binary.md").write_bytes(b"\xff\xfe partial \x80 content")
    monkeypatch.setattr(files_mod, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(files_mod, "SPECS_ROOT", specs)

    res = await _get(client, session_cookie, "specs/binary.md")
    assert res.status_code == 415
    assert b"partial" not in res.content


@pytest.mark.asyncio
async def test_symlink_escaping_specs_returns_403(client, session_cookie, monkeypatch, tmp_path):
    import app.routers.files as files_mod

    specs = tmp_path / "specs"
    specs.mkdir()
    outside = tmp_path / "secret.txt"
    outside.write_text("secret", encoding="utf-8")
    link = specs / "link.md"
    try:
        os.symlink(outside, link)
    except (OSError, NotImplementedError) as exc:
        pytest.skip(f"本机无符号链接权限，未验证该分支: {exc}")
    monkeypatch.setattr(files_mod, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(files_mod, "SPECS_ROOT", specs)

    res = await _get(client, session_cookie, "specs/link.md")
    assert res.status_code == 403
    assert b"secret" not in res.content
