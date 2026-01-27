"""잉여 전력 계산 API 라우터"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from pydantic import BaseModel, Field
import sys
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

# re100 도메인 경로 추가
# app/api/v1/re100/surplus_router.py에서 프로젝트 루트까지 5단계 올라가야 함
project_root = Path(__file__).parent.parent.parent.parent.parent
re100_domain = str(project_root / "app" / "domain" / "re100")
# re100_domain을 sys.path의 맨 앞에 추가 (Python 3.13 호환성)
if re100_domain in sys.path:
    sys.path.remove(re100_domain)
sys.path.insert(0, re100_domain)

# Python 3.13 호환성: 다른 도메인에서 로드된 모듈 제거
# re100 도메인의 모든 모듈을 다시 로드하기 위해 캐시 제거
modules_to_remove = []
for module_name in list(sys.modules.keys()):
    if module_name in ['repository', 'models', 'bases', 'enums', 'services']:
        modules_to_remove.append(module_name)
    elif any(module_name.startswith(prefix + '.') for prefix in ['repository', 'models', 'bases', 'enums', 'services']):
        modules_to_remove.append(module_name)
for module_name in modules_to_remove:
    del sys.modules[module_name]

from bases.re100_bases import get_db
from services.surplus_service import SurplusService
from repository.power_capacity_repository import PowerCapacityRepository
# RE100Orchestrator는 동적 import로 처리 (함수 내부에서)

router = APIRouter(prefix="/api/v1/surplus", tags=["surplus"])

# 응답 모델
class SurplusResponse(BaseModel):
    """잉여 전력 계산 응답"""
    region: str
    energy_type: str
    installed_capacity_mw: float
    expected_generation_mw: float
    current_demand_mw: float
    demand_source: Optional[str] = None  # "realtime_api", "parameter", "parameter_or_default"
    surplus_mw: float
    surplus_duration_hours: float
    is_curtailment_risk: bool
    efficiency: Optional[float] = None
    saved_to_db: bool
    report_id: Optional[int] = None
    timestamp: str

class CombinedSurplusResponse(BaseModel):
    """합산 잉여 전력 계산 응답"""
    region: str
    energy_type: str
    installed_capacity_mw: float
    expected_generation_mw: float
    current_demand_mw: float
    demand_source: Optional[str] = None
    surplus_mw: float
    surplus_duration_hours: float
    is_curtailment_risk: bool
    saved_to_db: bool
    report_id: Optional[int] = None
    timestamp: str

class ErrorResponse(BaseModel):
    """에러 응답"""
    error: str
    region: str

@router.get(
    "/wind/{region_name}",
    response_model=SurplusResponse,
    summary="풍력 발전 잉여 전력 계산",
    description="""
    풍력 발전소의 예상 발전량과 잉여 전력을 계산합니다.
    
    - **region_name**: 세부지역명 (예: '강원도 태백시')
    - **wind_speed**: 현재 풍속 (m/s)
    - **current_demand**: 현재 지역 전력 수요 (MW, 선택사항). 제공하지 않으면 한국전력거래소 API에서 실시간 조회
    - **use_realtime_demand**: 실시간 전력 수요 사용 여부 (기본값: true)
    - **save_to_db**: energy_status 테이블에 저장 여부 (기본값: true)
    
    계산된 잉여 전력이 0보다 크면 energy_status 테이블에 자동 저장됩니다.
    """
)
async def calculate_wind_surplus(
    region_name: str,
    wind_speed: float = Query(..., description="풍속 (m/s)", ge=0, le=50),
    current_demand: Optional[float] = Query(None, description="현재 전력 수요 (MW, 선택사항)", ge=0),
    use_realtime_demand: bool = Query(True, description="실시간 전력 수요 사용 여부"),
    save_to_db: bool = Query(True, description="DB 저장 여부"),
    db: Session = Depends(get_db)
):
    """
    풍력 발전 잉여 전력 계산
    
    오케스트레이터를 통해 처리:
    1. 오케스트레이터가 계산 타입 결정
    2. 적절한 서비스로 라우팅
    3. 결과 반환
    """
    # 오케스트레이터를 통한 처리
    try:
        # RE100 도메인 경로를 sys.path 맨 앞에 확실히 배치
        re100_domain_str = str(re100_domain)
        if re100_domain_str in sys.path:
            sys.path.remove(re100_domain_str)
        sys.path.insert(0, re100_domain_str)
        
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
        
        from orchestrator import RE100Orchestrator
        orchestrator = RE100Orchestrator(db)
        
        request_data = {
            "region_name": region_name,
            "wind_speed": wind_speed,
            "current_demand": current_demand,
            "save_to_db": save_to_db,
            "use_realtime_demand": use_realtime_demand
        }
        
        result = await orchestrator.process_surplus_calculation(
            request_data,
            calculation_type="wind"
        )
    except (ImportError, AttributeError) as e:
        logger.warning(f"오케스트레이터 import 실패, 기존 서비스로 진행: {e}")
        # 폴백: 기존 서비스 사용
        from services.surplus_service import SurplusService
        service = SurplusService(db)
        result = service.calculate_wind_surplus(
            region_name,
            wind_speed,
            current_demand=current_demand,
            save_to_db=save_to_db,
            use_realtime_demand=use_realtime_demand
        )
    
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    
    return result

@router.get(
    "/solar/{region_name}",
    response_model=SurplusResponse,
    summary="태양광 발전 잉여 전력 계산",
    description="""
    태양광 발전소의 예상 발전량과 잉여 전력을 계산합니다.
    
    - **region_name**: 세부지역명 (예: '경기도 안산시')
    - **irradiance**: 일사량 (W/m²)
    - **current_demand**: 현재 지역 전력 수요 (MW, 선택사항). 제공하지 않으면 한국전력거래소 API에서 실시간 조회
    - **cloud_cover**: 구름량 (0.0 = 맑음, 1.0 = 완전 흐림)
    - **use_realtime_demand**: 실시간 전력 수요 사용 여부 (기본값: true)
    - **save_to_db**: energy_status 테이블에 저장 여부 (기본값: true)
    
    계산된 잉여 전력이 0보다 크면 energy_status 테이블에 자동 저장됩니다.
    """
)
async def calculate_solar_surplus(
    region_name: str,
    irradiance: float = Query(..., description="일사량 (W/m²)", ge=0, le=1500),
    current_demand: Optional[float] = Query(None, description="현재 전력 수요 (MW, 선택사항)", ge=0),
    cloud_cover: float = Query(0.0, description="구름량 (0.0~1.0)", ge=0, le=1),
    use_realtime_demand: bool = Query(True, description="실시간 전력 수요 사용 여부"),
    save_to_db: bool = Query(True, description="DB 저장 여부"),
    db: Session = Depends(get_db)
):
    """
    태양광 발전 잉여 전력 계산
    
    오케스트레이터를 통해 처리
    """
    # 오케스트레이터를 통한 처리
    try:
        # RE100 도메인 경로를 sys.path 맨 앞에 확실히 배치
        re100_domain_str = str(re100_domain)
        if re100_domain_str in sys.path:
            sys.path.remove(re100_domain_str)
        sys.path.insert(0, re100_domain_str)
        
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
        
        from orchestrator import RE100Orchestrator
        orchestrator = RE100Orchestrator(db)
        
        request_data = {
            "region_name": region_name,
            "irradiance": irradiance,
            "current_demand": current_demand,
            "cloud_cover": cloud_cover,
            "save_to_db": save_to_db,
            "use_realtime_demand": use_realtime_demand
        }
        
        result = await orchestrator.process_surplus_calculation(
            request_data,
            calculation_type="solar"
        )
    except (ImportError, AttributeError) as e:
        logger.warning(f"오케스트레이터 import 실패, 기존 서비스로 진행: {e}")
        # 폴백: 기존 서비스 사용
        service = SurplusService(db)
        result = service.calculate_solar_surplus(
            region_name,
            irradiance,
            current_demand=current_demand,
            cloud_cover=cloud_cover,
            save_to_db=save_to_db,
            use_realtime_demand=use_realtime_demand
        )
    
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    
    return result

@router.get(
    "/regions/wind",
    summary="풍력 설비가 있는 지역 목록",
    description="풍력 발전 설비가 있는 모든 지역 목록을 반환합니다."
)
def get_wind_regions(db: Session = Depends(get_db)):
    """풍력 설비가 있는 지역 목록"""
    repo = PowerCapacityRepository(db)
    regions = repo.get_all_wind_regions()
    
    return {
        "total_count": len(regions),
        "regions": sorted(regions)
    }

@router.get(
    "/regions/solar",
    summary="태양광 설비가 있는 지역 목록",
    description="태양광 발전 설비가 있는 모든 지역 목록을 반환합니다."
)
def get_solar_regions(db: Session = Depends(get_db)):
    """태양광 설비가 있는 지역 목록"""
    repo = PowerCapacityRepository(db)
    regions = repo.get_all_solar_regions()
    
    return {
        "total_count": len(regions),
        "regions": sorted(regions)
    }

@router.get(
    "/combined/{region_name}",
    response_model=CombinedSurplusResponse,
    summary="풍력+태양광 합산 잉여 전력 계산",
    description="""
    풍력과 태양광 발전소의 합산 예상 발전량과 잉여 전력을 계산합니다.
    
    - **region_name**: 세부지역명 (예: '경기도 안산시')
    - **wind_speed**: 현재 풍속 (m/s)
    - **irradiance**: 일사량 (W/m²)
    - **current_demand**: 현재 지역 전력 수요 (MW, 선택사항). 제공하지 않으면 한국전력거래소 API에서 실시간 조회
    - **cloud_cover**: 구름량 (0.0 = 맑음, 1.0 = 완전 흐림)
    - **use_realtime_demand**: 실시간 전력 수요 사용 여부 (기본값: true)
    - **save_to_db**: energy_status 테이블에 저장 여부 (기본값: true)
    
    계산된 합산 잉여 전력이 0보다 크면 energy_status 테이블에 자동 저장됩니다.
    응답에는 풍력과 태양광의 상세 정보도 포함됩니다.
    """
)
async def calculate_combined_surplus(
    region_name: str,
    wind_speed: float = Query(..., description="풍속 (m/s)", ge=0, le=50),
    irradiance: float = Query(..., description="일사량 (W/m²)", ge=0, le=1500),
    current_demand: Optional[float] = Query(None, description="현재 전력 수요 (MW, 선택사항)", ge=0),
    cloud_cover: float = Query(0.0, description="구름량 (0.0~1.0)", ge=0, le=1),
    use_realtime_demand: bool = Query(True, description="실시간 전력 수요 사용 여부"),
    save_to_db: bool = Query(True, description="DB 저장 여부"),
    db: Session = Depends(get_db)
):
    """
    풍력과 태양광 합산 잉여 전력 계산
    
    오케스트레이터를 통해 처리
    """
    # 오케스트레이터를 통한 처리
    try:
        # RE100 도메인 경로를 sys.path 맨 앞에 확실히 배치
        re100_domain_str = str(re100_domain)
        if re100_domain_str in sys.path:
            sys.path.remove(re100_domain_str)
        sys.path.insert(0, re100_domain_str)
        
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
        
        from orchestrator import RE100Orchestrator
        orchestrator = RE100Orchestrator(db)
        
        request_data = {
            "region_name": region_name,
            "wind_speed": wind_speed,
            "irradiance": irradiance,
            "current_demand": current_demand,
            "cloud_cover": cloud_cover,
            "save_to_db": save_to_db,
            "use_realtime_demand": use_realtime_demand
        }
        
        result = await orchestrator.process_surplus_calculation(
            request_data,
            calculation_type="combined"
        )
    except (ImportError, AttributeError) as e:
        logger.warning(f"오케스트레이터 import 실패, 기존 서비스로 진행: {e}")
        # 폴백: 기존 서비스 사용
        service = SurplusService(db)
        result = service.calculate_combined_surplus(
            region_name,
            wind_speed,
            irradiance,
            current_demand=current_demand,
            cloud_cover=cloud_cover,
            save_to_db=save_to_db,
            use_realtime_demand=use_realtime_demand
        )
    
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    
    return result

