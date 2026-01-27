"""
배터리 용량 및 충방전 속도 계산기 (한국-독일 ESS 프로젝트 사례 기반)
Battery Energy Storage Systems in Korea and Germany PDF 기반 계산 로직 구현

참고 문헌:
1. Energy Partnership Korea (2024).
   "Battery Energy Storage Systems in Korea and Germany"
   Energy Partnership Korea, 2024.
   URL: https://energypartnership-korea.org/fileadmin/korea/media_elements/Battery_Energy_Storage_Systems_in_Korea_and_Germany.pdf
   - 한국과 독일의 ESS 프로젝트 사례 분석
   - 프로젝트별 설치 용량(MWh) 및 정격출력(MW) 데이터
   - 기술별 특성 및 운영 환경 비교
   - 국가별 ESS 도입 정책 및 기준

2. Samsung SDI (2019).
   "Energy Storage System Battery Business"
   Samsung SDI ESS Brochure, February 2019.
   URL: https://www.samsungsdi.com/upload/ess_brochure/201902_Samsung%20SDI%20ESS_EN.pdf
   - 제품별 용량 및 출력 사양
   - 규모별 제품 라인업

3. 제11차 전력수급기본계획 (2024-2038).
   산업통상자원부 공고 제2025-238호, 2025년 3월 13일.
   - 국가 ESS 확충 계획
   - 지역별 ESS 투입 계획
"""
import logging

logger = logging.getLogger(__name__)

# ============================================================================
# 규모별 기본 용량 (kWh)
# ============================================================================

# 출처: 한국-독일 ESS 프로젝트 사례, Samsung SDI (2019)
# 소규모 (Residential): 10-100 kWh
# 중규모 (Commercial): 100-1,000 kWh
# 대규모 (Utility): 1,000-10,000+ kWh
BASE_CAPACITY_BY_SCALE = {
    'small': 50.0,      # 소규모 (Residential) - 기본값 50 kWh
    'medium': 500.0,    # 중규모 (Commercial) - 기본값 500 kWh
    'large': 5000.0,   # 대규모 (Utility) - 기본값 5,000 kWh
}

# ============================================================================
# 기술별 용량 범위 (kWh)
# ============================================================================

# 출처: 한국-독일 ESS 프로젝트 사례
# 리튬이온: 소규모부터 대규모까지 광범위
# 플로우: 중규모~대규모 중심
# NaS: 대규모 중심
CAPACITY_RANGE_BY_TYPE = {
    'lithium_ion': {'min': 10.0, 'max': 10000.0},      # 10 kWh ~ 10 MWh
    'flow': {'min': 100.0, 'max': 50000.0},            # 100 kWh ~ 50 MWh
    'lead_acid': {'min': 50.0, 'max': 5000.0},        # 50 kWh ~ 5 MWh
    'sodium_sulfur': {'min': 1000.0, 'max': 100000.0}, # 1 MWh ~ 100 MWh
}

# ============================================================================
# 용량 대비 출력 비율 (Energy-to-Power Ratio)
# ============================================================================

# 출처: 한국-독일 ESS 프로젝트 사례
# 한국: 주로 에너지 저장 중심 (1.5:1 ~ 2:1)
# 독일: 주파수 조정 등 전력 중심 (1:1 ~ 1.5:1)
# 일반: 1:1 ~ 4:1 범위
# 계산식: 출력(MW) = 용량(MWh) / 비율
ENERGY_TO_POWER_RATIO = {
    'small': 1.0,      # 소규모: 1:1 (1시간 방전)
    'medium': 1.5,     # 중규모: 1.5:1 (1.5시간 방전)
    'large': 2.0,     # 대규모: 2:1 (2시간 방전)
}

# 기술별 보정 계수
# 리튬이온: 일반적 비율
# 플로우: 장시간 방전 가능 (높은 비율)
# NaS: 장시간 방전 가능 (높은 비율)
ENERGY_TO_POWER_RATIO_BY_TYPE = {
    'lithium_ion': 1.0,      # 기본값
    'flow': 1.2,             # +20% (장시간 방전 특성)
    'lead_acid': 0.9,        # -10% (빠른 방전 특성)
    'sodium_sulfur': 1.3,    # +30% (장시간 방전 특성)
}

