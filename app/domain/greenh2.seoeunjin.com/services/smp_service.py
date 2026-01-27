import logging
from datetime import datetime
from typing import Optional, List, Dict
import os
import requests
from pathlib import Path

from bases.greenh2_bases import SessionLocal
from repository.h2_repository import H2Repository
from enums.region_code import RegionCode

logger = logging.getLogger(__name__)

# Redis 클라이언트 import
REDIS_AVAILABLE = False
try:
    import sys
    project_root = Path(__file__).parent.parent.parent.parent.parent
    config_path = str(project_root / "app" / "config")
    if config_path not in sys.path:
        sys.path.insert(0, config_path)
    from redis_client import get_cache, set_cache
    REDIS_AVAILABLE = True
    logger.info("✅ Redis 클라이언트 로드 성공 (smp_service)")
except ImportError as e:
    logger.warning(f"Redis 클라이언트를 불러올 수 없습니다. 로컬 캐시만 사용합니다: {str(e)}")
except Exception as e:
    logger.warning(f"Redis 초기화 오류: {str(e)}")

# 공공데이터포털 API 설정
# 한국전력거래소_계통한계가격 및 수요예측(하루전 발전계획용) API 사용
# https://www.data.go.kr/data/15131225/openapi.do
# re100 도메인과 동일한 API 사용
API_BASE_URL = os.getenv("KEPCO_API_BASE_URL", "")
API_KEY = os.getenv("KEPCO_SERVICE_KEY", "")

# 캐시 설정
SMP_CACHE_DURATION = 3600  # 1시간 (SMP는 시간별로 변경)

# 환경 변수 확인
if not API_BASE_URL:
    logger.warning("⚠️ KEPCO_API_BASE_URL이 .env 파일에 설정되지 않았습니다.")
if not API_KEY:
    logger.warning("⚠️ KEPCO_SERVICE_KEY가 .env 파일에 설정되지 않았습니다.")


def fetch_smp_from_api(date: Optional[datetime] = None, area: str = "육지") -> List[Dict]:
    """
    공공데이터포털 API를 통해 SMP 및 수요예측 데이터를 가져옵니다 (Redis 캐싱 지원).
    https://www.data.go.kr/data/15131225/openapi.do
    
    Args:
        date: 조회할 날짜 (기본값: 오늘)
        area: 지역 ("육지" 또는 "제주", 기본값: "육지")
    
    Returns:
        List[Dict]: SMP 및 수요예측 데이터 리스트
        [
            {
                "hour": 1,
                "smp_price": 123.45,
                "forecast_load": 75000.0,
                ...
            },
            ...
        ]
    """
    if date is None:
        date = datetime.now()
    
    # Redis 캐시 확인
    cache_key = f"smp:{date.strftime('%Y%m%d')}:{area}"
    if REDIS_AVAILABLE:
        try:
            cached_data = get_cache(cache_key)
            if cached_data is not None:
                logger.info(f"Redis에서 캐시된 SMP 데이터 조회: {cache_key}")
                return cached_data
        except Exception as e:
            logger.warning(f"Redis 캐시 조회 실패: {str(e)}")
    
    # API URL 확인
    if not API_BASE_URL:
        logger.error("❌ KEPCO_API_BASE_URL이 설정되지 않았습니다. .env 파일을 확인하세요.")
        raise ValueError("KEPCO_API_BASE_URL이 .env 파일에 설정되지 않았습니다.")
    
    # API 파라미터 구성
    params = {
        "serviceKey": API_KEY,
        "pageNo": "1",
        "numOfRows": "100",  # 24시간 데이터
        "dataType": "json",
        "baseDate": date.strftime("%Y%m%d"),  # YYYYMMDD 형식
        "area": area  # "육지" 또는 "제주"
    }
    
    try:
        logger.info(f"SMP 및 수요예측 API 호출 시도: date={date.strftime('%Y%m%d')}, area={area}")
        resp = requests.get(API_BASE_URL, params=params, timeout=30)
        resp.raise_for_status()
        
        data = resp.json()
        
        # API 응답 구조 파싱
        if "response" in data and "body" in data["response"]:
            items = data["response"]["body"].get("items", {}).get("item", [])
            
            # 단일 항목인 경우 리스트로 변환
            if isinstance(items, dict):
                items = [items]
            
            logger.info(f"SMP 및 수요예측 API 호출 성공: {len(items)}개 데이터 수신")
            
            # Redis 캐시에 저장
            if REDIS_AVAILABLE:
                try:
                    set_cache(cache_key, items, expire_seconds=SMP_CACHE_DURATION)
                    logger.debug(f"Redis에 SMP 데이터 캐시 저장: {cache_key}")
                except Exception as e:
                    logger.warning(f"Redis 캐시 저장 실패: {str(e)}")
            
            return items
        else:
            logger.warning(f"SMP API 응답 형식 오류: {data}")
            return []
            
    except requests.exceptions.RequestException as e:
        logger.error(f"SMP API 호출 네트워크 오류: {e}")
        raise
    except Exception as e:
        logger.error(f"SMP API 호출 실패: {e}")
        raise


