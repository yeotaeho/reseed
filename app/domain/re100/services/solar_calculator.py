"""태양광 발전량 계산 서비스"""
import logging
import math
from datetime import datetime
from typing import Dict, Optional

# 설정 파일에서 값 가져오기
try:
    from enums.config import (
        SOLAR_STANDARD_IRRADIANCE,
        SOLAR_PANEL_EFFICIENCY,
        SOLAR_SYSTEM_LOSS,
        SOLAR_DEFAULT_LATITUDE,
        SOLAR_HOUR_ANGLE_DEGREES,
        SOLAR_DECLINATION_ANGLE,
        SOLAR_CLOUD_FACTOR,
        REGION_LATITUDE,
        SKY_CLEAR_REDUCTION,
        SKY_CLOUDY_REDUCTION,
        SKY_OVERCAST_REDUCTION,
        PRECIP_NONE_REDUCTION,
        PRECIP_RAIN_REDUCTION,
        PRECIP_SNOW_REDUCTION,
        PRECIP_SLEET_REDUCTION,
        PRECIP_SHOWER_REDUCTION,
        SOLAR_DAY_START_HOUR,
        SOLAR_DAY_END_HOUR,
        SOLAR_MAX_ALTITUDE_BASE,
        SOLAR_MAX_REDUCTION
    )
except ImportError:
    # 상대 import 시도
    try:
        from ..enums.config import (
            SOLAR_STANDARD_IRRADIANCE,
            SOLAR_PANEL_EFFICIENCY,
            SOLAR_SYSTEM_LOSS,
            SOLAR_DEFAULT_LATITUDE,
            SOLAR_HOUR_ANGLE_DEGREES,
            SOLAR_DECLINATION_ANGLE,
            SOLAR_CLOUD_FACTOR,
            REGION_LATITUDE,
            SKY_CLEAR_REDUCTION,
            SKY_CLOUDY_REDUCTION,
            SKY_OVERCAST_REDUCTION,
            PRECIP_NONE_REDUCTION,
            PRECIP_RAIN_REDUCTION,
            PRECIP_SNOW_REDUCTION,
            PRECIP_SLEET_REDUCTION,
            PRECIP_SHOWER_REDUCTION,
            SOLAR_DAY_START_HOUR,
            SOLAR_DAY_END_HOUR,
            SOLAR_MAX_ALTITUDE_BASE,
            SOLAR_MAX_REDUCTION
        )
    except ImportError:
        # 절대 경로로 import 시도
        import sys
        from pathlib import Path
        current_dir = Path(__file__).parent.parent
        if str(current_dir) not in sys.path:
            sys.path.insert(0, str(current_dir))
        from enums.config import (
            SOLAR_STANDARD_IRRADIANCE,
            SOLAR_PANEL_EFFICIENCY,
            SOLAR_SYSTEM_LOSS,
            SOLAR_DEFAULT_LATITUDE,
            SOLAR_HOUR_ANGLE_DEGREES,
            SOLAR_DECLINATION_ANGLE,
            SOLAR_CLOUD_FACTOR,
            REGION_LATITUDE,
            SKY_CLEAR_REDUCTION,
            SKY_CLOUDY_REDUCTION,
            SKY_OVERCAST_REDUCTION,
            PRECIP_NONE_REDUCTION,
            PRECIP_RAIN_REDUCTION,
            PRECIP_SNOW_REDUCTION,
            PRECIP_SLEET_REDUCTION,
            PRECIP_SHOWER_REDUCTION,
            SOLAR_DAY_START_HOUR,
            SOLAR_DAY_END_HOUR,
            SOLAR_MAX_ALTITUDE_BASE,
            SOLAR_MAX_REDUCTION
        )

logger = logging.getLogger(__name__)

