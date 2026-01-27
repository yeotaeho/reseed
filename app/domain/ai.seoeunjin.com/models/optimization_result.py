"""
최적화 결과 모델

최적화됨:
- 3중 try-except 제거
- 단순화된 import
"""
from sqlalchemy import Column, Integer, Float, DateTime, String, Text
from datetime import datetime
from pathlib import Path
import sys
import importlib.util

# Base import (단일 경로 방식)
_current_dir = Path(__file__).parent.parent
_bases_path = _current_dir / "bases" / "ai_bases.py"

if _bases_path.exists():
    spec = importlib.util.spec_from_file_location("ai_bases", _bases_path)
    if spec and spec.loader:
        ai_bases = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(ai_bases)
        Base = ai_bases.Base
    else:
        raise ImportError(f"ai_bases 모듈 로드 실패: {_bases_path}")
else:
    raise ImportError(f"ai_bases.py를 찾을 수 없습니다: {_bases_path}")


class OptimizationResult(Base):
    """최적화 결과 - 에이전트 의사결정 결과 (4가지 옵션 분배)"""
    __tablename__ = "optimization_results"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    region_code = Column(String(10), nullable=True)
    
    # 의사결정 결과 (기존 호환성)
    action = Column(String(20), nullable=False)  # "PRODUCE_H2", "SELL_POWER", "PRODUCE_BIOCHAR", "STORE_BATTERY", "IDLE"
    expected_profit = Column(Float, nullable=False)  # 예상 수익 (원)
    
    # 4가지 옵션 분배 비율
    decision_sell = Column(Float, nullable=True, default=0.0)
    decision_hydrogen = Column(Float, nullable=True, default=0.0)
    decision_biochar = Column(Float, nullable=True, default=0.0)
    decision_storage = Column(Float, nullable=True, default=0.0)
    
    # 4가지 옵션 점수
    score_sell = Column(Float, nullable=True)
    score_hydrogen = Column(Float, nullable=True)
    score_biochar = Column(Float, nullable=True)
    score_storage = Column(Float, nullable=True)
    
    # 4가지 옵션 가치
    value_sell = Column(Float, nullable=True)
    value_hydrogen = Column(Float, nullable=True)
    value_biochar = Column(Float, nullable=True)
    value_storage = Column(Float, nullable=True)
    
    # 탄소 영향
    carbon_impact_sell = Column(Float, nullable=True, default=0.0)
    carbon_impact_hydrogen = Column(Float, nullable=True)
    carbon_impact_biochar = Column(Float, nullable=True)
    carbon_impact_storage = Column(Float, nullable=True, default=0.0)
    
    # Reason codes (JSON string으로 저장)
    reason_codes = Column(Text, nullable=True)
    
    # 계산된 값 (수소 관련)
    usable_mw = Column(Float, nullable=True)
    surplus_kwh = Column(Float, nullable=True)
    h2_production_kg = Column(Float, nullable=True)
    carbon_reduction_kg = Column(Float, nullable=True)
    
    # 바이오차 관련
    biochar_output_ton = Column(Float, nullable=True)
    biochar_carbon_removed_kg = Column(Float, nullable=True)
    
    # 배터리 관련
    storage_kwh = Column(Float, nullable=True)
    storage_profit = Column(Float, nullable=True)
    
    # 수익 구성
    h2_sales_revenue = Column(Float, nullable=True)
    carbon_value = Column(Float, nullable=True)
    subsidy_revenue = Column(Float, nullable=True)
    power_sell_revenue = Column(Float, nullable=True)
    total_cost = Column(Float, nullable=True)
    
    # 입력 데이터 (참고용)
    smp_price = Column(Float, nullable=True)
    h2_price = Column(Float, nullable=True)
    surplus_mw = Column(Float, nullable=True)
    carbon_credit_price = Column(Float, nullable=True)
    
    # 시스템 상태 추적 (정확도 향상용)
    previous_action = Column(String(20), nullable=True)
    last_startup_time = Column(DateTime, nullable=True)
    current_runtime_hours = Column(Float, nullable=True)
