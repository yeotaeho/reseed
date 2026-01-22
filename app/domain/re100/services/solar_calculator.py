"""태양광 발전량 계산 서비스"""
import logging
import math
from datetime import datetime
from typing import Dict, Optional

logger = logging.getLogger(__name__)

class SolarCalculator:
    """태양광 발전량 계산기"""
    
    # 태양광 발전 파라미터
    STANDARD_IRRADIANCE = 1000  # W/m² - 표준 일사량
    PANEL_EFFICIENCY = 0.20  # 20% - 일반적인 태양광 패널 효율
    SYSTEM_LOSS = 0.15  # 15% - 시스템 손실 (인버터, 케이블 등)
    
    @staticmethod
    def calculate_sun_angle(hour: int, latitude: float = 37.5) -> float:
        """
        태양 고도각 근사 계산 (간소화된 모델)
        
        Args:
            hour: 시간 (0-23)
            latitude: 위도 (기본값: 서울 37.5°)
        
        Returns:
            태양 고도각 (도)
        """
        # 정오(12시)를 기준으로 태양 고도각 계산
        hour_angle = 15 * (hour - 12)  # 1시간당 15도 회전
        
        # 위도 기반 최대 태양 고도각 (여름 기준)
        max_altitude = 90 - latitude + 23.5
        
        # 코사인 함수로 근사
        altitude = max_altitude * math.cos(math.radians(hour_angle))
        
        return max(0, altitude)
    
    @classmethod
    def calculate_efficiency(
        cls,
        irradiance: float,
        hour: int,
        cloud_cover: float = 0.0
    ) -> float:
        """
        태양광 발전 효율 계산
        
        Args:
            irradiance: 일사량 (W/m²)
            hour: 현재 시간 (0-23)
            cloud_cover: 구름량 (0.0 ~ 1.0, 기상 API에서 가져옴)
        
        Returns:
            발전 효율 (0.0 ~ 1.0)
        """
        # 야간에는 발전 불가
        if hour < 6 or hour > 18:
            return 0.0
        
        # 일사량 기반 효율
        irradiance_efficiency = irradiance / cls.STANDARD_IRRADIANCE
        
        # 구름량에 따른 감소
        cloud_factor = 1.0 - (cloud_cover * 0.7)  # 구름 70% 영향
        
        # 태양 고도각에 따른 보정
        sun_angle = cls.calculate_sun_angle(hour)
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
        cloud_cover: float = 0.0
    ) -> Dict[str, float]:
        """
        태양광 발전량 계산
        
        Args:
            installed_capacity_mw: 설비 용량 (MW)
            irradiance: 일사량 (W/m²)
            hour: 시간 (None이면 현재 시간)
            cloud_cover: 구름량 (0.0 ~ 1.0)
        
        Returns:
            {
                'efficiency': 효율,
                'expected_generation_mw': 예상 발전량 (MW)
            }
        """
        if hour is None:
            hour = datetime.now().hour
        
        efficiency = cls.calculate_efficiency(irradiance, hour, cloud_cover)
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

