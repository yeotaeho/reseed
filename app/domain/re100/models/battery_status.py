from sqlalchemy import Column, Integer, Float, DateTime, String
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

class BatteryStatus(Base):
    """배터리 현재 상태 (시간별 변화)"""
    __tablename__ = "battery_status"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    region_code = Column(String(10), nullable=True, index=True)
    
    # 현재 상태
    soc_pct = Column(Float, nullable=False)  # % (충전 상태)
    available_capacity_kwh = Column(Float, nullable=True)  # kWh (사용 가능한 용량)
    
    # 예측 SMP
    expected_future_smp = Column(Float, nullable=True)  # 원/kWh (예상 미래 SMP)
    forecast_hours = Column(Integer, nullable=True, default=6)  # h (예측 시간)
    
    # 타임스탬프
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)

