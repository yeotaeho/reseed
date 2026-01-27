from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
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
from services.smp_service import fetch_smp_from_api, parse_smp_data
from services.h2_price_service import scrape_h2_prices, get_region_code

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/h2", tags=["hydrogen-market"])

# 요청 스키마
class H2MarketRequest(BaseModel):
    region_name: Optional[str] = None
    region_code: Optional[str] = None
    smp_price: Optional[float] = None  # 원/kWh
    h2_price: Optional[float] = None  # 원/kg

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
    repository: H2Repository = Depends(get_repository),
    db: Session = Depends(get_db)
):
    """
    수소 시장 지표 저장
    저장 버튼 클릭 시 SMP 데이터와 수소 가격을 자동으로 수집하여 저장합니다.
    
    오케스트레이터를 통해 처리:
    1. 오케스트레이터가 정책/규칙 기반 판단
    2. 적절한 실행 경로로 라우팅 (Agent 또는 Services)
    3. 결과 반환
    """
    try:
        logger.info(f"지표 저장 요청 받음: {request.dict()}")
        
        # 오케스트레이터를 통한 처리 (동적 import)
        try:
            # Green H2 도메인 경로를 sys.path 맨 앞에 확실히 배치
            greenh2_domain_str = str(greenh2_domain)
            if greenh2_domain_str in sys.path:
                sys.path.remove(greenh2_domain_str)
            sys.path.insert(0, greenh2_domain_str)
            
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
            
            from orchestrator import GreenH2Orchestrator
            orchestrator = GreenH2Orchestrator(db)
            orchestrator_result = await orchestrator.process_market_indicator(request.dict())
            logger.info(f"오케스트레이터 처리 완료: {orchestrator_result.get('mode', 'unknown')}")
        except (ImportError, AttributeError) as e:
            logger.warning(f"오케스트레이터 import 실패, 기존 로직으로 진행: {e}")
            import traceback
            logger.debug(traceback.format_exc())
        
        # 권역코드 결정
        if request.region_name:
            region_code = RegionCode.from_region_name(request.region_name)
        elif request.region_code:
            region_code = request.region_code
        else:
            region_code = RegionCode.SEOUL.value  # 기본값
        
        # 저장 버튼 클릭 시 자동으로 SMP 데이터와 수소 가격 수집
        smp_price = request.smp_price
        h2_price = request.h2_price
        
        # SMP 가격이 없으면 API에서 자동 수집
        if smp_price is None:
            try:
                logger.info("SMP 데이터 자동 수집 시작...")
                # 지역에 따라 육지/제주 구분
                area = "제주" if region_code == "KR-JJ" else "육지"
                api_items = fetch_smp_from_api(area=area)
                
                if api_items:
                    smp_data = parse_smp_data(api_items, area=area)
                    smp_price = smp_data.get(region_code)
                    logger.info(f"SMP 데이터 수집 성공: {region_code} - {smp_price}원/kWh")
                    
                    # SMP 데이터를 DB에 저장 (모든 지역 저장)
                    timestamp = datetime.utcnow()
                    for smp_region_code, smp_price_value in smp_data.items():
                        try:
                            repository.create_indicator(
                                region_code=smp_region_code,
                                smp_price=smp_price_value,
                                timestamp=timestamp
                            )
                            logger.info(f"SMP DB 저장 완료: {smp_region_code} - {smp_price_value}원/kWh")
                        except Exception as e:
                            logger.error(f"SMP DB 저장 실패: {smp_region_code} - {e}")
                else:
                    logger.warning("SMP API에서 데이터를 받지 못했습니다.")
            except Exception as e:
                logger.error(f"SMP 데이터 수집 실패: {str(e)}")
                # 실패해도 계속 진행 (기존 값 사용)
        
        # 수소 가격이 없으면 크롤링으로 자동 수집
        if h2_price is None:
            try:
                logger.info("수소 가격 자동 크롤링 시작...")
                h2_prices = scrape_h2_prices()
                
                if h2_prices:
                    # region_code에 해당하는 가격 찾기
                    for price_info in h2_prices:
                        price_region_code = get_region_code(price_info["region"])
                        if price_region_code == region_code:
                            h2_price = price_info["price"]
                            logger.info(f"수소 가격 크롤링 성공: {region_code} - {h2_price}원/kg")
                            break
                    
                    # 정확히 일치하는 지역이 없으면 첫 번째 가격 사용
                    if h2_price is None and h2_prices:
                        h2_price = h2_prices[0]["price"]
                        logger.info(f"기본 수소 가격 사용: {h2_price}원/kg")
                    
                    # 수소 가격을 DB에 저장 (모든 지역 저장)
                    timestamp = datetime.utcnow()
                    saved_count = 0
                    for price_info in h2_prices:
                        try:
                            price_region_code = get_region_code(price_info["region"])
                            if price_region_code:
                                repository.create_indicator(
                                    region_code=price_region_code,
                                    h2_price=price_info["price"],
                                    timestamp=timestamp
                                )
                                saved_count += 1
                                logger.info(f"수소 가격 DB 저장 완료: {price_info['region']} ({price_region_code}) - {price_info['price']}원/kg")
                        except Exception as e:
                            logger.error(f"수소 가격 DB 저장 실패: {price_info} - {e}")
                    logger.info(f"총 {saved_count}개 지역의 수소 가격 저장 완료")
                else:
                    logger.warning("수소 가격 크롤링에서 데이터를 받지 못했습니다.")
            except Exception as e:
                logger.error(f"수소 가격 크롤링 실패: {str(e)}")
                # 실패해도 계속 진행 (기존 값 사용)
        
        logger.info(f"저장할 데이터: region_code={region_code}, smp_price={smp_price}, h2_price={h2_price}")
        
        # 지표 저장
        indicator = repository.create_indicator(
            region_code=region_code,
            smp_price=smp_price,
            h2_price=h2_price,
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

@router.get("/market/current-prices")
async def get_current_prices(region_name: Optional[str] = None):
    """
    실시간 SMP 가격과 수소 가격을 조회합니다.
    
    Args:
        region_name: 지역명 (예: "수도권", "서울")
    
    Returns:
        {
            "smp_price": 123.45,  # 원/kWh
            "h2_price": 10344.0,  # 원/kg
            "region_code": "KR-SU",
            "timestamp": "2024-01-01T00:00:00"
        }
    """
    try:
        logger.info(f"실시간 가격 조회 요청: region_name={region_name}")
        
        # 기본값 설정
        smp_price = None
        h2_price = None
        region_code = None
        
        # 지역명을 region_code로 변환
        if region_name:
            try:
                region_code = RegionCode.from_region_name(region_name)
            except Exception as e:
                logger.warning(f"지역명 변환 실패: {region_name} - {e}")
                region_code = RegionCode.SEOUL.value
        else:
            region_code = RegionCode.SEOUL.value
        
        # 1. SMP 가격 조회
        try:
            # 지역에 따라 육지/제주 구분
            area = "제주" if region_code == "KR-JJ" else "육지"
            api_items = fetch_smp_from_api(area=area)
            
            if api_items:
                smp_data = parse_smp_data(api_items, area=area)
                smp_price = smp_data.get(region_code)
                logger.info(f"SMP 가격 조회 성공: {region_code} - {smp_price}원/kWh")
            else:
                logger.warning(f"SMP API에서 데이터를 받지 못했습니다.")
        except Exception as e:
            logger.error(f"SMP 가격 조회 실패: {e}")
        
        # 2. 수소 가격 조회 (크롤링)
        try:
            h2_prices = scrape_h2_prices()
            
            if h2_prices:
                # region_name에 해당하는 가격 찾기
                for price_info in h2_prices:
                    price_region_code = get_region_code(price_info["region"])
                    if price_region_code == region_code:
                        h2_price = price_info["price"]
                        logger.info(f"수소 가격 조회 성공: {region_code} - {h2_price}원/kg")
                        break
                
                # 정확히 일치하는 지역이 없으면 첫 번째 가격 사용
                if h2_price is None and h2_prices:
                    h2_price = h2_prices[0]["price"]
                    logger.info(f"기본 수소 가격 사용: {h2_price}원/kg")
            else:
                logger.warning(f"수소 가격 크롤링에서 데이터를 받지 못했습니다.")
        except Exception as e:
            logger.error(f"수소 가격 조회 실패: {e}")
        
        # 결과 반환
        result = {
            "smp_price": smp_price,
            "h2_price": h2_price,
            "region_code": region_code,
            "region_name": region_name,
            "timestamp": datetime.utcnow().isoformat(),
            "success": True
        }
        
        logger.info(f"실시간 가격 조회 완료: {result}")
        return result
        
    except Exception as e:
        error_trace = traceback.format_exc()
        logger.error(f"실시간 가격 조회 실패: {str(e)}\n{error_trace}")
        raise HTTPException(status_code=500, detail=f"가격 조회 실패: {str(e)}")