# ============================================================================
# C-rate 기반 충방전 속도 계산
# ============================================================================

# 출처: Samsung SDI (2019), 일반 배터리 연구
# C-rate: 용량 대비 충방전 속도
# 1C = 1시간에 완전 충전/방전
# 0.5C = 2시간에 완전 충전/방전
# 2C = 0.5시간에 완전 충전/방전
DEFAULT_C_RATE = {
    'small': 1.0,      # 소규모: 1C (1시간)
    'medium': 1.0,     # 중규모: 1C (1시간)
    'large': 0.5,      # 대규모: 0.5C (2시간, 보수적)
}

def _get_scale_category(capacity_kwh: float = None, scale_category: str = None) -> str:
    """
    규모 카테고리 결정
    
    Args:
        capacity_kwh: 배터리 용량 (kWh), None이면 scale_category 사용
        scale_category: 규모 카테고리 ('small', 'medium', 'large')
    
    Returns:
        'small', 'medium', 'large'
    """
    if scale_category:
        return scale_category
    
    if capacity_kwh is None:
        return 'medium'  # 기본값
    
    if capacity_kwh < 100.0:
        return 'small'  # 소규모 (Residential)
    elif capacity_kwh < 1000.0:
        return 'medium'  # 중규모 (Commercial)
    else:
        return 'large'  # 대규모 (Utility)

def calculate_capacity_kwh(
    scale_category: str = 'medium',
    battery_type: str = 'lithium_ion',
    target_power_mw: float = None
) -> float:
    """
    한국-독일 ESS 프로젝트 사례 기반 capacity_kwh 계산
    
    Args:
        scale_category: 규모 ('small', 'medium', 'large')
        battery_type: 배터리 기술 ('lithium_ion', 'flow', 'lead_acid', 'sodium_sulfur')
        target_power_mw: 목표 출력 (MW), None이면 규모별 기본값 사용
    
    Returns:
        capacity_kwh (kWh)
    
    참고:
        - 한국-독일 ESS 프로젝트 사례 기반
        - 규모별 기본 용량 사용
        - 기술별 용량 범위 제한
        - 목표 출력이 있으면 역산
    """
    # 규모별 기본 용량
    base_capacity = BASE_CAPACITY_BY_SCALE.get(scale_category, 500.0)
    
    # 목표 출력이 있으면 역산
    if target_power_mw is not None:
        ratio = ENERGY_TO_POWER_RATIO.get(scale_category, 1.5)
        type_factor = ENERGY_TO_POWER_RATIO_BY_TYPE.get(battery_type, 1.0)
        calculated_capacity = target_power_mw * 1000 * ratio * type_factor  # MW → kWh
        base_capacity = calculated_capacity
    
    # 기술별 용량 범위 제한
    capacity_range = CAPACITY_RANGE_BY_TYPE.get(battery_type, {'min': 10.0, 'max': 10000.0})
    base_capacity = max(capacity_range['min'], min(capacity_range['max'], base_capacity))
    
    logger.debug(
        f"배터리 용량 계산: 규모={scale_category}, 기술={battery_type}, "
        f"목표출력={target_power_mw}MW, 최종용량={base_capacity:.1f}kWh"
    )
    
    return round(base_capacity, 2)

