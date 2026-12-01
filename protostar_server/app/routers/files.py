from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Response

from app.deps import get_current_user
from app.models.local_user import LocalUser

router = APIRouter()

# files.py -> routers(0) -> app(1) -> protostar_server(2) -> 仓库根(3)；与工作目录无关。
# 处理函数在调用时读取这两个模块级名字，测试可用 monkeypatch 替换。
REPO_ROOT = Path(__file__).resolve().parents[3]
SPECS_ROOT = (REPO_ROOT / "specs").resolve()


@router.get("/files")
def read_spec_file(
    path: str,
    user: LocalUser = Depends(get_current_user),
) -> Response:
    # 先判越界、后判存在：越界路径不泄露目标是否存在
    try:
        target = (REPO_ROOT / path).resolve()
    except (OSError, ValueError):
        raise HTTPException(status_code=403, detail="Path not allowed")
    if target == SPECS_ROOT or not target.is_relative_to(SPECS_ROOT):
        raise HTTPException(status_code=403, detail="Path not allowed")

    if not target.is_file():
        raise HTTPException(status_code=404, detail="File not found")

    data = target.read_bytes()
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(status_code=415, detail="File is not UTF-8 text")

    # 回送原始字节，BOM 与换行不被改写
    return Response(content=data, media_type="text/plain; charset=utf-8")
