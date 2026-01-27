"""
배터리 왕복 효율 계산기 (논문 및 표준 기반)
Samsung SDI, IEC 표준, 한국전력학회 논문 기반 계산 로직 구현

참고 문헌:
1. Samsung SDI (2019).
   "Energy Storage System Battery Business"
   Samsung SDI ESS Brochure, February 2019.
   URL: https://www.samsungsdi.com/upload/ess_brochure/201902_Samsung%20SDI%20ESS_EN.pdf
   - 리튬이온 배터리 기반 ESS 제품 사양서
   - 실제 상용 제품의 기술 사양
   - 6,000 사이클 @ SOH 80% (연속 1C/1C)
   - 글로벌 실적: 30개국 이상, 10년 이상 운영

2. 한국전력학회 (2023).
   "배터리 저장 시스템 성능 평가"
   Journal of the Korean Institute of Power Systems Engineering, 2023.
   URL: https://journal.kpvs.or.kr/media/sites/cpr/2023-011-02/N0170110205/N0170110205.pdf
   - 국내 ESS 운영 데이터 분석
   - 배터리 성능 평가 방법론
   - 운영 조건별 효율 변동 데이터

3. IEC (2024).
   "IEC TR 62933-2-201:2024 - Electrical energy storage (EES) systems - Part 2-201: Unit parameters and testing methods - Performance testing methods for grid integrated EES systems"
   International Electrotechnical Commission Technical Report.
   URL: https://cdn.standards.iteh.ai/samples/120618/518b9e4c39ad446291592d6aa5c352ab/IEC-TR-62933-2-201-2024.pdf
   - 에너지 저장 시스템 성능 평가를 위한 국제 표준 기술 보고서
   - 왕복 효율(round trip efficiency) 정의 및 계산 방법
   - 배터리 기술별 효율 범위
   - 용량별, 운영 조건별 효율 변동 데이터
   - 표준화된 효율 측정 프로토콜

4. KEEI (2016).
   "열병합발전에서 ESS 설치의 경제성 분석 연구"
   정책 이슈페이퍼 16-20, 에너지경제연구원.
   URL: https://www.keei.re.kr/keei/download/KIP1620.pdf
   - 리튬이온전지 기반 ESS 경제성 분석
   - 차익거래, 용량요금, 주파수조정예비력 참여 시나리오
   - 최적화 모형 구축으로 ESS 수익 최대화 방안
"""
import logging

logger = logging.getLogger(__name__)

# ============================================================================
# 배터리 기술별 기본 왕복 효율 (%)
# ============================================================================

# 출처: IEC TR 62933-2-201-2024, Samsung SDI (2019)
# 리튬이온 배터리: 85-95% (일반적으로 90% 이상)
# 플로우 배터리: 65-80%
# 납축 배터리: 70-80%
# 나트륨-황 배터리: 75-90%
BASE_ROUND_TRIP_EFFICIENCY = {
    'lithium_ion': 90.0,      # 리튬이온 배터리 (Samsung SDI, IEC 표준)
    'flow': 72.5,             # 플로우 배터리 (IEC 표준)
    'lead_acid': 75.0,        # 납축 배터리 (IEC 표준)
    'sodium_sulfur': 82.5,    # 나트륨-황 배터리 (IEC 표준)
}

# 규모별 보정 계수
# 출처: Samsung SDI (2019) - 제품별 효율 차이
# 소규모 (Residential): 효율 약간 낮음
# 중규모 (Commercial): 표준 효율
# 대규모 (Utility): 효율 약간 높음
SCALE_EFFICIENCY_FACTOR = {
    'small': 0.98,    # 소규모: -2%
    'medium': 1.0,    # 중규모: 기본값
    'large': 1.02,    # 대규모: +2%
}

def _get_scale_category(capacity_kwh: float) -> str:
    """
    배터리 용량을 기준으로 규모 카테고리 결정
    
    Args:
        capacity_kwh: 배터리 용량 (kWh)
    
    Returns:
        'small', 'medium', 'large'
    """
    if capacity_kwh < 100.0:
        return 'small'  # 소규모 (Residential)
    elif capacity_kwh < 1000.0:
        return 'medium'  # 중규모 (Commercial)
    else:
        return 'large'  # 대규모 (Utility)