def calculate_max_charge_discharge_rate_kw(
    capacity_kwh: float,
    battery_type: str = 'lithium_ion',
    scale_category: str = None,
    c_rate: float = None
) -> tuple[float, float]:
    """
    한국-독일 ESS 프로젝트 사례 기반 max_charge_rate_kw, max_discharge_rate_kw 계산
    
    Args:
        capacity_kwh: 배터리 용량 (kWh)
        battery_type: 배터리 기술 ('lithium_ion', 'flow', 'lead_acid', 'sodium_sulfur')
        scale_category: 규모 ('small', 'medium', 'large'), None이면 용량 기반 자동 결정
        c_rate: 충방전 속도 (C-rate), None이면 규모별 기본값 사용
    
    Returns:
        (max_charge_rate_kw, max_discharge_rate_kw) 튜플
    
    참고:
        - 한국-독일 ESS 프로젝트 사례 기반
        - C-rate 기반 계산: 출력(kW) = 용량(kWh) × C-rate
        - 규모별 기본 C-rate 사용
        - 기술별 보정 계수 적용 가능
    """
    # 규모 카테고리 결정
    if scale_category is None:
        scale_category = _get_scale_category(capacity_kwh)
    
    # C-rate 결정
    if c_rate is None:
        c_rate = DEFAULT_C_RATE.get(scale_category, 1.0)
    
    # 기본 출력 계산: 출력(kW) = 용량(kWh) × C-rate
    base_power_kw = capacity_kwh * c_rate
    
    # 기술별 보정 (필요시)
    # 리튬이온: 기본값
    # 플로우: 충방전 속도 제한 가능
    # NaS: 충방전 속도 제한 가능
    power_factor = 1.0  # 기본값
    if battery_type == 'flow':
        power_factor = 0.9  # 플로우 배터리는 충방전 속도 제한 가능
    elif battery_type == 'sodium_sulfur':
        power_factor = 0.8  # NaS 배터리는 충방전 속도 제한 가능
    
    max_charge_rate_kw = base_power_kw * power_factor
    max_discharge_rate_kw = base_power_kw * power_factor
    
    logger.debug(
        f"배터리 충방전 속도 계산: 용량={capacity_kwh:.1f}kWh, 규모={scale_category}, "
        f"C-rate={c_rate}, 기술={battery_type}, "
        f"충전속도={max_charge_rate_kw:.1f}kW, 방전속도={max_discharge_rate_kw:.1f}kW"
    )
    
    return round(max_charge_rate_kw, 2), round(max_discharge_rate_kw, 2)

def get_capacity_and_rates_from_config(battery_config) -> dict:
    """
    BatterySystemConfig 객체에서 용량 및 충방전 속도 가져오기 (계산 또는 고정값)
    
    Args:
        battery_config: BatterySystemConfig 객체
    
    Returns:
        {
            'capacity_kwh': float,
            'max_charge_rate_kw': float,
            'max_discharge_rate_kw': float
        }
    """
    if not battery_config:
        return {
            'capacity_kwh': 1000.0,
            'max_charge_rate_kw': 500.0,
            'max_discharge_rate_kw': 500.0
        }
    
    # 계산 모드 확인 (향후 확장 가능)
    use_calculated = getattr(battery_config, 'use_calculated_capacity', False)
    
    if use_calculated:
        scale_category = getattr(battery_config, 'scale_category', 'medium') or 'medium'
        battery_type = getattr(battery_config, 'battery_type', 'lithium_ion') or 'lithium_ion'
        target_power_mw = getattr(battery_config, 'target_power_mw', None)
        c_rate = getattr(battery_config, 'charge_discharge_rate_c', None)
        
        # 용량 계산
        calculated_capacity = calculate_capacity_kwh(
            scale_category=scale_category,
            battery_type=battery_type,
            target_power_mw=target_power_mw
        )
        
        # 충방전 속도 계산
        max_charge_rate, max_discharge_rate = calculate_max_charge_discharge_rate_kw(
            capacity_kwh=calculated_capacity,
            battery_type=battery_type,
            scale_category=scale_category,
            c_rate=c_rate
        )
        
        logger.info(
            f"한국-독일 ESS 프로젝트 사례 기반 계산: "
            f"용량={calculated_capacity:.1f}kWh, "
            f"충전속도={max_charge_rate:.1f}kW, 방전속도={max_discharge_rate:.1f}kW "
            f"(규모: {scale_category}, 기술: {battery_type})"
        )
        
        return {
            'capacity_kwh': calculated_capacity,
            'max_charge_rate_kw': max_charge_rate,
            'max_discharge_rate_kw': max_discharge_rate
        }
    else:
        # 고정값 사용
        capacity = getattr(battery_config, 'capacity_kwh', 1000.0) or 1000.0
        max_charge_rate = getattr(battery_config, 'max_charge_rate_kw', 500.0) or 500.0
        max_discharge_rate = getattr(battery_config, 'max_discharge_rate_kw', 500.0) or 500.0
        
        logger.info(
            f"고정값 사용: 용량={capacity:.1f}kWh, "
            f"충전속도={max_charge_rate:.1f}kW, 방전속도={max_discharge_rate:.1f}kW"
        )
        
        return {
            'capacity_kwh': capacity,
            'max_charge_rate_kw': max_charge_rate,
            'max_discharge_rate_kw': max_discharge_rate
        }

