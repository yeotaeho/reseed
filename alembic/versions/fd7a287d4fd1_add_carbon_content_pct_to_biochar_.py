"""Add carbon_content_pct to biochar_system_configs

Revision ID: fd7a287d4fd1
Revises: 
Create Date: 2026-01-27 10:19:57.921112

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'fd7a287d4fd1'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # biochar_system_configs 테이블에 누락된 컬럼들 추가
    # 기존 테이블에 컬럼이 없을 수 있으므로 조건부로 추가
    op.add_column('biochar_system_configs', sa.Column('carbon_content_pct', sa.Float(), nullable=True))
    op.add_column('biochar_system_configs', sa.Column('renewable_energy_ratio', sa.Float(), nullable=True))
    op.add_column('biochar_system_configs', sa.Column('biomass_type', sa.String(length=20), nullable=True))
    op.add_column('biochar_system_configs', sa.Column('pyrolysis_temperature', sa.Float(), nullable=True))
    op.add_column('biochar_system_configs', sa.Column('residence_time_min', sa.Float(), nullable=True))
    op.add_column('biochar_system_configs', sa.Column('heating_rate', sa.Float(), nullable=True))
    op.add_column('biochar_system_configs', sa.Column('moisture_content_pct', sa.Float(), nullable=True))
    op.add_column('biochar_system_configs', sa.Column('use_calculated_rate', sa.Boolean(), nullable=True))
    op.add_column('biochar_system_configs', sa.Column('biomass_inventory_ton', sa.Float(), nullable=True))
    op.add_column('biochar_system_configs', sa.Column('scale_category', sa.String(length=10), nullable=True))
    op.add_column('biochar_system_configs', sa.Column('hourly_capacity_kg', sa.Float(), nullable=True))
    op.add_column('biochar_system_configs', sa.Column('operating_hours_per_day', sa.Float(), nullable=True))
    op.add_column('biochar_system_configs', sa.Column('equipment_efficiency', sa.Float(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    # biochar_system_configs 테이블에서 추가된 컬럼들 제거
    op.drop_column('biochar_system_configs', 'equipment_efficiency')
    op.drop_column('biochar_system_configs', 'operating_hours_per_day')
    op.drop_column('biochar_system_configs', 'hourly_capacity_kg')
    op.drop_column('biochar_system_configs', 'scale_category')
    op.drop_column('biochar_system_configs', 'biomass_inventory_ton')
    op.drop_column('biochar_system_configs', 'use_calculated_rate')
    op.drop_column('biochar_system_configs', 'moisture_content_pct')
    op.drop_column('biochar_system_configs', 'heating_rate')
    op.drop_column('biochar_system_configs', 'residence_time_min')
    op.drop_column('biochar_system_configs', 'pyrolysis_temperature')
    op.drop_column('biochar_system_configs', 'biomass_type')
    op.drop_column('biochar_system_configs', 'renewable_energy_ratio')
    op.drop_column('biochar_system_configs', 'carbon_content_pct')
