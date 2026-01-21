// Optimization Agent 의사결정 로직

// Optimization Agent 입력값
export interface OptimizationInput {
  // 에너지·시장 입력
  SMP: number; // 원/kWh (전력 판매 가격)
  SurplusPower: number; // kWh (잉여 전력량)
  ForecastSurplus: number; // h (향후 잉여 지속 시간)
  
  // 수소 관련
  H2_ConversionEfficiency: number; // kg/kWh
  H2_Price: number; // 원/kg
  H2_StorageLevel: number; // % (수소 저장 수준)
  H2_StorageCapacity: number; // kg (수소 저장 용량)
  
  // 바이오차 관련
  BiomassAvailable: boolean; // 바이오매스 가용 여부
  Biochar_ConversionRate: number; // % (바이오차 전환율)
  CarbonRemovalFactor: number; // tCO₂/ton (탄소 제거 계수)
  CarbonCreditPrice: number; // 원/tCO₂ (탄소 크레딧 단가)
  Biochar_OperatingCost: number; // 원/ton (바이오차 운영 비용)
  
  // 배터리 저장
  Battery_SOC: number; // % (배터리 충전 상태)
  Battery_Capacity: number; // kWh (배터리 용량)
  Battery_RoundTripEfficiency: number; // % (배터리 왕복 효율)
  ExpectedFutureSMP: number; // 원/kWh (예상 미래 SMP)
}

// 옵션별 가치
export interface OptionValue {
  sell: number;
  hydrogen: number;
  biochar: number;
  storage: number;
}

// 옵션별 점수 (탄소 가중치 포함)
export interface OptionScore {
  sell: number;
  hydrogen: number;
  biochar: number;
  storage: number;
}

// 탄소 영향
export interface CarbonImpact {
  sell: number; // 전력 판매는 탄소 영향 없음
  hydrogen: number; // 간접 감축
  biochar: number; // 영구 제거
  storage: number; // 탄소 영향 없음
}

// Optimization Agent 출력
export interface OptimizationDecision {
  decision: {
    sell: number; // 0.0 ~ 1.0 (비율)
    hydrogen: number;
    biochar: number;
    storage: number;
  };
  reason_codes: string[]; // 결정 이유 코드
  scores: OptionScore; // 각 옵션별 점수
  values: OptionValue; // 각 옵션별 가치
}

// ① 전력 판매 가치 계산
export const calculateSellValue = (
  SurplusPower: number,
  SMP: number
): number => {
  return SurplusPower * SMP;
};

// ② 그린수소 생산 가치 계산
export const calculateHydrogenValue = (
  SurplusPower: number,
  H2_ConversionEfficiency: number,
  H2_Price: number,
  H2_StorageLevel: number
): number => {
  // 제약 조건: 저장 포화 시 선택 불가
  if (H2_StorageLevel >= 90) {
    return -Infinity;
  }
  
  const H2_Produced = SurplusPower * H2_ConversionEfficiency;
  return H2_Produced * H2_Price;
};

// ③ 바이오차 생산 가치 계산
export const calculateBiocharValue = (
  BiomassAvailable: boolean,
  SurplusPower: number, // 전력 기반 처리 가능량 계산용
  Biochar_ConversionRate: number,
  CarbonRemovalFactor: number,
  CarbonCreditPrice: number,
  Biochar_OperatingCost: number,
  powerAssistRequired: number = 50 // kWh/ton (전력 보조 투입량)
): number => {
  // 제약 조건: 바이오매스 없으면 선택 불가
  if (!BiomassAvailable) {
    return -Infinity;
  }
  
  // 실제 처리 가능량 계산 (간소화: 잉여전력 기반)
  const powerBasedCapacity = (SurplusPower / powerAssistRequired) * 1000; // ton
  const biocharInput = powerBasedCapacity; // 간소화
  const Biochar_Output = (biocharInput * Biochar_ConversionRate) / 100;
  const CO2_Removed = Biochar_Output * CarbonRemovalFactor;
  
  const carbonCreditValue = CO2_Removed * CarbonCreditPrice;
  const operatingCost = Biochar_Output * Biochar_OperatingCost;
  
  return carbonCreditValue - operatingCost;
};

// ④ 배터리 저장 가치 계산
export const calculateStorageValue = (
  SurplusPower: number,
  SMP: number,
  ExpectedFutureSMP: number,
  Battery_RoundTripEfficiency: number,
  Battery_SOC: number
): number => {
  // 제약 조건: 배터리 포화 시 선택 불가
  if (Battery_SOC >= 95) {
    return -Infinity;
  }
  
  const FutureValue = ExpectedFutureSMP * (Battery_RoundTripEfficiency / 100);
  return (FutureValue - SMP) * SurplusPower;
};

// 탄소 영향 계산
export const calculateCarbonImpact = (
  SurplusPower: number,
  H2_ConversionEfficiency: number,
  BiomassAvailable: boolean,
  Biochar_ConversionRate: number,
  CarbonRemovalFactor: number,
  powerAssistRequired: number = 50
): CarbonImpact => {
  // 전력 판매: 탄소 영향 없음
  const sell = 0;
  
  // 수소: 간접 감축 (회색 수소 대비)
  const H2_Produced = SurplusPower * H2_ConversionEfficiency;
  const hydrogen = H2_Produced * 10 / 1000; // kg → tCO₂ (회색 수소 1kg = 10kg CO₂)
  
  // 바이오차: 영구 제거
  let biochar = 0;
  if (BiomassAvailable) {
    const powerBasedCapacity = (SurplusPower / powerAssistRequired) * 1000; // ton
    const Biochar_Output = (powerBasedCapacity * Biochar_ConversionRate) / 100;
    biochar = Biochar_Output * CarbonRemovalFactor;
  }
  
  // 배터리: 탄소 영향 없음
  const storage = 0;
  
  return { sell, hydrogen, biochar, storage };
};

