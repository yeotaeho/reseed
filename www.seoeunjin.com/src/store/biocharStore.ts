import { create } from 'zustand';
import {
  BiocharMaterial,
  BiocharProduction,
  BiocharFacility,
  BiocharSystemStatus,
  BiocharProductionForecast,
  CarbonRemovalImpact,
  BiocharValue,
  BiocharMRVData,
  BiocharOptimizationInput,
  biocharMaterials,
  mockBiocharFacilities,
  calculateBiocharProduction,
  calculateBiocharSystemStatus,
  calculateBiocharProductionForecast,
  calculateCarbonRemovalImpact,
  calculateBiocharValue,
  generateBiocharMRVData,
  generateBiocharOptimizationInput,
} from '@/lib/mockData/biochar';
import { mockEnergyForecast } from '@/lib/mockData/energy';

interface BiocharState {
  materials: BiocharMaterial[];
  facilities: BiocharFacility[];
  currentProduction: BiocharProduction | null;
  selectedMaterial: BiocharMaterial | null;
  inputAmount: number;
  temperature: number;
  
  // 새로운 상태
  systemStatus: BiocharSystemStatus;
  productionForecast: BiocharProductionForecast[];
  carbonRemovalImpact: CarbonRemovalImpact | null;
  biocharValue: BiocharValue | null;
  mrvData: BiocharMRVData | null;
  optimizationInput: BiocharOptimizationInput | null;
  priorityShift: boolean; // 수소 저장 포화 시 우선순위 전환
  
  isLoading: boolean;
  
  // Actions
  setSelectedMaterial: (material: BiocharMaterial | null) => void;
  setInputAmount: (amount: number) => void;
  setTemperature: (temp: number) => void;
  calculateProduction: () => void;
  calculateForecast: (energyForecast?: Array<{ hour: number; excessPower?: number }>, userBiomassInput?: number, userConversionRate?: number) => void;
  calculateValueAndImpact: () => void;
  generateMRVData: () => void;
  generateOptimizationOutput: () => void;
  checkPriorityShift: (hydrogenStorageSaturated: boolean) => void;
  updateValueAndImpact: (biocharOutput: number, co2Removed: number, economicValue: number, carbonCreditValue?: number, biocharSaleValue?: number, operatingCost?: number) => void;
  fetchBiocharData: () => Promise<void>;
}

// 초기 시스템 상태
const initialSystemStatus = calculateBiocharSystemStatus(
  10, // ton/day
  30, // % (전환율)
  true, // 열분해 설비 가동 가능
  50 // kWh/ton
);

