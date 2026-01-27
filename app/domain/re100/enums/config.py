"""
RE100 도메인 설정 파일
하드코딩된 값들을 중앙에서 관리
"""
import os
from typing import Dict
from pathlib import Path
from dotenv import load_dotenv
import logging

logger = logging.getLogger(__name__)

# .env 파일 로드
root_dir = Path(__file__).parent.parent.parent.parent.parent
env_path = root_dir / '.env'
if env_path.exists():
    load_dotenv(dotenv_path=env_path)
else:
    load_dotenv()

# ============================================================================
# API 설정
# ============================================================================
CACHE_DURATION_SECONDS = int(os.getenv("RE100_CACHE_DURATION_SECONDS", "300"))  # 기본값: 5분

# ============================================================================
# 전력 수요 설정
# ============================================================================
# 기본 전력 수요 (MW) - API 실패 시 사용
# 전국 기준 약 75GW (2023년 기준)
DEFAULT_DEMAND_MW = float(os.getenv("RE100_DEFAULT_DEMAND_MW", "75000.0"))

# 기본 지역 비율 (전국의 평균 비율)
# 한국은 약 250개 시군구가 있으므로 평균적으로 약 0.4%
DEFAULT_REGION_RATIO = float(os.getenv("RE100_DEFAULT_REGION_RATIO", "0.004"))

