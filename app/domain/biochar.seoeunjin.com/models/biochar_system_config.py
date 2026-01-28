from sqlalchemy import Column, Integer, Float, DateTime, String, Boolean
from datetime import datetime

# Base import (여러 방법 시도)
try:
    from bases.biochar_bases import Base
except ImportError:
    try:
        from ..bases.biochar_bases import Base
    except ImportError:
        # 직접 경로로 import
        import sys
        from pathlib import Path
        import importlib.util
        
        current_dir = Path(__file__).parent.parent
        bases_path = current_dir / "bases" / "biochar_bases.py"
        
        if bases_path.exists():
            spec = importlib.util.spec_from_file_location("biochar_bases", bases_path)
            biochar_bases = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(biochar_bases)
            Base = biochar_bases.Base
        else:
            raise ImportError(f"biochar_bases.py를 찾을 수 없습니다: {bases_path}")

class BiocharSystemConfig(Base):
    """바이오차 생산 시스템 설정"""
    __tablename__ = "biochar_system_configs"
    __table_args__ = {'extend_existing': True}
    
    # 기본 필드
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    config_name = Column(String(50), nullable=False, unique=True)
    region_code = Column(String(10), nullable=True)
    
    # 바이오차 생산 사양
    conversion_rate_pct = Column(Float, nullable=False, default=30.0)  # 바이오차 전환율 (%) - 계산된 값 또는 고정값
    carbon_removal_factor = Column(Float, nullable=False, default=2.18)  # tCO₂/ton (탄소 제거 계수) - 계산된 값 또는 고정값
    power_assist_kwh_per_ton = Column(Float, nullable=False, default=50.0)  # kWh/ton (전력 보조 투입량)
    
    # 탄소 제거 계수 계산용 (선택사항)
    carbon_content_pct = Column(Float, nullable=True)  # 바이오차 탄소 함량 (%), None이면 원료별 기본값 사용
    renewable_energy_ratio = Column(Float, nullable=True, default=0.5)  # 재생에너지 사용 비율 (0.0-1.0)
    
    # 공정 조건 (논문 기반 계산용)
    biomass_type = Column(String(20), nullable=True, default='agricultural')  # 원료 종류: 'forestry', 'agricultural', 'food-waste', 'livestock', 'seaweed', 'citrus_pomace'
    pyrolysis_temperature = Column(Float, nullable=True, default=500.0)  # 탄화 온도 (°C)
    residence_time_min = Column(Float, nullable=True, default=30.0)  # 체류 시간 (분)
    heating_rate = Column(Float, nullable=True, default=10.0)  # 가열 속도 (°C/min)
    moisture_content_pct = Column(Float, nullable=True, default=15.0)  # 수분 함량 (%)
    
    # 계산 모드 선택
    use_calculated_rate = Column(Boolean, default=True)  # True: 논문 기반 계산, False: 고정값 사용
    
    # 운영 비용
    operating_cost_per_ton = Column(Float, nullable=False, default=200000.0)  # 원/ton
    
    # 바이오매스 가용성
    biomass_available = Column(Boolean, default=True)
    biomass_capacity_ton_per_day = Column(Float, nullable=True, default=100.0)  # ton/day (계산된 값 또는 고정값)
    biomass_inventory_ton = Column(Float, nullable=True)  # 바이오매스 재고량 (ton), None이면 무제한으로 가정
    
    # 설비 규모 및 용량 계산용 (선택사항)
    scale_category = Column(String(10), nullable=True, default='medium')  # 규모 카테고리: 'small', 'medium', 'large'
    hourly_capacity_kg = Column(Float, nullable=True)  # 시간당 처리량 (kg/h), None이면 규모 카테고리 기준값 사용
    operating_hours_per_day = Column(Float, nullable=True, default=20.0)  # 일일 가동 시간 (h/day)
    equipment_efficiency = Column(Float, nullable=True, default=0.90)  # 설비 효율 (0.0-1.0)
    
    # 메타 정보
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    description = Column(String(200), nullable=True)

