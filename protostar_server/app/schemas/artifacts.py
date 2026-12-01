from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, StringConstraints

Sha256 = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]


class ArtifactUpsert(BaseModel):
    requirement_id: UUID
    file_path: str
    sha256: Sha256 | None = None
    # 故意用宽松的 str：取值判断在路由的 _validate_basis 里统一返回 400（FR-004）
    input_type: str | None = None
    input_sha256: Sha256 | None = None


class ArtifactResponse(BaseModel):
    id: UUID
    requirement_id: UUID
    type: Literal["spec", "plan", "tasks"]
    file_path: str
    version: int
    created_by: str
    updated_by: str
    sha256: str | None
    input_type: Literal["spec", "plan", "tasks"] | None
    input_sha256: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
