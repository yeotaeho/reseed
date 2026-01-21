import { create } from 'zustand';
import {
  EnergyGeneration,
  EnergyForecast,
  CurtailmentData,
  WeatherData,
  GenerationSuitability,
  OptimizationInput,
  mockRealtimeEnergy,
  mockEnergyForecast,
  mockCurtailmentData,
  mockWeatherData,
  calculateWindSuitability,
  calculateSolarSuitability,
  generateOptimizationInput,
  calculateWindGeneration,
  calculateSolarGeneration,
  calculateForecastGeneration,
} from '@/lib/mockData/energy';

interface EnergyState {
  currentGeneration: EnergyGeneration;
  forecast: EnergyForecast[];
  curtailment: CurtailmentData;
  weatherData: WeatherData;
  suitability: GenerationSuitability;
  optimizationInput: OptimizationInput | null;
  surplusEnergy: number;
  isLoading: boolean;
  
  // Actions
  updateGeneration: (generation: EnergyGeneration) => void;
  updateForecast: (forecast: EnergyForecast[]) => void;
  updateWeather: (weather: WeatherData) => void;
  calculateSuitability: () => void;
  calculateSurplus: (demand: number) => void;
  generateOptimizationOutput: () => void;
  updateOptimizationInput: (input: OptimizationInput) => void; // 계산된 값으로 업데이트
  fetchEnergyData: () => Promise<void>;
  recalculateGeneration: () => void;
  recalculateForecast: (windCapacity: number, solarCapacity: number, gridLimit: number) => void;
}

const initialSuitability: GenerationSuitability = {
  wind: calculateWindSuitability(mockWeatherData.windSpeed),
  solar: calculateSolarSuitability(
    mockWeatherData.solarIrradiance,
    mockWeatherData.cloudCover
  ),
};

