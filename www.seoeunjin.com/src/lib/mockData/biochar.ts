// 바이오차 Mock 데이터

export interface BiocharMaterial {
  id: string;
  name: string;
  nameEn: string;
  carbonContent: number; // %
  yield: number; // %
  costPerTon: number; // 원/톤
}

export interface BiocharProduction {
  material: string;
  inputAmount: number; // 톤
  outputAmount: number; // 톤
  carbonStored: number; // 톤 CO₂eq
  temperature: number; // °C
  duration: number; // 시간
}

// 바이오차 시스템 상태
export interface BiocharSystemStatus {
  biomassAvailable: boolean;
  biomassInputCapacity: number; // ton/day
  conversionRate: number; // % (전환율)
  biocharOutput: number; // ton/day
  pyrolysisAvailable: boolean; // 열분해 설비 가동 가능 여부
  powerAssistRequired: number; // kWh/ton (전력 보조 투입량)
}

// 시간대별 바이오차 생산 예측
export interface BiocharProductionForecast {
  hour: number;
  excessPowerMW: number;
  biomassProcessed: number; // ton
  biocharProduced: number; // ton
  powerUsed: number; // MWh
}

// 탄소 제거 효과
export interface CarbonRemovalImpact {
  permanentCO2Removed: number; // tCO₂/day
  durabilityYears: number; // 년 (영구 저장 기간)
  carbonContent: number; // %C (탄소 함량)
  stabilityFactor: number; // 안정계수 (IPCC 기준)
}

// 바이오차 경제 가치
export interface BiocharValue {
  carbonCreditValue: number; // 원/day (탄소 제거 크레딧 가치)
  biocharSaleValue: number; // 원/day (바이오차 부가 판매)
  operationCost: number; // 원/day (운영 비용)
  netValue: number; // 원/day (순 가치)
}

// MRV 연계 데이터
export interface BiocharMRVData {
  process: string;
  biomass_type: string;
  biochar_output_ton: number;
  carbon_removed_tco2: number;
  durability_years: number;
}

// Optimization Agent 출력 값
export interface BiocharOptimizationInput {
  option: 'biochar';
  carbon_removal_score: number; // 0~1
  economic_value_score: number; // 0~1
  operational_feasibility: boolean;
  constraints: {
    biomass_availability: boolean;
  };
}

export interface BiocharFacility {
  id: number;
  name: string;
  location: { lat: number; lng: number };
  type: 'pyrolysis' | 'gasification' | 'hybrid';
  capacity: number; // 톤/일
  currentProduction: number;
  status: 'active' | 'idle' | 'maintenance';
}

// 원료 종류별 특성
export const biocharMaterials: BiocharMaterial[] = [
  {
    id: 'food-waste',
    name: '음식물 쓰레기',
    nameEn: 'Food Waste',
    carbonContent: 45,
    yield: 35,
    costPerTon: 50000,
  },
  {
    id: 'livestock',
    name: '가축분뇨',
    nameEn: 'Livestock Manure',
    carbonContent: 38,
    yield: 30,
    costPerTon: 30000,
  },
  {
    id: 'forestry',
    name: '산림 부산물',
    nameEn: 'Forestry Residue',
    carbonContent: 52,
    yield: 40,
    costPerTon: 80000,
  },
  {
    id: 'agricultural',
    name: '농업 부산물',
    nameEn: 'Agricultural Residue',
    carbonContent: 42,
    yield: 32,
    costPerTon: 40000,
  },
  {
    id: 'seaweed',
    name: '해조류',
    nameEn: 'Seaweed',
    carbonContent: 35,
    yield: 28,
    costPerTon: 60000,
  },
];

// 바이오차 생산 시설
export const mockBiocharFacilities: BiocharFacility[] = [
  {
    id: 1,
    name: '바이오차 생산센터 A',
    location: { lat: 33.4890, lng: 126.4900 },
    type: 'pyrolysis',
    capacity: 10,
    currentProduction: 8.5,
    status: 'active',
  },
  {
    id: 2,
    name: '서귀포 가스화 플랜트',
    location: { lat: 33.2541, lng: 126.5601 },
    type: 'gasification',
    capacity: 15,
    currentProduction: 12.3,
    status: 'active',
  },
  {
    id: 3,
    name: '동부 바이오차 공장',
    location: { lat: 33.5088, lng: 126.6594 },
    type: 'hybrid',
    capacity: 12,
    currentProduction: 0,
    status: 'maintenance',
  },
  {
    id: 4,
    name: '한림 순환자원 센터',
    location: { lat: 33.4120, lng: 126.2694 },
    type: 'pyrolysis',
    capacity: 8,
    currentProduction: 7.2,
    status: 'active',
  },
];

