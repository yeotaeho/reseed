from sqlalchemy import Column, Integer, Float, DateTime, String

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

class RenewableEnergyReport(Base):
    """재생에너지 리포트 모델 (테이블은 이미 NeonDB에 생성됨)"""
    __tablename__ = "energy_status"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)  # serial
    timestamp = Column(DateTime, nullable=False)  # timestamp (데이터 생성 시간)
    region_code = Column(String(10), nullable=False)  # varchar(10) (지역)
    surplus_power_mw = Column(Float, nullable=False)  # numeric (잉여 전력량(MW))
    surplus_power_kwh = Column(Float, nullable=False)  # numeric (잉여 에너지량(kWh))
    surplus_duration_hours = Column(Float, nullable=False)  # numeric (잉여 지속 예상 시간(시간))

