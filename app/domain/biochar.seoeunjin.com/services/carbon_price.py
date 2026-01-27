"""
탄소배출권 시세 조회 서비스 (Redis 캐싱 지원)
금융위원회 일반상품시세정보 API 사용
https://www.data.go.kr/data/15094805/openapi.do
"""
import logging
from datetime import datetime
from typing import Optional, Dict, List
import os
import requests
from pathlib import Path
from dotenv import load_dotenv

from bases.biochar_bases import SessionLocal
from repository.carbon_repository import CarbonRepository

logger = logging.getLogger(__name__)

# .env 파일 로드
root_dir = Path(__file__).parent.parent.parent.parent.parent
env_path = root_dir / '.env'
if env_path.exists():
    load_dotenv(dotenv_path=env_path)
else:
    load_dotenv()

# Redis 클라이언트 import
REDIS_AVAILABLE = False
try:
    import sys
    config_path = str(root_dir / "app" / "config")
    if config_path not in sys.path:
        sys.path.insert(0, config_path)
    from redis_client import get_cache, set_cache
    REDIS_AVAILABLE = True
    logger.info("✅ Redis 클라이언트 로드 성공 (carbon_price)")
except ImportError as e:
    logger.warning(f"Redis 클라이언트를 불러올 수 없습니다. 로컬 캐시만 사용합니다: {str(e)}")
except Exception as e:
    logger.warning(f"Redis 초기화 오류: {str(e)}")

# 금융위원회 API 설정
# 일반상품시세정보 API - 배출권시세 조회
# https://www.data.go.kr/data/15094805/openapi.do
FSS_API_BASE_URL = os.getenv("FSS_API_BASE_URL", "")
FSS_SERVICE_KEY = os.getenv("FSS_SERVICE_KEY", "")

# 환경 변수 확인
if not FSS_API_BASE_URL:
    logger.warning("⚠️ FSS_API_BASE_URL이 .env 파일에 설정되지 않았습니다.")
if not FSS_SERVICE_KEY:
    logger.warning("⚠️ FSS_SERVICE_KEY가 .env 파일에 설정되지 않았습니다.")

# 캐시 설정
CARBON_PRICE_CACHE_DURATION = 86400  # 24시간 (하루 1회 갱신)