// 바이오차 생산량 계산 함수
export const calculateBiocharProduction = (
  materialId: string,
  inputAmount: number,
  temperature: number = 500
): BiocharProduction => {
  const material = biocharMaterials.find(m => m.id === materialId);
  if (!material) {
    throw new Error('Invalid material');
  }

  // 온도에 따른 수율 조정 (400-600°C 최적)
  const tempFactor = temperature >= 400 && temperature <= 600 ? 1.0 : 0.85;
  const outputAmount = (inputAmount * material.yield * tempFactor) / 100;

  // 탄소 저장량 계산 (CO₂eq)
  // 바이오차 탄소 함량 * 탄소의 CO₂ 전환 계수 (3.67)
  const carbonStored = (outputAmount * material.carbonContent * 3.67) / 100;

  return {
    material: material.name,
    inputAmount,
    outputAmount,
    carbonStored,
    temperature,
    duration: 4, // 평균 4시간
  };
};

// 토양 개량 효과
export interface SoilImprovementEffect {
  waterRetention: number; // % 증가
  nutrientRetention: number; // % 증가
  phAdjustment: number;
  microbialActivity: number; // % 증가
}

export const calculateSoilImprovement = (
  biocharAmount: number // kg/m²
): SoilImprovementEffect => {
  return {
    waterRetention: Math.min(biocharAmount * 15, 60),
    nutrientRetention: Math.min(biocharAmount * 12, 50),
    phAdjustment: biocharAmount * 0.3,
    microbialActivity: Math.min(biocharAmount * 20, 80),
  };
};

// CCUS 성능 점수 (0-100)
export const calculateCCUSScore = (
  carbonStored: number,
  productionEfficiency: number,
  costEffectiveness: number
): number => {
  const storageScore = Math.min((carbonStored / 100) * 40, 40);
  const efficiencyScore = Math.min(productionEfficiency * 0.4, 30);
  const costScore = Math.min((1 / costEffectiveness) * 30, 30);
  
  return Math.round(storageScore + efficiencyScore + costScore);
};

// 주간 바이오차 생산량
export const mockWeeklyBiocharProduction = [
  { day: '월', production: 85, carbonStored: 32 },
  { day: '화', production: 92, carbonStored: 35 },
  { day: '수', production: 78, carbonStored: 30 },
  { day: '목', production: 88, carbonStored: 34 },
  { day: '금', production: 95, carbonStored: 36 },
  { day: '토', production: 72, carbonStored: 28 },
  { day: '일', production: 68, carbonStored: 26 },
];

// 탄소 제거 비용 계산 ($/tCO₂)
export const calculateCarbonRemovalCost = (
  materialCost: number,
  operatingCost: number,
  carbonStored: number
): number => {
  const totalCost = materialCost + operatingCost;
  const usdExchangeRate = 1300; // 원/달러
  return (totalCost / usdExchangeRate) / carbonStored;
};

// 바이오차 시스템 상태 계산
export const calculateBiocharSystemStatus = (
  biomassInputCapacity: number, // ton/day
  conversionRate: number, // % (전환율)
  pyrolysisAvailable: boolean = true,
  powerAssistRequired: number = 50 // kWh/ton
): BiocharSystemStatus => {
  const biocharOutput = (biomassInputCapacity * conversionRate) / 100;
  
  return {
    biomassAvailable: biomassInputCapacity > 0,
    biomassInputCapacity,
    conversionRate,
    biocharOutput: Math.round(biocharOutput * 10) / 10,
    pyrolysisAvailable,
    powerAssistRequired,
  };
};

