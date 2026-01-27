"""
배터리 사이클 저하 비용 계산기 (KEEI 보고서 기반)
에너지저장시스템(ESS) 수요 관리 효과분석 및 시장조성 방안 연구 기반 계산 로직 구현

참고 문헌:
1. KEEI (2014).
   "에너지저장시스템(ESS) 수요 관리 효과분석 및 시장조성 방안 연구"
   기본연구보고서 14-23, 에너지경제연구원, 2014년 11월.
   URL: https://www.keei.re.kr/pdfOpen.es?bid=0001&list_no=81686&seq=1
   - ESS 수요 관리 효과 분석
   - ESS 보급 활성화를 위한 제도적, 경제적, 정책적 측면 검토
   - 초기 투자비용 부담 해소 방안
   - ESS 활용 분야별 경제성 분석
   - 규모별, 기술별 비용 데이터

2. Samsung SDI (2019).
   "Energy Storage System Battery Business"
   Samsung SDI ESS Brochure, February 2019.
   URL: https://www.samsungsdi.com/upload/ess_brochure/201902_Samsung%20SDI%20ESS_EN.pdf
   - 리튬이온 배터리 수명: 6,000 사이클 @ SOH 80% (연속 1C/1C)
   - 제품별 사양 및 수명 데이터

3. KEEI (2016).
   "열병합발전에서 ESS 설치의 경제성 분석 연구"
   정책 이슈페이퍼 16-20, 에너지경제연구원.
   URL: https://www.keei.re.kr/keei/download/KIP1620.pdf
   - 리튬이온전지 기반 ESS 경제성 분석
   - LCOS (Levelized Cost of Storage) 데이터
   - 차익거래, 용량요금, 주파수조정예비력 참여 시나리오

4. Energy Partnership Korea (2024).
   "Battery Energy Storage Systems in Korea and Germany"
   Energy Partnership Korea, 2024.
   URL: https://energypartnership-korea.org/fileadmin/korea/media_elements/Battery_Energy_Storage_Systems_in_Korea_and_Germany.pdf
   - 한국과 독일의 ESS 프로젝트 사례 분석
   - 프로젝트별 비용 데이터
"""
import logging

logger = logging.getLogger(__name__)

# ============================================================================
# 규모별 기본 초기 투자 비용 (원/kWh)
# ============================================================================

# 출처: KEEI (2014), 일반 ESS 시장 데이터
# 소규모: 높은 단가 (소량 생산)
# 중규모: 표준 단가
# 대규모: 낮은 단가 (대량 구매)
BASE_COST_PER_KWH = {
    'small': 2000000.0,   # 소규모: 200만원/kWh
    'medium': 1500000.0,   # 중규모: 150만원/kWh
    'large': 1200000.0,    # 대규모: 120만원/kWh
}

# ============================================================================
# 기술별 초기 투자 비용 보정 계수
# ============================================================================

# 출처: KEEI (2014), 일반 ESS 시장 데이터
# 리튬이온: 표준 비용
# 플로우: 높은 비용 (장수명 특성)
# 납축: 낮은 비용 (기존 기술)
# NaS: 높은 비용 (대규모 특화)
COST_FACTOR_BY_TYPE = {
    'lithium_ion': 1.0,      # 기본값
    'flow': 1.3,             # +30% (장수명 특성)
    'lead_acid': 0.6,        # -40% (기존 기술, 낮은 비용)
    'sodium_sulfur': 1.5,    # +50% (대규모 특화, 높은 비용)
}

# ============================================================================
# 기술별 총 사이클 수명
# ============================================================================

# 출처: Samsung SDI (2019), 일반 배터리 연구
# 리튬이온: 6,000 사이클 @ SOH 80%
# 플로우: 장수명 (10,000+ 사이클)
# 납축: 짧은 수명 (1,000-2,000 사이클)
# NaS: 중장수명 (4,000-6,000 사이클)
TOTAL_CYCLE_LIFE_BY_TYPE = {
    'lithium_ion': 6000,      # Samsung SDI: 6,000 사이클 @ SOH 80%
    'flow': 10000,            # 플로우 배터리: 장수명 특성
    'lead_acid': 1500,        # 납축 배터리: 짧은 수명
    'sodium_sulfur': 5000,   # 나트륨-황 배터리: 중장수명
}

# ============================================================================
# 교체 비용 비율 (초기 투자 대비)
# ============================================================================

