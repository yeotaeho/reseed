"""한국전력거래소 API 서비스 - 실시간 전력 수급 현황 조회"""
import os
import logging
import requests
from typing import Optional, Dict
from datetime import datetime, timedelta
from pathlib import Path
from dotenv import load_dotenv
import time
import xml.etree.ElementTree as ET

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
    logger.info("✅ Redis 클라이언트 로드 성공")
except ImportError as e:
    logger.warning(f"Redis 클라이언트를 불러올 수 없습니다. 로컬 캐시만 사용합니다: {str(e)}")
except Exception as e:
    logger.warning(f"Redis 초기화 오류: {str(e)}")

# 한국전력거래소 API 설정
# 계통한계가격 및 수요예측(하루전 발전계획용) API
# https://www.data.go.kr/data/15131225/openapi.do
KEPCO_API_BASE_URL = os.getenv("KEPCO_API_BASE_URL", "")
KEPCO_SERVICE_KEY = os.getenv("KEPCO_SERVICE_KEY", "")

# 환경 변수 확인
if not KEPCO_API_BASE_URL:
    logger.warning("⚠️ KEPCO_API_BASE_URL이 .env 파일에 설정되지 않았습니다.")
if not KEPCO_SERVICE_KEY:
    logger.warning("⚠️ KEPCO_SERVICE_KEY가 .env 파일에 설정되지 않았습니다.")

# 설정 파일에서 값 가져오기
try:
    from enums.config import (
        CACHE_DURATION_SECONDS,
        DEFAULT_DEMAND_MW,
        DEFAULT_REGION_RATIO,
        REGION_DEMAND_RATIO
    )
except ImportError:
    # 상대 import 시도
    try:
        from ..enums.config import (
            CACHE_DURATION_SECONDS,
            DEFAULT_DEMAND_MW,
            DEFAULT_REGION_RATIO,
            REGION_DEMAND_RATIO
        )
    except ImportError:
        # 절대 경로로 import 시도
        import sys
        from pathlib import Path
        current_dir = Path(__file__).parent.parent
        if str(current_dir) not in sys.path:
            sys.path.insert(0, str(current_dir))
        from enums.config import (
            CACHE_DURATION_SECONDS,
            DEFAULT_DEMAND_MW,
            DEFAULT_REGION_RATIO,
            REGION_DEMAND_RATIO
        )

_demand_cache: Optional[Dict] = None
_cache_timestamp: Optional[datetime] = None


