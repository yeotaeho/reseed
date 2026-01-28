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

class EnvironmentalConfig(Base):
    """환경 지표 설정 (거의 변하지 않는 상수값)"""
    __tablename__ = "environmental_configs"
    __table_args__ = {'extend_existing': True}
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    config_name = Column(String(50), nullable=False, unique=True)  # 예: "default_korea"
    
    # 탄소 감축 지표 (벤치마크 데이터)
    benchmark_emission_factor = Column(Float, nullable=False, default=9.1)  # kg
    
    # 청정수소 인센티브
    green_h2_subsidy = Column(Float, nullable=True, default=2500.0)  # 원/kg
    
    # 그리드 탄소 집약도
    grid_emission_factor = Column(Float, nullable=True, default=0.45)  # kg-CO2/kWh
    
    # 메타 정보
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    description = Column(String(200), nullable=True)
