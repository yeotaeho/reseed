from sqlalchemy import Column, Integer, Float, DateTime, String

# Base import (여러 방법 시도)
try:
    from bases.ai_bases import Base
except ImportError:
    try:
        from ..bases.ai_bases import Base
    except ImportError:
        # 직접 경로로 import
        import sys
        from pathlib import Path
        import importlib.util
        
        current_dir = Path(__file__).parent.parent
        bases_path = current_dir / "bases" / "ai_bases.py"
        
        if bases_path.exists():
            spec = importlib.util.spec_from_file_location("ai_bases", bases_path)
            ai_bases = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(ai_bases)
            Base = ai_bases.Base
        else:
            raise ImportError(f"ai_bases.py를 찾을 수 없습니다: {bases_path}")

class OptimizationResult(Base):
    """최적화 결과 - 에이전트 의사결정 결과"""
    __tablename__ = "optimization_results"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    region_code = Column(String(10), nullable=True)
    
    # 의사결정 결과
    action = Column(String(20), nullable=False)  # "PRODUCE_H2", "SELL_POWER", "IDLE"
    expected_profit = Column(Float, nullable=False)  # 예상 수익 (원)
    
    # 계산된 값
    usable_mw = Column(Float, nullable=True)  # 사용 가능한 전력 (MW)
    h2_production_kg = Column(Float, nullable=True)  # 수소 생산량 (kg)
    carbon_reduction_kg = Column(Float, nullable=True)  # 탄소 감축량 (kg)
    
    # 수익 구성
    h2_sales_revenue = Column(Float, nullable=True)  # 수소 판매 매출
    carbon_value = Column(Float, nullable=True)  # 탄소 가치
    subsidy_revenue = Column(Float, nullable=True)  # 보조금
    power_sell_revenue = Column(Float, nullable=True)  # 전력 판매 수익
    total_cost = Column(Float, nullable=True)  # 총 비용
    
    # 입력 데이터 (참고용)
    smp_price = Column(Float, nullable=True)  # 계통한계가격 (원/kWh)
    h2_price = Column(Float, nullable=True)  # 수소 판매가격 (원/kg)
    surplus_mw = Column(Float, nullable=True)  # 잉여전력 (MW)
    carbon_credit_price = Column(Float, nullable=True)  # 탄소배출권 가격 (원/tCO2eq)