# 출처: KEEI (2014), 일반 ESS 운영 데이터
# 교체 비용은 일반적으로 초기 투자 비용의 60-80%
# 배터리 팩만 교체하는 경우와 전체 시스템 교체의 차이
REPLACEMENT_COST_RATIO = {
    'small': 0.7,    # 소규모: 70% (전체 교체 가능성 높음)
    'medium': 0.65,  # 중규모: 65% (배터리 팩 교체 중심)
    'large': 0.6,    # 대규모: 60% (배터리 팩 교체 중심)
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

def calculate_cycle_degradation_cost(
    capacity_kwh: float = 1000.0,
    battery_type: str = 'lithium_ion',
    scale_category: str = None,
    initial_investment_cost: float = None,
    replacement_cost: float = None,
    total_cycle_life: int = None
) -> float:
    """
    KEEI 보고서 기반 cycle_degradation_cost 계산
    
    계산식:
    cycle_degradation_cost = (초기 투자 비용 + 교체 비용) / 총 사이클 수
    
    Args:
        capacity_kwh: 배터리 용량 (kWh), 기본값 1000.0
        battery_type: 배터리 기술 ('lithium_ion', 'flow', 'lead_acid', 'sodium_sulfur')
        scale_category: 규모 ('small', 'medium', 'large'), None이면 용량 기반 자동 결정
        initial_investment_cost: 초기 투자 비용 (원), None이면 규모별/기술별 기본값 사용
        replacement_cost: 교체 비용 (원), None이면 초기 투자 비용 기반 계산
        total_cycle_life: 총 사이클 수명, None이면 기술별 기본값 사용
    
    Returns:
        cycle_degradation_cost (원/사이클)
    
    참고:
        - KEEI (2014): ESS 경제성 분석 방법론
        - Samsung SDI (2019): 리튬이온 배터리 수명 데이터 (6,000 사이클)
        - 규모별, 기술별 비용 차이 반영
    """
    # 규모 카테고리 결정
    if scale_category is None:
        scale_category = _get_scale_category(capacity_kwh)
    
    # 초기 투자 비용 계산
    if initial_investment_cost is None:
        base_cost_per_kwh = BASE_COST_PER_KWH.get(scale_category, 1500000.0)
        type_factor = COST_FACTOR_BY_TYPE.get(battery_type, 1.0)
        initial_investment_cost = capacity_kwh * base_cost_per_kwh * type_factor
    
    # 교체 비용 계산
    if replacement_cost is None:
        replacement_ratio = REPLACEMENT_COST_RATIO.get(scale_category, 0.65)
        replacement_cost = initial_investment_cost * replacement_ratio
    
    # 총 사이클 수명 결정
    if total_cycle_life is None:
        total_cycle_life = TOTAL_CYCLE_LIFE_BY_TYPE.get(battery_type, 6000)
    
    # 사이클당 비용 계산
    total_cost = initial_investment_cost + replacement_cost
    cycle_degradation_cost = total_cost / total_cycle_life
    
    logger.debug(
        f"배터리 사이클 저하 비용 계산: 용량={capacity_kwh:.1f}kWh, 규모={scale_category}, "
        f"기술={battery_type}, 초기투자={initial_investment_cost:,.0f}원, "
        f"교체비용={replacement_cost:,.0f}원, 총사이클={total_cycle_life}, "
        f"사이클당비용={cycle_degradation_cost:.2f}원/사이클"
    )
    
    return round(cycle_degradation_cost, 2)

def get_cycle_degradation_cost_from_config(battery_config) -> float:
    """
    BatterySystemConfig 객체에서 cycle_degradation_cost 가져오기 (계산 또는 고정값)
    
    Args:
        battery_config: BatterySystemConfig 객체
    
    Returns:
        cycle_degradation_cost (원/사이클)
    """
    if not battery_config:
        return 100.0  # 기본값
    
    # 계산 모드 확인
    use_calculated = getattr(battery_config, 'use_calculated_cycle_cost', False)
    
    if use_calculated:
        capacity = getattr(battery_config, 'capacity_kwh', 1000.0) or 1000.0
        battery_type = getattr(battery_config, 'battery_type', 'lithium_ion') or 'lithium_ion'
        scale_category = getattr(battery_config, 'scale_category', None)
        initial_investment = getattr(battery_config, 'initial_investment_cost', None)
        replacement_cost = getattr(battery_config, 'replacement_cost', None)
        total_cycle_life = getattr(battery_config, 'total_cycle_life', None)
        
        calculated_cost = calculate_cycle_degradation_cost(
            capacity_kwh=capacity,
            battery_type=battery_type,
            scale_category=scale_category,
            initial_investment_cost=initial_investment,
            replacement_cost=replacement_cost,
            total_cycle_life=total_cycle_life
        )
        
        logger.info(
            f"KEEI 보고서 기반 계산 배터리 사이클 저하 비용: {calculated_cost:.2f}원/사이클 "
            f"(용량: {capacity:.1f}kWh, 규모: {scale_category or 'auto'}, 기술: {battery_type})"
        )
        return calculated_cost
    else:
        # 고정값 사용
        fixed_cost = getattr(battery_config, 'cycle_degradation_cost', 100.0) or 100.0
        logger.info(f"고정값 배터리 사이클 저하 비용 사용: {fixed_cost:.2f}원/사이클")
        return fixed_cost