def parse_smp_data(api_items: List[Dict], area: str = "육지") -> Dict[str, float]:
    """
    API 응답 데이터를 파싱하여 권역별 평균 SMP를 계산합니다.
    
    Args:
        api_items: API에서 받은 아이템 리스트
        area: 지역 ("육지" 또는 "제주")
    
    Returns:
        Dict[str, float]: 권역별 평균 SMP
        {
            "KR-SU": 123.45,  # 육지인 경우
            "KR-JJ": 120.00,  # 제주인 경우
            ...
        }
    """
    region_prices = {}
    region_counts = {}
    
    # 지역 코드 매핑
    if area == "제주":
        region_codes = ["KR-JJ"]
    else:
        # 육지인 경우, 모든 육지 권역에 동일한 SMP 적용
        region_codes = ["KR-SU", "KR-GW", "KR-CC", "KR-HN", "KR-GN"]
    
    for item in api_items:
        try:
            # SMP 필드명 확인 (가능한 필드명들)
            smp_fields = ['smp', 'smpPrice', 'systemMarginalPrice', 'price']
            smp_value = None
            
            for field in smp_fields:
                if field in item:
                    try:
                        smp_value = float(item[field])
                        break
                    except (ValueError, TypeError):
                        continue
            
            if smp_value is None or smp_value <= 0:
                logger.warning(f"SMP 값을 찾을 수 없습니다: {item}")
                continue
            
            # 지역별로 SMP 저장
            if area == "제주":
                target_regions = ["KR-JJ"]
            else:
                target_regions = region_codes
            
            for region_code in target_regions:
                if region_code not in region_prices:
                    region_prices[region_code] = 0
                    region_counts[region_code] = 0
                
                region_prices[region_code] += smp_value
                region_counts[region_code] += 1
            
        except (ValueError, TypeError) as e:
            logger.warning(f"SMP 데이터 파싱 실패: {item}, error={e}")
            continue
    
    # 평균 계산
    region_avg = {
        area_code: total / region_counts[area_code]
        for area_code, total in region_prices.items()
        if region_counts[area_code] > 0
    }
    
    logger.info(f"권역별 평균 SMP 계산 완료: {region_avg}")
    return region_avg


def save_smp_to_db(db: SessionLocal, smp_data: Dict[str, float]) -> None:
    """
    SMP 데이터를 데이터베이스에 저장합니다.
    
    Args:
        db: 데이터베이스 세션
        smp_data: 권역별 SMP 데이터
    """
    repo = H2Repository(db)
    timestamp = datetime.utcnow()
    
    for region_code, smp_price in smp_data.items():
        try:
            repo.create_indicator(
                region_code=region_code,
                smp_price=smp_price,
                timestamp=timestamp
            )
            logger.info(f"SMP DB 저장 완료: {region_code} - {smp_price}원/kWh")
        except Exception as e:
            logger.error(f"SMP DB 저장 실패: {region_code} - {e}")


def fetch_and_save_smp():
    """
    SMP 데이터를 API에서 가져와서 DB에 저장하는 통합 함수 (스케줄러용).
    육지와 제주 모두 조회하여 저장합니다.
    """
    logger.info("SMP API 호출 및 DB 저장 작업 시작...")
    db = None
    try:
        db = SessionLocal()
        
        # 육지와 제주 모두 조회
        all_smp_data = {}
        
        for area in ["육지", "제주"]:
            try:
                # API에서 데이터 가져오기
                api_items = fetch_smp_from_api(area=area)
                
                if not api_items:
                    logger.warning(f"{area} 지역 SMP API에서 데이터를 받지 못했습니다.")
                    continue
                
                # 데이터 파싱 (권역별 평균 계산)
                smp_data = parse_smp_data(api_items, area=area)
                all_smp_data.update(smp_data)
                
            except Exception as e:
                logger.error(f"{area} 지역 SMP API 호출 실패: {e}")
                continue
        
        if not all_smp_data:
            logger.warning("모든 지역에서 SMP 데이터를 받지 못했습니다.")
            return
        
        # DB에 저장
        save_smp_to_db(db, all_smp_data)
        
        logger.info("SMP API 호출 및 DB 저장 작업 완료.")
    except Exception as e:
        logger.error(f"SMP API 호출 및 DB 저장 중 오류 발생: {e}")
    finally:
        if db:
            db.close()