# 지역별 전력 수요 비율 (전국 대비, 2023년 기준)
# 출처: 한국전력공사 전력통계
# 환경 변수에서 JSON으로 받을 수도 있지만, 기본값은 하드코딩 유지
REGION_DEMAND_RATIO: Dict[str, float] = {
    # 수도권
    "서울": 0.185,  # 18.5%
    "경기도": 0.215,  # 21.5%
    "수원": 0.0215,  # 2.15% (경기도의 약 10% 추정)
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

# ============================================================================
# 풍력 발전 설정
# ============================================================================
# 풍력 발전기 표준 파라미터 (일반적인 3MW급 풍력발전기 기준)
WIND_CUT_IN_SPEED = float(os.getenv("RE100_WIND_CUT_IN_SPEED", "3.0"))  # m/s - 최소 작동 풍속
WIND_RATED_SPEED = float(os.getenv("RE100_WIND_RATED_SPEED", "12.0"))  # m/s - 정격 풍속
WIND_CUT_OUT_SPEED = float(os.getenv("RE100_WIND_CUT_OUT_SPEED", "25.0"))  # m/s - 최대 작동 풍속

# 풍력 잉여 지속 시간 추정 기준 (시간)
WIND_DURATION_HIGH_SPEED = float(os.getenv("RE100_WIND_DURATION_HIGH", "3.0"))  # 정격 풍속 이상
WIND_DURATION_MID_SPEED = float(os.getenv("RE100_WIND_DURATION_MID", "2.0"))  # 중간 풍속
WIND_DURATION_LOW_SPEED = float(os.getenv("RE100_WIND_DURATION_LOW", "1.0"))  # 낮은 풍속

# 중간 풍속 기준 (m/s)
WIND_MID_SPEED_THRESHOLD = float(os.getenv("RE100_WIND_MID_SPEED_THRESHOLD", "8.0"))

# ============================================================================
# 태양광 발전 설정
# ============================================================================
# 태양광 발전 파라미터
SOLAR_STANDARD_IRRADIANCE = float(os.getenv("RE100_SOLAR_STANDARD_IRRADIANCE", "1000"))  # W/m² - 표준 일사량
SOLAR_PANEL_EFFICIENCY = float(os.getenv("RE100_SOLAR_PANEL_EFFICIENCY", "0.20"))  # 20% - 일반적인 태양광 패널 효율
SOLAR_SYSTEM_LOSS = float(os.getenv("RE100_SOLAR_SYSTEM_LOSS", "0.15"))  # 15% - 시스템 손실 (인버터, 케이블 등)

# 태양 고도각 계산 파라미터
SOLAR_DEFAULT_LATITUDE = float(os.getenv("RE100_SOLAR_DEFAULT_LATITUDE", "37.5"))  # 서울 위도 (기본값)
SOLAR_HOUR_ANGLE_DEGREES = float(os.getenv("RE100_SOLAR_HOUR_ANGLE", "15"))  # 1시간당 15도 회전
SOLAR_DECLINATION_ANGLE = float(os.getenv("RE100_SOLAR_DECLINATION", "23.5"))  # 태양 경사각 (여름 기준)

# 구름량 영향 계수
SOLAR_CLOUD_FACTOR = float(os.getenv("RE100_SOLAR_CLOUD_FACTOR", "0.7"))  # 구름 70% 영향

# 태양광 잉여 지속 시간 추정 기준 (시간)
SOLAR_DURATION_PEAK = float(os.getenv("RE100_SOLAR_DURATION_PEAK", "3.0"))  # 정오 부근 (11-14시)
SOLAR_DURATION_DAY = float(os.getenv("RE100_SOLAR_DURATION_DAY", "2.0"))  # 낮 시간대 (9-16시)
SOLAR_DURATION_OTHER = float(os.getenv("RE100_SOLAR_DURATION_OTHER", "1.0"))  # 기타 시간대

# 태양광 시간대 설정
SOLAR_PEAK_HOUR_START = int(os.getenv("RE100_SOLAR_PEAK_HOUR_START", "11"))
SOLAR_PEAK_HOUR_END = int(os.getenv("RE100_SOLAR_PEAK_HOUR_END", "14"))
SOLAR_DAY_HOUR_START = int(os.getenv("RE100_SOLAR_DAY_HOUR_START", "9"))
SOLAR_DAY_HOUR_END = int(os.getenv("RE100_SOLAR_DAY_HOUR_END", "16"))

# 구름량에 따른 지속 시간 감소 계수
SOLAR_CLOUD_DURATION_FACTOR = float(os.getenv("RE100_SOLAR_CLOUD_DURATION_FACTOR", "0.5"))

# 태양광 발전 가능 시간대
SOLAR_DAY_START_HOUR = int(os.getenv("RE100_SOLAR_DAY_START_HOUR", "6"))  # 태양광 발전 시작 시간
SOLAR_DAY_END_HOUR = int(os.getenv("RE100_SOLAR_DAY_END_HOUR", "18"))  # 태양광 발전 종료 시간

# 태양 고도각 계산 상수
SOLAR_MAX_ALTITUDE_BASE = float(os.getenv("RE100_SOLAR_MAX_ALTITUDE_BASE", "90"))  # 최대 고도각 기준 (90도)

# 최대 감소율 제한
SOLAR_MAX_REDUCTION = float(os.getenv("RE100_SOLAR_MAX_REDUCTION", "0.9"))  # 최대 90% 감소 제한

# ============================================================================
# 기상 예보 설정
# ============================================================================
# 예보 시간 (시간 단위)
WEATHER_FORECAST_HOURS = int(os.getenv("RE100_WEATHER_FORECAST_HOURS", "6"))  # 기본 예보 시간

# 풍속 변동 허용 범위
WIND_SPEED_VARIATION_THRESHOLD = float(os.getenv("RE100_WIND_SPEED_VARIATION_THRESHOLD", "0.8"))  # 20% 변동 허용 (0.8)
WIND_SPEED_VARIATION_TOLERANCE = float(os.getenv("RE100_WIND_SPEED_VARIATION_TOLERANCE", "0.3"))  # 30% 변동 허용 (0.3)

# 최소 지속 시간
MIN_SURPLUS_DURATION_HOURS = float(os.getenv("RE100_MIN_SURPLUS_DURATION_HOURS", "1.0"))  # 최소 잉여 지속 시간

# 기상청 하늘상태 코드 (기상청 API 표준)
# SKY: 1=맑음, 3=구름많음, 4=흐림
SKY_CLEAR_CODE = int(os.getenv("RE100_SKY_CLEAR_CODE", "1"))  # 맑음
SKY_CLOUDY_CODE = int(os.getenv("RE100_SKY_CLOUDY_CODE", "3"))  # 구름많음
SKY_OVERCAST_CODE = int(os.getenv("RE100_SKY_OVERCAST_CODE", "4"))  # 흐림

# 기상청 강수형태 코드 (기상청 API 표준)
# PTY: 0=없음, 1=비, 2=비/눈, 3=눈, 4=소나기
PTY_NONE_CODE = int(os.getenv("RE100_PTY_NONE_CODE", "0"))  # 없음
PTY_RAIN_CODE = int(os.getenv("RE100_PTY_RAIN_CODE", "1"))  # 비
PTY_SLEET_CODE = int(os.getenv("RE100_PTY_SLEET_CODE", "2"))  # 비/눈
PTY_SNOW_CODE = int(os.getenv("RE100_PTY_SNOW_CODE", "3"))  # 눈
PTY_SHOWER_CODE = int(os.getenv("RE100_PTY_SHOWER_CODE", "4"))  # 소나기

# ============================================================================
# 지역별 위도/경도 데이터
# ============================================================================
# 지역별 위도 (태양 고도각 계산용)
# 출처: 국가지리정보원 좌표계
REGION_LATITUDE: Dict[str, float] = {
    # 수도권
    "서울": 37.5665,
    "경기도": 37.4138,  # 수원 기준
    "인천": 37.4563,
    "수원": 37.2636, "성남": 37.4201, "고양": 37.6584,
    "용인": 37.2411, "부천": 37.5034, "안산": 37.3219,
    "안양": 37.3924, "평택": 36.9920, "의정부": 37.7381,
    "시흥": 37.3800, "김포": 37.6156, "광명": 37.4772,
    "군포": 37.3616, "하남": 37.5394, "오산": 37.1498,
    "이천": 37.2790, "안성": 37.0079, "구리": 37.5944,
    "남양주": 37.6364, "화성": 37.1995, "양주": 37.8338,
    "포천": 37.8947, "의왕": 37.3450, "과천": 37.4292,
    "가평": 37.8314, "양평": 37.4914, "여주": 37.2983,
    "연천": 38.0968, "동두천": 37.9034,
    
    # 강원권
    "강원도": 37.8228,  # 춘천 기준
    "춘천": 37.8813, "원주": 37.3422, "강릉": 37.7519,
    "동해": 37.5247, "태백": 37.1641, "속초": 38.2070,
    "삼척": 37.4496, "홍천": 37.6970, "횡성": 37.4917,
    "강원도 태백시": 37.1641, "강원도 춘천시": 37.8813, "강원도 원주시": 37.3422,
    
    # 충청권
    "충청북도": 36.8000,  # 청주 기준
    "충청남도": 36.5184,  # 천안 기준
    "대전": 36.3504, "세종": 36.4800,
    "청주": 36.6424, "충주": 36.9910,
    "천안": 36.8151, "아산": 36.7848,
    "서산": 36.7849, "당진": 36.8943,
    
    # 전라권
    "전라북도": 35.7175,  # 전주 기준
    "전라남도": 34.8679,  # 목포 기준
    "광주": 35.1595,
    "전주": 35.8242, "익산": 35.9450,
    "군산": 35.9679, "목포": 34.8118,
    "여수": 34.7604, "순천": 34.9506, "나주": 35.0160,
    
    # 경상권
    "경상북도": 36.4919,  # 대구 기준
    "경상남도": 35.1796,  # 창원 기준
    "부산": 35.1796, "울산": 35.5384, "대구": 35.8714,
    "창원": 35.2272, "김해": 35.2284, "양산": 35.3390,
    "거제": 34.8806, "진주": 35.1806, "통영": 34.8544,
    
    # 제주권
    "제주도": 33.4996, "제주": 33.4996, "서귀포": 33.2541,
}

# 지역별 기상청 격자 좌표 (nx, ny)
# 기상청 단기예보 API 사용 시 필요
REGION_WEATHER_COORDINATES: Dict[str, Dict[str, int]] = {
    "서울": {"nx": 60, "ny": 127},
    "경기도": {"nx": 60, "ny": 120},  # 수원 기준
    "수원": {"nx": 60, "ny": 120},  # 경기도와 동일 좌표
    "인천": {"nx": 55, "ny": 124},
    "강원도": {"nx": 73, "ny": 134},  # 춘천 기준
    "춘천": {"nx": 73, "ny": 134}, "원주": {"nx": 76, "ny": 122},
    "강릉": {"nx": 92, "ny": 131}, "태백": {"nx": 95, "ny": 119},
    "강원도 태백시": {"nx": 95, "ny": 119},
    "강원도 춘천시": {"nx": 73, "ny": 134},
    "강원도 원주시": {"nx": 76, "ny": 122},
    "충청북도": {"nx": 69, "ny": 107},  # 청주 기준
    "청주": {"nx": 69, "ny": 107},  # 충청북도와 동일 좌표
    "충청남도": {"nx": 68, "ny": 100},  # 천안 기준
    "천안": {"nx": 68, "ny": 100},  # 충청남도와 동일 좌표
    "대전": {"nx": 67, "ny": 100}, "세종": {"nx": 66, "ny": 103},
    "전라북도": {"nx": 63, "ny": 89},  # 전주 기준
    "전주": {"nx": 63, "ny": 89},  # 전라북도와 동일 좌표
    "전라남도": {"nx": 51, "ny": 67},  # 목포 기준
    "목포": {"nx": 51, "ny": 67},  # 전라남도와 동일 좌표
    "광주": {"nx": 58, "ny": 74},
    "경상북도": {"nx": 89, "ny": 91},  # 대구 기준
    "경상남도": {"nx": 91, "ny": 77},  # 창원 기준
    "창원": {"nx": 91, "ny": 77},  # 경상남도와 동일 좌표
    "부산": {"nx": 98, "ny": 76}, "울산": {"nx": 102, "ny": 84},
    "대구": {"nx": 89, "ny": 90},
    "제주도": {"nx": 52, "ny": 38}, "제주": {"nx": 52, "ny": 38},
}

# ============================================================================
# 기상청 API 설정
# ============================================================================
# 기상청 단기예보 API
# https://www.data.go.kr/data/15084084/fileData.do
# NEXT_PUBLIC_ 접두사가 있는 환경 변수 우선 사용 (프론트엔드와 공유)
KMA_API_BASE_URL = os.getenv("NEXT_PUBLIC_KMA_BASE_URL") or os.getenv("KMA_API_BASE_URL", "http://apis.data.go.kr/1360000/VilageFcstInfoService_2.0")
KMA_SERVICE_KEY = os.getenv("NEXT_PUBLIC_KMA_SERVICE_KEY") or os.getenv("KMA_SERVICE_KEY", "")

# 환경 변수 확인
if not KMA_SERVICE_KEY:
    logger.warning("⚠️ NEXT_PUBLIC_KMA_SERVICE_KEY 또는 KMA_SERVICE_KEY가 .env 파일에 설정되지 않았습니다. 기상 예보 기능이 제한될 수 있습니다.")

# ============================================================================
# 구름량 세밀 계산 설정
# ============================================================================
# 기상청 하늘상태 코드별 일사량 감소율
# SKY: 1=맑음, 3=구름많음, 4=흐림
SKY_CLEAR_REDUCTION = float(os.getenv("RE100_SKY_CLEAR_REDUCTION", "0.0"))  # 맑음: 감소 없음
SKY_CLOUDY_REDUCTION = float(os.getenv("RE100_SKY_CLOUDY_REDUCTION", "0.3"))  # 구름많음: 30% 감소
SKY_OVERCAST_REDUCTION = float(os.getenv("RE100_SKY_OVERCAST_REDUCTION", "0.6"))  # 흐림: 60% 감소

# 강수형태별 추가 감소율
# PTY: 0=없음, 1=비, 2=비/눈, 3=눈, 4=소나기
PRECIP_NONE_REDUCTION = float(os.getenv("RE100_PRECIP_NONE_REDUCTION", "0.0"))
PRECIP_RAIN_REDUCTION = float(os.getenv("RE100_PRECIP_RAIN_REDUCTION", "0.5"))  # 비: 50% 추가 감소
PRECIP_SNOW_REDUCTION = float(os.getenv("RE100_PRECIP_SNOW_REDUCTION", "0.7"))  # 눈: 70% 추가 감소
PRECIP_SLEET_REDUCTION = float(os.getenv("RE100_PRECIP_SLEET_REDUCTION", "0.6"))  # 비/눈: 60% 추가 감소
PRECIP_SHOWER_REDUCTION = float(os.getenv("RE100_PRECIP_SHOWER_REDUCTION", "0.4"))  # 소나기: 40% 추가 감소

# ============================================================================
# 설정 검증 및 로깅
# ============================================================================
def validate_config():
    """설정값 검증"""
    errors = []
    
    # 풍속 검증
    if WIND_CUT_IN_SPEED >= WIND_RATED_SPEED:
        errors.append("WIND_CUT_IN_SPEED는 WIND_RATED_SPEED보다 작아야 합니다.")
    if WIND_RATED_SPEED >= WIND_CUT_OUT_SPEED:
        errors.append("WIND_RATED_SPEED는 WIND_CUT_OUT_SPEED보다 작아야 합니다.")
    
    # 태양광 효율 검증
    if SOLAR_PANEL_EFFICIENCY <= 0 or SOLAR_PANEL_EFFICIENCY > 1:
        errors.append("SOLAR_PANEL_EFFICIENCY는 0과 1 사이여야 합니다.")
    if SOLAR_SYSTEM_LOSS < 0 or SOLAR_SYSTEM_LOSS >= 1:
        errors.append("SOLAR_SYSTEM_LOSS는 0 이상 1 미만이어야 합니다.")
    
    # 시간대 검증
    if SOLAR_PEAK_HOUR_START >= SOLAR_PEAK_HOUR_END:
        errors.append("SOLAR_PEAK_HOUR_START는 SOLAR_PEAK_HOUR_END보다 작아야 합니다.")
    if SOLAR_DAY_HOUR_START >= SOLAR_DAY_HOUR_END:
        errors.append("SOLAR_DAY_HOUR_START는 SOLAR_DAY_HOUR_END보다 작아야 합니다.")
    
    if errors:
        for error in errors:
            logger.error(f"설정 오류: {error}")
        raise ValueError(f"설정 검증 실패: {', '.join(errors)}")
    
    logger.info("✅ RE100 설정 검증 완료")

# 모듈 로드 시 검증 실행
try:
    validate_config()
except Exception as e:
    logger.warning(f"⚠️ 설정 검증 중 오류 발생 (기본값 사용): {str(e)}")

