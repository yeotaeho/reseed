"""기상청 API 서비스 - 기상 예보 데이터 조회"""
import os
import logging
import requests
from typing import Optional, Dict, List
from datetime import datetime, timedelta
from pathlib import Path
from dotenv import load_dotenv

# 설정 파일에서 값 가져오기
try:
    from enums.config import (
        KMA_API_BASE_URL,
        KMA_SERVICE_KEY,
        REGION_WEATHER_COORDINATES,
        WEATHER_FORECAST_HOURS,
        WIND_SPEED_VARIATION_THRESHOLD,
        WIND_SPEED_VARIATION_TOLERANCE,
        MIN_SURPLUS_DURATION_HOURS,
        SKY_CLEAR_CODE,
        SKY_CLOUDY_CODE,
        SKY_OVERCAST_CODE,
        PTY_NONE_CODE,
        SOLAR_DAY_START_HOUR,
        SOLAR_DAY_END_HOUR
    )
except ImportError:
    # 상대 import 시도
    try:
        from ..enums.config import (
            KMA_API_BASE_URL,
            KMA_SERVICE_KEY,
            REGION_WEATHER_COORDINATES
        )
    except ImportError:
        # 절대 경로로 import 시도
        import sys
        from pathlib import Path
        current_dir = Path(__file__).parent.parent
        if str(current_dir) not in sys.path:
            sys.path.insert(0, str(current_dir))
        from enums.config import (
            KMA_API_BASE_URL,
            KMA_SERVICE_KEY,
            REGION_WEATHER_COORDINATES
        )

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
    logger.info("✅ Redis 클라이언트 로드 성공 (weather_api)")
except ImportError as e:
    logger.warning(f"Redis 클라이언트를 불러올 수 없습니다. 로컬 캐시만 사용합니다: {str(e)}")
except Exception as e:
    logger.warning(f"Redis 초기화 오류: {str(e)}")

# 기상 예보 캐시 (전역 변수 - Redis fallback용)
_weather_cache: Dict[str, Dict] = {}
_weather_cache_timestamp: Dict[str, datetime] = {}
WEATHER_CACHE_DURATION_SECONDS = 1800  # 30분 (기상 예보는 3시간마다 업데이트되므로)