// 잉여 전력 → 바이오차 전환 시뮬레이션
export const calculateBiocharProductionForecast = (
  excessPowerForecast: Array<{ hour: number; excessPower?: number }>,
  biomassAvailablePerHour: number, // ton/hour
  powerAssistRequired: number, // kWh/ton
  conversionRate: number // %
): BiocharProductionForecast[] => {
  return excessPowerForecast.map((forecast) => {
    const excessPowerMW = forecast.excessPower || 0;
    const excessPowerMWh = excessPowerMW * 1; // 시간당 = MWh
    
    // 실제 처리량 = min(바이오매스 가용량, 잉여 전력 기반 처리 가능량)
    const powerBasedCapacity = (excessPowerMWh * 1000) / powerAssistRequired; // ton
    const biomassProcessed = Math.min(biomassAvailablePerHour, powerBasedCapacity);
    
    // 바이오차 생산량 = 바이오매스 투입량 × 전환율
    const biocharProduced = (biomassProcessed * conversionRate) / 100;
    
    // 사용된 전력
    const powerUsed = (biomassProcessed * powerAssistRequired) / 1000; // MWh
    
    return {
      hour: forecast.hour,
      excessPowerMW,
      biomassProcessed: Math.round(biomassProcessed * 100) / 100,
      biocharProduced: Math.round(biocharProduced * 100) / 100,
      powerUsed: Math.round(powerUsed * 100) / 100,
    };
  });
};

// 탄소 제거 효과 계산
export const calculateCarbonRemovalImpact = (
  biocharProducedTon: number,
  carbonContent: number = 50, // %C (바이오차 평균 탄소 함량)
  stabilityFactor: number = 0.8 // 안정계수 (IPCC 기준, 80% 안정)
): CarbonRemovalImpact => {
  // CO₂ 제거량 = 바이오차 생산량 × 탄소 함량 × 44/12 × 안정계수
  // 44/12 = CO₂/C 비율
  const carbonInBiochar = (biocharProducedTon * carbonContent) / 100; // ton C
  const co2Equivalent = carbonInBiochar * (44 / 12); // ton CO₂
  const permanentCO2Removed = co2Equivalent * stabilityFactor;
  
  return {
    permanentCO2Removed: Math.round(permanentCO2Removed * 10) / 10, // tCO₂/day
    durabilityYears: 100, // 년 (영구 저장, >100년)
    carbonContent,
    stabilityFactor,
  };
};

// 바이오차 경제 가치 계산
export const calculateBiocharValue = (
  carbonRemovedTCO2: number,
  carbonCreditPrice: number = 150000, // 원/tCO₂ (탄소 크레딧 단가)
  biocharProducedTon: number,
  biocharPrice: number = 500000, // 원/ton (바이오차 판매 단가)
  operationCostPerTon: number = 200000 // 원/ton (운영 비용)
): BiocharValue => {
  const carbonCreditValue = carbonRemovedTCO2 * carbonCreditPrice;
  const biocharSaleValue = biocharProducedTon * biocharPrice;
  const operationCost = biocharProducedTon * operationCostPerTon;
  const netValue = carbonCreditValue + biocharSaleValue - operationCost;
  
  return {
    carbonCreditValue: Math.round(carbonCreditValue),
    biocharSaleValue: Math.round(biocharSaleValue),
    operationCost: Math.round(operationCost),
    netValue: Math.round(netValue),
  };
};

// MRV 연계 데이터 생성
export const generateBiocharMRVData = (
  biomassType: string,
  biocharOutputTon: number,
  carbonRemovedTCO2: number
): BiocharMRVData => {
  return {
    process: 'biochar_pyrolysis',
    biomass_type: biomassType,
    biochar_output_ton: Math.round(biocharOutputTon * 10) / 10,
    carbon_removed_tco2: Math.round(carbonRemovedTCO2 * 10) / 10,
    durability_years: 100,
  };
};

// Optimization Agent 출력 값 생성
export const generateBiocharOptimizationInput = (
  carbonRemovalScore: number,
  economicValueScore: number,
  operationalFeasibility: boolean,
  biomassAvailability: boolean
): BiocharOptimizationInput => {
  return {
    option: 'biochar',
    carbon_removal_score: Math.round(carbonRemovalScore * 100) / 100,
    economic_value_score: Math.round(economicValueScore * 100) / 100,
    operational_feasibility: operationalFeasibility,
    constraints: {
      biomass_availability: biomassAvailability,
    },
  };
};


