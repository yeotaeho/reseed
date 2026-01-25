from sqlalchemy import Column, Integer, Float, DateTime, String, Boolean
from datetime import datetime

# Base import (여러 방법 시도)
try:
    from bases.greenh2_bases import Base
except ImportError:
    try:
        from ..bases.greenh2_bases import Base
    except ImportError:
        # 직접 경로로 import
        import sys
        from pathlib import Path
        import importlib.util
        
        current_dir = Path(__file__).parent.parent
        bases_path = current_dir / "bases" / "greenh2_bases.py"
        
        if bases_path.exists():
            spec = importlib.util.spec_from_file_location("greenh2_bases", bases_path)
            greenh2_bases = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(greenh2_bases)
            Base = greenh2_bases.Base
        else:
            raise ImportError(f"greenh2_bases.py를 찾을 수 없습니다: {bases_path}")

class H2SystemConfig(Base):
    """수소 생산 시스템 설정 - 설비 카탈로그 스펙 (거의 변하지 않는 상수값)"""
    __tablename__ = "h2_system_configs"
    
    # 기본 필드
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    config_name = Column(String(50), nullable=False, unique=True)  # 예: "jeju_demo_plant"
    region_code = Column(String(10), nullable=False)
    
    # 설비 사양 (카탈로그 스펙)
    system_limit_mw = Column(Float, nullable=False, default=3.3)  # 설비 최대 용량 (MW)
    kg_per_mwh = Column(Float, nullable=False, default=18.5)  # MWh당 수소 생산량 (kg/MWh)
    efficiency_pct = Column(Float, nullable=False, default=95.0)  # 가동 효율 (%)
    
    # 운영 비용
    water_cost_per_kg = Column(Float, nullable=False, default=100.0)  # 물 비용 (원/kg)
    maintenance_cost_per_hour = Column(Float, nullable=True, default=0.0)  # 유지보수 비용 (원/시간)
    startup_cost = Column(Float, nullable=True, default=50000.0)  # 기동 비용 (원)
    
    # 저장소 사양
    storage_limit_kg = Column(Float, nullable=True, default=10000.0)  # 저장 한계 (kg)
    
    # 메타 정보
    is_active = Column(Boolean, default=True)  # 현재 사용 중인 설정인지
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    description = Column(String(200), nullable=True)  # 설정 설명
