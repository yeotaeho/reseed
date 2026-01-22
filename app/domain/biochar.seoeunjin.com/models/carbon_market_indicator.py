from sqlalchemy import Column, Integer, Float, DateTime, String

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

class CarbonMarketIndicator(Base):
    """탄소 시장 지표 모델 (테이블은 이미 NeonDB에 생성됨)"""
    __tablename__ = "carbon_market_indicators"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)  # serial
    timestamp = Column(DateTime, nullable=False)  # timestamp
    region_code = Column(String(10), nullable=False)  # varchar(10)
    carbon_credit_price = Column(Float, nullable=False)  # numeric (탄소배출권 가격 원/tCO2)