class KepcoAPIService:
    """한국전력거래소 API 서비스"""
    
    # 설정 파일에서 가져온 값들
    REGION_DEMAND_RATIO = REGION_DEMAND_RATIO
    DEFAULT_DEMAND_MW = DEFAULT_DEMAND_MW
    
    @staticmethod
    def _get_cached_demand() -> Optional[float]:
        """캐시된 전력 수요 조회 (Redis 우선, 로컬 캐시 fallback)"""
        global _demand_cache, _cache_timestamp
        
        # 1. Redis 캐시 확인
        if REDIS_AVAILABLE:
            try:
                cached_data = get_cache("kepco:national_demand")
                if cached_data is not None:
                    logger.debug("Redis에서 캐시된 전력 수요 조회")
                    return cached_data.get('demand_mw') if isinstance(cached_data, dict) else float(cached_data)
            except Exception as e:
                logger.warning(f"Redis 캐시 조회 실패, 로컬 캐시 사용: {str(e)}")
        
        # 2. 로컬 캐시 확인 (fallback)
        if _demand_cache is None or _cache_timestamp is None:
            return None
        
        # 캐시 유효성 확인
        cache_age = (datetime.now() - _cache_timestamp).total_seconds()
        if cache_age > CACHE_DURATION_SECONDS:
            logger.debug(f"로컬 캐시 만료 (경과 시간: {cache_age:.1f}초)")
            return None
        
        return _demand_cache.get('demand_mw')
    
    @staticmethod
    def _set_cached_demand(demand_mw: float):
        """전력 수요 캐시 저장 (Redis + 로컬 캐시)"""
        global _demand_cache, _cache_timestamp
        
        cache_data = {
            'demand_mw': demand_mw,
            'timestamp': datetime.now().isoformat()
        }
        
        # 1. Redis 캐시 저장
        if REDIS_AVAILABLE:
            try:
                set_cache("kepco:national_demand", cache_data, expire_seconds=CACHE_DURATION_SECONDS)
                logger.debug(f"Redis에 전력 수요 캐시 저장: {demand_mw:.2f} MW")
            except Exception as e:
                logger.warning(f"Redis 캐시 저장 실패: {str(e)}")
        
        # 2. 로컬 캐시 저장 (fallback)
        _demand_cache = cache_data
        _cache_timestamp = datetime.now()
        logger.debug(f"로컬 캐시에 전력 수요 저장: {demand_mw:.2f} MW")
    
    @staticmethod
    def _parse_xml_response(xml_content: str) -> Dict:
        """
        XML 응답 파싱
        
        Args:
            xml_content: XML 응답 문자열
            
        Returns:
            파싱된 데이터 딕셔너리
        """
        try:
            root = ET.fromstring(xml_content)
            
            # 에러 확인
            header = root.find('header')
            if header is not None:
                result_code = header.find('resultCode')
                result_msg = header.find('resultMsg')
                
                if result_code is not None and result_code.text != '00':
                    error_msg = result_msg.text if result_msg is not None else 'Unknown error'
                    raise ValueError(f"API 오류 (코드: {result_code.text}): {error_msg}")
            
            # body에서 items 추출
            body = root.find('body')
            if body is None:
                return {}
            
            items = body.find('items')
            if items is None:
                return {}
            
            # item 리스트 추출
            item_list = items.findall('item')
            if not item_list:
                return {}
            
            # 첫 번째 item의 모든 필드를 딕셔너리로 변환
            first_item = item_list[0]
            data = {}
            for child in first_item:
                data[child.tag] = child.text
            
            return data
            
        except ET.ParseError as e:
            logger.error(f"XML 파싱 오류: {str(e)}")
            raise ValueError(f"XML 파싱 실패: {str(e)}")
    
    @classmethod
    def get_national_demand(cls, date: Optional[datetime] = None, area: str = "육지") -> float:
        """
        한국전력거래소 계통한계가격 및 수요예측 API에서 전국 전력 수요 조회
        https://www.data.go.kr/data/15131225/openapi.do
        
        Args:
            date: 조회할 날짜 (기본값: 오늘)
            area: 지역 ("육지" 또는 "제주", 기본값: "육지")
        
        Returns:
            전국 전력 수요 (MW)
        """
        # 캐시 확인
        cached_demand = cls._get_cached_demand()
        if cached_demand is not None:
            logger.info(f"캐시된 전력 수요 사용: {cached_demand:.2f} MW")
            return cached_demand
        
        # API 키 확인
        if not KEPCO_SERVICE_KEY or KEPCO_SERVICE_KEY == "":
            logger.warning("⚠️ KEPCO_SERVICE_KEY가 설정되지 않았습니다. 기본값을 사용합니다.")
            default_demand = cls.DEFAULT_DEMAND_MW
            cls._set_cached_demand(default_demand)
            return default_demand
        
        if date is None:
            date = datetime.now()
        
        try:
            # API 호출 - JSON 형식으로 요청
            if not KEPCO_API_BASE_URL:
                logger.error("❌ KEPCO_API_BASE_URL이 설정되지 않았습니다. .env 파일을 확인하세요.")
                default_demand = cls.DEFAULT_DEMAND_MW
                cls._set_cached_demand(default_demand)
                return default_demand
            
            api_url = KEPCO_API_BASE_URL
            if not api_url.startswith(('http://', 'https://')):
                api_url = f"https://{api_url}"
            
            params = {
                "serviceKey": KEPCO_SERVICE_KEY,
                "pageNo": 1,
                "numOfRows": 100,  # 24시간 데이터
                "dataType": "json",
                "baseDate": date.strftime("%Y%m%d"),  # YYYYMMDD 형식
                "area": area  # "육지" 또는 "제주"
            }
            
            logger.info(f"한국전력거래소 수요예측 API 호출: date={date.strftime('%Y%m%d')}, area={area}")
            logger.debug(f"API 파라미터: serviceKey={KEPCO_SERVICE_KEY[:20]}...")
            
            response = requests.get(api_url, params=params, timeout=30)
            response.raise_for_status()
            
            # JSON 응답 파싱
            json_data = response.json()
            
            # API 응답 구조 파싱
            if "response" in json_data:
                response_body = json_data.get("response", {}).get("body", {})
                items = response_body.get("items", {}).get("item", [])
                
                # 단일 항목인 경우 리스트로 변환
                if isinstance(items, dict):
                    items = [items]
                
                if not items:
                    logger.warning("API 응답에 데이터가 없습니다. 기본값을 사용합니다.")
                    default_demand = cls.DEFAULT_DEMAND_MW
                    cls._set_cached_demand(default_demand)
                    return default_demand
                
                # 현재 시간에 해당하는 수요예측 값 찾기
                current_hour = date.hour
                demand_mw = None
                
                for item in items:
                    # 시간 필드 확인 (가능한 필드명들)
                    hour_field = item.get("hour") or item.get("tradeHour") or item.get("time")
                    if hour_field:
                        try:
                            item_hour = int(hour_field)
                            if item_hour == current_hour or item_hour == (current_hour - 1):
                                # 수요예측 필드 확인
                                # 실제 API 응답: slfd (수요예측), jlfd, mlfd
                                forecast_fields = [
                                    'slfd',  # 수요예측 (실제 API 필드명, 우선순위)
                                    'forecastLoad',
                                    'demandForecast',
                                    'loadForecast',
                                    'demand',
                                    'demand_mw'
                                ]
                                
                                for field in forecast_fields:
                                    if field in item:
                                        try:
                                            demand_mw = float(item[field])
                                            logger.debug(f"수요예측 필드 발견: {field} = {demand_mw} (hour={item_hour})")
                                            break
                                        except (ValueError, TypeError):
                                            continue
                                
                                if demand_mw is not None:
                                    break
                        except (ValueError, TypeError):
                            continue
                
                # 현재 시간 데이터를 찾지 못한 경우, 가장 최근 데이터 사용
                if demand_mw is None:
                    logger.warning(f"현재 시간({current_hour}시) 데이터를 찾지 못했습니다. 최신 데이터를 사용합니다.")
                    for item in items:
                        forecast_fields = ['slfd', 'forecastLoad', 'demandForecast', 'loadForecast', 'demand', 'demand_mw']
                        for field in forecast_fields:
                            if field in item:
                                try:
                                    demand_mw = float(item[field])
                                    logger.info(f"최신 수요예측 사용: {field} = {demand_mw}")
                                    break
                                except (ValueError, TypeError):
                                    continue
                        if demand_mw is not None:
                            break
                
                if demand_mw is None:
                    logger.warning("수요예측 값을 추출할 수 없습니다. 기본값을 사용합니다.")
                    default_demand = cls.DEFAULT_DEMAND_MW
                    cls._set_cached_demand(default_demand)
                    return default_demand
                
                logger.info(f"✅ 한국전력거래소 수요예측 API 조회 성공: {demand_mw:.2f} MW")
                
                # 캐시 저장
                cls._set_cached_demand(demand_mw)
                
                return demand_mw
            else:
                logger.warning("API 응답 구조가 예상과 다릅니다. 기본값을 사용합니다.")
                default_demand = cls.DEFAULT_DEMAND_MW
                cls._set_cached_demand(default_demand)
                return default_demand
            
        except requests.exceptions.RequestException as e:
            logger.error(f"❌ 한국전력거래소 API 호출 실패: {str(e)}")
            # 기본값 반환
            default_demand = cls.DEFAULT_DEMAND_MW
            cls._set_cached_demand(default_demand)
            return default_demand
            
        except (KeyError, ValueError, TypeError) as e:
            logger.error(f"❌ API 응답 파싱 실패: {str(e)}")
            if 'response' in locals():
                logger.debug(f"응답 내용 (처음 500자): {response.text[:500] if 'response' in locals() else 'N/A'}")
            # 기본값 반환
            default_demand = cls.DEFAULT_DEMAND_MW
            cls._set_cached_demand(default_demand)
            return default_demand
            
        except Exception as e:
            logger.error(f"❌ 예상치 못한 오류: {str(e)}")
            import traceback
            logger.debug(traceback.format_exc())
            # 기본값 반환
            default_demand = cls.DEFAULT_DEMAND_MW
            cls._set_cached_demand(default_demand)
            return default_demand
    
    @classmethod
    def get_regional_demand(cls, region: str, date: Optional[datetime] = None) -> float:
        """
        지역별 전력 수요 조회 (하드코딩된 비율 사용 - 새 API는 전국 수요만 제공)
        
        Args:
            region: 지역명 (예: '서울', '강원도 태백시')
            date: 조회할 날짜 (기본값: 오늘)
        
        Returns:
            지역별 전력 수요 (MW)
        """
        # 제주 지역인지 확인
        is_jeju = "제주" in region or "제주도" in region
        
        # 전국 전력 수요 조회 (육지 또는 제주)
        area = "제주" if is_jeju else "육지"
        national_demand = cls.get_national_demand(date=date, area=area)
        
        # 제주인 경우 전국 수요를 그대로 사용 (제주는 별도 계통)
        if is_jeju:
            logger.info(f"제주 지역 수요: {national_demand:.2f} MW")
            return national_demand
        
        # 육지 지역인 경우, 지역별 비율 적용
        region_ratio = cls.REGION_DEMAND_RATIO.get(region, None)
        
        if region_ratio is None:
            # 정확한 매칭이 없는 경우, 부분 매칭 시도
            for key, ratio in cls.REGION_DEMAND_RATIO.items():
                if key in region or region in key:
                    region_ratio = ratio
                    logger.info(f"부분 매칭 성공: '{region}' -> '{key}' (비율: {ratio:.1%})")
                    break
        
        if region_ratio is None:
            # 매칭 실패 시 기본 비율 사용 (전국의 평균 비율)
            # 한국은 약 250개 시군구가 있으므로 평균적으로 약 0.4%
            region_ratio = DEFAULT_REGION_RATIO
            logger.warning(
                f"⚠️ '{region}' 지역의 전력 수요 비율을 찾을 수 없습니다. "
                f"기본 비율({region_ratio:.1%})을 사용합니다."
            )
        
        regional_demand = national_demand * region_ratio
        
        logger.info(
            f"지역별 전력 수요 계산: {region} = "
            f"전국({national_demand:.2f} MW) × {region_ratio:.1%} = {regional_demand:.2f} MW"
        )
        
        return regional_demand
    
    @classmethod
    def clear_cache(cls):
        """캐시 초기화 (테스트용)"""
        global _demand_cache, _cache_timestamp
        _demand_cache = None
        _cache_timestamp = None
        logger.info("전력 수요 캐시 초기화 완료")