export const useEnergyStore = create<EnergyState>((set, get) => ({
  currentGeneration: mockRealtimeEnergy,
  forecast: mockEnergyForecast,
  curtailment: mockCurtailmentData,
  weatherData: mockWeatherData,
  suitability: initialSuitability,
  optimizationInput: null,
  surplusEnergy: 0,
  isLoading: false,

  updateGeneration: (generation) =>
    set({ currentGeneration: generation }),

  updateForecast: (forecast) =>
    set({ forecast }),

  updateWeather: (weather) => {
    set({ weatherData: weather });
    get().calculateSuitability();
    // 기상 데이터 변경 시 발전량도 재계산
    // 단, recalculateGeneration은 currentGeneration을 업데이트하므로
    // 무한 루프를 방지하기 위해 조건부로 호출
    const { currentGeneration } = get();
    if (currentGeneration.windCapacity > 0 && currentGeneration.solarCapacity > 0) {
      get().recalculateGeneration();
    }
  },

  calculateSuitability: () => {
    const { weatherData } = get();
    const suitability: GenerationSuitability = {
      wind: calculateWindSuitability(weatherData.windSpeed),
      solar: calculateSolarSuitability(
        weatherData.solarIrradiance,
        weatherData.cloudCover
      ),
    };
    set({ suitability });
  },

  calculateSurplus: (demand) => {
    const { currentGeneration } = get();
    const surplus = Math.max(0, currentGeneration.total - demand);
    set({ surplusEnergy: surplus });
  },

  recalculateGeneration: () => {
    const { weatherData, currentGeneration } = get();
    
    // 기상 데이터 기반으로 실제 발전량 재계산
    const windGen = calculateWindGeneration(
      weatherData.windSpeed,
      currentGeneration.windCapacity
    );
    const solarGen = calculateSolarGeneration(
      weatherData.solarIrradiance,
      weatherData.cloudCover,
      currentGeneration.solarCapacity
    );
    
    const updatedGeneration: EnergyGeneration = {
      ...currentGeneration,
      wind: windGen,
      solar: solarGen,
      total: windGen + solarGen,
      windPercentage: currentGeneration.windCapacity > 0 
        ? (windGen / currentGeneration.windCapacity) * 100 
        : 0,
      solarPercentage: currentGeneration.solarCapacity > 0
        ? (solarGen / currentGeneration.solarCapacity) * 100
        : 0,
      timestamp: new Date(),
    };
    
    set({ currentGeneration: updatedGeneration });
    get().generateOptimizationOutput();
  },

  recalculateForecast: (windCapacity: number, solarCapacity: number, gridLimit: number) => {
    const { weatherData, currentGeneration } = get();
    
    // 사용자 입력 용량으로 현재 발전량도 재계산
    const windGen = calculateWindGeneration(weatherData.windSpeed, windCapacity);
    const solarGen = calculateSolarGeneration(
      weatherData.solarIrradiance,
      weatherData.cloudCover,
      solarCapacity
    );
    
    const updatedGeneration: EnergyGeneration = {
      ...currentGeneration,
      windCapacity,
      solarCapacity,
      wind: windGen,
      solar: solarGen,
      total: windGen + solarGen,
      windPercentage: windCapacity > 0 ? (windGen / windCapacity) * 100 : 0,
      solarPercentage: solarCapacity > 0 ? (solarGen / solarCapacity) * 100 : 0,
      timestamp: new Date(),
    };
    
    set({ currentGeneration: updatedGeneration });
    
    // 시간대별 예측 데이터 생성 (6~17시)
    const newForecast: EnergyForecast[] = [];
    for (let hour = 6; hour <= 17; hour++) {
      const gen = calculateForecastGeneration(hour, weatherData, windCapacity, solarCapacity);
      const excessPower = Math.max(0, gen.total - gridLimit);
      
      newForecast.push({
        hour,
        wind: gen.wind,
        solar: gen.solar,
        temperature: weatherData.temperature + (hour - 12) * 0.5, // 시간대별 온도 조정
        cloudCover: weatherData.cloudCover,
        demand: gridLimit,
        excessPower,
      });
    }
    
    set({ forecast: newForecast });
    get().generateOptimizationOutput();
  },

  generateOptimizationOutput: () => {
    const { weatherData, forecast, currentGeneration } = get();
    const output = generateOptimizationInput(
      weatherData,
      forecast,
      currentGeneration
    );
    set({ optimizationInput: output });
  },

  updateOptimizationInput: (input) => {
    set({ optimizationInput: input });
  },

  fetchEnergyData: async () => {
    set({ isLoading: true });
    try {
      // 기상청 API에서 데이터 가져오기 시도
      const { fetchKMAWeatherData } = await import('@/lib/services/weatherApi');
      let weather = await fetchKMAWeatherData();
      
      // API 데이터가 없으면 Mock 데이터 사용
      if (!weather) {
        await new Promise((resolve) => setTimeout(resolve, 500));
        weather = mockWeatherData;
      }
      
      const suitability: GenerationSuitability = {
        wind: calculateWindSuitability(weather.windSpeed),
        solar: calculateSolarSuitability(
          weather.solarIrradiance,
          weather.cloudCover
        ),
      };
      const optimizationInput = generateOptimizationInput(
        weather,
        mockEnergyForecast,
        mockRealtimeEnergy
      );
      set({
        currentGeneration: mockRealtimeEnergy,
        forecast: mockEnergyForecast,
        curtailment: mockCurtailmentData,
        weatherData: weather,
        suitability,
        optimizationInput,
      });
    } catch (error) {
      console.error('Failed to fetch energy data:', error);
      // 에러 발생 시 Mock 데이터 사용
      const weather = mockWeatherData;
      const suitability: GenerationSuitability = {
        wind: calculateWindSuitability(weather.windSpeed),
        solar: calculateSolarSuitability(
          weather.solarIrradiance,
          weather.cloudCover
        ),
      };
      set({
        currentGeneration: mockRealtimeEnergy,
        forecast: mockEnergyForecast,
        curtailment: mockCurtailmentData,
        weatherData: weather,
        suitability,
        optimizationInput: null,
      });
    } finally {
      set({ isLoading: false });
    }
  },
}));


