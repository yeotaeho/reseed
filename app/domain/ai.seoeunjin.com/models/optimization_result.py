from sqlalchemy import Column, Integer, Float, DateTime, String, Text
from datetime import datetime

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
    """최적화 결과 - 에이전트 의사결정 결과 (4가지 옵션 분배)"""
    __tablename__ = "optimization_results"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    region_code = Column(String(10), nullable=True)
    
    # 의사결정 결과 (기존 호환성)
    action = Column(String(20), nullable=False)  # "PRODUCE_H2", "SELL_POWER", "PRODUCE_BIOCHAR", "STORE_BATTERY", "IDLE"
    expected_profit = Column(Float, nullable=False)  # 예상 수익 (원)
    
    # 4가지 옵션 분배 비율 (새로 추가)
    decision_sell = Column(Float, nullable=True, default=0.0)  # 전력 판매 비율 (0.0 ~ 1.0)
    decision_hydrogen = Column(Float, nullable=True, default=0.0)  # 그린수소 비율
    decision_biochar = Column(Float, nullable=True, default=0.0)  # 바이오차 비율
    decision_storage = Column(Float, nullable=True, default=0.0)  # 배터리 저장 비율
    
    # 4가지 옵션 점수 (새로 추가)
    score_sell = Column(Float, nullable=True)
    score_hydrogen = Column(Float, nullable=True)
    score_biochar = Column(Float, nullable=True)
    score_storage = Column(Float, nullable=True)
    
    # 4가지 옵션 가치 (새로 추가)
    value_sell = Column(Float, nullable=True)
    value_hydrogen = Column(Float, nullable=True)
    value_biochar = Column(Float, nullable=True)
    value_storage = Column(Float, nullable=True)
    
    # 탄소 영향 (새로 추가)
    carbon_impact_sell = Column(Float, nullable=True, default=0.0)
    carbon_impact_hydrogen = Column(Float, nullable=True)
    carbon_impact_biochar = Column(Float, nullable=True)
    carbon_impact_storage = Column(Float, nullable=True, default=0.0)
    
    # Reason codes (JSON string으로 저장)
    reason_codes = Column(Text, nullable=True)  # JSON 배열 문자열
    
    # 계산된 값 (기존 호환성 - 수소 관련)
    usable_mw = Column(Float, nullable=True)  # 사용 가능한 전력 (MW)
    surplus_kwh = Column(Float, nullable=True)  # 잉여 전력 (kWh)
    h2_production_kg = Column(Float, nullable=True)  # 수소 생산량 (kg)
    carbon_reduction_kg = Column(Float, nullable=True)  # 탄소 감축량 (kg) - 수소 기준
    
    # 바이오차 관련 (새로 추가)
    biochar_output_ton = Column(Float, nullable=True)  # 바이오차 생산량 (ton)
    biochar_carbon_removed_kg = Column(Float, nullable=True)  # 바이오차 탄소 제거량 (kg)
    
    # 배터리 관련 (새로 추가)
    storage_kwh = Column(Float, nullable=True)  # 저장 전력량 (kWh)
    storage_profit = Column(Float, nullable=True)  # 저장 수익 (원)
    
    # 수익 구성 (기존 호환성 - 수소 기준)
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
    
    # 시스템 상태 추적 (정확도 향상용)
    previous_action = Column(String(20), nullable=True)  # 이전 행동 ("PRODUCE_H2", "SELL_POWER", "IDLE" 등)
    last_startup_time = Column(DateTime, nullable=True)  # 마지막 기동 시간
    current_runtime_hours = Column(Float, nullable=True)  # 현재 가동 시간 (시간)
