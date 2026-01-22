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
from enums.region_code import RegionCode
from services.carbon_scheduler_service import CarbonDataScheduler

logger = logging.getLogger(__name__)

# 전역 스케줄러 인스턴스 (main.py에서 초기화)
_scheduler: Optional[CarbonDataScheduler] = None

def set_scheduler(scheduler_instance: CarbonDataScheduler):
    """스케줄러 인스턴스 설정"""
    global _scheduler
    _scheduler = scheduler_instance

def get_scheduler() -> Optional[CarbonDataScheduler]:
    """스케줄러 인스턴스 가져오기"""
    return _scheduler


router = APIRouter(prefix="/api/v1/carbon", tags=["carbon-market"])

# 요청 스키마
class CarbonMarketRequest(BaseModel):
    region_name: Optional[str] = None
    region_code: Optional[str] = None
    carbon_credit_price: float  # 원/tCO2

# 응답 스키마
class CarbonMarketResponse(BaseModel):
    success: bool
    indicator_id: int
    message: str

def get_repository(db: Session = Depends(get_db)):
    return CarbonRepository(db)

@router.post("/market/save", response_model=CarbonMarketResponse)
async def save_carbon_market_indicator(
    request: CarbonMarketRequest,
    repository: CarbonRepository = Depends(get_repository)
):
    """탄소 시장 지표 저장"""
    try:
        logger.info(f"지표 저장 요청 받음: {request.dict()}")
        
        # 권역코드 결정
        if request.region_name:
            region_code = RegionCode.from_region_name(request.region_name)
        elif request.region_code:
            region_code = request.region_code
        else:
            region_code = RegionCode.SEOUL.value  # 기본값
        
        logger.info(f"저장할 데이터: region_code={region_code}, carbon_credit_price={request.carbon_credit_price}")
        
        indicator = repository.create_indicator(
            region_code=region_code,
            carbon_credit_price=request.carbon_credit_price,
        )
        
        logger.info(f"지표 저장 성공: ID={indicator.id}")
        
        return CarbonMarketResponse(
            success=True,
            indicator_id=indicator.id,
            message="탄소 시장 지표가 성공적으로 저장되었습니다."
        )
    except Exception as e:
        error_trace = traceback.format_exc()
        logger.error(f"지표 저장 실패: {str(e)}\n{error_trace}")
        raise HTTPException(status_code=500, detail=f"저장 실패: {str(e)}")

@router.post("/market/update")
async def update_carbon_market_data(
    request: CarbonMarketRequest
):
    """프론트엔드로부터 데이터 수신 및 스케줄러에 업데이트 (백엔드 스케줄러가 10분마다 저장)"""
    try:
        scheduler = get_scheduler()
        if not scheduler:
            logger.error("❌ 스케줄러가 초기화되지 않았습니다.")
            raise HTTPException(status_code=500, detail="스케줄러가 초기화되지 않았습니다.")
        
        region_name = request.region_name or "서울"
        
        # 스케줄러의 최신 데이터 업데이트 (즉시 저장하지 않음)
        scheduler.update_latest_data(
            region_name=region_name,
            carbon_credit_price=request.carbon_credit_price,
        )
        
        logger.info(f"📥 탄소 데이터 업데이트 완료 (스케줄러에 저장됨): region={region_name}, carbon_credit={request.carbon_credit_price}원/tCO2")
        
        return {
            "success": True,
            "message": "탄소 시장 데이터가 스케줄러에 업데이트되었습니다. 백엔드가 10분마다 자동으로 저장합니다."
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"탄소 데이터 업데이트 실패: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"데이터 업데이트 실패: {str(e)}")

@router.get("/market")
async def get_carbon_market_indicators(
    limit: int = 100,
    skip: int = 0,
    region_code: Optional[str] = None,
    repository: CarbonRepository = Depends(get_repository)
):
    """탄소 시장 지표 조회"""
    indicators = repository.get_indicators(limit=limit, skip=skip, region_code=region_code)
    return {"indicators": indicators, "count": len(indicators)}