class WeatherAPIService:
    """기상청 단기예보 API 서비스"""
    
    # 발표 시각 (하루 8회: 0200, 0500, 0800, 1100, 1400, 1700, 2000, 2300)
    BASE_TIMES = ["0200", "0500", "0800", "1100", "1400", "1700", "2000", "2300"]
    
    # 권역코드별 대표 도시 2~3개 (가중치 포함, 전력 수요 비율 기반)
    # 가중치는 정규화되어 있음 (합계 = 1.0)
    REGION_CODE_REPRESENTATIVE_CITIES: Dict[str, List[tuple[str, float]]] = {
        "KR-SU": [  # 수도권: 서울, 인천, 수원
            ("서울", 0.681),   # 18.5% / 27.15% (서울+인천+수원 합계)
            ("인천", 0.239),   # 6.5% / 27.15%
            ("수원", 0.080),   # 2.15% / 27.15% (경기도의 약 10% 추정)
        ],
        "KR-GW": [  # 강원: 춘천, 강릉, 태백
            ("춘천", 0.500),   # 강원도 대표
            ("강릉", 0.300),   # 동해안 대표
            ("태백", 0.200),   # 산간 지역 대표
        ],
        "KR-CC": [  # 충청: 대전, 천안, 청주
            ("대전", 0.444),   # 4.0% / 9.0%
            ("천안", 0.333),   # 3.0% / 9.0% (충남의 일부 추정)
            ("청주", 0.222),   # 2.0% / 9.0% (충북의 일부 추정)
        ],
        "KR-HN": [  # 호남: 전주, 광주, 목포
            ("전주", 0.400),   # 전북 대표
            ("광주", 0.350),   # 광역시
            ("목포", 0.250),   # 전남 대표
        ],
        "KR-GN": [  # 경남: 부산, 창원, 대구
            ("부산", 0.500),   # 8.0% / 16.0%
            ("창원", 0.313),   # 5.0% / 16.0% (경남의 일부 추정)
            ("대구", 0.188),   # 3.0% / 16.0% (경북의 일부 추정)
        ],
        "KR-JJ": [  # 제주: 제주
            ("제주", 1.000),   # 단일 도시
        ],
    }
    
    @classmethod
    def _get_base_time(cls, current_time: datetime) -> tuple[str, str]:
        """
        현재 시간에 가장 가까운 발표 시각과 날짜 반환
        
        Args:
            current_time: 현재 시간
            
        Returns:
            (base_date, base_time) 튜플
        """
        current_hour = current_time.hour
        current_minute = current_time.minute
        
        # 발표 시각 찾기 (현재 시간 이전의 가장 최근 발표 시각)
        base_time = None
        for bt in reversed(cls.BASE_TIMES):
            bt_hour = int(bt[:2])
            if current_hour > bt_hour or (current_hour == bt_hour and current_minute >= 0):
                base_time = bt
                break
        
        # 오늘 날짜
        base_date = current_time.strftime("%Y%m%d")
        
        # 자정 근처인 경우 전날 2300 발표 사용
        if base_time is None:
            base_date = (current_time - timedelta(days=1)).strftime("%Y%m%d")
            base_time = "2300"
        
        return base_date, base_time
    
    @classmethod
    def _get_weighted_average_weather(
        cls,
        weather_data_list: List[Dict],
        weights: List[float]
    ) -> Optional[Dict]:
        """
        여러 지역의 기상 데이터를 가중평균으로 통합
        
        Args:
            weather_data_list: 각 지역의 기상 데이터 리스트
            weights: 각 지역의 가중치 리스트 (합계 = 1.0)
        
        Returns:
            가중평균된 기상 데이터 또는 None
        """
        if not weather_data_list or not weights or len(weather_data_list) != len(weights):
            return None
        
        # 가중치 정규화
        total_weight = sum(weights)
        if total_weight == 0:
            return None
        normalized_weights = [w / total_weight for w in weights]
        
        # 풍속 가중평균
        wind_speeds = []
        wind_weights = []
        for data, weight in zip(weather_data_list, normalized_weights):
            if data and data.get('wind_speed') is not None:
                wind_speeds.append(data['wind_speed'])
                wind_weights.append(weight)
        
        weighted_wind_speed = None
        if wind_speeds:
            weighted_wind_speed = sum(ws * w for ws, w in zip(wind_speeds, wind_weights)) / sum(wind_weights)
        
        # 하늘상태 가중평균 (가장 높은 가중치를 가진 지역의 값 사용, 또는 평균)
        sky_values = []
        sky_weights = []
        for data, weight in zip(weather_data_list, normalized_weights):
            if data and data.get('sky') is not None:
                sky_values.append(data['sky'])
                sky_weights.append(weight)
        
        weighted_sky = None
        if sky_values:
            # 가중평균 (소수점 반올림)
            weighted_sky = round(sum(sky * w for sky, w in zip(sky_values, sky_weights)) / sum(sky_weights))
        
        # 강수형태 가중평균
        pty_values = []
        pty_weights = []
        for data, weight in zip(weather_data_list, normalized_weights):
            if data and data.get('pty') is not None:
                pty_values.append(data['pty'])
                pty_weights.append(weight)
        
        weighted_pty = None
        if pty_values:
            weighted_pty = round(sum(pty * w for pty, w in zip(pty_values, pty_weights)) / sum(pty_weights))
        
        # 강수확률 가중평균
        pop_values = []
        pop_weights = []
        for data, weight in zip(weather_data_list, normalized_weights):
            if data and data.get('pop') is not None:
                pop_values.append(data['pop'])
                pop_weights.append(weight)
        
        weighted_pop = None
        if pop_values:
            weighted_pop = sum(pop * w for pop, w in zip(pop_values, pop_weights)) / sum(pop_weights)
        
        # 예보 데이터 통합 (시간별로 가중평균)
        forecast_data_list = [data.get('forecast_data', []) for data in weather_data_list if data]
        if forecast_data_list:
            # 첫 번째 지역의 예보 데이터 구조를 기준으로 통합
            base_forecast = forecast_data_list[0]
            integrated_forecast = []
            
            for forecast_item in base_forecast:
                datetime_key = forecast_item.get('datetime', '')
                base_data = forecast_item.get('data', {})
                
                # 같은 시간대의 데이터를 모든 지역에서 수집하여 가중평균
                integrated_data = {}
                for category in ['WSD', 'SKY', 'PTY', 'POP']:  # 풍속, 하늘상태, 강수형태, 강수확률
                    values = []
                    weights_for_category = []
                    for data, weight in zip(weather_data_list, normalized_weights):
                        forecast_list = data.get('forecast_data', [])
                        for item in forecast_list:
                            if item.get('datetime') == datetime_key:
                                item_data = item.get('data', {})
                                if category in item_data:
                                    try:
                                        val = float(item_data[category])
                                        values.append(val)
                                        weights_for_category.append(weight)
                                    except (ValueError, TypeError):
                                        pass
                                break
                    
                    if values:
                        if category in ['SKY', 'PTY']:  # 정수 값
                            integrated_data[category] = str(round(sum(v * w for v, w in zip(values, weights_for_category)) / sum(weights_for_category)))
                        else:  # 실수 값
                            integrated_data[category] = str(sum(v * w for v, w in zip(values, weights_for_category)) / sum(weights_for_category))
                
                if integrated_data:
                    integrated_forecast.append({
                        'datetime': datetime_key,
                        'data': integrated_data
                    })
        else:
            integrated_forecast = []
        
        return {
            'wind_speed': weighted_wind_speed,
            'sky': weighted_sky,
            'pty': weighted_pty,
            'pop': weighted_pop,
            'forecast_data': integrated_forecast,
            'region': 'weighted_average',
            'coordinates': None,  # 여러 지역의 평균이므로 좌표 없음
            'base_date': weather_data_list[0].get('base_date') if weather_data_list else None,
            'base_time': weather_data_list[0].get('base_time') if weather_data_list else None
        }
    
    @classmethod
    def _get_region_coordinates(cls, region: str) -> Optional[Dict[str, int]]:
        """
        지역명 또는 권역코드로 기상청 격자 좌표 조회
        
        Args:
            region: 지역명 또는 권역코드 (예: "서울", "KR-SU")
            
        Returns:
            {"nx": int, "ny": int} 또는 None
        """
        # 권역코드를 대표 지역명으로 변환
        region_code_to_name = {
            "KR-SU": "서울",  # 수도권 → 서울
            "KR-GW": "강원",  # 강원
            "KR-CC": "대전",  # 충청 → 대전
            "KR-HN": "전주",  # 호남 → 전주
            "KR-GN": "부산",  # 경남 → 부산
            "KR-JJ": "제주"   # 제주
        }
        
        # 권역코드인 경우 지역명으로 변환
        original_region = region
        if region in region_code_to_name:
            region = region_code_to_name[region]
            logger.debug(f"권역코드를 지역명으로 변환: {original_region} -> {region}")
        
        # 정확한 매칭
        if region in REGION_WEATHER_COORDINATES:
            return REGION_WEATHER_COORDINATES[region]
        
        # 부분 매칭 시도
        for key, coords in REGION_WEATHER_COORDINATES.items():
            if key in region or region in key:
                logger.info(f"부분 매칭 성공: '{region}' -> '{key}' (nx={coords['nx']}, ny={coords['ny']})")
                return coords
        
        logger.warning(f"⚠️ '{region}' 지역의 기상청 좌표를 찾을 수 없습니다.")
        return None
    
    @classmethod
    def _get_cached_weather(cls, cache_key: str) -> Optional[Dict]:
        """캐시된 기상 예보 조회 (Redis 우선, 로컬 캐시 fallback)"""
        global _weather_cache, _weather_cache_timestamp
        
        # 1. Redis 캐시 확인
        if REDIS_AVAILABLE:
            try:
                redis_key = f"weather:{cache_key}"
                cached_data = get_cache(redis_key)
                if cached_data is not None:
                    logger.debug(f"Redis에서 캐시된 기상 예보 조회: {cache_key}")
                    return cached_data
            except Exception as e:
                logger.warning(f"Redis 캐시 조회 실패, 로컬 캐시 사용: {str(e)}")
        
        # 2. 로컬 캐시 확인 (fallback)
        if cache_key not in _weather_cache or cache_key not in _weather_cache_timestamp:
            return None
        
        # 캐시 유효성 확인
        cache_age = (datetime.now() - _weather_cache_timestamp[cache_key]).total_seconds()
        if cache_age > WEATHER_CACHE_DURATION_SECONDS:
            logger.debug(f"로컬 기상 예보 캐시 만료: {cache_key} (경과 시간: {cache_age:.1f}초)")
            return None
        
        logger.debug(f"로컬 캐시에서 기상 예보 사용: {cache_key}")
        return _weather_cache[cache_key]
    
    @classmethod
    def _set_cached_weather(cls, cache_key: str, weather_data: Dict):
        """기상 예보 캐시 저장 (Redis + 로컬 캐시)"""
        global _weather_cache, _weather_cache_timestamp
        
        # 1. Redis 캐시 저장
        if REDIS_AVAILABLE:
            try:
                redis_key = f"weather:{cache_key}"
                set_cache(redis_key, weather_data, expire_seconds=WEATHER_CACHE_DURATION_SECONDS)
                logger.debug(f"Redis에 기상 예보 캐시 저장: {cache_key}")
            except Exception as e:
                logger.warning(f"Redis 캐시 저장 실패: {str(e)}")
        
        # 2. 로컬 캐시 저장 (fallback)
        _weather_cache[cache_key] = weather_data
        _weather_cache_timestamp[cache_key] = datetime.now()
        logger.debug(f"로컬 캐시에 기상 예보 저장: {cache_key}")
    
    @classmethod
    def get_weather_forecast(
        cls,
        region: str,
        forecast_hours: Optional[int] = None,
        current_time: Optional[datetime] = None
    ) -> Optional[Dict]:
        """
        기상청 단기예보 API에서 기상 데이터 조회 (캐싱 지원)
        
        Args:
            region: 지역명 또는 권역코드 (예: "서울", "KR-SU")
            forecast_hours: 예보 시간 (시간 단위, 기본값: 6시간)
            current_time: 현재 시간 (None이면 현재 시간 사용)
        
        Returns:
            {
                'wind_speed': 풍속 (m/s),
                'sky': 하늘상태 (1=맑음, 3=구름많음, 4=흐림),
                'pty': 강수형태 (0=없음, 1=비, 2=비/눈, 3=눈, 4=소나기),
                'pop': 강수확률 (%),
                'forecast_data': 예보 데이터 리스트 (시간별)
            } 또는 None
        """
        if forecast_hours is None:
            forecast_hours = WEATHER_FORECAST_HOURS
        
        if not KMA_SERVICE_KEY or KMA_SERVICE_KEY == "":
            logger.warning("⚠️ KMA_SERVICE_KEY가 설정되지 않았습니다. 기상 예보를 사용할 수 없습니다.")
            return None
        
        if current_time is None:
            current_time = datetime.now()
        
        # 캐시 키 생성 (지역 + 발표시각 기준)
        base_date, base_time = cls._get_base_time(current_time)
        cache_key = f"{region}_{base_date}_{base_time}_{forecast_hours}"
        
        # 캐시 확인
        cached_weather = cls._get_cached_weather(cache_key)
        if cached_weather is not None:
            logger.info(f"캐시된 기상 예보 사용: region={region}, base_date={base_date}, base_time={base_time}")
            return cached_weather
        
        # 권역코드인 경우 대표 도시들의 기상 데이터를 수집하여 가중평균 계산
        if region in cls.REGION_CODE_REPRESENTATIVE_CITIES:
            representative_cities = cls.REGION_CODE_REPRESENTATIVE_CITIES[region]
            logger.info(f"권역코드 {region}에 대해 대표 도시 {len(representative_cities)}개의 기상 데이터 수집: {[city for city, _ in representative_cities]}")
            
            weather_data_list = []
            weights = []
            
            for city_name, weight in representative_cities:
                # 각 도시의 기상 데이터 수집 (재귀 호출, 단일 도시)
                city_weather = cls.get_weather_forecast(city_name, forecast_hours, current_time)
                if city_weather:
                    weather_data_list.append(city_weather)
                    weights.append(weight)
                    logger.debug(f"도시 '{city_name}' 기상 데이터 수집 완료 (가중치: {weight:.3f})")
                else:
                    logger.warning(f"도시 '{city_name}' 기상 데이터 수집 실패")
            
            if weather_data_list:
                # 가중평균 계산
                weighted_weather = cls._get_weighted_average_weather(weather_data_list, weights)
                if weighted_weather:
                    logger.info(f"✅ 권역코드 {region} 가중평균 기상 데이터 계산 완료: {len(weather_data_list)}개 도시")
                    # 캐시에 저장
                    cls._set_cached_weather(cache_key, weighted_weather)
                    return weighted_weather
                else:
                    logger.warning(f"권역코드 {region} 가중평균 계산 실패")
            else:
                logger.warning(f"권역코드 {region}의 모든 대표 도시에서 기상 데이터 수집 실패")
        
        # 단일 지역인 경우 기존 로직 사용
        # 지역 좌표 조회
        coords = cls._get_region_coordinates(region)
        if coords is None:
            logger.warning(f"⚠️ '{region}' 지역의 기상청 좌표를 찾을 수 없습니다.")
            return None
        
        nx, ny = coords['nx'], coords['ny']
        
        # 발표 시각 조회
        base_date, base_time = cls._get_base_time(current_time)
        
        try:
            # API 호출
            api_url = f"{KMA_API_BASE_URL}/getVilageFcst"
            if not api_url.startswith(('http://', 'https://')):
                api_url = f"https://{api_url}"
            
            params = {
                "serviceKey": KMA_SERVICE_KEY,
                "pageNo": 1,
                "numOfRows": 1000,  # 충분한 데이터
                "dataType": "JSON",
                "base_date": base_date,
                "base_time": base_time,
                "nx": nx,
                "ny": ny
            }
            
            logger.info(f"기상청 단기예보 API 호출: region={region}, nx={nx}, ny={ny}, base_date={base_date}, base_time={base_time}")
            
            response = requests.get(api_url, params=params, timeout=30)
            response.raise_for_status()
            
            # JSON 응답 파싱
            json_data = response.json()
            
            if "response" not in json_data:
                logger.error("API 응답 구조가 예상과 다릅니다.")
                return None
            
            response_body = json_data.get("response", {}).get("body", {})
            items = response_body.get("items", {}).get("item", [])
            
            if not items:
                logger.warning("API 응답에 데이터가 없습니다.")
                return None
            
            # 단일 항목인 경우 리스트로 변환
            if isinstance(items, dict):
                items = [items]
            
            # 현재 시간부터 forecast_hours 시간까지의 데이터 추출
            forecast_data = []
            target_times = []
            for i in range(forecast_hours):
                target_time = current_time + timedelta(hours=i)
                target_times.append(target_time.strftime("%Y%m%d%H00"))
            
            # 시간별 데이터 정리
            time_data = {}
            for item in items:
                fcst_date = item.get("fcstDate", "")
                fcst_time = item.get("fcstTime", "")
                fcst_key = f"{fcst_date}{fcst_time}"
                
                if fcst_key in target_times:
                    if fcst_key not in time_data:
                        time_data[fcst_key] = {}
                    time_data[fcst_key][item.get("category", "")] = item.get("fcstValue", "")
            
            # 현재 시간 데이터 추출
            current_key = current_time.strftime("%Y%m%d%H00")
            current_data = time_data.get(current_key, {})
            
            # 풍속 (WSD: 풍속, m/s)
            wind_speed = None
            if "WSD" in current_data:
                try:
                    wind_speed = float(current_data["WSD"])
                except (ValueError, TypeError):
                    pass
            
            # 하늘상태 (SKY: 1=맑음, 3=구름많음, 4=흐림)
            sky = None
            if "SKY" in current_data:
                try:
                    sky = int(current_data["SKY"])
                except (ValueError, TypeError):
                    pass
            
            # 강수형태 (PTY: 0=없음, 1=비, 2=비/눈, 3=눈, 4=소나기)
            pty = None
            if "PTY" in current_data:
                try:
                    pty = int(current_data["PTY"])
                except (ValueError, TypeError):
                    pass
            
            # 강수확률 (POP: %)
            pop = None
            if "POP" in current_data:
                try:
                    pop = float(current_data["POP"])
                except (ValueError, TypeError):
                    pass
            
            # 예보 데이터 정리
            forecast_list = []
            for key in sorted(time_data.keys()):
                forecast_list.append({
                    'datetime': key,
                    'data': time_data[key]
                })
            
            result = {
                'wind_speed': wind_speed,
                'sky': sky,
                'pty': pty,
                'pop': pop,
                'forecast_data': forecast_list,
                'region': region,
                'coordinates': coords,
                'base_date': base_date,
                'base_time': base_time
            }
            
            logger.info(f"✅ 기상청 예보 조회 성공: region={region}, wind_speed={wind_speed}m/s, sky={sky}, pty={pty}")
            
            # 캐시에 저장
            cls._set_cached_weather(cache_key, result)
            
            return result
            
        except requests.exceptions.RequestException as e:
            logger.error(f"❌ 기상청 API 호출 실패: {str(e)}")
            return None
        except (KeyError, ValueError, TypeError) as e:
            logger.error(f"❌ API 응답 파싱 실패: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"❌ 예상치 못한 오류: {str(e)}")
            import traceback
            logger.debug(traceback.format_exc())
            return None
    
    @classmethod
    def estimate_surplus_duration(
        cls,
        region: str,
        energy_type: str,  # "wind" or "solar"
        current_wind_speed: Optional[float] = None,
        current_hour: Optional[int] = None,
        forecast_hours: Optional[int] = None
    ) -> float:
        """
        기상 예보 기반 잉여 지속 시간 추정
        
        Args:
            region: 지역명 또는 권역코드 (예: "서울", "KR-SU")
            energy_type: 에너지 타입 ("wind" or "solar")
            current_wind_speed: 현재 풍속 (풍력의 경우)
            current_hour: 현재 시간 (태양광의 경우)
            forecast_hours: 예보 시간 (기본값: 6시간)
        
        Returns:
            예상 지속 시간 (시간)
        """
        if forecast_hours is None:
            forecast_hours = WEATHER_FORECAST_HOURS
        
        weather_data = cls.get_weather_forecast(region, forecast_hours=forecast_hours)
        
        if weather_data is None:
            # API 실패 시 기본값 반환
            logger.warning("기상 예보 조회 실패, 기본 지속 시간 사용")
            return MIN_SURPLUS_DURATION_HOURS
        
        forecast_list = weather_data.get('forecast_data', [])
        
        if not forecast_list:
            return MIN_SURPLUS_DURATION_HOURS
        
        # 풍력의 경우: 풍속이 유지되는 시간 추정
        if energy_type == "wind":
            if current_wind_speed is None:
                current_wind_speed = weather_data.get('wind_speed', 0)
            
            if current_wind_speed is None:
                return MIN_SURPLUS_DURATION_HOURS
            
            # 예보 데이터에서 풍속이 유사하게 유지되는 시간 계산
            try:
                from enums.config import WIND_RATED_SPEED, WIND_MID_SPEED_THRESHOLD
            except ImportError:
                try:
                    from ..enums.config import WIND_RATED_SPEED, WIND_MID_SPEED_THRESHOLD
                except ImportError:
                    WIND_RATED_SPEED = 12.0
                    WIND_MID_SPEED_THRESHOLD = 8.0
            
            duration = 0
            threshold = current_wind_speed * WIND_SPEED_VARIATION_THRESHOLD  # 변동 허용 범위
            
            for forecast in forecast_list:
                data = forecast.get('data', {})
                wind_speed = data.get('WSD')
                if wind_speed:
                    try:
                        ws = float(wind_speed)
                        # 변동 허용 범위 내에서 지속 시간 계산
                        if abs(ws - current_wind_speed) <= (current_wind_speed * WIND_SPEED_VARIATION_TOLERANCE):
                            duration += 1
                        else:
                            break
                    except (ValueError, TypeError):
                        break
            
            return max(MIN_SURPLUS_DURATION_HOURS, min(duration, forecast_hours))
        
        # 태양광의 경우: 일사량이 유지되는 시간 추정
        elif energy_type == "solar":
            if current_hour is None:
                current_hour = datetime.now().hour
            
            # 야간이면 0
            if current_hour < SOLAR_DAY_START_HOUR or current_hour > SOLAR_DAY_END_HOUR:
                return 0.0
            
            # 예보 데이터에서 하늘상태가 양호한 시간 계산
            duration = 0
            for forecast in forecast_list:
                data = forecast.get('data', {})
                sky = data.get('SKY')
                pty = data.get('PTY')
                
                # 맑거나 구름많음이고 강수 없으면 발전 가능
                # 기상청 API 표준 코드 사용: SKY <= 3 (맑음 또는 구름많음), PTY == 0 (강수 없음)
                if sky and int(sky) <= SKY_CLOUDY_CODE and (not pty or int(pty) == PTY_NONE_CODE):
                    duration += 1
                else:
                    break
            
            return max(MIN_SURPLUS_DURATION_HOURS, min(duration, forecast_hours))
        
        return MIN_SURPLUS_DURATION_HOURS

