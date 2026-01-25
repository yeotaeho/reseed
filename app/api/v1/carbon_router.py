from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
import traceback
import logging
import sys
from pathlib import Path

# Biochar 도메인 경로 추가
project_root = Path(__file__).parent.parent.parent.parent
biochar_domain = str(project_root / "app" / "domain" / "biochar.seoeunjin.com")
# biochar_domain을 sys.path의 맨 앞에 추가 (Python 3.13 호환성)
if biochar_domain in sys.path:
    sys.path.remove(biochar_domain)
sys.path.insert(0, biochar_domain)

# Python 3.13 호환성: 다른 도메인에서 로드된 모듈 제거
# biochar 도메인의 모든 모듈을 다시 로드하기 위해 캐시 제거
modules_to_remove = []
for module_name in list(sys.modules.keys()):
    if module_name in ['repository', 'models', 'bases', 'enums', 'services']:
        modules_to_remove.append(module_name)
    elif any(module_name.startswith(prefix + '.') for prefix in ['repository', 'models', 'bases', 'enums', 'services']):
        modules_to_remove.append(module_name)
for module_name in modules_to_remove:
    del sys.modules[module_name]

from repository.carbon_repository import CarbonRepository
from bases.biochar_bases import get_db

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/carbon", tags=["carbon-market"])

# 요청 스키마
class EnvironmentalIndicatorRequest(BaseModel):
    carbon_credit_price_ton: float  # KAU 가격 (원/tCO2eq)

class EnvironmentalConfigRequest(BaseModel):
    config_name: str
    benchmark_emission_factor: Optional[float] = None  # 그레이 수소(SMR) 배출량 기준 (kg)
    green_h2_subsidy: Optional[float] = None  # 청정수소 인센티브 (원/kg)
    grid_emission_factor: Optional[float] = None  # 그리드 탄소 집약도 (kg-CO2/kWh)
    description: Optional[str] = None
    is_active: bool = True

# 응답 스키마
class EnvironmentalIndicatorResponse(BaseModel):
    success: bool
    indicator_id: int
    message: str

class EnvironmentalConfigResponse(BaseModel):
    success: bool
    config_id: int
    message: str

def get_repository(db: Session = Depends(get_db)):
    return CarbonRepository(db)

@router.post("/environmental/save", response_model=EnvironmentalIndicatorResponse)
async def save_environmental_indicator(
    request: EnvironmentalIndicatorRequest,
    repository: CarbonRepository = Depends(get_repository)
):
    """환경 지표 저장 (시계열 데이터 - 탄소배출권 가격)"""
    try:
        logger.info(f"환경 지표 저장 요청 받음: carbon_credit_price_ton={request.carbon_credit_price_ton}")
        
        indicator = repository.create_indicator(
            carbon_credit_price_ton=request.carbon_credit_price_ton,
        )
        
        logger.info(f"환경 지표 저장 성공: ID={indicator.id}")
        
        return EnvironmentalIndicatorResponse(
            success=True,
            indicator_id=indicator.id,
            message="환경 지표가 성공적으로 저장되었습니다."
        )
    except Exception as e:
        error_trace = traceback.format_exc()
        logger.error(f"환경 지표 저장 실패: {str(e)}\n{error_trace}")
        raise HTTPException(status_code=500, detail=f"저장 실패: {str(e)}")

@router.get("/environmental")
async def get_environmental_indicators(
    limit: int = 100,
    skip: int = 0,
    repository: CarbonRepository = Depends(get_repository)
):
    """환경 지표 조회 (시계열 데이터)"""
    indicators = repository.get_indicators(limit=limit, skip=skip)
    return {"indicators": indicators, "count": len(indicators)}

@router.post("/config/save", response_model=EnvironmentalConfigResponse)
async def save_environmental_config(
    request: EnvironmentalConfigRequest,
    repository: CarbonRepository = Depends(get_repository)
):
    """환경 설정 저장"""
    try:
        logger.info(f"환경 설정 저장 요청 받음: config_name={request.config_name}")
        
        config = repository.create_config(
            config_name=request.config_name,
            benchmark_emission_factor=request.benchmark_emission_factor or 9.1,
            green_h2_subsidy=request.green_h2_subsidy or 2500.0,
            grid_emission_factor=request.grid_emission_factor or 0.45,
            description=request.description,
            is_active=request.is_active,
        )
        
        logger.info(f"환경 설정 저장 성공: ID={config.id}")
        
        return EnvironmentalConfigResponse(
            success=True,
            config_id=config.id,
            message="환경 설정이 성공적으로 저장되었습니다."
        )
    except Exception as e:
        error_trace = traceback.format_exc()
        logger.error(f"환경 설정 저장 실패: {str(e)}\n{error_trace}")
        raise HTTPException(status_code=500, detail=f"저장 실패: {str(e)}")

@router.get("/config")
async def get_environmental_configs(
    repository: CarbonRepository = Depends(get_repository)
):
    """환경 설정 조회"""
    active_config = repository.get_active_config()
    return {"config": active_config}