def fetch_carbon_price_from_api() -> Optional[float]:
    """
    금융위원회 API에서 탄소배출권 시세를 가져옵니다 (Redis 캐싱 지원).
    
    Returns:
        Optional[float]: 탄소배출권 가격 (원/tCO2eq), 실패 시 None
    """
    # Redis 캐시 확인
    cache_key = "carbon_price:latest"
    if REDIS_AVAILABLE:
        try:
            cached_price = get_cache(cache_key)
            if cached_price is not None:
                logger.info(f"Redis에서 캐시된 탄소배출권 가격 조회: {cached_price}원/tCO2eq")
                return float(cached_price) if not isinstance(cached_price, float) else cached_price
        except Exception as e:
            logger.warning(f"Redis 캐시 조회 실패: {str(e)}")
    
    # API URL 확인
    if not FSS_API_BASE_URL:
        logger.error("❌ FSS_API_BASE_URL이 설정되지 않았습니다. .env 파일을 확인하세요.")
        return None
    
    # API 키 확인
    if not FSS_SERVICE_KEY or FSS_SERVICE_KEY == "":
        logger.warning("⚠️ FSS_SERVICE_KEY가 설정되지 않았습니다.")
        return None
    
    try:
        # API 파라미터 구성
        params = {
            "serviceKey": FSS_SERVICE_KEY,
            "pageNo": "1",
            "numOfRows": "100",
            "dataType": "json",
        }
        
        logger.info(f"탄소배출권 시세 API 호출 시도: {FSS_API_BASE_URL}")
        logger.debug(f"API 파라미터: serviceKey={FSS_SERVICE_KEY[:20]}...")
        
        response = requests.get(FSS_API_BASE_URL, params=params, timeout=30)
        response.raise_for_status()
        
        # Content-Type 확인하여 JSON 또는 XML 파싱
        content_type = response.headers.get('Content-Type', '').lower()
        
        if 'xml' in content_type or response.text.strip().startswith('<?xml'):
            # XML 응답 파싱
            import xml.etree.ElementTree as ET
            try:
                root = ET.fromstring(response.text)
                
                # header 확인
                header = root.find('header')
                if header is not None:
                    result_code = header.find('resultCode')
                    result_msg = header.find('resultMsg')
                    
                    if result_code is not None and result_code.text != '00':
                        error_msg = result_msg.text if result_msg is not None else 'Unknown error'
                        logger.error(f"API 오류 (코드: {result_code.text}): {error_msg}")
                        return None
                
                # body에서 items 추출
                body = root.find('body')
                if body is None:
                    logger.warning("API 응답에 body가 없습니다.")
                    return None
                
                items_elem = body.find('items')
                if items_elem is None:
                    logger.warning("API 응답에 items가 없습니다.")
                    return None
                
                # item 리스트 추출
                item_list = items_elem.findall('item')
                if not item_list:
                    logger.warning("API 응답에 배출권 시세 데이터가 없습니다.")
                    return None
                
                # XML을 딕셔너리로 변환
                items = []
                for item in item_list:
                    item_dict = {}
                    for child in item:
                        item_dict[child.tag] = child.text
                    items.append(item_dict)
                
                logger.info(f"XML 응답 파싱 성공: {len(items)}개 항목")
                
            except ET.ParseError as e:
                logger.error(f"XML 파싱 오류: {str(e)}")
                return None
        else:
            # JSON 응답 파싱
            data = response.json()
            
            # API 응답 구조 파싱
            if "response" in data and "body" in data["response"]:
                body = data["response"]["body"]
                items = body.get("items", {}).get("item", [])
                
                # 단일 항목인 경우 리스트로 변환
                if isinstance(items, dict):
                    items = [items]
                
                if not items:
                    logger.warning("API 응답에 배출권 시세 데이터가 없습니다.")
                    return None
            else:
                logger.warning(f"API 응답 형식 오류: {data}")
                return None
        
        # 배출권 가격 필드 찾기
        # 가능한 필드명: price, closePrice, lastPrice, currentPrice, 시세, 종가 등
        price_fields = [
            'closePrice',  # 종가 (우선순위)
            'lastPrice',   # 최종가격
            'currentPrice', # 현재가격
            'price',       # 가격
            '시세',        # 한글 필드명
            '종가',
            '현재가',
            'last',        # 최종가
            'close'        # 종가
        ]
        
        carbon_price = None
        
        # 첫 번째 항목에서 가격 찾기 (가장 최신 데이터)
        for item in items:
            for field in price_fields:
                if field in item:
                    try:
                        price_value = float(item[field])
                        # 합리적인 가격 범위 확인 (1원 ~ 100,000원/tCO2eq)
                        if 1 <= price_value <= 100000:
                            carbon_price = price_value
                            logger.info(f"탄소배출권 가격 필드 발견: {field} = {carbon_price:.2f} 원/tCO2eq")
                            break
                    except (ValueError, TypeError):
                        continue
            
            if carbon_price is not None:
                break
        
        # 필드를 찾지 못한 경우, 숫자 필드 자동 탐색
        if carbon_price is None:
            logger.warning("표준 가격 필드를 찾지 못했습니다. 응답 데이터를 분석합니다.")
            logger.debug(f"응답 데이터 필드: {list(items[0].keys()) if items else 'N/A'}")
            
            # 날짜/시간 필드 제외
            excluded_fields = ['date', 'time', 'datetime', 'timestamp', 'baseDate', 'baseTime', 'basDt', 'srtnCd', 'isinCd']
            
            for item in items:
                for key, value in item.items():
                    # 제외 필드 스킵
                    if any(excluded in key.lower() for excluded in excluded_fields):
                        continue
                    
                    try:
                        num_value = float(value)
                        # 합리적인 가격 범위 확인
                        if 1 <= num_value <= 100000:
                            carbon_price = num_value
                            logger.info(f"응답 데이터에서 추정된 탄소배출권 가격: {key} = {carbon_price:.2f} 원/tCO2eq")
                            break
                    except (ValueError, TypeError):
                        continue
                
                if carbon_price is not None:
                    break
        
        if carbon_price is None:
            logger.error("탄소배출권 가격을 추출할 수 없습니다.")
            logger.debug(f"응답 데이터 샘플: {items[0] if items else 'N/A'}")
            return None
        
        logger.info(f"✅ 탄소배출권 시세 API 조회 성공: {carbon_price:.2f} 원/tCO2eq")
        
        # Redis 캐시에 저장
        if REDIS_AVAILABLE:
            try:
                set_cache(cache_key, carbon_price, expire_seconds=CARBON_PRICE_CACHE_DURATION)
                logger.debug(f"Redis에 탄소배출권 가격 캐시 저장: {carbon_price}원/tCO2eq")
            except Exception as e:
                logger.warning(f"Redis 캐시 저장 실패: {str(e)}")
        
        return carbon_price
            
    except requests.exceptions.RequestException as e:
        logger.error(f"❌ 탄소배출권 시세 API 호출 네트워크 오류: {e}")
        return None
    except (KeyError, ValueError, TypeError) as e:
        logger.error(f"❌ API 응답 파싱 실패: {str(e)}")
        if 'response' in locals():
            logger.debug(f"응답 내용 (처음 500자): {response.text[:500] if 'response' in locals() else 'N/A'}")
        return None
    except Exception as e:
        logger.error(f"❌ 예상치 못한 오류: {str(e)}")
        import traceback
        logger.debug(traceback.format_exc())
        return None


