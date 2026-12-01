from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from app.database import async_session_factory
from app.models.artifact import Artifact
from app.models.requirement import Requirement
from app.models.local_user import LocalUser
from app.deps import get_current_user
from app.schemas.artifacts import ArtifactUpsert, ArtifactResponse
import uuid

router = APIRouter()

_VALID_TYPES = {"spec", "plan", "tasks"}


async def _get_db() -> AsyncSession:
    async with async_session_factory() as session:
        yield session


# 创建依据只能是上一层产物：plan 依据 spec，tasks 依据 plan，spec 没有依据
_BASIS_TYPE = {"plan": "spec", "tasks": "plan"}


def _validate_basis(artifact_type: str, body: ArtifactUpsert) -> None:
    """FR-004：创建依据校验。两个字段都省略（旧调用方式）放行；规则依赖路径参数，故不放进 Pydantic。"""
    if artifact_type == "spec":
        if body.input_type is not None or body.input_sha256 is not None:
            raise HTTPException(status_code=400, detail="spec must not carry input_type/input_sha256")
        return
    if (body.input_type is None) != (body.input_sha256 is None):
        raise HTTPException(status_code=400, detail="input_type and input_sha256 must be given together")
    if body.input_type is not None and body.input_type != _BASIS_TYPE[artifact_type]:
        raise HTTPException(
            status_code=400,
            detail=f"{artifact_type} input_type must be {_BASIS_TYPE[artifact_type]}",
        )


@router.put("/artifacts/{artifact_type}", response_model=ArtifactResponse)
async def upsert_artifact(
    artifact_type: str,
    body: ArtifactUpsert,
    db: AsyncSession = Depends(_get_db),
    user: LocalUser = Depends(get_current_user),
) -> ArtifactResponse:
    if artifact_type not in _VALID_TYPES:
        raise HTTPException(status_code=400, detail=f"type must be one of {_VALID_TYPES}")

    _validate_basis(artifact_type, body)

    result = await db.execute(
        select(Requirement).where(Requirement.id == body.requirement_id)
    )
    if result.scalar_one_or_none() is None:
        raise HTTPException(status_code=404, detail="Requirement not found")

    # 判定 201/200 只看 RETURNING 是否返回行：并发下只有一个请求能新建
    inserted = await db.execute(
        pg_insert(Artifact)
        .values(
            requirement_id=body.requirement_id,
            type=artifact_type,
            file_path=body.file_path,
            sha256=body.sha256,
            input_type=body.input_type,
            input_sha256=body.input_sha256,
            version=1,
            created_by=user.username,
            updated_by=user.username,
        )
        .on_conflict_do_nothing(constraint="uq_artifacts_requirement_type")
        .returning(Artifact)
    )
    created = inserted.scalars().first()
    if created is not None:
        await db.commit()
        await db.refresh(created)
        return JSONResponse(
            content=ArtifactResponse.model_validate(created).model_dump(mode="json"),
            status_code=201,
        )

    # 行已存在：持行锁读取，使并发更新串行，version 在 SQL 内自增
    result = await db.execute(
        select(Artifact)
        .where(Artifact.requirement_id == body.requirement_id, Artifact.type == artifact_type)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    row = result.scalar_one()

    unchanged = (row.file_path, row.sha256, row.input_type, row.input_sha256) == (
        body.file_path, body.sha256, body.input_type, body.input_sha256
    )
    if unchanged:
        await db.commit()
        return ArtifactResponse.model_validate(row)

    updated = await db.execute(
        update(Artifact)
        .where(Artifact.id == row.id)
        .values(
            file_path=body.file_path,
            sha256=body.sha256,
            input_type=body.input_type,
            input_sha256=body.input_sha256,
            version=Artifact.version + 1,
            updated_by=user.username,
        )
        .returning(Artifact)
        .execution_options(populate_existing=True)
    )
    row = updated.scalar_one()
    await db.commit()
    await db.refresh(row)
    return ArtifactResponse.model_validate(row)


@router.get("/artifacts", response_model=list[ArtifactResponse])
async def list_artifacts_by_requirement(
    requirement_id: uuid.UUID,
    db: AsyncSession = Depends(_get_db),
    user: LocalUser = Depends(get_current_user),
) -> list[ArtifactResponse]:
    result = await db.execute(
        select(Artifact).where(Artifact.requirement_id == requirement_id)
    )
    artifacts = result.scalars().all()
    return [ArtifactResponse.model_validate(a) for a in artifacts]


@router.get("/artifacts/{artifact_type}", response_model=ArtifactResponse)
async def get_artifact(
    artifact_type: str,
    requirement_id: uuid.UUID,
    db: AsyncSession = Depends(_get_db),
    user: LocalUser = Depends(get_current_user),
) -> ArtifactResponse:
    if artifact_type not in _VALID_TYPES:
        raise HTTPException(status_code=400, detail=f"type must be one of {_VALID_TYPES}")

    result = await db.execute(
        select(Artifact).where(
            Artifact.requirement_id == requirement_id,
            Artifact.type == artifact_type,
        )
    )
    artifact = result.scalar_one_or_none()
    if artifact is None:
        raise HTTPException(status_code=404, detail="Artifact not found")
    return ArtifactResponse.model_validate(artifact)
