"""add_artifact_version_metadata

Revision ID: c3d4e5f6a7b8
Revises: b2c3d4e5f6a7
Create Date: 2026-11-17
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "c3d4e5f6a7b8"
down_revision: Union[str, None] = "b2c3d4e5f6a7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 先加可空列，回填存量行后再收紧 NOT NULL；不设 server_default，强制写入方显式给值
    op.add_column('artifacts', sa.Column('version', sa.Integer(), nullable=True))
    op.add_column('artifacts', sa.Column('created_by', sa.String(), nullable=True))
    op.add_column('artifacts', sa.Column('updated_by', sa.String(), nullable=True))
    op.add_column('artifacts', sa.Column('sha256', sa.String(length=64), nullable=True))
    op.add_column('artifacts', sa.Column('input_type', sa.Enum('spec', 'plan', 'tasks', name='artifact_type', create_type=False), nullable=True))
    op.add_column('artifacts', sa.Column('input_sha256', sa.String(length=64), nullable=True))
    op.execute("UPDATE artifacts SET version = 1, created_by = 'unrecorded', updated_by = 'unrecorded'")
    op.alter_column('artifacts', 'version', existing_type=sa.Integer(), nullable=False)
    op.alter_column('artifacts', 'created_by', existing_type=sa.String(), nullable=False)
    op.alter_column('artifacts', 'updated_by', existing_type=sa.String(), nullable=False)


def downgrade() -> None:
    # artifact_type 枚举仍被 artifacts.type 使用，不删除
    op.drop_column('artifacts', 'input_sha256')
    op.drop_column('artifacts', 'input_type')
    op.drop_column('artifacts', 'sha256')
    op.drop_column('artifacts', 'updated_by')
    op.drop_column('artifacts', 'created_by')
    op.drop_column('artifacts', 'version')
