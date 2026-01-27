from sqlalchemy import Column, Integer, Float, DateTime, String, Boolean
from datetime import datetime

# Base import (여러 방법 시도)
try:
    from bases.re100_bases import Base
except ImportError:
    try:
        from ..bases.re100_bases import Base
    except ImportError:
        # 직접 경로로 import
        import sys
        from pathlib import Path
        import importlib.util
        
        current_dir = Path(__file__).parent.parent
        bases_path = current_dir / "bases" / "re100_bases.py"
        
        if bases_path.exists():
            spec = importlib.util.spec_from_file_location("re100_bases", bases_path)
            re100_bases = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(re100_bases)
            Base = re100_bases.Base
        else:
            raise ImportError(f"re100_bases.py를 찾을 수 없습니다: {bases_path}")

class BatterySystemConfig(Base):
    """배터리 저장 시스템 설정"""
    __tablename__ = "battery_system_configs"
    
    # 기본 필드
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    config_name = Column(String(50), nullable=False, unique=True)
    region_code = Column(String(10), nullable=True)
    
    # 배터리 사양
    capacity_kwh = Column(Float, nullable=False, default=1000.0)  # kWh (배터리 용량)
    round_trip_efficiency_pct = Column(Float, nullable=False, default=85.0)  # % (왕복 효율) - 계산된 값 또는 고정값
    max_charge_rate_kw = Column(Float, nullable=True, default=500.0)  # kW (최대 충전 속도)
    max_discharge_rate_kw = Column(Float, nullable=True, default=500.0)  # kW (최대 방전 속도)
    
    # 배터리 기술 및 운영 조건 (논문 기반 계산용)
    battery_type = Column(String(20), nullable=True, default='lithium_ion')  # 배터리 기술: 'lithium_ion', 'flow', 'lead_acid', 'sodium_sulfur'
    operating_temperature_c = Column(Float, nullable=True, default=25.0)  # 운영 온도 (°C)
    charge_discharge_rate_c = Column(Float, nullable=True, default=1.0)  # 충방전 속도 (C-rate)
    cycle_count = Column(Integer, nullable=True, default=0)  # 누적 사이클 횟수
    scale_category = Column(String(10), nullable=True, default='medium')  # 규모: 'small', 'medium', 'large'
    
    # 계산 모드 선택
    use_calculated_efficiency = Column(Boolean, default=True)  # True: 논문 기반 계산, False: 고정값 사용
    use_calculated_capacity = Column(Boolean, default=False)  # True: 한국-독일 ESS 프로젝트 사례 기반 계산, False: 고정값 사용
    
    # 용량 계산용 파라미터 (한국-독일 ESS 프로젝트 사례 기반)
    target_power_mw = Column(Float, nullable=True)  # 목표 출력 (MW), None이면 규모별 기본값 사용
    
    # 현재 상태 (초기값)
    current_soc_pct = Column(Float, nullable=False, default=60.0)  # % (현재 충전 상태)
    
    # 운영 비용
    cycle_degradation_cost = Column(Float, nullable=True, default=100.0)  # 원/사이클 (사이클당 비용) - 계산된 값 또는 고정값
    use_calculated_cycle_cost = Column(Boolean, default=False)  # True: KEEI 보고서 기반 계산, False: 고정값 사용
    
    # 사이클 비용 계산용 파라미터 (KEEI 보고서 기반)
    initial_investment_cost = Column(Float, nullable=True)  # 초기 투자 비용 (원), None이면 규모별/기술별 기본값 사용
    replacement_cost = Column(Float, nullable=True, default=0.0)  # 교체 비용 (원), 기본값 0
    total_cycle_life = Column(Integer, nullable=True)  # 총 사이클 수명, None이면 기술별 기본값 사용
    
    # 메타 정보
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    description = Column(String(200), nullable=True)