def save_carbon_price_to_db(carbon_price: float) -> bool:
    """
    탄소배출권 가격을 데이터베이스에 저장합니다.
    
    Args:
        carbon_price: 탄소배출권 가격 (원/tCO2eq)
    
    Returns:
        bool: 저장 성공 여부
    """
    db = None
    try:
        db = SessionLocal()
        repo = CarbonRepository(db)
        
        # 기존 최신 데이터 확인 (중복 저장 방지)
        latest = repo.get_latest_indicator()
        if latest and latest.carbon_credit_price_ton == carbon_price:
            # 같은 가격이면 저장하지 않음 (데이터 갱신 주기가 하루 1회이므로)
            logger.info(f"동일한 탄소배출권 가격이 이미 저장되어 있습니다: {carbon_price:.2f} 원/tCO2eq")
            return True
        
        # 환경 지표 생성 (탄소배출권 가격만 저장)
        indicator = repo.create_indicator(
            carbon_credit_price_ton=carbon_price,
        )
        
        logger.info(f"✅ 탄소배출권 가격 DB 저장 완료: {carbon_price:.2f} 원/tCO2eq (ID: {indicator.id})")
        return True
        
    except Exception as e:
        logger.error(f"❌ 탄소배출권 가격 DB 저장 실패: {str(e)}")
        import traceback
        logger.debug(traceback.format_exc())
        return False
    finally:
        if db:
            db.close()


def fetch_and_save_carbon_price():
    """
    탄소배출권 시세를 API에서 가져와서 DB에 저장하는 통합 함수 (스케줄러용).
    """
    logger.info("탄소배출권 시세 조회 및 DB 저장 작업 시작...")
    
    try:
        # API에서 가격 가져오기
        carbon_price = fetch_carbon_price_from_api()
        
        if carbon_price is None:
            logger.warning("탄소배출권 시세를 가져오지 못했습니다.")
            return False
        
        # DB에 저장
        success = save_carbon_price_to_db(carbon_price)
        
        if success:
            logger.info("탄소배출권 시세 조회 및 DB 저장 작업 완료.")
        else:
            logger.error("탄소배출권 시세 DB 저장 실패.")
        
        return success
        
    except Exception as e:
        logger.error(f"탄소배출권 시세 조회 및 DB 저장 중 오류 발생: {e}")
        import traceback
        logger.debug(traceback.format_exc())
        return False
