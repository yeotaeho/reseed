from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
import traceback
import logging
import sys
from pathlib import Path

# Green H2 도메인 경로 추가
project_root = Path(__file__).parent.parent.parent.parent
greenh2_domain = str(project_root / "app" / "domain" / "greenh2.seoeunjin.com")
# greenh2_domain을 sys.path의 맨 앞에 추가 (Python 3.13 호환성)
if greenh2_domain in sys.path:
    sys.path.remove(greenh2_domain)
sys.path.insert(0, greenh2_domain)

# Python 3.13 호환성: 다른 도메인에서 로드된 모듈 제거
# greenh2 도메인의 모든 모듈을 다시 로드하기 위해 캐시 제거
modules_to_remove = []
for module_name in list(sys.modules.keys()):
    if module_name in ['repository', 'models', 'bases', 'enums', 'services']:
        modules_to_remove.append(module_name)
    elif any(module_name.startswith(prefix + '.') for prefix in ['repository', 'models', 'bases', 'enums', 'services']):
        modules_to_remove.append(module_name)
for module_name in modules_to_remove:
    del sys.modules[module_name]

from repository.h2_repository import H2Repository
from bases.greenh2_bases import get_db
from enums.region_code import RegionCode

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/h2", tags=["hydrogen-market"])

# 요청 스키마
class H2MarketRequest(BaseModel):
    region_name: Optional[str] = None
    region_code: Optional[str] = None
    smp_price: Optional[float] = None  # 원/kWh
    h2_price: Optional[float] = None  # 원/kg
    # 새로운 필드들
    system_limit_mw: Optional[float] = None  # 시스템 한계 용량 (MW)
    kg_per_mwh: Optional[float] = None  # MWh당 수소 생산량 (kg/MWh)
    efficiency_pct: Optional[float] = None  # 효율 (%)
    is_available: Optional[bool] = None  # 사용 가능 여부
    storage_limit: Optional[float] = None  # 저장 한계 (kg)
    current_storage_kg: Optional[float] = None  # 현재 저장량 (kg)
    h2_sale_price: Optional[float] = None  # 수소 판매가 (원/kg)
    grid_buy_price: Optional[float] = None  # 전력 구매가 (원/kWh)

# 응답 스키마
class H2MarketResponse(BaseModel):
    success: bool
    indicator_id: int
    message: str

def get_repository(db: Session = Depends(get_db)):
    return H2Repository(db)

@router.post("/market/save", response_model=H2MarketResponse)
async def save_h2_market_indicator(
    request: H2MarketRequest,
    repository: H2Repository = Depends(get_repository)
):
    """수소 시장 지표 저장"""
    try:
        logger.info(f"지표 저장 요청 받음: {request.dict()}")
        
        # 권역코드 결정
        if request.region_name:
            region_code = RegionCode.from_region_name(request.region_name)
        elif request.region_code:
            region_code = request.region_code
        else:
            region_code = RegionCode.SEOUL.value  # 기본값
        
        logger.info(f"저장할 데이터: region_code={region_code}, smp_price={request.smp_price}, h2_price={request.h2_price}")
        
        indicator = repository.create_indicator(
            region_code=region_code,
            smp_price=request.smp_price,
            h2_price=request.h2_price,
            system_limit_mw=request.system_limit_mw,
            kg_per_mwh=request.kg_per_mwh,
            efficiency_pct=request.efficiency_pct,
            is_available=request.is_available,
            storage_limit=request.storage_limit,
            current_storage_kg=request.current_storage_kg,
            h2_sale_price=request.h2_sale_price,
            grid_buy_price=request.grid_buy_price,
        )
        
        logger.info(f"지표 저장 성공: ID={indicator.id}")
        
        return H2MarketResponse(
            success=True,
            indicator_id=indicator.id,
            message="수소 시장 지표가 성공적으로 저장되었습니다."
        )
    except Exception as e:
        error_trace = traceback.format_exc()
        logger.error(f"지표 저장 실패: {str(e)}\n{error_trace}")
        raise HTTPException(status_code=500, detail=f"저장 실패: {str(e)}")

@router.get("/market")
async def get_h2_market_indicators(
    limit: int = 100,
    skip: int = 0,
    region_code: Optional[str] = None,
    repository: H2Repository = Depends(get_repository)
):
    """수소 시장 지표 조회"""
    indicators = repository.get_indicators(limit=limit, skip=skip, region_code=region_code)
    return {"indicators": indicators, "count": len(indicators)}

