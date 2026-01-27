// 재생에너지 Mock 데이터
export interface EnergyGeneration {
  solar: number;
  wind: number;
  total: number;
  timestamp: Date;
  // 용량 대비 출력 %
  solarCapacity: number; // MW (설비 용량)
  windCapacity: number;  // MW (설비 용량)
  solarPercentage: number; // %
  windPercentage: number;  // %
}

export interface EnergyForecast {
  hour: number;
  solar: number;
  wind: number;
  temperature: number;
  cloudCover: number;
  // 잉여전력 계산용
  demand?: number;
  excessPower?: number;
}

// 기상 데이터
export interface WeatherData {
  windSpeed: number;      // m/s
  solarIrradiance: number; // W/m²
  cloudCover: number;      // %
  precipitation: number;   // mm
  temperature: number;     // °C
}

// 발전 적합도
export type SuitabilityLevel = 'LOW' | 'MODERATE' | 'HIGH' | 'CUT-OUT RISK';

export interface GenerationSuitability {
  wind: SuitabilityLevel;
  solar: SuitabilityLevel;
}

// Optimization Agent 출력 데이터
export interface OptimizationInput {
  timestamp: string;
  forecast_excess_power: number;
  wind_suitability: SuitabilityLevel;
  solar_suitability: SuitabilityLevel;
  confidence_score: number;
  surplus_duration_hours?: number; // 잉여전력 지속 시간 (h)
  region?: string; // 선택된 지역
}

export interface CurtailmentData {
  todayEvents: number;
  totalLossMWh: number;
  currentStatus: 'normal' | 'warning' | 'curtailment';
  affectedCapacity: number;
}

// 실시간 발전량 (예시)
export const mockRealtimeEnergy: EnergyGeneration = {
  solar: 450.5, // MW
  wind: 320.2,  // MW
  total: 770.7,
  timestamp: new Date(),
  solarCapacity: 620,  // MW (설비 용량)
  windCapacity: 445,   // MW (설비 용량)
  solarPercentage: 72.7, // %
  windPercentage: 72.0,  // %
};

// 실시간 기상 데이터
export const mockWeatherData: WeatherData = {
  windSpeed: 10.5,      // m/s
  solarIrradiance: 850, // W/m²
  cloudCover: 25,       // %
  precipitation: 0,     // mm
  temperature: 22,      // °C
};

// 풍력 적합도 계산 (룰 기반)
export const calculateWindSuitability = (windSpeed: number): SuitabilityLevel => {
  if (windSpeed < 3) return 'LOW';
  if (windSpeed >= 3 && windSpeed < 8) return 'MODERATE';
  if (windSpeed >= 8 && windSpeed <= 14) return 'HIGH';
  return 'CUT-OUT RISK'; // > 14 m/s
};

// 태양광 적합도 계산 (룰 기반)
export const calculateSolarSuitability = (
  irradiance: number,
  cloudCover: number
): SuitabilityLevel => {
  // 일사량이 높고 구름이 적음 → High
  if (irradiance >= 700 && cloudCover < 30) return 'HIGH';
  // 일사량 중간 → Moderate
  if (irradiance >= 300 && irradiance < 700) return 'MODERATE';
  // 일사량 낮음 → Low
  return 'LOW';
};

// 12시간 발전량 예측 (6~12시간, 잉여전력 포함)
const baseDemand = 650; // MW (기준 부하)
export const mockEnergyForecast: EnergyForecast[] = [
  { hour: 6, solar: 50, wind: 270, temperature: 12, cloudCover: 40, demand: baseDemand, excessPower: 0 },
  { hour: 7, solar: 150, wind: 260, temperature: 14, cloudCover: 35, demand: baseDemand, excessPower: 0 },
  { hour: 8, solar: 280, wind: 250, temperature: 16, cloudCover: 30, demand: baseDemand, excessPower: 0 },
  { hour: 9, solar: 380, wind: 240, temperature: 18, cloudCover: 25, demand: baseDemand, excessPower: 0 },
  { hour: 10, solar: 450, wind: 230, temperature: 20, cloudCover: 20, demand: baseDemand, excessPower: 30 },
  { hour: 11, solar: 490, wind: 225, temperature: 22, cloudCover: 15, demand: baseDemand, excessPower: 65 },
  { hour: 12, solar: 520, wind: 220, temperature: 23, cloudCover: 10, demand: baseDemand, excessPower: 90 },
  { hour: 13, solar: 510, wind: 225, temperature: 24, cloudCover: 10, demand: baseDemand, excessPower: 85 },
  { hour: 14, solar: 480, wind: 235, temperature: 24, cloudCover: 15, demand: baseDemand, excessPower: 65 },
  { hour: 15, solar: 420, wind: 250, temperature: 23, cloudCover: 20, demand: baseDemand, excessPower: 20 },
  { hour: 16, solar: 330, wind: 270, temperature: 22, cloudCover: 25, demand: baseDemand, excessPower: 0 },
  { hour: 17, solar: 200, wind: 290, temperature: 20, cloudCover: 30, demand: baseDemand, excessPower: 0 },
];

// 출력 제한 (Curtailment) 데이터
export const mockCurtailmentData: CurtailmentData = {
  todayEvents: 3,
  totalLossMWh: 45.2,
  currentStatus: 'warning',
  affectedCapacity: 120, // MW
};

// 잉여 전력 계산 (간소화)
export const calculateSurplusEnergy = (
  generation: number,
  demand: number
): number => {
  return Math.max(0, generation - demand);
};

