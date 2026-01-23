from sqlalchemy import Column, Integer, Float, DateTime, String, Boolean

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
    """재생에너지 리포트 모델 (API 응답 JSON 구조에 맞춘 스키마)"""
    __tablename__ = "energy_status"
    
    # 기본 필드
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)  # serial (report_id와 동일)
    timestamp = Column(DateTime, nullable=False)  # timestamp (데이터 생성 시간)
    
    # 지역 정보
    region = Column(String(100), nullable=True)  # 지역명 (예: '경기도 안산시')
    region_code = Column(String(10), nullable=True)  # varchar(10) (지역 코드, 기존 호환성 유지)
    
    # 에너지 타입
    energy_type = Column(String(20), nullable=True)  # "solar" 또는 "wind"
    
    # 설비 및 발전 정보
    installed_capacity_mw = Column(Float, nullable=True)  # 설비 용량 (MW)
    expected_generation_mw = Column(Float, nullable=True)  # 예상 발전량 (MW)
    efficiency = Column(Float, nullable=True)  # 효율 (%)
    
    # 수요 정보
    current_demand_mw = Column(Float, nullable=True)  # 현재 전력 수요 (MW)
    demand_source = Column(String(50), nullable=True)  # "realtime_api", "parameter", "parameter_or_default"
    
    # 잉여 전력 정보
    surplus_mw = Column(Float, nullable=True)  # 잉여 전력량 (MW) - surplus_power_mw와 동일
    surplus_power_mw = Column(Float, nullable=True)  # 잉여 전력량 (MW) - 기존 호환성 유지
    surplus_power_kwh = Column(Float, nullable=True)  # 잉여 에너지량 (kWh)
    surplus_duration_hours = Column(Float, nullable=True)  # 잉여 지속 예상 시간(시간)
    is_curtailment_risk = Column(Boolean, nullable=True)  # 잉여 전력 존재 여부

