from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
import traceback
import logging
import sys
from pathlib import Path

# AI 도메인 경로 추가
project_root = Path(__file__).parent.parent.parent.parent
ai_domain = str(project_root / "app" / "domain" / "ai.seoeunjin.com")
if ai_domain in sys.path:
    sys.path.remove(ai_domain)
sys.path.insert(0, ai_domain)

# Python 3.13 호환성: 다른 도메인에서 로드된 모듈 제거
modules_to_remove = []
for module_name in list(sys.modules.keys()):
    if module_name in ['repository', 'models', 'bases', 'enums', 'services', 'orchestrator']:
        modules_to_remove.append(module_name)
    elif any(module_name.startswith(prefix + '.') for prefix in ['repository', 'models', 'bases', 'enums', 'services', 'orchestrator']):
        modules_to_remove.append(module_name)
for module_name in modules_to_remove:
    del sys.modules[module_name]

from repository.optimization_repository import OptimizationRepository
from bases.ai_bases import get_db
# optimization_service는 레거시 호환용 (오케스트레이터 사용 권장)
from services.optimization_service import OptimizationService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/optimization", tags=["optimization"])

# 요청 스키마
class OptimizationRequest(BaseModel):
    region_code: str  # 예: "KR-JJ"

# 응답 스키마
class OptimizationResponse(BaseModel):
    success: bool
    region_code: str
    result: Optional[dict] = None
    result_id: Optional[int] = None
    timestamp: Optional[str] = None
    error: Optional[str] = None

class OptimizationResultResponse(BaseModel):
    id: int
    timestamp: str
    region_code: Optional[str]
    action: str
    expected_profit: float
    h2_production_kg: Optional[float]
    carbon_reduction_kg: Optional[float]
    usable_mw: Optional[float]
    h2_sales_revenue: Optional[float]
    carbon_value: Optional[float]
    subsidy_revenue: Optional[float]
    power_sell_revenue: Optional[float]
    total_cost: Optional[float]
    smp_price: Optional[float]
    h2_price: Optional[float]
    surplus_mw: Optional[float]
    carbon_credit_price: Optional[float]

def get_repository(db: Session = Depends(get_db)):
    return OptimizationRepository(db)

def get_service(db: Session = Depends(get_db)):
    return OptimizationService(db)

@router.post("/run", response_model=OptimizationResponse)
async def run_optimization(
    request: OptimizationRequest,
    db: Session = Depends(get_db)
):
    """
    최적화 실행 및 결과 저장
    
    오케스트레이터를 통해 처리:
    1. 오케스트레이터가 정책/규칙 기반 판단
    2. 적절한 실행 경로로 라우팅 (Agent 또는 Services)
    3. 결과 반환
    
    Args:
        request: 지역 코드 포함
    
    Returns:
        최적화 결과 (JSON)
    """
    try:
        logger.info(f"최적화 실행 요청: region_code={request.region_code}")
        
        # 오케스트레이터를 통한 처리 (동적 import)
        try:
            # AI 도메인 경로를 sys.path 맨 앞에 확실히 배치
            ai_domain_str = str(ai_domain)
            if ai_domain_str in sys.path:
                sys.path.remove(ai_domain_str)
            sys.path.insert(0, ai_domain_str)
            
            # orchestrator 패키지 및 모든 하위 모듈 캐시 제거
            modules_to_remove = []
            for module_name in list(sys.modules.keys()):
                if module_name == 'orchestrator' or module_name.startswith('orchestrator.'):
                    modules_to_remove.append(module_name)
            for module_name in modules_to_remove:
                try:
                    del sys.modules[module_name]
                except KeyError:
                    pass
            
            from orchestrator import AIOrchestrator
            orchestrator = AIOrchestrator(db)
            result = await orchestrator.process_optimization({"region_code": request.region_code})
            logger.info(f"오케스트레이터 처리 완료: {result.get('mode', 'unknown')}")
        except (ImportError, AttributeError) as e:
            logger.warning(f"오케스트레이터 import 실패, 기존 서비스로 진행: {e}")
            import traceback
            logger.debug(traceback.format_exc())
            # 폴백: 기존 서비스 사용
            service = OptimizationService(db)
            result = service.run_optimization(request.region_code)
        
        if result is None:
            raise HTTPException(
                status_code=404, 
                detail=f"최적화 실행 실패: 필요한 데이터를 찾을 수 없습니다 (region_code={request.region_code})"
            )
        
        if not result.get("success", False):
            raise HTTPException(
                status_code=500,
                detail=f"최적화 실행 중 오류 발생: {result.get('error', 'Unknown error')}"
            )
        
        return OptimizationResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        error_trace = traceback.format_exc()
        logger.error(f"최적화 실행 실패: {str(e)}\n{error_trace}")
        raise HTTPException(status_code=500, detail=f"최적화 실행 실패: {str(e)}")

