import { create } from 'zustand';
import {
  OptimizationInput,
  OptimizationDecision,
  optimizeDecision,
  mockOptimizationInput,
} from '@/lib/mockData/optimization';
import { useEnergyStore } from './energyStore';
import { useHydrogenStore } from './hydrogenStore';
import { useBiocharStore } from './biocharStore';

interface OptimizationState {
  input: OptimizationInput;
  decision: OptimizationDecision | null;
  carbonWeight: number; // α (탄소 가중치)
  isLoading: boolean;
  
  // Actions
  updateInput: (input: Partial<OptimizationInput>) => void;
  setCarbonWeight: (weight: number) => void;
  calculateDecision: () => void;
  syncFromTabs: () => void; // 재생에너지/수소/바이오차 탭에서 데이터 동기화
  fetchOptimizationData: () => Promise<void>;
}

// 초기 decision 생성
const initialDecision = optimizeDecision(mockOptimizationInput, 100000);

export const useOptimizationStore = create<OptimizationState>((set, get) => ({
  input: mockOptimizationInput,
  decision: initialDecision,
  carbonWeight: 100000, // 원/tCO₂ (기본값)
  isLoading: false,

  updateInput: (newInput) => {
    const { input } = get();
    set({ input: { ...input, ...newInput } });
    get().calculateDecision();
  },

  setCarbonWeight: (weight) => {
    set({ carbonWeight: weight });
    get().calculateDecision();
  },

  calculateDecision: () => {
    const { input, carbonWeight } = get();
    const decision = optimizeDecision(input, carbonWeight);
    set({ decision });
  },

  syncFromTabs: () => {
    // 재생에너지, 수소, 바이오차 탭의 데이터를 읽어서 OptimizationInput 생성
    const energyStore = useEnergyStore.getState();
    const hydrogenStore = useHydrogenStore.getState();
    const biocharStore = useBiocharStore.getState();

    // 재생에너지 탭 데이터 - 실제 계산된 값 사용
    const energyInput = energyStore.optimizationInput;
    const maxExcessPower = energyInput?.forecast_excess_power || 90; // MW (예측 잉여전력)
    // 레퍼런스: agent.md - SurplusPower는 총량(kWh) = MW × 1000 × 지속시간(h)
    const forecastSurplus = energyInput?.surplus_duration_hours || 6; // h
    const surplusPower = maxExcessPower * 1000 * forecastSurplus; // 총 잉여전력 kWh

    // 수소 탭 데이터
    const hydrogenOptimization = hydrogenStore.optimizationInput;
    let h2ConversionEfficiency = 0.0192; // 기본값 kg/kWh
    if (hydrogenOptimization?.h2_yield_kg_per_mwh) {
      // h2_yield_kg_per_mwh는 kg/MWh 단위, 이를 kg/kWh로 변환
      h2ConversionEfficiency = hydrogenOptimization.h2_yield_kg_per_mwh / 1000;
    } else if (hydrogenStore.electrolyzerStatus?.efficiency) {
      // efficiency는 kWh/kg 단위, 역수를 취해 kg/kWh로 변환
      h2ConversionEfficiency = 1 / (hydrogenStore.electrolyzerStatus.efficiency || 52);
    }
    const h2StorageLevel = hydrogenStore.storageLimit ? 90 : (hydrogenStore.optimizationInput?.constraints?.storage_limit ? 85 : 75);

    // 바이오차 탭 데이터
    const biocharOptimization = biocharStore.optimizationInput;
    const biomassAvailable = biocharOptimization?.constraints?.biomass_availability ?? true;
    const biocharSystemStatus = biocharStore.systemStatus;
    const biocharConversionRate = biocharSystemStatus?.conversionRate || 30; // %

    // OptimizationInput 생성
    const newInput: OptimizationInput = {
      SMP: 80, // 원/kWh (기본값)
      SurplusPower: surplusPower > 0 ? surplusPower : 90000, // kWh (MW * 1000)
      ForecastSurplus: forecastSurplus, // h (향후 잉여 지속 시간)

      H2_ConversionEfficiency: h2ConversionEfficiency,
      H2_Price: hydrogenStore.hydrogenPrice || 7000, // 원/kg
      H2_StorageLevel: h2StorageLevel,
      H2_StorageCapacity: 10000, // kg

      BiomassAvailable: biomassAvailable,
      Biochar_ConversionRate: biocharConversionRate,
      CarbonRemovalFactor: 2.18, // tCO₂/ton
      CarbonCreditPrice: 150000, // 원/tCO₂
      Biochar_OperatingCost: 200000, // 원/ton

      Battery_SOC: 60, // %
      Battery_Capacity: 1000, // kWh
      Battery_RoundTripEfficiency: 85, // %
      ExpectedFutureSMP: 120, // 원/kWh
    };

    console.log('🔗 Syncing from tabs:', {
      energyInput,
      hydrogenOptimization,
      biocharOptimization,
      newInput,
    });

    set({ input: newInput });
    get().calculateDecision();
  },

  fetchOptimizationData: async () => {
    set({ isLoading: true });
    try {
      await new Promise((resolve) => setTimeout(resolve, 500));
      // 재생에너지/수소/바이오차 탭에서 데이터 동기화
      get().syncFromTabs();
    } catch (error) {
      console.error('Failed to fetch optimization data:', error);
    } finally {
      set({ isLoading: false });
    }
  },
}));
