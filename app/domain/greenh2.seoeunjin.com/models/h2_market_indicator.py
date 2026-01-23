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
    """수소 시장 지표 모델 (확장된 스키마)"""
    __tablename__ = "h2_market_indicators"
    
    # 기본 필드
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)  # serial
    timestamp = Column(DateTime, nullable=False)  # timestamp
    region_code = Column(String(10), nullable=True)  # varchar(10)
    
    # 기존 가격 정보
    smp_price = Column(Float, nullable=True)  # numeric (계통한계가격 원/kWh)
    h2_price = Column(Float, nullable=True)  # numeric (수소 판매가 원/kg)
    
    # 새로운 필드들
    system_limit_mw = Column(Float, nullable=True)  # 시스템 한계 용량 (MW)
    kg_per_mwh = Column(Float, nullable=True)  # MWh당 수소 생산량 (kg/MWh)
    efficiency_pct = Column(Float, nullable=True)  # 효율 (%)
    is_available = Column(Boolean, nullable=True)  # 사용 가능 여부
    storage_limit = Column(Float, nullable=True)  # 저장 한계 (kg)
    current_storage_kg = Column(Float, nullable=True)  # 현재 저장량 (kg)
    h2_sale_price = Column(Float, nullable=True)  # 수소 판매가 (원/kg)
    grid_buy_price = Column(Float, nullable=True)  # 전력 구매가 (원/kWh)

