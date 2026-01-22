"""태양광 발전 설비 용량 모델"""
from sqlalchemy import Column, Integer, Float, String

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


class SolarPower(Base):
    """태양광 발전 설비 용량 모델"""
    __tablename__ = "solar_power"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    region = Column(String(100), nullable=False, comment="세부지역")
    energy_source = Column(String(50), nullable=False, comment="발전원")
    province = Column(String(50), nullable=False, comment="광역지역")
    capacity_mw = Column(Float, nullable=False, comment="설비용량(MW)")
    
    def __repr__(self):
        return f"<SolarPower(region={self.region}, capacity={self.capacity_mw}MW)>"

