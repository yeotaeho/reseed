from sqlalchemy import Column, Integer, Float, DateTime, String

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

class H2MarketIndicator(Base):
    """수소 시장 지표 모델 (테이블은 이미 NeonDB에 생성됨)"""
    __tablename__ = "h2_market_indicators"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)  # serial
    timestamp = Column(DateTime, nullable=False)  # timestamp
    region_code = Column(String(10), nullable=False)  # varchar(10)
    smp_price = Column(Float, nullable=False)  # numeric (계통한계가격 원/kWh)
    h2_price = Column(Float, nullable=False)  # numeric (수소 판매가 원/kg)

