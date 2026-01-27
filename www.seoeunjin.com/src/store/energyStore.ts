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
  weatherUpdateInterval: NodeJS.Timeout | null;
  selectedRegion: string; // 선택된 지역
  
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
  startWeatherUpdateInterval: (nx?: number, ny?: number) => void;
  stopWeatherUpdateInterval: () => void;
  setSelectedRegion: (region: string) => void; // 지역 설정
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
  weatherUpdateInterval: null,
  selectedRegion: '수도권', // 기본 지역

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

  startWeatherUpdateInterval: (nx?: number, ny?: number) => {
    // 기존 interval이 있으면 정리
    const { weatherUpdateInterval } = get();
    if (weatherUpdateInterval) {
      clearInterval(weatherUpdateInterval);
    }

    // 실시간 기상 데이터 시뮬레이션 함수 (API가 없을 때 사용)
    const simulateRealTimeWeather = () => {
      const now = new Date();
      const hour = now.getHours();

      // 시간대별 기본 패턴
      let baseWindSpeed = 8;
      let baseSolarIrradiance = 500;
      let baseCloudCover = 30;

      // 시간대별 패턴 (실제 기상 패턴 반영)
      if (hour >= 6 && hour < 12) {
        // 오전: 풍속 증가, 일사량 증가
        baseWindSpeed = 10 + Math.sin((hour - 6) / 6 * Math.PI) * 3;
        baseSolarIrradiance = 300 + (hour - 6) * 80;
        baseCloudCover = 25;
      } else if (hour >= 12 && hour < 18) {
        // 오후: 최대 일사량, 풍속 안정
        baseWindSpeed = 12 + Math.random() * 2;
        baseSolarIrradiance = 800 + Math.random() * 150;
        baseCloudCover = 20 + Math.random() * 15;
      } else if (hour >= 18 && hour < 22) {
        // 저녁: 일사량 감소, 풍속 유지
        baseWindSpeed = 9 + Math.random() * 2;
        baseSolarIrradiance = 400 - (hour - 18) * 50;
        baseCloudCover = 30 + Math.random() * 20;
      } else {
        // 밤/새벽: 낮은 일사량, 풍속 변동
        baseWindSpeed = 6 + Math.random() * 4;
        baseSolarIrradiance = 0;
        baseCloudCover = 40 + Math.random() * 20;
      }

      // 랜덤 변동성 추가 (실제 기상 데이터처럼)
      const windVariation = (Math.random() - 0.5) * 2; // -1 ~ +1 m/s
      const solarVariation = (Math.random() - 0.5) * 100; // -50 ~ +50 W/m²
      const cloudVariation = (Math.random() - 0.5) * 10; // -5 ~ +5 %

      // 기온 계산: 현재 시간대에 맞는 현실적인 기온
      const month = now.getMonth(); // 0-11
      const isSummer = month >= 5 && month <= 8; // 6-9월
      const baseTemp = isSummer
        ? 22 + Math.sin((hour - 6) / 12 * Math.PI) * 6 // 여름: 16-28도
        : 8 + Math.sin((hour - 6) / 12 * Math.PI) * 4;  // 겨울: 4-12도

      const newWeather: WeatherData = {
        windSpeed: Math.round((Math.max(0, Math.min(25, baseWindSpeed + windVariation))) * 10) / 10,
        solarIrradiance: Math.round(Math.max(0, Math.min(1000, baseSolarIrradiance + solarVariation))),
        cloudCover: Math.round((Math.max(0, Math.min(100, baseCloudCover + cloudVariation))) * 10) / 10,
        precipitation: Math.random() < 0.1 ? Math.round((Math.random() * 5) * 10) / 10 : 0,
        temperature: Math.round((baseTemp + (Math.random() - 0.5) * 2) * 10) / 10,
      };

      get().updateWeather(newWeather);
    };

    // 기상 데이터 가져오기 함수
    const fetchWeatherData = async () => {
      try {
        const { fetchKMAWeatherData, isKMAAPIAvailable } = await import('@/lib/services/weatherApi');
        
        if (isKMAAPIAvailable()) {
          // 좌표가 제공되면 해당 좌표 사용, 없으면 기본값
          const apiWeather = nx !== undefined && ny !== undefined
            ? await fetchKMAWeatherData(nx, ny)
            : await fetchKMAWeatherData();
          
          if (apiWeather) {
            get().updateWeather(apiWeather);
            return;
          }
        }

        // API가 없거나 실패하면 시뮬레이션 데이터 사용
        simulateRealTimeWeather();
      } catch (error) {
        console.error('기상 데이터 가져오기 실패:', error);
        // 에러 시 시뮬레이션 데이터 사용
        simulateRealTimeWeather();
      }
    };

    // 초기 실행
    fetchWeatherData();

    // 30초마다 업데이트 (탭이 비활성화되어 있어도 계속 실행)
    const interval = setInterval(() => {
      fetchWeatherData();
    }, 30000);

    set({ weatherUpdateInterval: interval });
  },

  stopWeatherUpdateInterval: () => {
    const { weatherUpdateInterval } = get();
    if (weatherUpdateInterval) {
      clearInterval(weatherUpdateInterval);
      set({ weatherUpdateInterval: null });
    }
  },
  
  setSelectedRegion: (region: string) => {
    set({ selectedRegion: region });
    // optimizationInput이 있으면 region도 업데이트
    const { optimizationInput } = get();
    if (optimizationInput) {
      set({ 
        optimizationInput: { 
          ...optimizationInput, 
          region 
        } 
      });
    }
  },
}));


