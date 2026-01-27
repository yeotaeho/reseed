"""풍력 발전량 계산 서비스"""
import logging
from typing import Dict

# 설정 파일에서 값 가져오기
try:
    from enums.config import (
        WIND_CUT_IN_SPEED,
        WIND_RATED_SPEED,
        WIND_CUT_OUT_SPEED
    )
except ImportError:
    # 상대 import 시도
    try:
        from ..enums.config import (
            WIND_CUT_IN_SPEED,
            WIND_RATED_SPEED,
            WIND_CUT_OUT_SPEED
        )
    except ImportError:
        # 절대 경로로 import 시도
        import sys
        from pathlib import Path
        current_dir = Path(__file__).parent.parent
        if str(current_dir) not in sys.path:
            sys.path.insert(0, str(current_dir))
        from enums.config import (
            WIND_CUT_IN_SPEED,
            WIND_RATED_SPEED,
            WIND_CUT_OUT_SPEED
        )

logger = logging.getLogger(__name__)

class WindCalculator:
    """풍력 발전량 계산기"""
    
    # 설정 파일에서 가져온 값들
    CUT_IN_SPEED = WIND_CUT_IN_SPEED
    RATED_SPEED = WIND_RATED_SPEED
    CUT_OUT_SPEED = WIND_CUT_OUT_SPEED
    
    @staticmethod
    def calculate_efficiency(wind_speed: float) -> float:
        """
        풍속에 따른 발전 효율 계산
        
        Args:
            wind_speed: 풍속 (m/s)
        
        Returns:
            발전 효율 (0.0 ~ 1.0)
        """
        if wind_speed < WindCalculator.CUT_IN_SPEED:
            return 0.0
        
        if wind_speed > WindCalculator.CUT_OUT_SPEED:
            logger.warning(f"풍속이 너무 강함 ({wind_speed} m/s), 안전을 위해 발전 중단")
            return 0.0
        
        if wind_speed >= WindCalculator.RATED_SPEED:
            return 1.0
        
        # 선형 보간 (실제는 3차 곡선이지만 단순화)
        efficiency = (wind_speed - WindCalculator.CUT_IN_SPEED) / \
                    (WindCalculator.RATED_SPEED - WindCalculator.CUT_IN_SPEED)
        
        return min(1.0, max(0.0, efficiency))
    
    @classmethod
    def calculate_generation(
        cls,
        installed_capacity_mw: float,
        wind_speed: float
    ) -> Dict[str, float]:
        """
        풍력 발전량 계산
        
        Args:
            installed_capacity_mw: 설비 용량 (MW)
            wind_speed: 풍속 (m/s)
        
        Returns:
            {
                'efficiency': 효율,
                'expected_generation_mw': 예상 발전량 (MW)
            }
        """
        efficiency = cls.calculate_efficiency(wind_speed)
        expected_generation = installed_capacity_mw * efficiency
        
        logger.info(
            f"풍력 발전량 계산: 설비용량={installed_capacity_mw}MW, "
            f"풍속={wind_speed}m/s, 효율={efficiency:.2%}, "
            f"예상발전={expected_generation:.2f}MW"
        )
        
        return {
            'efficiency': efficiency,
            'expected_generation_mw': round(expected_generation, 2)
        }