@router.get("/latest", response_model=OptimizationResultResponse)
async def get_latest_optimization(
    region_code: Optional[str] = None,
    repository: OptimizationRepository = Depends(get_repository)
):
    """
    최신 최적화 결과 조회
    
    Args:
        region_code: 지역 코드 (선택사항)
    
    Returns:
        최신 최적화 결과 (JSON)
    """
    try:
        result = repository.get_latest_result(region_code)
        
        if not result:
            raise HTTPException(
                status_code=404,
                detail=f"최적화 결과를 찾을 수 없습니다 (region_code={region_code or 'all'})"
            )
        
        return OptimizationResultResponse(
            id=result.id,
            timestamp=result.timestamp.isoformat() if result.timestamp else "",
            region_code=result.region_code,
            action=result.action,
            expected_profit=result.expected_profit,
            h2_production_kg=result.h2_production_kg,
            carbon_reduction_kg=result.carbon_reduction_kg,
            usable_mw=result.usable_mw,
            h2_sales_revenue=result.h2_sales_revenue,
            carbon_value=result.carbon_value,
            subsidy_revenue=result.subsidy_revenue,
            power_sell_revenue=result.power_sell_revenue,
            total_cost=result.total_cost,
            smp_price=result.smp_price,
            h2_price=result.h2_price,
            surplus_mw=result.surplus_mw,
            carbon_credit_price=result.carbon_credit_price,
        )
        
    except HTTPException:
        raise
    except Exception as e:
        error_trace = traceback.format_exc()
        logger.error(f"최적화 결과 조회 실패: {str(e)}\n{error_trace}")
        raise HTTPException(status_code=500, detail=f"결과 조회 실패: {str(e)}")

@router.get("/results", response_model=List[OptimizationResultResponse])
async def get_optimization_results(
    region_code: Optional[str] = None,
    limit: int = 100,
    skip: int = 0,
    repository: OptimizationRepository = Depends(get_repository)
):
    """
    최적화 결과 목록 조회
    
    Args:
        region_code: 지역 코드 (선택사항)
        limit: 조회 개수
        skip: 건너뛸 개수
    
    Returns:
        최적화 결과 목록 (JSON)
    """
    try:
        results = repository.get_results(limit=limit, region_code=region_code, skip=skip)
        
        return [
            OptimizationResultResponse(
                id=result.id,
                timestamp=result.timestamp.isoformat() if result.timestamp else "",
                region_code=result.region_code,
                action=result.action,
                expected_profit=result.expected_profit,
                h2_production_kg=result.h2_production_kg,
                carbon_reduction_kg=result.carbon_reduction_kg,
                usable_mw=result.usable_mw,
                h2_sales_revenue=result.h2_sales_revenue,
                carbon_value=result.carbon_value,
                subsidy_revenue=result.subsidy_revenue,
                power_sell_revenue=result.power_sell_revenue,
                total_cost=result.total_cost,
                smp_price=result.smp_price,
                h2_price=result.h2_price,
                surplus_mw=result.surplus_mw,
                carbon_credit_price=result.carbon_credit_price,
            )
            for result in results
        ]
        
    except Exception as e:
        error_trace = traceback.format_exc()
        logger.error(f"최적화 결과 목록 조회 실패: {str(e)}\n{error_trace}")
        raise HTTPException(status_code=500, detail=f"결과 목록 조회 실패: {str(e)}")
