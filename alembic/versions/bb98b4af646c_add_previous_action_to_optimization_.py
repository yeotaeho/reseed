"""add_previous_action_to_optimization_results

Revision ID: bb98b4af646c
Revises: fd7a287d4fd1
Create Date: 2026-01-27 11:00:06.089060

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'bb98b4af646c'
down_revision: Union[str, Sequence[str], None] = 'fd7a287d4fd1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # optimization_results 테이블에 시스템 상태 추적 컬럼 추가
    op.add_column('optimization_results', sa.Column('previous_action', sa.String(length=20), nullable=True))
    op.add_column('optimization_results', sa.Column('last_startup_time', sa.DateTime(), nullable=True))
    op.add_column('optimization_results', sa.Column('current_runtime_hours', sa.Float(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    # optimization_results 테이블에서 시스템 상태 추적 컬럼 제거
    op.drop_column('optimization_results', 'current_runtime_hours')
    op.drop_column('optimization_results', 'last_startup_time')
    op.drop_column('optimization_results', 'previous_action')