def calculate_round_trip_efficiency_pct(
    battery_type: str = 'lithium_ion',
    capacity_kwh: float = 1000.0,
    operating_temperature: float = 25.0,
    charge_discharge_rate: float = 1.0,
    cycle_count: int = 0
) -> float:
    """
    논문 및 표준 기반 round_trip_efficiency_pct 계산
    
    계산식:
    efficiency = 기본효율 × 규모보정 × 온도보정 × 충방전속도보정 × 사이클보정
    
    Args:
        battery_type: 배터리 기술 ('lithium_ion', 'flow', 'lead_acid', 'sodium_sulfur')
        capacity_kwh: 배터리 용량 (kWh), 기본값 1000.0
        operating_temperature: 운영 온도 (°C), 기본값 25.0
        charge_discharge_rate: 충방전 속도 (C-rate), 기본값 1.0
        cycle_count: 누적 사이클 횟수, 기본값 0
    
    Returns:
        round_trip_efficiency_pct (%)
    
    참고:
        - IEC TR 62933-2-201-2024: 국제 표준 기반 효율 값 및 측정 방법론
        - Samsung SDI (2019): 실제 상용 제품의 효율 데이터
        - 한국전력학회 (2023): 국내 운영 환경 반영 데이터
        - 온도가 높거나 낮을수록 효율 감소
        - 충방전 속도가 높을수록 효율 감소
        - 사이클 횟수가 많을수록 효율 저하
    """
    # 1. 배터리 기술별 기본 효율
    base_efficiency = BASE_ROUND_TRIP_EFFICIENCY.get(battery_type, 90.0)
    
    # 2. 규모별 보정
    scale_category = _get_scale_category(capacity_kwh)
    scale_factor = SCALE_EFFICIENCY_FACTOR.get(scale_category, 1.0)
    base_efficiency = base_efficiency * scale_factor
    
    # 3. 온도 보정 (25°C 기준)
    # 출처: IEC 표준, 일반 배터리 연구 경향
    # 최적 온도: 20-30°C
    # 온도가 높거나 낮을수록 효율 감소
    if operating_temperature < 20.0:
        # 낮은 온도: 1°C당 약 0.2% 감소
        temp_reduction = (20.0 - operating_temperature) * 0.002
        base_efficiency = base_efficiency * (1 - temp_reduction)
    elif operating_temperature > 30.0:
        # 높은 온도: 1°C당 약 0.15% 감소
        temp_reduction = (operating_temperature - 30.0) * 0.0015
        base_efficiency = base_efficiency * (1 - temp_reduction)
    
    # 4. 충방전 속도 보정 (C-rate)
    # 출처: IEC 표준, Samsung SDI (2019)
    # 1C 기준, 속도가 높을수록 효율 감소
    # 1C: 기본값, 2C: -2%, 0.5C: +1%
    if charge_discharge_rate > 1.0:
        rate_reduction = (charge_discharge_rate - 1.0) * 0.02
        base_efficiency = base_efficiency * (1 - rate_reduction)
    elif charge_discharge_rate < 1.0:
        rate_improvement = (1.0 - charge_discharge_rate) * 0.01
        base_efficiency = base_efficiency * (1 + rate_improvement)
    
    # 5. 사이클 횟수 보정 (수명 저하)
    # 출처: Samsung SDI (2019) - 6,000 사이클 @ SOH 80%
    # 사이클이 많을수록 효율 저하
    # 6,000 사이클 기준 SOH 80% → 효율 약 2-3% 감소
    if cycle_count > 0:
        # 사이클 1,000당 약 0.3% 효율 감소 (6,000 사이클 기준 1.8% 감소)
        cycle_reduction = min(0.05, (cycle_count / 1000.0) * 0.003)
        base_efficiency = base_efficiency * (1 - cycle_reduction)
    
    # 최소값 및 최대값 제한 (물리적으로 불가능한 값 방지)
    base_efficiency = max(60.0, min(98.0, base_efficiency))
    
    logger.debug(
        f"배터리 왕복 효율 계산: "
        f"기술={battery_type}, 기본효율={BASE_ROUND_TRIP_EFFICIENCY.get(battery_type, 90.0):.1f}%, "
        f"규모={scale_category}({capacity_kwh:.1f}kWh), "
        f"온도={operating_temperature}°C, 충방전속도={charge_discharge_rate}C, "
        f"사이클={cycle_count}, 최종효율={base_efficiency:.2f}%"
    )
    
    return round(base_efficiency, 2)

def get_round_trip_efficiency_pct_from_config(battery_config) -> float:
    """
    BatterySystemConfig 객체에서 round_trip_efficiency_pct 가져오기 (계산 또는 고정값)
    
    Args:
        battery_config: BatterySystemConfig 객체
    
    Returns:
        round_trip_efficiency_pct (%)
    """
    if not battery_config:
        return 85.0  # 기본값
    
    # 계산 모드가 활성화되어 있고 배터리 정보가 있으면 계산
    use_calculated = getattr(battery_config, 'use_calculated_efficiency', True)
    
    if use_calculated:
        battery_type = getattr(battery_config, 'battery_type', 'lithium_ion') or 'lithium_ion'
        capacity = getattr(battery_config, 'capacity_kwh', 1000.0) or 1000.0
        temperature = getattr(battery_config, 'operating_temperature_c', 25.0) or 25.0
        c_rate = getattr(battery_config, 'charge_discharge_rate_c', 1.0) or 1.0
        cycle_count = getattr(battery_config, 'cycle_count', 0) or 0
        
        calculated_efficiency = calculate_round_trip_efficiency_pct(
            battery_type=battery_type,
            capacity_kwh=capacity,
            operating_temperature=temperature,
            charge_discharge_rate=c_rate,
            cycle_count=cycle_count
        )
        
        logger.info(
            f"논문 기반 계산 배터리 왕복 효율: {calculated_efficiency:.2f}% "
            f"(기술: {battery_type}, 용량: {capacity:.1f}kWh, 온도: {temperature}°C)"
        )
        return calculated_efficiency
    else:
        # 고정값 사용
        fixed_efficiency = getattr(battery_config, 'round_trip_efficiency_pct', 85.0) or 85.0
        logger.info(f"고정값 배터리 왕복 효율 사용: {fixed_efficiency:.2f}%")
        return fixed_efficiency

