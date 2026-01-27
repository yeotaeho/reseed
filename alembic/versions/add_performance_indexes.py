"""Add performance indexes for optimization

Revision ID: perf_indexes_001
Revises: bb98b4af646c
Create Date: 2026-01-27 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'perf_indexes_001'
down_revision: Union[str, None] = 'bb98b4af646c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """성능 최적화를 위한 인덱스 추가"""
    
    # 테이블 존재 여부 확인 함수
    def table_exists(table_name: str) -> bool:
        """테이블이 존재하는지 확인"""
        connection = op.get_bind()
        inspector = sa.inspect(connection)
        return table_name in inspector.get_table_names()
    
    # 1. optimization_results 테이블 인덱스
    if table_exists('optimization_results'):
        # - timestamp + region_code: 시간대별 지역 조회 최적화
        try:
            op.create_index(
                'idx_optimization_results_timestamp_region',
                'optimization_results',
                ['timestamp', 'region_code']
            )
        except Exception:
            pass  # 이미 존재하면 무시
        
        # - region_code + timestamp: 지역별 최근 결과 조회 최적화
        try:
            op.create_index(
                'idx_optimization_results_region_timestamp',
                'optimization_results',
                ['region_code', 'timestamp']
            )
        except Exception:
            pass
    
    # 2. battery_system_configs 테이블 인덱스
    if table_exists('battery_system_configs'):
        # - region_code: 지역별 설정 조회 최적화
        try:
            op.create_index(
                'idx_battery_system_configs_region',
                'battery_system_configs',
                ['region_code']
            )
        except Exception:
            pass
    
    # 3. battery_status 테이블 인덱스
    if table_exists('battery_status'):
        # - region_code + timestamp: 지역별 시간대 조회 최적화
        try:
            op.create_index(
                'idx_battery_status_region_timestamp',
                'battery_status',
                ['region_code', 'timestamp']
            )
        except Exception:
            pass
    
    # 4. biochar_system_configs 테이블 인덱스
    if table_exists('biochar_system_configs'):
        # - region_code: 지역별 설정 조회 최적화
        try:
            op.create_index(
                'idx_biochar_system_configs_region',
                'biochar_system_configs',
                ['region_code']
            )
        except Exception:
            pass
    
    # 5. h2_system_configs 테이블 인덱스
    if table_exists('h2_system_configs'):
        # - region_code + is_active: 활성 설정 조회 최적화
        try:
            op.create_index(
                'idx_h2_system_configs_region_active',
                'h2_system_configs',
                ['region_code', 'is_active']
            )
        except Exception:
            pass
    
    # 6. energy_status 테이블 인덱스 (renewable_energy_report 모델)
    if table_exists('energy_status'):
        # - region_code + timestamp: 지역별 최근 보고서 조회 최적화
        try:
            op.create_index(
                'idx_energy_status_region_timestamp',
                'energy_status',
                ['region_code', 'timestamp']
            )
        except Exception:
            pass
        
        # - energy_type + region_code: 에너지 타입별 지역 조회 최적화
        try:
            op.create_index(
                'idx_energy_status_type_region',
                'energy_status',
                ['energy_type', 'region_code']
            )
        except Exception:
            pass


def downgrade() -> None:
    """인덱스 제거"""
    
    # 테이블 존재 여부 확인 함수
    def table_exists(table_name: str) -> bool:
        """테이블이 존재하는지 확인"""
        connection = op.get_bind()
        inspector = sa.inspect(connection)
        return table_name in inspector.get_table_names()
    
    # 역순으로 제거 (존재하는 경우에만)
    if table_exists('energy_status'):
        try:
            op.drop_index('idx_energy_status_type_region', table_name='energy_status')
        except Exception:
            pass
        try:
            op.drop_index('idx_energy_status_region_timestamp', table_name='energy_status')
        except Exception:
            pass
    
    if table_exists('h2_system_configs'):
        try:
            op.drop_index('idx_h2_system_configs_region_active', table_name='h2_system_configs')
        except Exception:
            pass
    
    if table_exists('biochar_system_configs'):
        try:
            op.drop_index('idx_biochar_system_configs_region', table_name='biochar_system_configs')
        except Exception:
            pass
    
    if table_exists('battery_status'):
        try:
            op.drop_index('idx_battery_status_region_timestamp', table_name='battery_status')
        except Exception:
            pass
    
    if table_exists('battery_system_configs'):
        try:
            op.drop_index('idx_battery_system_configs_region', table_name='battery_system_configs')
        except Exception:
            pass
    
    if table_exists('optimization_results'):
        try:
            op.drop_index('idx_optimization_results_region_timestamp', table_name='optimization_results')
        except Exception:
            pass
        try:
            op.drop_index('idx_optimization_results_timestamp_region', table_name='optimization_results')
        except Exception:
            pass