// Optimization Agent 최종 결정
export const optimizeDecision = (
  input: OptimizationInput,
  carbonWeight: number = 100000 // α (탄소 가중치, 원/tCO₂)
): OptimizationDecision => {
  // 1단계: 각 옵션별 경제 가치 계산
  const valueSell = calculateSellValue(input.SurplusPower, input.SMP);
  const valueHydrogen = calculateHydrogenValue(
    input.SurplusPower,
    input.H2_ConversionEfficiency,
    input.H2_Price,
    input.H2_StorageLevel
  );
  const valueBiochar = calculateBiocharValue(
    input.BiomassAvailable,
    input.SurplusPower,
    input.Biochar_ConversionRate,
    input.CarbonRemovalFactor,
    input.CarbonCreditPrice,
    input.Biochar_OperatingCost
  );
  const valueStorage = calculateStorageValue(
    input.SurplusPower,
    input.SMP,
    input.ExpectedFutureSMP,
    input.Battery_RoundTripEfficiency,
    input.Battery_SOC
  );
  
  const values: OptionValue = {
    sell: valueSell,
    hydrogen: valueHydrogen,
    biochar: valueBiochar,
    storage: valueStorage,
  };
  
  // 2단계: 탄소 영향 계산
  const carbonImpact = calculateCarbonImpact(
    input.SurplusPower,
    input.H2_ConversionEfficiency,
    input.BiomassAvailable,
    input.Biochar_ConversionRate,
    input.CarbonRemovalFactor
  );
  
  // 3단계: 탄소 가중치 적용하여 총 점수 계산
  const scores: OptionScore = {
    sell: valueSell + carbonWeight * carbonImpact.sell,
    hydrogen: valueHydrogen + carbonWeight * carbonImpact.hydrogen,
    biochar: valueBiochar + carbonWeight * carbonImpact.biochar,
    storage: valueStorage + carbonWeight * carbonImpact.storage,
  };
  
  // 4단계: 선택 불가 옵션 제거 (점수가 -Infinity인 경우)
  const validOptions = Object.entries(scores).filter(
    ([_, score]) => score !== -Infinity
  );
  
  if (validOptions.length === 0) {
    // 모든 옵션이 불가능한 경우 기본값
    return {
      decision: { sell: 1.0, hydrogen: 0, biochar: 0, storage: 0 },
      reason_codes: ['NO_VALID_OPTIONS'],
      scores,
      values,
    };
  }
  
  // 5단계: 최고 점수 옵션 찾기
  const maxScore = Math.max(...validOptions.map(([_, score]) => score));
  const bestOption = validOptions.find(([_, score]) => score === maxScore)?.[0];
  
  // 6단계: 분할 결정 (점수가 근접한 경우)
  const threshold = maxScore * 0.95; // 5% 이내 차이
  const closeOptions = validOptions.filter(
    ([_, score]) => score >= threshold
  );
  
  let decision: { sell: number; hydrogen: number; biochar: number; storage: number };
  const reason_codes: string[] = [];
  
  if (closeOptions.length === 1) {
    // 단일 선택
    decision = { sell: 0, hydrogen: 0, biochar: 0, storage: 0 };
    decision[bestOption as keyof typeof decision] = 1.0;
    
    if (bestOption === 'sell') reason_codes.push('HIGH_SMP');
    if (bestOption === 'hydrogen') reason_codes.push('HIGH_H2_VALUE', 'H2_STORAGE_AVAILABLE');
    if (bestOption === 'biochar') reason_codes.push('HIGH_CARBON_VALUE', 'BIOMASS_AVAILABLE');
    if (bestOption === 'storage') reason_codes.push('HIGH_FUTURE_SMP', 'BATTERY_CAPACITY_AVAILABLE');
  } else {
    // 분할 결정 (2개 이상 점수 근접)
    const totalScore = closeOptions.reduce((sum, [_, score]) => sum + score, 0);
    decision = { sell: 0, hydrogen: 0, biochar: 0, storage: 0 };
    
    closeOptions.forEach(([option, score]) => {
      const ratio = score / totalScore;
      decision[option as keyof typeof decision] = Math.round(ratio * 100) / 100;
    });
    
    if (decision.hydrogen > 0 && decision.biochar > 0) {
      reason_codes.push('BALANCED_OPTIMIZATION', 'HIGH_CARBON_VALUE');
    }
    if (input.SMP < 100) reason_codes.push('LOW_SMP');
    if (input.BiomassAvailable) reason_codes.push('BIOMASS_AVAILABLE');
  }
  
  return {
    decision,
    reason_codes,
    scores,
    values,
  };
};

// 모의 입력 데이터
export const mockOptimizationInput: OptimizationInput = {
  SMP: 80, // 원/kWh
  SurplusPower: 50000, // kWh
  ForecastSurplus: 6, // h
  
  H2_ConversionEfficiency: 0.0192, // kg/kWh (52 kWh/kg의 역수)
  H2_Price: 7000, // 원/kg
  H2_StorageLevel: 75, // %
  H2_StorageCapacity: 10000, // kg
  
  BiomassAvailable: true,
  Biochar_ConversionRate: 30, // %
  CarbonRemovalFactor: 2.18, // tCO₂/ton
  CarbonCreditPrice: 150000, // 원/tCO₂
  Biochar_OperatingCost: 200000, // 원/ton
  
  Battery_SOC: 60, // %
  Battery_Capacity: 1000, // kWh
  Battery_RoundTripEfficiency: 85, // %
  ExpectedFutureSMP: 120, // 원/kWh
};
