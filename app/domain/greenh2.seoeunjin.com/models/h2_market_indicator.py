from sqlalchemy import Column, Integer, Float, DateTime, String, Boolean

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
    """수소 시장 지표 - 시계열 데이터 (매 시간 변하는 시장 가격 및 환경 데이터)"""
    __tablename__ = "h2_market_indicators"
    
    # 기본 필드
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    region_code = Column(String(10), nullable=True)
    
    # 외부에서 가져오는 시장 가격 (API/크롤링)
    smp_price = Column(Float, nullable=True)  # 계통한계가격 (원/kWh)
    h2_price = Column(Float, nullable=True)  # 수소 판매가격 (원/kg)
    
    # 외부에서 가져오는 환경 데이터
    surplus_mw = Column(Float, nullable=True)  # 잉여전력 (MW) - CSV 또는 실시간 API