class SolarCalculator:
    """태양광 발전량 계산기"""
    
    # 설정 파일에서 가져온 값들
    STANDARD_IRRADIANCE = SOLAR_STANDARD_IRRADIANCE
    PANEL_EFFICIENCY = SOLAR_PANEL_EFFICIENCY
    SYSTEM_LOSS = SOLAR_SYSTEM_LOSS
    
    @staticmethod
    def calculate_sun_angle(hour: int, latitude: float = None, region: str = None) -> float:
        """
        태양 고도각 근사 계산 (간소화된 모델)
        
        Args:
            hour: 시간 (0-23)
            latitude: 위도 (None이면 region 또는 기본값 사용)
            region: 지역명 (지역별 위도 자동 조회용)
        
        Returns:
            태양 고도각 (도)
        """
        if latitude is None:
            if region:
                # 지역별 위도 조회
                latitude = REGION_LATITUDE.get(region, None)
                if latitude is None:
                    # 부분 매칭 시도
                    for key, lat in REGION_LATITUDE.items():
                        if key in region or region in key:
                            latitude = lat
                            logger.debug(f"지역별 위도 매칭: '{region}' -> '{key}' ({latitude}°)")
                            break
            if latitude is None:
                latitude = SOLAR_DEFAULT_LATITUDE
        
        # 정오(12시)를 기준으로 태양 고도각 계산
        hour_angle = SOLAR_HOUR_ANGLE_DEGREES * (hour - 12)  # 1시간당 회전 각도
        
        # 위도 기반 최대 태양 고도각 (여름 기준)
        max_altitude = SOLAR_MAX_ALTITUDE_BASE - latitude + SOLAR_DECLINATION_ANGLE
        
        # 코사인 함수로 근사
        altitude = max_altitude * math.cos(math.radians(hour_angle))
        
        return max(0, altitude)
    
    @classmethod
    def calculate_efficiency(
        cls,
        irradiance: float,
        hour: int,
        cloud_cover: float = 0.0,
        region: str = None,
        sky_code: int = None,
        pty_code: int = None
    ) -> float:
        """
        태양광 발전 효율 계산 (개선된 구름량 계산)
        
        Args:
            irradiance: 일사량 (W/m²)
            hour: 현재 시간 (0-23)
            cloud_cover: 구름량 (0.0 ~ 1.0, 기상 API에서 가져옴, 하위 호환용)
            region: 지역명 (지역별 위도 자동 조회용)
            sky_code: 하늘상태 코드 (1=맑음, 3=구름많음, 4=흐림, 기상청 API)
            pty_code: 강수형태 코드 (0=없음, 1=비, 2=비/눈, 3=눈, 4=소나기, 기상청 API)
        
        Returns:
            발전 효율 (0.0 ~ 1.0)
        """
        # 야간에는 발전 불가
        if hour < SOLAR_DAY_START_HOUR or hour > SOLAR_DAY_END_HOUR:
            return 0.0
        
        # 일사량 기반 효율
        irradiance_efficiency = irradiance / cls.STANDARD_IRRADIANCE
        
        # 구름량/하늘상태에 따른 감소 (세밀한 계산)
        if sky_code is not None:
            # 기상청 하늘상태 코드 사용 (더 정확)
            if sky_code == 1:  # 맑음
                sky_reduction = SKY_CLEAR_REDUCTION
            elif sky_code == 3:  # 구름많음
                sky_reduction = SKY_CLOUDY_REDUCTION
            elif sky_code == 4:  # 흐림
                sky_reduction = SKY_OVERCAST_REDUCTION
            else:
                sky_reduction = SKY_CLOUDY_REDUCTION  # 기본값
        else:
            # 기존 cloud_cover 사용 (하위 호환)
            sky_reduction = cloud_cover * SOLAR_CLOUD_FACTOR
        
        # 강수형태에 따른 추가 감소
        precip_reduction = 0.0
        if pty_code is not None:
            if pty_code == 0:  # 없음
                precip_reduction = PRECIP_NONE_REDUCTION
            elif pty_code == 1:  # 비
                precip_reduction = PRECIP_RAIN_REDUCTION
            elif pty_code == 2:  # 비/눈
                precip_reduction = PRECIP_SLEET_REDUCTION
            elif pty_code == 3:  # 눈
                precip_reduction = PRECIP_SNOW_REDUCTION
            elif pty_code == 4:  # 소나기
                precip_reduction = PRECIP_SHOWER_REDUCTION
        
        # 종합 구름/강수 영향 (최대 감소율 제한)
        total_reduction = min(SOLAR_MAX_REDUCTION, sky_reduction + precip_reduction)
        cloud_factor = 1.0 - total_reduction
        
        # 태양 고도각에 따른 보정 (지역별 위도 사용)
        sun_angle = cls.calculate_sun_angle(hour, region=region)
        angle_factor = math.sin(math.radians(sun_angle)) if sun_angle > 0 else 0
        
        # 종합 효율
        total_efficiency = irradiance_efficiency * cloud_factor * angle_factor
        
        return min(1.0, max(0.0, total_efficiency))
    
    @classmethod
    def calculate_generation(
        cls,
        installed_capacity_mw: float,
        irradiance: float,
        hour: Optional[int] = None,
        cloud_cover: float = 0.0,
        region: str = None,
        sky_code: int = None,
        pty_code: int = None
    ) -> Dict[str, float]:
        """
        태양광 발전량 계산 (개선된 구름량 계산)
        
        Args:
            installed_capacity_mw: 설비 용량 (MW)
            irradiance: 일사량 (W/m²)
            hour: 시간 (None이면 현재 시간)
            cloud_cover: 구름량 (0.0 ~ 1.0, 하위 호환용)
            region: 지역명 (지역별 위도 자동 조회용)
            sky_code: 하늘상태 코드 (1=맑음, 3=구름많음, 4=흐림, 기상청 API)
            pty_code: 강수형태 코드 (0=없음, 1=비, 2=비/눈, 3=눈, 4=소나기, 기상청 API)
        
        Returns:
            {
                'efficiency': 효율,
                'expected_generation_mw': 예상 발전량 (MW)
            }
        """
        if hour is None:
            hour = datetime.now().hour
        
        efficiency = cls.calculate_efficiency(
            irradiance, hour, cloud_cover, 
            region=region, sky_code=sky_code, pty_code=pty_code
        )
        expected_generation = installed_capacity_mw * efficiency * \
                            cls.PANEL_EFFICIENCY * (1 - cls.SYSTEM_LOSS)
        
        logger.info(
            f"태양광 발전량 계산: 설비용량={installed_capacity_mw}MW, "
            f"일사량={irradiance}W/m², 시간={hour}시, 구름량={cloud_cover:.1%}, "
            f"효율={efficiency:.2%}, 예상발전={expected_generation:.2f}MW"
        )
        
        return {
            'efficiency': efficiency,
            'expected_generation_mw': round(expected_generation, 2)
        }

