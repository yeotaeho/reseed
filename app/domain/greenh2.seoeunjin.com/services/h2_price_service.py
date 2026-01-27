"""
수소유통정보시스템에서 지역별 수소 가격을 크롤링하는 서비스 (Redis 캐싱 지원)
"""
import logging
from datetime import datetime
from typing import List, Dict, Optional
import requests
from bs4 import BeautifulSoup
import re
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
    logger.info("✅ Redis 클라이언트 로드 성공 (h2_price_service)")
except ImportError as e:
    logger.warning(f"Redis 클라이언트를 불러올 수 없습니다. 로컬 캐시만 사용합니다: {str(e)}")
except Exception as e:
    logger.warning(f"Redis 초기화 오류: {str(e)}")

# 수소유통정보시스템 가격 정보 페이지 URL
BASE_URL = "https://www.h2nbiz.or.kr/sym/mnu/mpm/EgovMainMenuIndex.do"
PARAMS = {
    "menuNo": "20300",
    "chkURL": "/rt/sts/pce/rtAmountInfo.do"
}

# 캐시 설정
H2_PRICE_CACHE_DURATION = 300  # 5분 (크롤링 주기와 동일)


def scrape_h2_prices() -> List[Dict[str, any]]:
    """
    수소유통정보시스템에서 지역별 수소 가격을 크롤링합니다 (Redis 캐싱 지원).
    
    Returns:
        List[Dict]: [{"region": "서울", "price": 10344.0, "region_id": "11"}, ...] 형태의 리스트
    """
    # Redis 캐시 확인
    cache_key = "h2_prices:latest"
    if REDIS_AVAILABLE:
        try:
            cached_data = get_cache(cache_key)
            if cached_data is not None:
                logger.info(f"Redis에서 캐시된 수소 가격 데이터 조회")
                return cached_data
        except Exception as e:
            logger.warning(f"Redis 캐시 조회 실패: {str(e)}")
    
    try:
        logger.info(f"수소 가격 크롤링 시도: {BASE_URL}")
        resp = requests.get(BASE_URL, params=PARAMS, timeout=10)
        resp.raise_for_status()
        
        # HTML 파싱
        soup = BeautifulSoup(resp.content, 'html.parser')
        
        # map_area03 클래스를 가진 div 찾기
        map_area = soup.find('div', class_='map_area03')
        if not map_area:
            raise ValueError("map_area03 클래스를 가진 div를 찾을 수 없습니다.")
        
        # 지역별 가격 정보 추출
        prices = []
        
        # map_area03 내부의 모든 지역 div 찾기 (data_XX02 클래스)
        region_divs = map_area.find_all('div', class_=re.compile(r'data_\w+02'))
        
        for div in region_divs:
            try:
                # 지역명 추출 (detail_head02 클래스)
                head_div = div.find('div', class_='detail_head02')
                if not head_div:
                    continue
                
                region_name = head_div.get_text(strip=True)
                
                # "전국"은 제외 (전국 평균이므로)
                if region_name == "전국":
                    continue
                
                # 지역 ID 추출 (detail_head02의 id 속성)
                region_id = head_div.get('id', '')
                
                # 가격 추출 (span.txt02 클래스)
                price_span = div.find('span', class_='txt02')
                if not price_span:
                    continue
                
                price_text = price_span.get_text(strip=True)
                # "10,344원" -> 10344.0
                price_match = re.search(r'([\d,]+)', price_text)
                if price_match:
                    price_str = price_match.group(1).replace(',', '')
                    price = float(price_str)
                    
                    prices.append({
                        "region": region_name,
                        "price": price,
                        "region_id": region_id
                    })
                    logger.debug(f"크롤링 성공: {region_name} - {price}원/kg (ID: {region_id})")
            except Exception as e:
                logger.warning(f"지역 정보 추출 실패: {e}")
                continue
        
        logger.info(f"크롤링 완료: {len(prices)}개 지역의 가격 정보 수집")
        
        # Redis 캐시에 저장
        if REDIS_AVAILABLE and prices:
            try:
                set_cache(cache_key, prices, expire_seconds=H2_PRICE_CACHE_DURATION)
                logger.debug(f"Redis에 수소 가격 데이터 캐시 저장: {len(prices)}개")
            except Exception as e:
                logger.warning(f"Redis 캐시 저장 실패: {str(e)}")
        
        return prices
        
    except requests.exceptions.RequestException as e:
        logger.error(f"수소 가격 크롤링 네트워크 오류: {e}")
        raise
    except Exception as e:
        logger.error(f"수소 가격 크롤링 실패: {e}")
        raise


def get_region_code(region_name: str) -> Optional[str]:
    """
    지역명을 region_code로 변환합니다.
    
    Args:
        region_name: 지역명 (예: "서울", "경기")
    
    Returns:
        region_code (예: "KR-SU") 또는 None
    """
    try:
        return RegionCode.from_region_name(region_name)
    except Exception as e:
        logger.warning(f"지역명 매핑 실패: {region_name} - {e}")
        return None


def save_h2_prices_to_db(prices: List[Dict[str, any]]) -> int:
    """
    크롤링한 수소 가격을 데이터베이스에 저장합니다 (배치 처리 최적화).
    
    Args:
        prices: 크롤링한 가격 정보 리스트
    
    Returns:
        저장된 레코드 수
    """
    db = SessionLocal()
    saved_count = 0
    
    try:
        repo = H2Repository(db)
        timestamp = datetime.utcnow()
        
        # 배치 처리를 위해 먼저 유효한 데이터만 필터링
        valid_prices = []
        for price_info in prices:
            region_name = price_info.get("region")
            price = price_info.get("price")
            region_code = get_region_code(region_name)
            
            if not region_code:
                logger.warning(f"region_code를 찾을 수 없어 건너뜀: {region_name}")
                continue
            
            valid_prices.append({
                "region_code": region_code,
                "region_name": region_name,
                "price": price
            })
        
        # 배치로 저장
        for price_data in valid_prices:
            try:
                # DB에 저장
                repo.create_indicator(
                    region_code=price_data["region_code"],
                    h2_price=price_data["price"],
                    timestamp=timestamp
                )
                saved_count += 1
                logger.info(f"저장 완료: {price_data['region_name']} ({price_data['region_code']}) - {price_data['price']}원/kg")
                
            except Exception as e:
                logger.error(f"가격 저장 실패: {price_data} - {e}")
                continue
        
        logger.info(f"총 {saved_count}개 지역의 수소 가격 저장 완료")
        return saved_count
        
    except Exception as e:
        logger.error(f"데이터베이스 저장 중 오류: {e}")
        raise
    finally:
        db.close()


def crawl_and_save_h2_prices() -> int:
    """
    수소 가격을 크롤링하고 데이터베이스에 저장하는 통합 함수.
    스케줄러에서 호출됩니다.
    
    Returns:
        저장된 레코드 수
    """
    try:
        logger.info("=" * 60)
        logger.info("수소 가격 크롤링 및 저장 시작")
        logger.info("=" * 60)
        
        # 크롤링
        prices = scrape_h2_prices()
        
        if not prices:
            logger.warning("크롤링된 가격 정보가 없습니다.")
            return 0
        
        # DB 저장
        saved_count = save_h2_prices_to_db(prices)
        
        logger.info("=" * 60)
        logger.info(f"수소 가격 크롤링 및 저장 완료: {saved_count}개 저장")
        logger.info("=" * 60)
        
        return saved_count
        
    except Exception as e:
        logger.error(f"수소 가격 크롤링 및 저장 실패: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return 0
