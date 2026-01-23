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

# 한국전력거래소 API 설정
KEPCO_API_BASE_URL = os.getenv(
    "KEPCO_API_BASE_URL",
    "http://apis.data.go.kr/B552552/ElctyPwrsplcPrcInfoService/getElctyPwrsplcPrcInfo"
)
KEPCO_SERVICE_KEY = os.getenv("KEPCO_SERVICE_KEY", "")

# 캐시 설정 (5분간 유효)
CACHE_DURATION_SECONDS = 300  # 5분
_demand_cache: Optional[Dict] = None
_cache_timestamp: Optional[datetime] = None


class KepcoAPIService:
    """한국전력거래소 API 서비스"""
    
    # 지역별 전력 수요 비율 (전국 대비, 2023년 기준)
    # 출처: 한국전력공사 전력통계
    REGION_DEMAND_RATIO = {
        # 수도권
        "서울": 0.185,  # 18.5%
        "경기도": 0.215,  # 21.5%
        "인천": 0.065,  # 6.5%
        
        # 강원권
        "강원도": 0.025,  # 2.5%
        "강원도 태백시": 0.001,  # 0.1%
        "강원도 춘천시": 0.003,  # 0.3%
        "강원도 원주시": 0.002,  # 0.2%
        
        # 충청권
        "충청북도": 0.035,  # 3.5%
        "충청남도": 0.045,  # 4.5%
        "대전": 0.040,  # 4.0%
        "세종": 0.015,  # 1.5%
        
        # 전라권
        "전라북도": 0.030,  # 3.0%
        "전라남도": 0.040,  # 4.0%
        "광주": 0.025,  # 2.5%
        
        # 경상권
        "경상북도": 0.050,  # 5.0%
        "경상남도": 0.065,  # 6.5%
        "부산": 0.080,  # 8.0%
        "대구": 0.045,  # 4.5%
        "울산": 0.030,  # 3.0%
        
        # 제주권
        "제주도": 0.010,  # 1.0%
        "제주": 0.010,  # 1.0%
    }
    
    # 기본 전력 수요 (MW) - API 실패 시 사용
    DEFAULT_DEMAND_MW = 75000.0  # 전국 기준 약 75GW
    
    @staticmethod
    def _get_cached_demand() -> Optional[float]:
        """캐시된 전력 수요 조회"""
        global _demand_cache, _cache_timestamp
        
        if _demand_cache is None or _cache_timestamp is None:
            return None
        
        # 캐시 유효성 확인 (5분)
        cache_age = (datetime.now() - _cache_timestamp).total_seconds()
        if cache_age > CACHE_DURATION_SECONDS:
            logger.debug(f"캐시 만료 (경과 시간: {cache_age:.1f}초)")
            return None
        
        return _demand_cache.get('demand_mw')
    
    @staticmethod
    def _set_cached_demand(demand_mw: float):
        """전력 수요 캐시 저장"""
        global _demand_cache, _cache_timestamp
        
        _demand_cache = {
            'demand_mw': demand_mw,
            'timestamp': datetime.now().isoformat()
        }
        _cache_timestamp = datetime.now()
        logger.debug(f"전력 수요 캐시 저장: {demand_mw:.2f} MW")
    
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
    def get_national_demand(cls) -> float:
        """
        한국전력거래소 API에서 전국 전력 수요 조회
        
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
        
        try:
            # API 호출 - XML 형식으로 요청
            # URL에 프로토콜이 없으면 https:// 추가
            api_url = KEPCO_API_BASE_URL
            if not api_url.startswith(('http://', 'https://')):
                api_url = f"https://{api_url}"
            
            params = {
                "serviceKey": KEPCO_SERVICE_KEY,
                "pageNo": 1,
                "numOfRows": 10,
                # dataType 파라미터 제거 (XML이 기본값)
            }
            
            logger.info(f"한국전력거래소 API 호출: {api_url}")
            logger.debug(f"API 파라미터: serviceKey={KEPCO_SERVICE_KEY[:20]}...")
            
            response = requests.get(api_url, params=params, timeout=10)
            response.raise_for_status()
            
            # Content-Type 확인
            content_type = response.headers.get('Content-Type', '').lower()
            logger.debug(f"응답 Content-Type: {content_type}")
            
            # XML 응답 파싱
            if 'xml' in content_type or response.text.strip().startswith('<?xml'):
                data = cls._parse_xml_response(response.text)
            else:
                # JSON 응답 시도 (하위 호환성)
                try:
                    json_data = response.json()
                    if "response" in json_data:
                        response_body = json_data.get("response", {}).get("body", {})
                        items = response_body.get("items", {}).get("item", [])
                        if items:
                            data = items[0] if isinstance(items, list) else items
                        else:
                            data = {}
                    else:
                        data = json_data
                except ValueError:
                    # JSON 파싱 실패 시 XML로 시도
                    logger.warning("JSON 파싱 실패, XML로 재시도")
                    data = cls._parse_xml_response(response.text)
            
            # 데이터가 비어있는 경우
            if not data:
                logger.warning("API 응답에 데이터가 없습니다. 기본값을 사용합니다.")
                default_demand = cls.DEFAULT_DEMAND_MW
                cls._set_cached_demand(default_demand)
                return default_demand
            
            # 전력 수요 필드명 확인 (API 문서에 따라 다를 수 있음)
            # 한국전력거래소 API의 가능한 필드명들
            # 실제 API 응답 필드: currPwrTot (현재 전력 총량), forecastLoad (예측 부하)
            demand_mw = None
            possible_fields = [
                # 한국전력거래소 API 실제 필드명 (우선순위 높음)
                'currPwrTot',  # 현재 전력 총량 (실제 전력 수요)
                'forecastLoad',  # 예측 부하
                'suppAbility',  # 공급 능력
                # 일반적인 필드명
                'demand', 'demand_mw', 'demandValue', 'demandValueMW',
                '전력수요', '수요전력', 'FORECAST_DEMAND', 'CURRENT_DEMAND',
                '현재수요', '현재부하', 'load', 'currentLoad'
            ]
            
            for field in possible_fields:
                if field in data:
                    try:
                        demand_mw = float(data[field])
                        logger.debug(f"전력 수요 필드 발견: {field} = {demand_mw}")
                        break
                    except (ValueError, TypeError):
                        continue
            
            if demand_mw is None:
                # 필드명을 찾지 못한 경우, 날짜/시간 필드를 제외하고 분석
                logger.warning("전력 수요 필드를 찾지 못했습니다. 응답 데이터를 분석합니다.")
                logger.debug(f"응답 데이터 필드: {list(data.keys())}")
                
                # 날짜/시간 필드 제외 (baseDatetime 등)
                excluded_fields = ['baseDatetime', 'datetime', 'date', 'time', 'timestamp']
                
                numeric_values = []
                for k, v in data.items():
                    # 날짜/시간 필드 제외
                    if any(excluded in k.lower() for excluded in excluded_fields):
                        continue
                    
                    try:
                        num_val = float(v)
                        # 전력 수요는 보통 10,000MW ~ 100,000MW 범위
                        # 날짜/시간 값(예: 20260123142000)은 훨씬 크므로 제외
                        if 1000 <= num_val <= 200000:  # 합리적인 전력 수요 범위
                            numeric_values.append((k, num_val))
                    except (ValueError, TypeError):
                        continue
                
                if numeric_values:
                    # 가장 큰 값 사용 (일반적으로 전력 수요가 가장 큰 값)
                    field_name, demand_mw = max(numeric_values, key=lambda x: x[1])
                    logger.info(f"응답 데이터에서 추정된 전력 수요: {field_name} = {demand_mw:.2f} MW")
                else:
                    raise ValueError("전력 수요 값을 추출할 수 없습니다.")
            
            logger.info(f"✅ 한국전력거래소 API 조회 성공: {demand_mw:.2f} MW")
            
            # 캐시 저장
            cls._set_cached_demand(demand_mw)
            
            return demand_mw
            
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
    def get_regional_demand(cls, region: str) -> float:
        """
        지역별 전력 수요 조회
        
        Args:
            region: 지역명 (예: '서울', '강원도 태백시')
        
        Returns:
            지역별 전력 수요 (MW)
        """
        # 전국 전력 수요 조회
        national_demand = cls.get_national_demand()
        
        # 지역별 비율 조회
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
            default_ratio = 0.004
            logger.warning(
                f"⚠️ '{region}' 지역의 전력 수요 비율을 찾을 수 없습니다. "
                f"기본 비율({default_ratio:.1%})을 사용합니다."
            )
            region_ratio = default_ratio
        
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
