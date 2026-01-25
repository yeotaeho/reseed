"""
탄소배출권 시세 조회 서비스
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

# 금융위원회 API 설정
# 일반상품시세정보 API - 배출권시세 조회
# https://www.data.go.kr/data/15094805/openapi.do
FSS_API_BASE_URL = os.getenv(
    "FSS_API_BASE_URL",
    "http://apis.data.go.kr/1160100/service/GetGeneralProductInfoService/getEmissionTradingPrice"  # 배출권시세
)
FSS_SERVICE_KEY = os.getenv("FSS_SERVICE_KEY", "")


def fetch_carbon_price_from_api() -> Optional[float]:
    """
    금융위원회 API에서 탄소배출권 시세를 가져옵니다.
    
    Returns:
        Optional[float]: 탄소배출권 가격 (원/tCO2eq), 실패 시 None
    """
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
                excluded_fields = ['date', 'time', 'datetime', 'timestamp', 'baseDate', 'baseTime']
                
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
            return carbon_price
            
        else:
            logger.warning(f"API 응답 형식 오류: {data}")
            return None
            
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