// 풍력 발전량 계산 (물리적 공식 기반)
// 풍력 발전량 = 0.5 * 공기밀도 * 터빈효율 * 풍속^3 * 면적
// 간소화: 풍속에 따른 발전량 비율 계산
export const calculateWindGeneration = (
  windSpeed: number, // m/s
  capacity: number // MW (설비 용량)
): number => {
  // 풍속별 발전 효율 (정규화된 곡선)
  let efficiency = 0;
  
  if (windSpeed < 3) {
    // Cut-in 속도 미만: 발전 안 함
    efficiency = 0;
  } else if (windSpeed >= 3 && windSpeed < 8) {
    // Cut-in ~ 정격 속도: 선형 증가
    efficiency = (windSpeed - 3) / 5; // 0 ~ 1
  } else if (windSpeed >= 8 && windSpeed <= 14) {
    // 정격 속도: 최대 효율
    efficiency = 1.0;
  } else if (windSpeed > 14 && windSpeed <= 25) {
    // Cut-out 속도까지: 효율 감소 (안전 모드)
    efficiency = 1.0 - ((windSpeed - 14) / 11) * 0.3; // 최대 30% 감소
  } else {
    // Cut-out 속도 초과: 발전 중단
    efficiency = 0;
  }
  
  // 풍속의 세제곱에 비례 (실제 물리 법칙)
  const powerCoefficient = Math.pow(windSpeed / 10, 3); // 기준 풍속 10m/s
  const normalizedPower = Math.min(powerCoefficient, 1.0); // 최대 1.0으로 제한
  
  return capacity * efficiency * normalizedPower;
};

// 태양광 발전량 계산 (물리적 공식 기반)
// 태양광 발전량 = 일사량 * 패널효율 * 면적 * 구름량 보정
export const calculateSolarGeneration = (
  irradiance: number, // W/m²
  cloudCover: number, // %
  capacity: number // MW (설비 용량)
): number => {
  // 표준 테스트 조건 (STC): 1000 W/m²에서 정격 출력
  const stcIrradiance = 1000; // W/m²
  
  // 일사량 기반 발전량 비율
  const irradianceRatio = Math.min(irradiance / stcIrradiance, 1.0);
  
  // 구름량 보정 (구름이 많을수록 발전량 감소)
  const cloudCorrection = 1.0 - (cloudCover / 100) * 0.7; // 최대 70% 감소
  
  // 온도 보정 (온도가 높을수록 효율 감소) - 간소화
  // 실제로는 온도 데이터 필요하지만 여기서는 일사량과 구름량만 사용
  
  return capacity * irradianceRatio * cloudCorrection;
};

// 시간대별 예측 발전량 계산 (기상 데이터 기반)
export const calculateForecastGeneration = (
  hour: number,
  weatherData: WeatherData,
  windCapacity: number,
  solarCapacity: number
): { wind: number; solar: number; total: number } => {
  // 시간대별 기상 조건 조정 (간단한 모델)
  // 실제로는 시간대별 기상 예보 데이터 필요
  
  // 시간대별 일사량 조정 (태양 고도 고려)
  const solarHourFactor = (hour: number): number => {
    if (hour >= 6 && hour <= 18) {
      // 태양이 떠있는 시간대
      const noon = 12;
      const hoursFromNoon = Math.abs(hour - noon);
      // 정오 기준으로 대칭적인 곡선
      return Math.max(0, 1.0 - Math.pow(hoursFromNoon / 6, 2));
    }
    return 0; // 밤 시간대
  };
  
  // 시간대별 풍속 조정 (간단한 모델)
  const windHourFactor = (hour: number): number => {
    // 일반적으로 밤/새벽에 풍속이 높음
    if (hour >= 0 && hour < 6) return 1.2; // 새벽
    if (hour >= 6 && hour < 12) return 0.9; // 오전
    if (hour >= 12 && hour < 18) return 1.0; // 오후
    return 1.1; // 저녁
  };
  
  // 시간대별 구름량 조정
  const cloudHourFactor = (hour: number): number => {
    // 일반적으로 오후에 구름 증가
    if (hour >= 12 && hour < 18) return 1.1;
    return 1.0;
  };
  
  // 조정된 기상 조건
  const adjustedIrradiance = weatherData.solarIrradiance * solarHourFactor(hour);
  const adjustedWindSpeed = weatherData.windSpeed * windHourFactor(hour);
  const adjustedCloudCover = Math.min(100, weatherData.cloudCover * cloudHourFactor(hour));
  
  // 발전량 계산
  const windGen = calculateWindGeneration(adjustedWindSpeed, windCapacity);
  const solarGen = calculateSolarGeneration(adjustedIrradiance, adjustedCloudCover, solarCapacity);
  
  return {
    wind: windGen,
    solar: solarGen,
    total: windGen + solarGen,
  };
};

// Optimization Agent 출력 데이터 생성
export const generateOptimizationInput = (
  weather: WeatherData,
  forecast: EnergyForecast[],
  currentGeneration: EnergyGeneration
): OptimizationInput => {
  const windSuitability = calculateWindSuitability(weather.windSpeed);
  const solarSuitability = calculateSolarSuitability(
    weather.solarIrradiance,
    weather.cloudCover
  );
  
  // 잉여전력 예측 (향후 6~12시간 중 최대값)
  const maxExcessPower = Math.max(
    ...forecast.map((f) => f.excessPower || 0),
    0
  );
  
  // 신뢰도 점수 (간단한 휴리스틱, 고도화 시 LSTM 예측 정확도 기반)
  const confidenceScore = 0.82; // MVP 기준 고정값
  
  return {
    timestamp: new Date().toISOString(),
    forecast_excess_power: maxExcessPower,
    wind_suitability: windSuitability,
    solar_suitability: solarSuitability,
    confidence_score: confidenceScore,
  };
};


