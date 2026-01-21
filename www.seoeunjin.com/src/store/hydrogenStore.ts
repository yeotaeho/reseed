import { create } from 'zustand';
import {
  ElectrolyzerType,
  HydrogenProduction,
  ElectrolyzerStatus,
  HydrogenProductionForecast,
  HydrogenValue,
  CarbonImpact,
  HydrogenOptimizationInput,
  electrolyzerTypes,
  calculateHydrogenProduction,
  calculateElectrolyzerStatus,
  calculateHydrogenProductionForecast,
  calculateHydrogenValue,
  calculateCarbonImpact,
  generateHydrogenOptimizationInput,
} from '@/lib/mockData/hydrogen';
import { mockEnergyForecast } from '@/lib/mockData/energy';

interface HydrogenState {
  electrolyzerTypes: ElectrolyzerType[];
  selectedElectrolyzer: ElectrolyzerType | null;
  electrolyzerStatus: ElectrolyzerStatus;
  productionForecast: HydrogenProductionForecast[];
  hydrogenValue: HydrogenValue | null;
  carbonImpact: CarbonImpact | null;
  optimizationInput: HydrogenOptimizationInput | null;
  surplusPower: number;
  electricityPrice: number;
  hydrogenPrice: number; // 원/kg (판매 단가)
  currentProduction: HydrogenProduction | null;
  storageLimit: boolean; // 저장 한계 여부
  biocharOptionAvailable: boolean; // 바이오차 옵션 활성화 여부
  isLoading: boolean;
  
  // Actions
  setSelectedElectrolyzer: (electrolyzer: ElectrolyzerType | null) => void;
  setSurplusPower: (power: number) => void;
  setElectricityPrice: (price: number) => void;
  setHydrogenPrice: (price: number) => void;
  setStorageLimit: (limit: boolean) => void;
  calculateProduction: () => void;
  calculateForecast: () => void;
  calculateValueAndImpact: () => void;
  generateOptimizationOutput: () => void;
  checkBiocharOption: () => void;
  fetchHydrogenData: () => Promise<void>;
}

const initialElectrolyzer = electrolyzerTypes[0]; // PEM
const initialStatus = calculateElectrolyzerStatus(
  20, // maxPowerInputMW
  initialElectrolyzer.powerConsumption // efficiency
);

export const useHydrogenStore = create<HydrogenState>((set, get) => ({
  electrolyzerTypes,
  selectedElectrolyzer: initialElectrolyzer,
  electrolyzerStatus: initialStatus,
  productionForecast: [],
  hydrogenValue: null,
  carbonImpact: null,
  optimizationInput: null,
  surplusPower: 0,
  electricityPrice: 80, // 원/kWh (SMP 평균)
  hydrogenPrice: 7000, // 원/kg
  currentProduction: null,
  storageLimit: false,
  biocharOptionAvailable: false,
  isLoading: false,

  setSelectedElectrolyzer: (electrolyzer) => {
    set({ selectedElectrolyzer: electrolyzer });
    if (electrolyzer) {
      const status = calculateElectrolyzerStatus(
        20, // maxPowerInputMW
        electrolyzer.powerConsumption // efficiency
      );
      set({ electrolyzerStatus: status });
      get().calculateForecast();
    }
  },

  setSurplusPower: (power) =>
    set({ surplusPower: power }),

  setElectricityPrice: (price) =>
    set({ electricityPrice: price }),

  setHydrogenPrice: (price) =>
    set({ hydrogenPrice: price }),

  setStorageLimit: (limit) => {
    set({ storageLimit: limit });
    get().checkBiocharOption();
  },

  calculateProduction: () => {
    const { selectedElectrolyzer, surplusPower, electricityPrice } = get();
    if (!selectedElectrolyzer || surplusPower <= 0) {
      return;
    }
    
    const production = calculateHydrogenProduction(
      selectedElectrolyzer.id,
      surplusPower,
      electricityPrice
    );
    
    set({ currentProduction: production });
  },

  calculateForecast: () => {
    const { selectedElectrolyzer, electrolyzerStatus } = get();
    if (!selectedElectrolyzer) {
      return;
    }

    // 재생에너지 탭의 잉여전력 예측 데이터 사용
    const forecast = calculateHydrogenProductionForecast(
      mockEnergyForecast,
      electrolyzerStatus.maxPowerInputMW,
      electrolyzerStatus.efficiency
    );

    set({ productionForecast: forecast });
    get().calculateValueAndImpact();
  },

  calculateValueAndImpact: () => {
    const { productionForecast, hydrogenPrice, electricityPrice, selectedElectrolyzer } = get();
    if (productionForecast.length === 0 || !selectedElectrolyzer) {
      return;
    }

    // 일일 합계 계산
    const totalHydrogenProduction = productionForecast.reduce(
      (sum, f) => sum + f.hydrogenProductionKg, 0
    );
    const totalPowerInput = productionForecast.reduce(
      (sum, f) => sum + f.actualInputPowerMW, 0
    );

    // 수소 가치 계산
    const hydrogenValue = calculateHydrogenValue(
      totalHydrogenProduction,
      hydrogenPrice,
      totalPowerInput,
      electricityPrice
    );

    // 탄소 감축 효과 계산
    const carbonImpact = calculateCarbonImpact(
      totalPowerInput,
      totalHydrogenProduction
    );

    set({ hydrogenValue, carbonImpact });
    get().generateOptimizationOutput();
  },

  generateOptimizationOutput: () => {
    const { electrolyzerStatus, hydrogenValue, carbonImpact, storageLimit, selectedElectrolyzer } = get();
    if (!selectedElectrolyzer || !hydrogenValue || !carbonImpact) {
      return;
    }

    // H2 yield (kg/MWh)
    const h2YieldKgPerMWh = 1000 / electrolyzerStatus.efficiency;

    // 경제 가치 점수 (0~1, 간소화)
    let economicValueScore = Math.min(hydrogenValue.comparedToPowerSale / 100, 1.0);
    if (hydrogenValue.comparedToPowerSale < 0) {
      economicValueScore = 0;
    }

    // 탄소 감축 점수 (0~1, 간소화)
    const carbonReductionScore = Math.min(carbonImpact.avoidedCO2 / 20, 1.0);

    const optimizationInput = generateHydrogenOptimizationInput(
      electrolyzerStatus.maxPowerInputMW,
      h2YieldKgPerMWh,
      economicValueScore,
      carbonReductionScore,
      storageLimit
    );

    set({ optimizationInput });
  },

  checkBiocharOption: () => {
    const { storageLimit, hydrogenValue, carbonImpact } = get();
    // 바이오차 옵션 활성화 조건:
    // - 수소 저장 한계 도달 and 바이오매스 가용 and 탄소 제거 가치 > 수소 판매 가치
    // 간소화: 저장 한계가 있고 탄소 감축 효과가 높을 때
    const biocharAvailable = storageLimit && carbonImpact && carbonImpact.avoidedCO2 > 10;
    set({ biocharOptionAvailable: biocharAvailable });
  },

  fetchHydrogenData: async () => {
    set({ isLoading: true });
    try {
      await new Promise((resolve) => setTimeout(resolve, 500));
      get().calculateForecast();
    } catch (error) {
      console.error('Failed to fetch hydrogen data:', error);
    } finally {
      set({ isLoading: false });
    }
  },
}));