export const useBiocharStore = create<BiocharState>((set, get) => ({
  materials: biocharMaterials,
  facilities: mockBiocharFacilities,
  currentProduction: null,
  selectedMaterial: null,
  inputAmount: 0,
  temperature: 500,
  systemStatus: initialSystemStatus,
  productionForecast: [],
  carbonRemovalImpact: null,
  biocharValue: null,
  mrvData: null,
  optimizationInput: null,
  priorityShift: false,
  isLoading: false,

  setSelectedMaterial: (material) =>
    set({ selectedMaterial: material }),

  setInputAmount: (amount) =>
    set({ inputAmount: amount }),

  setTemperature: (temp) =>
    set({ temperature: temp }),

  calculateProduction: () => {
    const { selectedMaterial, inputAmount, temperature } = get();
    if (!selectedMaterial || inputAmount <= 0) {
      return;
    }
    
    const production = calculateBiocharProduction(
      selectedMaterial.id,
      inputAmount,
      temperature
    );
    
    set({ currentProduction: production });
  },

  calculateForecast: (energyForecast?: Array<{ hour: number; excessPower?: number }>, userBiomassInput?: number, userConversionRate?: number) => {
    const { systemStatus } = get();
    
    // 재생에너지 탭의 잉여전력 예측 데이터 사용 (전달된 값이 있으면 사용, 없으면 mock 데이터 사용)
    const forecastData = energyForecast || mockEnergyForecast;
    
    // 사용자 입력값을 사용하거나 기본값 사용
    // 바이오매스 투입량: 사용자 설정값 또는 설비 최대 용량 중 최소값 사용
    const userInput = userBiomassInput || systemStatus.biomassInputCapacity;
    const actualBiomassInput = Math.min(userInput, systemStatus.biomassInputCapacity);
    const biomassPerHour = actualBiomassInput / 24;
    
    // 전환율: 사용자 입력값(공정 모델 출력값) 또는 기본 전환율 사용
    const conversionRate = userConversionRate || systemStatus.conversionRate;
    
    const forecast = calculateBiocharProductionForecast(
      forecastData,
      biomassPerHour,
      systemStatus.powerAssistRequired,
      conversionRate
    );
    
    set({ productionForecast: forecast });
    get().calculateValueAndImpact();
  },

  calculateValueAndImpact: () => {
    const { productionForecast, systemStatus } = get();
    if (productionForecast.length === 0) {
      return;
    }

    // 일일 합계 계산
    const totalBiocharProduced = productionForecast.reduce(
      (sum, f) => sum + f.biocharProduced, 0
    );

    // 탄소 제거 효과 계산
    const carbonRemovalImpact = calculateCarbonRemovalImpact(
      totalBiocharProduced
    );

    // 경제 가치 계산
    const biocharValue = calculateBiocharValue(
      carbonRemovalImpact.permanentCO2Removed,
      150000, // 탄소 크레딧 단가 (원/tCO₂)
      totalBiocharProduced,
      500000, // 바이오차 판매 단가 (원/ton)
      200000  // 운영 비용 (원/ton)
    );

    set({ carbonRemovalImpact, biocharValue });
    get().generateMRVData();
    get().generateOptimizationOutput();
  },

  generateMRVData: () => {
    const { carbonRemovalImpact, systemStatus, selectedMaterial } = get();
    if (!carbonRemovalImpact) {
      return;
    }

    const totalBiocharProduced = get().productionForecast.reduce(
      (sum, f) => sum + f.biocharProduced, 0
    );

    const mrvData = generateBiocharMRVData(
      selectedMaterial?.id || 'agricultural', // biomass_type
      totalBiocharProduced,
      carbonRemovalImpact.permanentCO2Removed
    );

    set({ mrvData });
  },

  generateOptimizationOutput: () => {
    const { carbonRemovalImpact, biocharValue, systemStatus, priorityShift } = get();
    if (!carbonRemovalImpact || !biocharValue) {
      return;
    }

    // 탄소 제거 점수 (0~1, 간소화)
    const carbonRemovalScore = Math.min(carbonRemovalImpact.permanentCO2Removed / 30, 1.0);

    // 경제 가치 점수 (0~1, 간소화)
    // 일일 가치 기준으로 정규화
    const dailyValueMillion = biocharValue.netValue / 1000000; // 백만원 단위
    let economicValueScore = Math.min(dailyValueMillion / 5, 1.0);
    if (biocharValue.netValue < 0) {
      economicValueScore = 0;
    }

    const operationalFeasibility = systemStatus.pyrolysisAvailable && systemStatus.biomassAvailable;

    const optimizationInput = generateBiocharOptimizationInput(
      carbonRemovalScore,
      economicValueScore,
      operationalFeasibility,
      systemStatus.biomassAvailable
    );

    set({ optimizationInput });
  },

  updateValueAndImpact: (
    biocharOutput: number, 
    co2Removed: number, 
    economicValue: number,
    carbonCreditValue: number = 0,
    biocharSaleValue: number = 0,
    operatingCost: number = 0
  ) => {
    const { calculateCarbonRemovalImpact } = require('@/lib/mockData/biochar');
    
    // 탄소 제거 효과 계산
    const carbonRemovalImpact = calculateCarbonRemovalImpact(biocharOutput);
    
    // 경제 가치 계산 (컴포넌트에서 계산한 값 사용)
    const biocharValue = {
      carbonCreditValue: Math.round(carbonCreditValue),
      biocharSaleValue: Math.round(biocharSaleValue),
      operationCost: Math.round(operatingCost),
      netValue: Math.round(economicValue),
    };

    // 스토어 상태 업데이트
    set({ carbonRemovalImpact, biocharValue });
    get().generateMRVData();
    get().generateOptimizationOutput();
  },

  checkPriorityShift: (hydrogenStorageSaturated: boolean) => {
    const { carbonRemovalImpact, biocharValue } = get();
    
    // 우선순위 전환 조건:
    // - 수소 저장 포화
    // - 탄소 제거 가치 > 수소 추가 생산 가치 (간소화: 탄소 제거량이 높고 경제 가치가 양수)
    const carbonValueHigh = carbonRemovalImpact && carbonRemovalImpact.permanentCO2Removed > 15;
    const economicValuePositive = biocharValue && biocharValue.netValue > 0;
    const biomassAvailable = get().systemStatus.biomassAvailable;
    
    const shouldPrioritize = !!(hydrogenStorageSaturated && 
                             carbonValueHigh && 
                             economicValuePositive && 
                             biomassAvailable);
    
    set({ priorityShift: shouldPrioritize });
  },

  fetchBiocharData: async () => {
    set({ isLoading: true });
    try {
      await new Promise((resolve) => setTimeout(resolve, 500));
      set({
        materials: biocharMaterials,
        facilities: mockBiocharFacilities,
      });
      get().calculateForecast();
    } catch (error) {
      console.error('Failed to fetch biochar data:', error);
    } finally {
      set({ isLoading: false });
    }
  },
}));
