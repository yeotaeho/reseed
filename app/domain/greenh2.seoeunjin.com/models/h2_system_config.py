from sqlalchemy import Column, Integer, Float, DateTime, String, Boolean
from datetime import datetime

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

class H2SystemConfig(Base):
    """
    수소 생산 시스템 설정 - 설비 카탈로그 스펙 (거의 변하지 않는 상수값)
    
    주요 출처:
    - 노고산 외 (2023). "제주도 MW급 저온 수전해 수소 생산 시스템의 그린수소 생산 능력 및 경제성 분석"
      Journal of Hydrogen and New Energy, Vol. 34, No. 3, pp. 235-245
      DOI: https://doi.org/10.7316/JHNE.2023.34.3.235
      URL: https://journal.hydrogen.or.kr/xml/36989/36989.pdf
    """
    __tablename__ = "h2_system_configs"
    __table_args__ = {'extend_existing': True}
    
    # 기본 필드
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    config_name = Column(String(50), nullable=False, unique=True)  # 예: "jeju_demo_plant"
    region_code = Column(String(10), nullable=False)
    
    # 설비 사양 (카탈로그 스펙)
    system_limit_mw = Column(Float, nullable=False, default=3.3)  
    # 설비 최대 용량 (MW)
    # 출처: 제주도 MW급 저온 수전해 논문 (2023) - 5MW 시스템 분석 기반, 제주 실증 플랜트 기준 3.3MW
    
    kg_per_mwh = Column(Float, nullable=False, default=18.5)  
    # MWh당 수소 생산량 (kg/MWh)
    # 출처: 제주도 MW급 저온 수전해 논문 (2023) - 저온 수전해 시스템의 이론적 생산량 기준
    # 참고: PEM 수전해 시스템의 일반적인 범위는 18-20 kg/MWh
    
    efficiency_pct = Column(Float, nullable=False, default=95.0)  
    # 가동 효율 (%)
    # 출처: 제주도 MW급 저온 수전해 논문 (2023) - 시스템 가동률 및 효율 분석 기반
    # 참고: 상용 PEM 수전해 시스템의 일반적인 효율 범위는 90-95%
    
    power_conversion_efficiency = Column(Float, nullable=True, default=0.95)  
    # 전력 변환 효율 (AC→DC, 0.0-1.0)
    # 출처: 일반적인 인버터/변환기 효율 기준 (IEC 표준 참고)
    # 참고: AC→DC 변환 시 일반적으로 5-10% 손실 발생
    
    # 운영 비용
    water_cost_per_kg = Column(Float, nullable=False, default=100.0)  
    # 물 비용 (원/kg)
    # 출처: 제주도 MW급 저온 수전해 논문 (2023) - LCOH 분석 및 제주도 상수도 요금 기준
    # 참고: 제주도 상수도 요금 (2022년 기준) 및 수전해 물 소비량 고려
    
    maintenance_cost_per_hour = Column(Float, nullable=True, default=0.0)  
    # 유지보수 비용 (원/시간)
    # 출처: 제주도 MW급 저온 수전해 논문 (2023) - OPEX 분석 기반
    # 참고: 소규모 실증 플랜트의 경우 시간당 유지보수 비용이 낮거나 0에 근접
    
    startup_cost = Column(Float, nullable=True, default=50000.0)  
    # 기동 비용 (원)
    # 출처: 제주도 MW급 저온 수전해 논문 (2023) - 시스템 기동 시 발생하는 초기 비용
    # 참고: 수전해 시스템 기동 시 전력 소비 및 시스템 준비 비용 포함
    
    # 저장소 사양
    storage_limit_kg = Column(Float, nullable=True, default=10000.0)  
    # 저장 한계 (kg)
    # 출처: 제주 실증 플랜트 설계 기준 (일반적인 소규모 수소 저장소 용량)
    # 참고: 10톤 저장소는 MW급 수전해 시스템의 일일 생산량을 저장하기에 적합한 규모
    
    # 메타 정보
    is_active = Column(Boolean, default=True)  # 현재 사용 중인 설정인지
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    description = Column(String(200), nullable=True)  # 설정 설명
