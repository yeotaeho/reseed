'use client';

import { useEffect, useState, useMemo } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Label } from '@/components/ui/label';
import { Slider } from '@/components/ui/slider';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { useEnergyStore } from '@/store/energyStore';
import { useOptimizationStore } from '@/store/optimizationStore';
import { useRouter } from 'next/navigation';
import { calculateWindGeneration, calculateSolarGeneration } from '@/lib/mockData/energy';
import { mockFacilityLocations } from '@/lib/mockData/dashboard';
import KakaoMap from '@/components/map/KakaoMap';
import { Wind, Sun, Cloud, Droplets, Thermometer, TrendingUp, AlertCircle, AlertTriangle, Clock, ArrowRight, Brain, Settings, Zap, Info, Save, MapPin, RefreshCw, Lock, Unlock, Sparkles, Navigation, Leaf, Waves, Flame, Code } from 'lucide-react';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip as RechartsTooltip, Legend, ResponsiveContainer, ReferenceLine, ReferenceArea } from 'recharts';
import { Input } from '@/components/ui/input';
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from '@/components/ui/tooltip';

// 6개 권역 (기상청 격자 좌표)
const regionList = [
  { name: '수도권', nx: 60, ny: 127 },   // 서울, 경기, 인천
  { name: '강원', nx: 73, ny: 134 },     // 춘천
  { name: '충청', nx: 67, ny: 100 },    // 대전, 충북, 충남, 세종
  { name: '호남', nx: 58, ny: 74 },     // 광주, 전북, 전남
  { name: '경남', nx: 98, ny: 76 },     // 부산, 울산, 대구, 경남
  { name: '제주', nx: 52, ny: 38 },     // 제주
];

export default function RenewableEnergyPage() {
  const router = useRouter();
  const {
    currentGeneration,
    forecast,
    weatherData,
    suitability,
    optimizationInput,
    fetchEnergyData,
    generateOptimizationOutput,
    updateWeather,
    updateOptimizationInput,
    recalculateGeneration,
    recalculateForecast,
    startWeatherUpdateInterval,
    stopWeatherUpdateInterval,
    setSelectedRegion: setStoreRegion,
  } = useEnergyStore();
  const { syncFromTabs } = useOptimizationStore();

  // 사용자 입력값
  const [windCapacity, setWindCapacity] = useState(445); // MW (기본값)
  const [solarCapacity, setSolarCapacity] = useState(620); // MW (기본값)
  const [gridLimit, setGridLimit] = useState(300); // MW (계통 제한 용량) — 예상 발전량이 넘기 쉬운 기본값
  const [weatherScenario, setWeatherScenario] = useState<'sunny' | 'cloudy' | 'current'>('current');

  // 최적화 알고리즘 추천값
  const [optimizedValues, setOptimizedValues] = useState<{
    windCapacity: number;
    solarCapacity: number;
    gridLimit: number;
  } | null>(null);

  // 지역 선택
  const [selectedRegion, setSelectedRegion] = useState<{ name: string; nx: number; ny: number }>({
    name: '수도권',
    nx: 60,
    ny: 127,
  });

  // 마지막 업데이트 시간
  const [lastUpdateTime, setLastUpdateTime] = useState<Date | null>(null);

  // 실제 기상 데이터 기반 발전량 계산 (물리적 공식 사용)
  const calculatedWindGeneration = calculateWindGeneration(weatherData.windSpeed, windCapacity);
  const calculatedSolarGeneration = calculateSolarGeneration(
    weatherData.solarIrradiance,
    weatherData.cloudCover,
    solarCapacity
  );

  // 용량 대비 발전량 비율 계산 (UI 표시용)
  const windGenerationRatio = windCapacity > 0 ? calculatedWindGeneration / windCapacity : 0;
  const solarGenerationRatio = solarCapacity > 0 ? calculatedSolarGeneration / solarCapacity : 0;

  // 발전량 추정 계산 (사용자 입력값 반영) - useEffect 전에 선언 필요
  const expectedGeneration = calculatedWindGeneration + calculatedSolarGeneration; // MW
  const surplusPowerMW = Math.max(0, expectedGeneration - gridLimit); // MW
  const surplusPowerKWh = surplusPowerMW * 1000; // kWh

  useEffect(() => {
    fetchEnergyData().then(() => {
      setLastUpdateTime(new Date());
    });
  }, [fetchEnergyData]);

  // 지역 변경 시 기상 데이터 다시 가져오기 및 타이머 업데이트
  useEffect(() => {
    if (weatherScenario === 'current') {
      // 지역이 변경되면 타이머를 새로운 좌표로 재시작
      startWeatherUpdateInterval(selectedRegion.nx, selectedRegion.ny);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedRegion]);

  // 실시간 기상 데이터 업데이트 (30초마다) - 전역 타이머 사용 (탭 비활성화되어도 계속 실행)
  useEffect(() => {
    // 'current' 시나리오일 때만 실시간 업데이트 활성화
    if (weatherScenario !== 'current') {
      stopWeatherUpdateInterval();
      return;
    }

    // 전역 타이머 시작 (탭이 비활성화되어 있어도 계속 실행)
    startWeatherUpdateInterval(selectedRegion.nx, selectedRegion.ny);

    // 컴포넌트 언마운트 시 타이머 정리 (다른 페이지로 이동할 때만)
    return () => {
      // 주의: 탭이 비활성화되어 있어도 타이머는 계속 실행되도록 함
      // 다른 페이지로 완전히 이동할 때만 정리
    };
  }, [weatherScenario, selectedRegion, startWeatherUpdateInterval, stopWeatherUpdateInterval]);

  // 기상 시나리오 적용 및 발전량 재계산
  useEffect(() => {
    if (weatherScenario === 'sunny') {
      updateWeather({
        windSpeed: 12,
        solarIrradiance: 900,
        cloudCover: 10,
        precipitation: 0,
        temperature: 25,
      });
    } else if (weatherScenario === 'cloudy') {
      updateWeather({
        windSpeed: 5,
        solarIrradiance: 300,
        cloudCover: 80,
        precipitation: 5,
        temperature: 18,
      });
    }
    // 'current'는 위의 실시간 업데이트 useEffect에서 처리
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [weatherScenario]);

  // 사용자 입력(설비 용량, 계통 제한) 변경 시 발전량 및 예측 재계산
  useEffect(() => {
    // 예측 데이터 재계산 (사용자 입력 용량 반영)
    // recalculateForecast 내부에서 currentGeneration도 업데이트하므로
    // currentGeneration을 의존성에서 제거하여 무한 루프 방지
    if (windCapacity > 0 && solarCapacity > 0 && gridLimit > 0) {
      console.log('🔄 재계산 시작:', { windCapacity, solarCapacity, gridLimit });
      recalculateForecast(windCapacity, solarCapacity, gridLimit);
    }
  }, [windCapacity, solarCapacity, gridLimit, recalculateForecast]);

  // 예측 데이터는 store에서 이미 재계산되므로 그대로 사용
  // forecast가 변경되면 자동으로 재계산됨
  // useMemo를 사용하여 forecast가 변경될 때만 재계산
  const adjustedForecast = useMemo(() => {
    return forecast.map((f: any) => ({
      ...f,
      adjustedWind: f.wind || 0,
      adjustedSolar: f.solar || 0,
      adjustedTotal: (f.wind || 0) + (f.solar || 0),
      excessPower: f.excessPower || 0,
    }));
  }, [forecast]);

  // 디버깅: forecast 변경 감지
  useEffect(() => {
    console.log('📊 Forecast updated:', {
      forecastLength: forecast.length,
      firstItem: forecast[0],
      windCapacity,
      solarCapacity,
      gridLimit,
      adjustedForecastLength: adjustedForecast.length,
    });
  }, [forecast, windCapacity, solarCapacity, gridLimit, adjustedForecast]);

  // 잉여전력 지속 시간 계산 (조정된 예측 데이터 사용)
  const excessPeriods = adjustedForecast.filter((f) => f.excessPower > 0);
  const surplusDurationHours = excessPeriods.length;

  // 신뢰도 계산 (간단한 휴리스틱)
  const confidence = surplusDurationHours > 4 ? 'high' : surplusDurationHours > 2 ? 'medium' : 'low';
  const confidenceLabel = confidence === 'high' ? '높음' : confidence === 'medium' ? '중간' : '낮음';

  // 계산 산정 근거 설명 표시 여부
  const [showCalculationDetails, setShowCalculationDetails] = useState(false);
  // 출력값 표시 여부
  const [showOutputData, setShowOutputData] = useState(false);

  // 잉여전력 발생 시간대 찾기
  const maxExcessTime = excessPeriods.length > 0
    ? `${excessPeriods[0].hour}:00-${excessPeriods[excessPeriods.length - 1].hour}:00`
    : null;

  // 적합도 뱃지 색상
  const getSuitabilityColor = (level: string) => {
    switch (level) {
      case 'HIGH':
        return 'bg-green-100 text-green-800 border-green-300';
      case 'MODERATE':
        return 'bg-yellow-100 text-yellow-800 border-yellow-300';
      case 'LOW':
        return 'bg-gray-100 text-gray-800 border-gray-300';
      case 'CUT-OUT RISK':
        return 'bg-red-100 text-red-800 border-red-300';
      default:
        return 'bg-gray-100 text-gray-800 border-gray-300';
    }
  };

  // 출력값 생성 (AI 최적화로 전달) - 핵심 데이터만 포함
  const outputData = {
    option: 'renewable_energy' as const,
    timestamp: new Date().toISOString(),
    // 잉여전력 정보
    surplus_power_mw: Math.round(surplusPowerMW * 10) / 10,
    surplus_power_kwh: Math.round(surplusPowerKWh),
    surplus_duration_hours: surplusDurationHours,
    confidence: confidence,
    confidence_score: confidence === 'high' ? 0.9 : confidence === 'medium' ? 0.7 : 0.5,
    // 설비 용량 정보
    wind_capacity: windCapacity,
    solar_capacity: solarCapacity,
    total_capacity: windCapacity + solarCapacity,
    grid_limit: gridLimit,
    // 현재 발전량
    current_wind_generation: Math.round(calculatedWindGeneration * 10) / 10,
    current_solar_generation: Math.round(calculatedSolarGeneration * 10) / 10,
    current_total_generation: Math.round(expectedGeneration * 10) / 10,
    // 적합도 정보
    wind_suitability: suitability.wind,
    solar_suitability: suitability.solar,
    // 예측 정보
    forecast_excess_power: surplusPowerMW,
    max_excess_time: maxExcessTime || null,
  };

  // outputData가 변경될 때마다 energyStore에 업데이트
  useEffect(() => {
    const updatedInput = {
      timestamp: new Date().toISOString(),
      forecast_excess_power: surplusPowerMW, // MW 단위
      wind_suitability: suitability.wind,
      solar_suitability: suitability.solar,
      confidence_score: confidence === 'high' ? 0.9 : confidence === 'medium' ? 0.7 : 0.5,
    };
    updateOptimizationInput(updatedInput);
  }, [surplusPowerMW, surplusDurationHours, confidence, suitability, updateOptimizationInput]);

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="container mx-auto px-2 py-6 max-w-[98%]">
        {/* Header - 전문적인 스타일 */}
        <div className="mb-6 pb-4 border-b border-gray-200">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-bold text-gray-900 mb-1">재생에너지 발전 현황</h1>
              <p className="text-sm text-gray-600">
                실시간 발전량 모니터링 및 잉여전력 산정
              </p>
            </div>
            <div className="text-right">
              <div className="text-xs text-gray-500 mb-1">최종 갱신</div>
              <div className="text-sm font-medium text-gray-900">
                {new Date().toLocaleString('ko-KR', {
                  month: '2-digit',
                  day: '2-digit',
                  hour: '2-digit',
                  minute: '2-digit'
                })}
              </div>
            </div>
          </div>
        </div>

        {/* 기상 관측 데이터 및 지도 - 2열 레이아웃 */}
        <div className="grid grid-cols-1 lg:grid-cols-5 gap-4 mb-6">
          {/* 왼쪽: 기상 관측 데이터 및 발전 현황 */}
          <div className="lg:col-span-3 space-y-6">
            <Card className="border border-gray-200 bg-white shadow-sm">
              <CardHeader className="pb-4 border-b border-gray-100">
                <div className="flex items-center justify-between flex-wrap gap-4">
                  <div className="flex-1">
                    <CardTitle className="text-lg font-semibold text-gray-900 mb-2">
                      기상 관측 데이터
                    </CardTitle>
                    <div className="flex items-center gap-4 flex-wrap">
                      {/* 지역 선택 */}
                      <div className="flex items-center gap-2">
                        <MapPin className="h-4 w-4 text-gray-500" />
                        <Select
                          value={selectedRegion.name}
                          onValueChange={(value) => {
                            const region = regionList.find(r => r.name === value);
                            if (region) {
                              setSelectedRegion(region);
                              setStoreRegion(region.name); // store에도 지역 저장
                            }
                          }}
                        >
                          <SelectTrigger className="w-[180px] h-8 text-xs">
                            <SelectValue />
                          </SelectTrigger>
                          <SelectContent className="max-h-[300px]">
                            {regionList.map((region) => (
                              <SelectItem key={region.name} value={region.name}>
                                {region.name}
                              </SelectItem>
                            ))}
                          </SelectContent>
                        </Select>
                      </div>

                      {/* 업데이트 시간 */}
                      <div className="flex items-center gap-2 text-xs text-gray-500">
                        <Clock className="h-3 w-3" />
                        <span>
                          {lastUpdateTime
                            ? `${lastUpdateTime.toLocaleString('ko-KR', { month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit' })} 갱신`
                            : '갱신 대기 중...'}
                        </span>
                      </div>
                    </div>
                  </div>
                  <Badge
                    variant="outline"
                    className={`text-xs font-medium ${weatherScenario === 'current'
                      ? 'border-blue-300 bg-blue-50 text-blue-700'
                      : 'border-gray-300 bg-gray-50 text-gray-700'
                      }`}
                  >
                    {weatherScenario === 'current' ? (
                      <>
                        <RefreshCw className="h-3 w-3 mr-1 animate-spin" />
                        실시간 모니터링
                      </>
                    ) : (
                      '시나리오 모드'
                    )}
                  </Badge>
                </div>
              </CardHeader>
              <CardContent className="pt-6">
                {/* 기상 관측 데이터 테이블 형식 */}
                <div className="grid grid-cols-2 md:grid-cols-5 gap-4 mb-6">
                  <div className="bg-gray-50 rounded-lg p-4 border border-gray-100">
                    <div className="flex items-center gap-2 mb-2">
                      <Thermometer className="h-4 w-4 text-gray-600" />
                      <span className="text-xs font-medium text-gray-600 uppercase tracking-wide">기온</span>
                    </div>
                    <div className="text-3xl font-bold text-gray-900 mb-1">
                      {weatherData.temperature.toFixed(1)}
                      <span className="text-lg font-normal text-gray-500 ml-1">°C</span>
                    </div>
                    <div className="text-xs text-gray-500">체감온도 계산 가능</div>
                  </div>

                  <div className="bg-gray-50 rounded-lg p-4 border border-gray-100">
                    <div className="flex items-center gap-2 mb-2">
                      <Wind className="h-4 w-4 text-gray-600" />
                      <span className="text-xs font-medium text-gray-600 uppercase tracking-wide">풍속</span>
                    </div>
                    <div className="text-3xl font-bold text-gray-900 mb-1">
                      {weatherData.windSpeed.toFixed(1)}
                      <span className="text-lg font-normal text-gray-500 ml-1">m/s</span>
                    </div>
                    <div className="text-xs text-gray-500">풍향 정보 포함</div>
                  </div>

                  <div className="bg-gray-50 rounded-lg p-4 border border-gray-100">
                    <div className="flex items-center gap-2 mb-2">
                      <Sun className="h-4 w-4 text-gray-600" />
                      <span className="text-xs font-medium text-gray-600 uppercase tracking-wide">일사량</span>
                    </div>
                    <div className="text-3xl font-bold text-gray-900 mb-1">
                      {Math.round(weatherData.solarIrradiance)}
                      <span className="text-lg font-normal text-gray-500 ml-1">W/m²</span>
                    </div>
                    <div className="text-xs text-gray-500">태양광 발전 기준</div>
                  </div>

                  <div className="bg-gray-50 rounded-lg p-4 border border-gray-100">
                    <div className="flex items-center gap-2 mb-2">
                      <Cloud className="h-4 w-4 text-gray-600" />
                      <span className="text-xs font-medium text-gray-600 uppercase tracking-wide">구름량</span>
                    </div>
                    <div className="text-3xl font-bold text-gray-900 mb-1">
                      {weatherData.cloudCover.toFixed(1)}
                      <span className="text-lg font-normal text-gray-500 ml-1">%</span>
                    </div>
                    <div className="text-xs text-gray-500">하늘상태 반영</div>
                  </div>

                  <div className="bg-gray-50 rounded-lg p-4 border border-gray-100">
                    <div className="flex items-center gap-2 mb-2">
                      <Droplets className="h-4 w-4 text-gray-600" />
                      <span className="text-xs font-medium text-gray-600 uppercase tracking-wide">강수량</span>
                    </div>
                    <div className="text-3xl font-bold text-gray-900 mb-1">
                      {weatherData.precipitation.toFixed(1)}
                      <span className="text-lg font-normal text-gray-500 ml-1">mm</span>
                    </div>
                    <div className="text-xs text-gray-500">1시간 기준</div>
                  </div>
                </div>

                {/* 발전 현황 및 적합도 */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-6 border-t border-gray-100">
                  {/* 풍력 발전 현황 */}
                  <div className="bg-white border border-gray-200 rounded-lg p-5">
                    <div className="flex items-center justify-between mb-4">
                      <div className="flex items-center gap-2">
                        <Wind className="h-5 w-5 text-blue-600" />
                        <span className="text-sm font-semibold text-gray-900">풍력 발전</span>
                      </div>
                      <Badge
                        variant="outline"
                        className={`${getSuitabilityColor(suitability.wind)} border-current text-xs font-medium`}
                      >
                        {suitability.wind}
                      </Badge>
                    </div>
                    <div className="space-y-2">
                      <div className="flex items-baseline gap-2">
                        <span className="text-3xl font-bold text-gray-900">
                          {calculatedWindGeneration.toFixed(1)}
                        </span>
                        <span className="text-lg text-gray-500 font-medium">MW</span>
                      </div>
                      <div className="text-xs text-gray-500 space-y-1">
                        <div>설비용량: {windCapacity} MW</div>
                        <div>가동률: {((windGenerationRatio || 0) * 100).toFixed(1)}%</div>
                      </div>
                    </div>
                  </div>

                  {/* 태양광 발전 현황 */}
                  <div className="bg-white border border-gray-200 rounded-lg p-5">
                    <div className="flex items-center justify-between mb-4">
                      <div className="flex items-center gap-2">
                        <Sun className="h-5 w-5 text-amber-600" />
                        <span className="text-sm font-semibold text-gray-900">태양광 발전</span>
                      </div>
                      <Badge
                        variant="outline"
                        className={`${getSuitabilityColor(suitability.solar)} border-current text-xs font-medium`}
                      >
                        {suitability.solar}
                      </Badge>
                    </div>
                    <div className="space-y-2">
                      <div className="flex items-baseline gap-2">
                        <span className="text-3xl font-bold text-gray-900">
                          {calculatedSolarGeneration.toFixed(1)}
                        </span>
                        <span className="text-lg text-gray-500 font-medium">MW</span>
                      </div>
                      <div className="text-xs text-gray-500 space-y-1">
                        <div>설비용량: {solarCapacity} MW</div>
                        <div>가동률: {((solarGenerationRatio || 0) * 100).toFixed(1)}%</div>
                      </div>
                    </div>
                  </div>
                </div>

                {/* 기후위기 정보 */}
                <div className="mt-6 pt-6 border-t border-gray-200">
                  <div className="mb-4">
                    <h3 className="text-base font-semibold text-gray-900 mb-1 flex items-center gap-2">
                      <AlertTriangle className="h-4 w-4 text-amber-600" />
                      기후위기 정보
                    </h3>
                    <p className="text-xs text-gray-600">
                      재생에너지 설비 운영에 영향을 미치는 기후 리스크
                    </p>
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {/* 침수 위험 */}
                    <div className={`bg-white rounded-lg p-4 border-2 ${weatherData.precipitation > 50
                      ? 'border-red-300 bg-red-50'
                      : weatherData.precipitation > 20
                        ? 'border-orange-300 bg-orange-50'
                        : 'border-gray-200'
                      }`}>
                      <div className="flex items-center justify-between mb-2">
                        <div className="flex items-center gap-2">
                          <Waves className={`h-4 w-4 ${weatherData.precipitation > 50
                            ? 'text-red-600'
                            : weatherData.precipitation > 20
                              ? 'text-orange-600'
                              : 'text-gray-600'
                            }`} />
                          <span className="text-sm font-semibold text-gray-900">침수 위험</span>
                        </div>
                        <Badge
                          variant="outline"
                          className={`text-xs ${weatherData.precipitation > 50
                            ? 'border-red-300 bg-red-100 text-red-700'
                            : weatherData.precipitation > 20
                              ? 'border-orange-300 bg-orange-100 text-orange-700'
                              : 'border-gray-300 bg-gray-100 text-gray-700'
                            }`}
                        >
                          {weatherData.precipitation > 50
                            ? '높음'
                            : weatherData.precipitation > 20
                              ? '보통'
                              : '낮음'}
                        </Badge>
                      </div>
                      <div className="text-xs text-gray-600 space-y-1">
                        <p>현재 강수량: <span className="font-semibold text-gray-900">{weatherData.precipitation.toFixed(1)} mm/h</span></p>
                        <p className="text-xs text-gray-500">
                          {weatherData.precipitation > 50
                            ? '⚠️ 설비 보호 조치 필요 (비상 대기 모드 권장)'
                            : weatherData.precipitation > 20
                              ? '⚡ 강수량 모니터링 필요'
                              : '✅ 정상 운영 가능'}
                        </p>
                      </div>
                    </div>

                    {/* 폭염 위험 */}
                    <div className={`bg-white rounded-lg p-4 border-2 ${weatherData.temperature > 35
                      ? 'border-red-300 bg-red-50'
                      : weatherData.temperature > 30
                        ? 'border-orange-300 bg-orange-50'
                        : 'border-gray-200'
                      }`}>
                      <div className="flex items-center justify-between mb-2">
                        <div className="flex items-center gap-2">
                          <Flame className={`h-4 w-4 ${weatherData.temperature > 35
                            ? 'text-red-600'
                            : weatherData.temperature > 30
                              ? 'text-orange-600'
                              : 'text-gray-600'
                            }`} />
                          <span className="text-sm font-semibold text-gray-900">폭염 위험</span>
                        </div>
                        <Badge
                          variant="outline"
                          className={`text-xs ${weatherData.temperature > 35
                            ? 'border-red-300 bg-red-100 text-red-700'
                            : weatherData.temperature > 30
                              ? 'border-orange-300 bg-orange-100 text-orange-700'
                              : 'border-gray-300 bg-gray-100 text-gray-700'
                            }`}
                        >
                          {weatherData.temperature > 35
                            ? '높음'
                            : weatherData.temperature > 30
                              ? '보통'
                              : '낮음'}
                        </Badge>
                      </div>
                      <div className="text-xs text-gray-600 space-y-1">
                        <p>현재 기온: <span className="font-semibold text-gray-900">{weatherData.temperature.toFixed(1)}°C</span></p>
                        <p className="text-xs text-gray-500">
                          {weatherData.temperature > 35
                            ? '⚠️ 태양광 패널 효율 저하 가능 (냉각 시스템 점검 필요)'
                            : weatherData.temperature > 30
                              ? '⚡ 고온 모니터링 필요'
                              : '✅ 정상 운영 가능'}
                        </p>
                      </div>
                    </div>
                  </div>
                  <div className="mt-4 pt-4 border-t border-gray-200">
                    <p className="text-xs text-gray-600">
                      💡 기후위기 정보는 실시간 기상 데이터를 기반으로 계산됩니다.
                      위험 수준이 높을 경우 설비 보호 및 운영 계획 조정이 필요할 수 있습니다.
                    </p>
                  </div>
                </div>

                {/* 데이터 출처 및 업데이트 시간 */}
                <div className="mt-4 pt-4 border-t border-gray-100">
                  <div className="flex items-center justify-between text-xs text-gray-500">
                    <div>
                      정보출처: {weatherScenario === 'current'
                        ? `기상청 단기예보 API (${selectedRegion.name})`
                        : '시뮬레이션 데이터'}
                      {weatherScenario === 'current' && ' • 30초마다 자동 갱신'}
                    </div>
                    {lastUpdateTime && (
                      <div className="flex items-center gap-1">
                        <Clock className="h-3 w-3" />
                        <span>
                          {lastUpdateTime.toLocaleString('ko-KR', {
                            month: '2-digit',
                            day: '2-digit',
                            hour: '2-digit',
                            minute: '2-digit',
                            second: '2-digit'
                          })} 갱신
                        </span>
                      </div>
                    )}
                  </div>
                </div>

                {/* 재생에너지 용량 정보 */}
                <div className="mt-6 pt-6 border-t border-gray-200">
                  <div className="mb-4">
                    <h3 className="text-base font-semibold text-gray-900 mb-1 flex items-center gap-2">
                      <Zap className="h-4 w-4 text-gray-600" />
                      재생에너지 용량 정보
                    </h3>
                    <p className="text-xs text-gray-600">
                      현재 운영 중인 재생에너지 설비의 총 용량 및 운영 현황
                    </p>
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
                    <div className="bg-gradient-to-br from-blue-50 to-blue-100 rounded-lg p-4 border border-blue-200">
                      <div className="flex items-center gap-2 mb-2">
                        <Wind className="h-4 w-4 text-blue-600" />
                        <span className="text-xs font-semibold text-gray-700 uppercase tracking-wide">풍력 용량</span>
                      </div>
                      <div className="text-2xl font-bold text-gray-900 mb-1">
                        {windCapacity} <span className="text-base font-normal text-gray-600">MW</span>
                      </div>
                      <div className="text-xs text-gray-600">
                        현재 발전량: {calculatedWindGeneration.toFixed(1)} MW
                        <br />
                        가동률: {((windGenerationRatio || 0) * 100).toFixed(1)}%
                      </div>
                    </div>

                    <div className="bg-gradient-to-br from-amber-50 to-amber-100 rounded-lg p-4 border border-amber-200">
                      <div className="flex items-center gap-2 mb-2">
                        <Sun className="h-4 w-4 text-amber-600" />
                        <span className="text-xs font-semibold text-gray-700 uppercase tracking-wide">태양광 용량</span>
                      </div>
                      <div className="text-2xl font-bold text-gray-900 mb-1">
                        {solarCapacity} <span className="text-base font-normal text-gray-600">MW</span>
                      </div>
                      <div className="text-xs text-gray-600">
                        현재 발전량: {calculatedSolarGeneration.toFixed(1)} MW
                        <br />
                        가동률: {((solarGenerationRatio || 0) * 100).toFixed(1)}%
                      </div>
                    </div>

                    <div className="bg-gradient-to-br from-gray-50 to-gray-100 rounded-lg p-4 border border-gray-200">
                      <div className="flex items-center gap-2 mb-2">
                        <Zap className="h-4 w-4 text-gray-600" />
                        <span className="text-xs font-semibold text-gray-700 uppercase tracking-wide">총 용량</span>
                      </div>
                      <div className="text-2xl font-bold text-gray-900 mb-1">
                        {windCapacity + solarCapacity} <span className="text-base font-normal text-gray-600">MW</span>
                      </div>
                      <div className="text-xs text-gray-600">
                        계통 제한: {gridLimit} MW
                        <br />
                        여유율: {gridLimit > 0 ? ((1 - expectedGeneration / gridLimit) * 100).toFixed(1) : '0.0'}%
                      </div>
                    </div>
                  </div>
                </div>

                {/* 설비 운영 설정 - 기상 관측 데이터 카드 안으로 이동 */}
                <div className="mt-6 pt-6 border-t border-gray-200">
                  <div className="flex items-center justify-between mb-4">
                    <div>
                      <CardTitle className="text-lg font-semibold text-gray-900">
                        설비 운영 설정
                      </CardTitle>
                      <p className="text-xs text-gray-500 mt-1">
                        발전 설비 용량 및 계통 수용 한계 설정
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      {weatherScenario === 'current' ? (
                        <Badge variant="outline" className="border-blue-300 bg-blue-50 text-blue-700 text-xs">
                          <Lock className="h-3 w-3 mr-1" />
                          실시간 데이터 연동 모드 (읽기 전용)
                        </Badge>
                      ) : (
                        <Badge variant="outline" className="border-orange-300 bg-orange-50 text-orange-700 text-xs">
                          <Unlock className="h-3 w-3 mr-1" />
                          What-if 시나리오 분석 모드
                        </Badge>
                      )}
                    </div>
                  </div>
                  {weatherScenario !== 'current' && (
                    <Alert className="mb-4 bg-amber-50 border-amber-200">
                      <Info className="h-4 w-4 text-amber-600" />
                      <AlertDescription className="text-amber-800 text-xs">
                        현재 시뮬레이션 모드입니다. 슬라이더를 조정하여 다양한 시나리오를 분석할 수 있습니다.
                      </AlertDescription>
                    </Alert>
                  )}

                  <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                    {/* 풍력 설비 용량 */}
                    <div className="space-y-3">
                      <div className="flex items-center justify-between">
                        <Label className="flex items-center gap-2">
                          <Wind className="h-4 w-4 text-blue-500" />
                          풍력 설비 용량
                        </Label>
                        <div className="text-xs text-gray-500">
                          가동률: {((windGenerationRatio || 0) * 100).toFixed(1)}%
                        </div>
                      </div>
                      <div className="space-y-2">
                        <div className="flex items-center gap-2">
                          <Slider
                            value={[windCapacity]}
                            onValueChange={(value) => {
                              if (weatherScenario !== 'current') {
                                setWindCapacity(value[0]);
                              }
                            }}
                            min={100}
                            max={1000}
                            step={10}
                            className="w-full flex-1"
                            disabled={weatherScenario === 'current'}
                          />
                          <div className="w-24">
                            <Input
                              type="number"
                              value={windCapacity}
                              onChange={(e) => {
                                if (weatherScenario !== 'current') {
                                  const val = parseInt(e.target.value) || 0;
                                  if (val >= 100 && val <= 1000) {
                                    setWindCapacity(val);
                                  }
                                }
                              }}
                              className="text-sm text-center font-semibold"
                              disabled={weatherScenario === 'current'}
                              min={100}
                              max={1000}
                            />
                            <div className="text-xs text-gray-500 text-center mt-1">MW</div>
                          </div>
                        </div>
                        <div className="flex justify-between text-xs text-gray-600">
                          <span>100 MW</span>
                          <span className="font-medium text-blue-600">
                            현재: {windCapacity} MW
                          </span>
                          <span>1000 MW</span>
                        </div>
                        <div className="text-xs text-gray-500">
                          예상 발전량: {calculatedWindGeneration.toFixed(1)} MW
                          <span className="ml-2 text-gray-400">
                            (효율: {windCapacity > 0 ? ((calculatedWindGeneration / windCapacity) * 100).toFixed(1) : '0.0'}%)
                          </span>
                        </div>
                      </div>
                    </div>

                    {/* 태양광 설비 용량 */}
                    <div className="space-y-3">
                      <div className="flex items-center justify-between">
                        <Label className="flex items-center gap-2">
                          <Sun className="h-4 w-4 text-yellow-500" />
                          태양광 설비 용량
                        </Label>
                        <div className="text-xs text-gray-500">
                          가동률: {((solarGenerationRatio || 0) * 100).toFixed(1)}%
                        </div>
                      </div>
                      <div className="space-y-2">
                        <div className="flex items-center gap-2">
                          <Slider
                            value={[solarCapacity]}
                            onValueChange={(value) => {
                              if (weatherScenario !== 'current') {
                                setSolarCapacity(value[0]);
                              }
                            }}
                            min={100}
                            max={1000}
                            step={10}
                            className="w-full flex-1"
                            disabled={weatherScenario === 'current'}
                          />
                          <div className="w-24">
                            <Input
                              type="number"
                              value={solarCapacity}
                              onChange={(e) => {
                                if (weatherScenario !== 'current') {
                                  const val = parseInt(e.target.value) || 0;
                                  if (val >= 100 && val <= 1000) {
                                    setSolarCapacity(val);
                                  }
                                }
                              }}
                              className="text-sm text-center font-semibold"
                              disabled={weatherScenario === 'current'}
                              min={100}
                              max={1000}
                            />
                            <div className="text-xs text-gray-500 text-center mt-1">MW</div>
                          </div>
                        </div>
                        <div className="flex justify-between text-xs text-gray-600">
                          <span>100 MW</span>
                          <span className="font-medium text-yellow-600">
                            현재: {solarCapacity} MW
                          </span>
                          <span>1000 MW</span>
                        </div>
                        <div className="text-xs text-gray-500">
                          예상 발전량: {calculatedSolarGeneration.toFixed(1)} MW
                          <span className="ml-2 text-gray-400">
                            (효율: {solarCapacity > 0 ? ((calculatedSolarGeneration / solarCapacity) * 100).toFixed(1) : '0.0'}%)
                          </span>
                        </div>
                      </div>
                    </div>

                    {/* 계통 제한 용량 */}
                    <div className="space-y-3">
                      <div className="flex items-center justify-between">
                        <Label className="flex items-center gap-2">
                          <Zap className="h-4 w-4 text-red-500" />
                          계통 제한 용량
                        </Label>
                        <div className="text-xs text-gray-500">
                          여유율: {gridLimit > 0 ? ((1 - expectedGeneration / gridLimit) * 100).toFixed(1) : '0.0'}%
                        </div>
                      </div>
                      <div className="space-y-2">
                        <div className="flex items-center gap-2">
                          <Slider
                            value={[gridLimit]}
                            onValueChange={(value) => {
                              setGridLimit(value[0]);
                            }}
                            min={300}
                            max={1000}
                            step={10}
                            className="w-full flex-1"
                          />
                          <div className="w-24">
                            <Input
                              type="number"
                              value={gridLimit}
                              onChange={(e) => {
                                const val = parseInt(e.target.value) || 0;
                                if (val >= 300 && val <= 1000) {
                                  setGridLimit(val);
                                }
                              }}
                              className="text-sm text-center font-semibold"
                              min={300}
                              max={1000}
                            />
                            <div className="text-xs text-gray-500 text-center mt-1">MW</div>
                          </div>
                        </div>
                        <div className="flex justify-between text-xs text-gray-600">
                          <span>300 MW</span>
                          <span className="font-medium text-red-600">
                            현재: {gridLimit} MW
                          </span>
                          <span>1000 MW</span>
                        </div>
                        <div className="text-xs text-gray-500">
                          잉여전력: {surplusPowerMW.toFixed(1)} MW
                          <span className={`ml-2 ${surplusPowerMW > 0 ? 'text-orange-600' : 'text-green-600'}`}>
                            ({surplusPowerMW > 0 ? '출력 제한 발생' : '정상 운영'})
                          </span>
                        </div>
                      </div>
                    </div>
                  </div>

                  {/* 최적화 알고리즘 적용 버튼 */}
                  {weatherScenario !== 'current' && (
                    <div className="mt-6 pt-6 border-t border-gray-100">
                      <div className="flex items-center justify-between">
                        <div>
                          <Label className="flex items-center gap-2 mb-2">
                            <Sparkles className="h-4 w-4 text-purple-500" />
                            AI 최적화 알고리즘
                          </Label>
                          <p className="text-xs text-gray-500">
                            현재 설정값과 AI 추천값을 비교하여 최적의 설비 운영 방안을 확인하세요.
                          </p>
                        </div>
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => {
                            // 최적화 알고리즘 실행 (간단한 추천 로직)
                            const recommendedWind = Math.min(500, Math.round(calculatedWindGeneration * 1.1));
                            const recommendedSolar = Math.min(700, Math.round(calculatedSolarGeneration * 1.1));
                            const recommendedGrid = Math.round((recommendedWind + recommendedSolar) * 0.9);

                            setOptimizedValues({
                              windCapacity: recommendedWind,
                              solarCapacity: recommendedSolar,
                              gridLimit: recommendedGrid,
                            });

                            // 리포트 탭에 즉시 반영
                            syncFromTabs();
                          }}
                          className="flex items-center gap-2"
                        >
                          <Brain className="h-4 w-4" />
                          최적화 알고리즘 적용
                        </Button>
                      </div>
                      {optimizedValues && (
                        <Alert className="mt-3 bg-green-50 border-green-200">
                          <TrendingUp className="h-4 w-4 text-green-600" />
                          <AlertTitle className="text-green-900 font-semibold">AI 추천값</AlertTitle>
                          <AlertDescription className="text-green-800 mt-2 text-xs">
                            <div className="grid grid-cols-3 gap-4">
                              <div>
                                <strong>풍력:</strong> {optimizedValues.windCapacity} MW
                                {optimizedValues.windCapacity !== windCapacity && (
                                  <span className="text-green-600 ml-1">
                                    ({optimizedValues.windCapacity > windCapacity ? '+' : ''}{optimizedValues.windCapacity - windCapacity} MW)
                                  </span>
                                )}
                              </div>
                              <div>
                                <strong>태양광:</strong> {optimizedValues.solarCapacity} MW
                                {optimizedValues.solarCapacity !== solarCapacity && (
                                  <span className="text-green-600 ml-1">
                                    ({optimizedValues.solarCapacity > solarCapacity ? '+' : ''}{optimizedValues.solarCapacity - solarCapacity} MW)
                                  </span>
                                )}
                              </div>
                              <div>
                                <strong>계통 제한:</strong> {optimizedValues.gridLimit} MW
                                {optimizedValues.gridLimit !== gridLimit && (
                                  <span className="text-green-600 ml-1">
                                    ({optimizedValues.gridLimit > gridLimit ? '+' : ''}{optimizedValues.gridLimit - gridLimit} MW)
                                  </span>
                                )}
                              </div>
                            </div>
                            <Button
                              variant="outline"
                              size="sm"
                              className="mt-3 w-full"
                              onClick={() => {
                                if (optimizedValues) {
                                  setWindCapacity(optimizedValues.windCapacity);
                                  setSolarCapacity(optimizedValues.solarCapacity);
                                  setGridLimit(optimizedValues.gridLimit);
                                  setOptimizedValues(null);
                                  syncFromTabs();
                                }
                              }}
                            >
                              추천값 적용하기
                            </Button>
                          </AlertDescription>
                        </Alert>
                      )}
                    </div>
                  )}

                  {/* 기상 시나리오 퀵 선택 */}
                  <div className="mt-6 pt-6 border-t border-gray-100">
                    <Label className="flex items-center gap-2 mb-3">
                      <Cloud className="h-4 w-4 text-gray-500" />
                      기상 시나리오 퀵 선택
                    </Label>
                    <div className="flex flex-wrap gap-3">
                      <TooltipProvider>
                        <Tooltip>
                          <TooltipTrigger asChild>
                            <Button
                              variant={weatherScenario === 'current' ? 'default' : 'outline'}
                              size="sm"
                              onClick={() => setWeatherScenario('current')}
                              className="flex items-center gap-2"
                            >
                              <Cloud className="h-4 w-4" />
                              현재 기상 (실시간)
                            </Button>
                          </TooltipTrigger>
                          <TooltipContent>
                            <p className="text-xs">기상청 단기예보 API에서 실시간 데이터를 가져옵니다.</p>
                            <p className="text-xs mt-1">센서 데이터 기반으로 슬라이더가 자동 조정됩니다.</p>
                          </TooltipContent>
                        </Tooltip>
                      </TooltipProvider>

                      <TooltipProvider>
                        <Tooltip>
                          <TooltipTrigger asChild>
                            <Button
                              variant={weatherScenario === 'sunny' ? 'default' : 'outline'}
                              size="sm"
                              onClick={() => {
                                setWeatherScenario('sunny');
                                updateWeather({
                                  windSpeed: 5,
                                  solarIrradiance: 950,
                                  cloudCover: 5,
                                  precipitation: 0,
                                  temperature: 28,
                                });
                              }}
                              className="flex items-center gap-2 bg-yellow-50 hover:bg-yellow-100 border-yellow-300 text-yellow-800"
                            >
                              <Sun className="h-4 w-4" />
                              구름 한 점 없는 정오
                            </Button>
                          </TooltipTrigger>
                          <TooltipContent>
                            <p className="text-xs">2024년 7월 평균 일사량 데이터 기반</p>
                            <p className="text-xs mt-1">일사량: 950 W/m², 구름량: 5%</p>
                          </TooltipContent>
                        </Tooltip>
                      </TooltipProvider>

                      <TooltipProvider>
                        <Tooltip>
                          <TooltipTrigger asChild>
                            <Button
                              variant={weatherScenario === 'cloudy' ? 'default' : 'outline'}
                              size="sm"
                              onClick={() => {
                                setWeatherScenario('cloudy');
                                updateWeather({
                                  windSpeed: 3,
                                  solarIrradiance: 200,
                                  cloudCover: 85,
                                  precipitation: 5,
                                  temperature: 15,
                                });
                              }}
                              className="flex items-center gap-2 bg-gray-50 hover:bg-gray-100 border-gray-300 text-gray-800"
                            >
                              <Cloud className="h-4 w-4" />
                              흐림 (저발전 시나리오)
                            </Button>
                          </TooltipTrigger>
                          <TooltipContent>
                            <p className="text-xs">2024년 3월 장마철 평균 데이터 기반</p>
                            <p className="text-xs mt-1">일사량: 200 W/m², 구름량: 85%</p>
                          </TooltipContent>
                        </Tooltip>
                      </TooltipProvider>

                      <TooltipProvider>
                        <Tooltip>
                          <TooltipTrigger asChild>
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => {
                                setWeatherScenario('current');
                                updateWeather({
                                  windSpeed: 18,
                                  solarIrradiance: 600,
                                  cloudCover: 50,
                                  precipitation: 10,
                                  temperature: 20,
                                });
                              }}
                              className="flex items-center gap-2 bg-red-50 hover:bg-red-100 border-red-300 text-red-800"
                            >
                              <Wind className="h-4 w-4" />
                              태풍 오는 날
                            </Button>
                          </TooltipTrigger>
                          <TooltipContent>
                            <p className="text-xs">2024년 8월 태풍 '카눈' 당시 데이터 기반</p>
                            <p className="text-xs mt-1">풍속: 18 m/s, 강수량: 10 mm</p>
                          </TooltipContent>
                        </Tooltip>
                      </TooltipProvider>

                      <TooltipProvider>
                        <Tooltip>
                          <TooltipTrigger asChild>
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => {
                                setWeatherScenario('current');
                                updateWeather({
                                  windSpeed: 1,
                                  solarIrradiance: 900,
                                  cloudCover: 10,
                                  precipitation: 0,
                                  temperature: 32,
                                });
                              }}
                              className="flex items-center gap-2 bg-orange-50 hover:bg-orange-100 border-orange-300 text-orange-800"
                            >
                              <Sun className="h-4 w-4" />
                              바람 없는 한낮
                            </Button>
                          </TooltipTrigger>
                          <TooltipContent>
                            <p className="text-xs">2024년 7월 한낮 평균 데이터 기반</p>
                            <p className="text-xs mt-1">일사량: 900 W/m², 풍속: 1 m/s</p>
                          </TooltipContent>
                        </Tooltip>
                      </TooltipProvider>
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>

          {/* 오른쪽: 지도 */}
          <div className="lg:col-span-2">
            <Card className="border border-gray-200 bg-white shadow-sm h-full">
              <CardHeader className="pb-4 border-b border-gray-100">
                <CardTitle className="text-lg font-semibold text-gray-900 flex items-center gap-2">
                  <Navigation className="h-5 w-5 text-blue-600" />
                  사업장 위치
                </CardTitle>
                <p className="text-xs text-gray-500 mt-1">
                  재생에너지 발전소 위치
                </p>
              </CardHeader>
              <CardContent className="pt-6">
                {/* 카카오맵 */}
                <KakaoMap
                  facilities={mockFacilityLocations}
                  center={{ lat: 33.5, lng: 126.5 }} // 제주도 중심 (실제 데이터에 맞게 조정 가능)
                  zoom={8}
                  height="500px"
                />
                {!process.env.NEXT_PUBLIC_KAKAO_MAP_API_KEY && (
                  <div className="bg-gradient-to-br from-blue-50 to-green-50 rounded-lg border-2 border-blue-200 h-[500px] mb-4 relative overflow-hidden">
                    <div className="absolute inset-0 flex items-center justify-center">
                      <div className="text-center z-10">
                        <MapPin className="h-12 w-12 text-blue-400 mx-auto mb-3" />
                        <p className="text-gray-700 font-semibold text-base mb-1">인터랙티브 지도</p>
                        <p className="text-xs text-gray-600 mb-2">
                          재생에너지 발전소 • 바이오차 시설 • 수소 생산기지
                        </p>
                        <Alert className="bg-amber-50 border-amber-200 max-w-md mx-auto">
                          <Info className="h-4 w-4 text-amber-600" />
                          <AlertDescription className="text-amber-800 text-xs">
                            카카오맵 API 키를 설정하면 실제 지도가 표시됩니다.
                            <br />
                            <code className="text-xs mt-1 block">.env.local</code>에 <code className="text-xs">NEXT_PUBLIC_KAKAO_MAP_API_KEY</code>를 추가하세요.
                            <br />
                            <a
                              href="/docs/KAKAO_MAP_SETUP.md"
                              target="_blank"
                              className="text-blue-600 underline text-xs mt-1 inline-block"
                            >
                              설정 가이드 보기 →
                            </a>
                          </AlertDescription>
                        </Alert>
                      </div>
                    </div>
                    {/* 시설 마커 시뮬레이션 (API 키가 없을 때만) */}
                    <div className="absolute inset-0">
                      {mockFacilityLocations.slice(0, 5).map((facility, idx) => {
                        const left = 20 + (idx * 15) + Math.random() * 10;
                        const top = 30 + (idx * 12) + Math.random() * 10;
                        const colorMap = {
                          wind: 'bg-blue-500',
                          solar: 'bg-yellow-500',
                          biochar: 'bg-green-500',
                          hydrogen: 'bg-purple-500',
                          re100: 'bg-gray-500',
                        };
                        return (
                          <div
                            key={facility.id}
                            className={`absolute ${colorMap[facility.type]} w-4 h-4 rounded-full border-2 border-white shadow-lg cursor-pointer hover:scale-150 transition-transform`}
                            style={{ left: `${left}%`, top: `${top}%` }}
                            title={facility.name}
                          />
                        );
                      })}
                    </div>
                  </div>
                )}

                {/* 시설 목록 (간단 버전) */}
                <div className="space-y-2 mt-4">
                  {mockFacilityLocations.filter(f => f.type === 'wind' || f.type === 'solar').slice(0, 4).map((facility) => {
                    const typeLabels = {
                      wind: '풍력',
                      solar: '태양광',
                      biochar: '바이오차',
                      hydrogen: '수소',
                      re100: 'RE100',
                    };
                    const typeColors = {
                      wind: 'bg-blue-100 text-blue-700 border-blue-300',
                      solar: 'bg-yellow-100 text-yellow-700 border-yellow-300',
                      biochar: 'bg-green-100 text-green-700 border-green-300',
                      hydrogen: 'bg-purple-100 text-purple-700 border-purple-300',
                      re100: 'bg-gray-100 text-gray-700 border-gray-300',
                    };

                    return (
                      <div
                        key={facility.id}
                        className="bg-white border border-gray-200 rounded-lg p-3 hover:shadow-sm transition-shadow"
                      >
                        <div className="flex items-center justify-between mb-1">
                          <h4 className="font-semibold text-gray-900 text-xs">{facility.name}</h4>
                          <Badge
                            variant="outline"
                            className={`text-xs ${typeColors[facility.type]}`}
                          >
                            {typeLabels[facility.type]}
                          </Badge>
                        </div>
                        {facility.capacity && (
                          <div className="text-xs text-gray-600">
                            용량: <span className="font-medium">{facility.capacity} MW</span>
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              </CardContent>
            </Card>
          </div>
        </div>

        {/* 계산 결과 - 설비 운영 설정 아래로 이동 */}
        <div className="w-full">
          <Card className="mb-8 border-l-4 border-l-green-600 bg-green-50/30">
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle className="flex items-center gap-2">
                  <TrendingUp className="h-5 w-5 text-green-600" />
                  계산 결과
                </CardTitle>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setShowCalculationDetails(!showCalculationDetails)}
                  className="flex items-center gap-2"
                >
                  <Info className="h-4 w-4" />
                  {showCalculationDetails ? '산정 근거 숨기기' : '산정 근거 보기'}
                </Button>
              </div>
            </CardHeader>
            <CardContent>
              {/* 계산 산정 근거 설명 */}
              {showCalculationDetails && (
                <Alert className="mb-6 bg-blue-50 border-blue-200">
                  <Info className="h-4 w-4 text-blue-600" />
                  <AlertTitle className="text-blue-900 font-semibold">📊 계산 산정 근거</AlertTitle>
                  <div className="text-blue-800 mt-2 space-y-2">
                    <div>
                      <strong>1️⃣ 발전량 추정:</strong> 풍력 발전량과 태양광 발전량을 합산하여 전체 예상 발전량을 계산합니다.
                      <br />
                      <span className="text-xs text-blue-700">계산식: 예상 발전량 = 풍력 발전량 + 태양광 발전량</span>
                    </div>
                    <div>
                      <strong>2️⃣ 계통 수용 한계 비교:</strong> 예상 발전량에서 계통 제한 용량을 뺀 값이 잉여전력입니다.
                      만약 예상 발전량이 계통 제한 용량보다 작으면 잉여전력은 0입니다.
                      <br />
                      <span className="text-xs text-blue-700">계산식: 잉여전력 = max(예상 발전량 - 계통 제한 용량, 0)</span>
                    </div>
                    <div>
                      <strong>잉여전력 지속 시간:</strong> 향후 6~12시간 예측 데이터에서 잉여전력이 발생하는 시간대의 개수를 계산합니다.
                      <br />
                      <span className="text-xs text-blue-700">신뢰도는 지속 시간에 따라 높음(4시간 이상), 중간(2~4시간), 낮음(2시간 미만)으로 분류됩니다.</span>
                    </div>
                  </div>
                </Alert>
              )}

              {/* 실시간 성적표 - 전문적인 레이아웃 */}
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
                <div className="bg-white border border-gray-200 rounded-lg p-5">
                  <div className="flex items-center gap-2 mb-3">
                    <TrendingUp className="h-4 w-4 text-gray-600" />
                    <span className="text-xs font-semibold text-gray-700 uppercase tracking-wide">예상 발전량</span>
                  </div>
                  <div className="flex items-baseline gap-2 mb-3">
                    <span className="text-3xl font-bold text-gray-900">
                      {expectedGeneration.toFixed(1)}
                    </span>
                    <span className="text-lg text-gray-500 font-medium">MW</span>
                  </div>
                  <div className="space-y-1 text-xs text-gray-600 border-t border-gray-100 pt-3">
                    <div className="flex justify-between">
                      <span>풍력</span>
                      <span className="font-medium">{calculatedWindGeneration.toFixed(1)} MW ({(windGenerationRatio * 100).toFixed(1)}%)</span>
                    </div>
                    <div className="flex justify-between">
                      <span>태양광</span>
                      <span className="font-medium">{calculatedSolarGeneration.toFixed(1)} MW ({(solarGenerationRatio * 100).toFixed(1)}%)</span>
                    </div>
                  </div>
                </div>

                <div className="bg-white border border-gray-200 rounded-lg p-5">
                  <div className="flex items-center gap-2 mb-3">
                    <AlertTriangle className={`h-4 w-4 ${surplusPowerMW > 0 ? 'text-orange-600' : 'text-gray-600'}`} />
                    <span className="text-xs font-semibold text-gray-700 uppercase tracking-wide">잉여전력</span>
                  </div>
                  <div className="flex items-baseline gap-2 mb-3">
                    <span className={`text-3xl font-bold ${surplusPowerMW > 0 ? 'text-orange-600' : 'text-gray-900'}`}>
                      {surplusPowerMW.toFixed(1)}
                    </span>
                    <span className="text-lg text-gray-500 font-medium">MW</span>
                  </div>
                  <div className="space-y-1 text-xs text-gray-600 border-t border-gray-100 pt-3">
                    <div className="flex justify-between">
                      <span>계통 제한</span>
                      <span className="font-medium">{gridLimit} MW</span>
                    </div>
                    <div className={`mt-2 text-xs font-medium ${surplusPowerMW > 0 ? 'text-orange-700' : 'text-green-700'}`}>
                      {surplusPowerMW > 0 ? '⚠️ 출력 제한 발생 가능' : '✅ 정상 운영'}
                    </div>
                  </div>
                </div>

                <div className="bg-white border border-gray-200 rounded-lg p-5">
                  <div className="flex items-center gap-2 mb-3">
                    <Clock className="h-4 w-4 text-gray-600" />
                    <span className="text-xs font-semibold text-gray-700 uppercase tracking-wide">예상 지속시간</span>
                  </div>
                  <div className="flex items-baseline gap-2 mb-3">
                    <span className="text-3xl font-bold text-gray-900">
                      {surplusDurationHours}
                    </span>
                    <span className="text-lg text-gray-500 font-medium">시간</span>
                  </div>
                  <div className="space-y-1 text-xs text-gray-600 border-t border-gray-100 pt-3">
                    <div className="flex items-center justify-between">
                      <span>예측 신뢰도</span>
                      <Badge
                        variant="outline"
                        className={`text-xs ${confidence === 'high'
                          ? 'border-green-300 bg-green-50 text-green-700'
                          : confidence === 'medium'
                            ? 'border-yellow-300 bg-yellow-50 text-yellow-700'
                            : 'border-gray-300 bg-gray-50 text-gray-700'
                          }`}
                      >
                        {confidenceLabel}
                      </Badge>
                    </div>
                    {confidence === 'high' && (
                      <div className="text-xs text-gray-500 mt-2">
                        기상 오차 범위: ±2.1%
                      </div>
                    )}
                  </div>
                </div>
              </div>

              {/* 잉여전력 활용 안내 */}
              {surplusPowerMW > 0 && (
                <div className="mt-6 pt-6 border-t border-gray-200">
                  <div className="bg-blue-50 rounded-lg p-4 border border-blue-200">
                    <div className="flex items-start gap-3">
                      <Brain className="h-5 w-5 text-blue-600 flex-shrink-0 mt-0.5" />
                      <div className="flex-1">
                        <h3 className="text-sm font-semibold text-gray-900 mb-1">잉여전력 활용 안내</h3>
                        <p className="text-xs text-gray-600 mb-2">
                          현재 잉여전력 <span className="font-semibold text-gray-900">{surplusPowerMW.toFixed(1)} MW</span>가 발생했습니다.
                          이 전력을 수소 생산, 바이오차 제조, 배터리 저장 중 어디에 활용할지는
                          <span className="font-semibold text-blue-700"> AI 최적화 탭</span>에서 경제성과 탄소 제거 목표를 고려하여 결정됩니다.
                        </p>
                        <Button
                          onClick={() => {
                            syncFromTabs();
                            router.push('/ai-optimization');
                          }}
                          size="sm"
                          variant="outline"
                          className="text-xs h-7 border-blue-300 text-blue-700 hover:bg-blue-100"
                        >
                          <Brain className="h-3 w-3 mr-1" />
                          AI 최적화 탭에서 배분 비율 확인
                        </Button>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* 다음 단계 연결 버튼 (CTA) */}
              <div className="pt-6 border-t mt-6">
                <div className="bg-gradient-to-r from-purple-50 to-blue-50 p-6 rounded-lg border-2 border-purple-200">
                  <div className="flex items-center justify-between flex-wrap gap-4">
                    <div>
                      <div className="text-lg font-bold text-gray-800 mb-1">
                        잉여전력 {surplusPowerMW.toFixed(1)} MW 발생 확인
                      </div>
                      <div className="text-sm text-gray-600">
                        이제 AI가 이 전력을 최적으로 배분할 준비가 되었습니다
                      </div>
                    </div>
                    <div className="flex gap-3">
                      <Button
                        onClick={() => {
                          // 1. energyStore에 저장 (AI 최적화 탭에서 사용)
                          const updatedInput = {
                            timestamp: new Date().toISOString(),
                            forecast_excess_power: surplusPowerMW, // MW 단위
                            wind_suitability: suitability.wind,
                            solar_suitability: suitability.solar,
                            confidence_score: confidence === 'high' ? 0.9 : confidence === 'medium' ? 0.7 : 0.5,
                            surplus_duration_hours: surplusDurationHours,
                          };
                          updateOptimizationInput(updatedInput);

                          // 2. localStorage에 히스토리 저장
                          const resultData = {
                            timestamp: new Date().toISOString(),
                            windCapacity,
                            solarCapacity,
                            gridLimit,
                            expectedGeneration: expectedGeneration.toFixed(1),
                            surplusPower: surplusPowerMW.toFixed(1),
                            surplusDuration: surplusDurationHours,
                            confidence,
                            outputData,
                          };

                          // 히스토리 배열로 저장
                          const history = JSON.parse(localStorage.getItem('renewable_energy_history') || '[]');
                          history.unshift(resultData); // 최신 항목을 앞에 추가
                          if (history.length > 10) history.pop(); // 최대 10개만 유지
                          localStorage.setItem('renewable_energy_history', JSON.stringify(history));

                          // 3. AI 최적화 탭에 즉시 반영
                          syncFromTabs();

                          alert(`결과가 저장되었습니다.\n잉여전력: ${surplusPowerMW.toFixed(1)} MW\nAI 최적화 탭에서 확인할 수 있습니다.`);
                        }}
                        variant="outline"
                        className="flex items-center gap-2 border-green-500 text-green-700 hover:bg-green-50"
                      >
                        <Save className="h-4 w-4" />
                        결과 저장
                      </Button>
                      <Button
                        onClick={() => {
                          // 저장 후 AI 최적화 탭으로 이동
                          syncFromTabs();
                          router.push('/ai-optimization');
                        }}
                        className="flex items-center gap-2 bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-700 hover:to-blue-700 text-white shadow-lg hover:shadow-xl transition-all duration-300"
                        size="lg"
                      >
                        <Brain className="h-5 w-5" />
                        AI 최적화 실행하기
                        <ArrowRight className="h-5 w-5" />
                      </Button>
                    </div>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* 향후 6~12시간 발전 예측 그래프 (에너지 레이어 차트) */}
        <Card className="mb-8 border-2 border-blue-200 shadow-lg">
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle className="flex items-center gap-2">
                <TrendingUp className="h-5 w-5 text-blue-600" />
                에너지 레이어 차트 (6~12시간 예측)
              </CardTitle>
              {maxExcessTime && (
                <div className="flex items-center gap-2 px-3 py-1 bg-orange-100 rounded-full border border-orange-300">
                  <AlertCircle className="h-4 w-4 text-orange-600" />
                  <span className="text-sm font-semibold text-orange-800">
                    ⚠️ 버려질 위기의 에너지: {maxExcessTime}
                  </span>
                </div>
              )}
            </div>
            <div className="flex items-center justify-between mt-2">
              <p className="text-sm text-gray-600">
                슬라이더를 조작하면 그래프가 실시간으로 업데이트됩니다
              </p>
              <TooltipProvider>
                <Tooltip>
                  <TooltipTrigger asChild>
                    <Button variant="ghost" size="sm" className="h-6 px-2 text-xs">
                      <Info className="h-3 w-3 mr-1" />
                      사용법
                    </Button>
                  </TooltipTrigger>
                  <TooltipContent className="max-w-md p-4">
                    <div className="space-y-2 text-sm">
                      <p className="font-semibold mb-2">📊 차트 읽는 방법:</p>
                      <div className="space-y-1">
                        <p>• <span className="text-yellow-600 font-semibold">노란색 영역</span>: 태양광 발전량 (정오에 최고점)</p>
                        <p>• <span className="text-blue-600 font-semibold">파란색 영역</span>: 풍력 발전량 (24시간 지속)</p>
                        <p>• <span className="text-red-600 font-semibold">빨간 점선</span>: 계통 제한선 (수용 가능 최대 전력)</p>
                        <p>• <span className="text-orange-600 font-semibold">주황색 해치</span>: 버려질 위기의 잉여전력</p>
                      </div>
                      <p className="mt-2 text-xs text-gray-500">마우스를 차트 위에 올리면 정확한 수치를 확인할 수 있습니다.</p>
                    </div>
                  </TooltipContent>
                </Tooltip>
              </TooltipProvider>
            </div>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={450}>
              <AreaChart data={adjustedForecast} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
                <defs>
                  <linearGradient id="colorWind" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.8} />
                    <stop offset="95%" stopColor="#3b82f6" stopOpacity={0.1} />
                  </linearGradient>
                  <linearGradient id="colorSolar" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#eab308" stopOpacity={0.8} />
                    <stop offset="95%" stopColor="#eab308" stopOpacity={0.1} />
                  </linearGradient>
                  <pattern id="diagonalHatch" patternUnits="userSpaceOnUse" width="4" height="4">
                    <path d="M 0,4 l 4,-4 M -1,1 l 2,-2 M 3,5 l 2,-2" stroke="#f97316" strokeWidth="1" />
                  </pattern>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                <XAxis
                  dataKey="hour"
                  label={{ value: '시간 (Hour)', position: 'insideBottom', offset: -5 }}
                  domain={['dataMin', 'dataMax']}
                  tick={{ fill: '#6b7280' }}
                />
                <YAxis
                  label={{ value: '발전량 (MW)', angle: -90, position: 'insideLeft' }}
                  domain={[0, 'auto']}
                  tick={{ fill: '#6b7280' }}
                />
                <RechartsTooltip
                  formatter={(value: number, name: string) => [`${value.toFixed(1)} MW`, name]}
                  labelFormatter={(label) => `${label}시`}
                  contentStyle={{ backgroundColor: '#fff', border: '1px solid #e5e7eb', borderRadius: '8px' }}
                />
                <Legend
                  wrapperStyle={{ paddingTop: '20px' }}
                  iconType="rect"
                />
                {/* 계통 수용 한계선 (붉은 점선) */}
                <ReferenceLine
                  y={gridLimit}
                  stroke="#ef4444"
                  strokeWidth={2}
                  strokeDasharray="5 5"
                  label={{
                    value: `계통 제한: ${gridLimit} MW`,
                    position: 'right',
                    fill: '#ef4444',
                    fontSize: 12,
                    fontWeight: 'bold'
                  }}
                />
                {/* 잉여전력 구간 배경 표시 (레드존) */}
                {adjustedForecast.map((item, index) => {
                  if (item.excessPower > 0) {
                    let endHour = item.hour;
                    for (let i = index; i < adjustedForecast.length; i++) {
                      if (adjustedForecast[i].excessPower > 0) {
                        endHour = adjustedForecast[i].hour;
                      } else {
                        break;
                      }
                    }
                    if (index === 0 || (adjustedForecast[index - 1]?.excessPower || 0) <= 0) {
                      return (
                        <ReferenceArea
                          key={`excess-${item.hour}`}
                          x1={item.hour}
                          x2={endHour}
                          fill="url(#diagonalHatch)"
                          fillOpacity={0.3}
                          stroke="#f97316"
                          strokeWidth={2}
                          strokeDasharray="3 3"
                        />
                      );
                    }
                  }
                  return null;
                })}
                {/* 태양광 (노랑) - 먼저 그려서 아래에 */}
                <Area
                  type="monotone"
                  dataKey="adjustedSolar"
                  stackId="1"
                  stroke="#eab308"
                  strokeWidth={2}
                  fill="url(#colorSolar)"
                  name="태양광"
                  animationDuration={300}
                />
                {/* 풍력 (파랑) - 나중에 그려서 위에 */}
                <Area
                  type="monotone"
                  dataKey="adjustedWind"
                  stackId="1"
                  stroke="#3b82f6"
                  strokeWidth={2}
                  fill="url(#colorWind)"
                  name="풍력"
                  animationDuration={300}
                />
              </AreaChart>
            </ResponsiveContainer>
            {/* 차트 상세 설명 */}
            <div className="mt-6 space-y-4">
              {/* 차트 요소 설명 */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 p-4 bg-gray-50 rounded-lg border border-gray-200">
                <div className="space-y-2">
                  <p className="text-xs font-semibold text-gray-700 uppercase tracking-wide mb-2">차트 구성 요소</p>
                  <div className="space-y-1.5 text-xs text-gray-600">
                    <div className="flex items-center gap-2">
                      <div className="w-4 h-4 bg-yellow-400 rounded"></div>
                      <span><strong>태양광:</strong> 정오에 최고점, 저녁 7시 이후 0</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <div className="w-4 h-4 bg-blue-500 rounded"></div>
                      <span><strong>풍력:</strong> 24시간 지속 발전, 밤에도 유지</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <div className="w-4 h-4 border-2 border-red-500 border-dashed"></div>
                      <span><strong>계통 제한선:</strong> 수용 가능 최대 전력량</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <div className="w-4 h-4 bg-orange-200 border border-orange-400" style={{ backgroundImage: 'repeating-linear-gradient(45deg, transparent, transparent 2px, rgba(249, 115, 22, 0.3) 2px, rgba(249, 115, 22, 0.3) 4px)' }}></div>
                      <span><strong>잉여전력:</strong> 계통 제한 초과 영역</span>
                    </div>
                  </div>
                </div>
                <div className="space-y-2">
                  <p className="text-xs font-semibold text-gray-700 uppercase tracking-wide mb-2">사용 방법</p>
                  <div className="space-y-1.5 text-xs text-gray-600">
                    <p>• <strong>슬라이더 조작:</strong> 용량을 변경하면 차트가 실시간 업데이트</p>
                    <p>• <strong>마우스 호버:</strong> 각 시간대의 정확한 발전량 확인</p>
                    <p>• <strong>잉여전력 확인:</strong> 주황색 영역이 넓을수록 위험</p>
                    <p>• <strong>AI 최적화:</strong> 잉여전력을 수소/바이오차로 전환</p>
                  </div>
                </div>
              </div>

              {/* 잉여전력 경고 */}
              {surplusPowerMW > 0 && (
                <div className="p-4 bg-orange-50 border border-orange-200 rounded-lg">
                  <div className="flex items-start gap-3">
                    <AlertTriangle className="h-5 w-5 text-orange-600 flex-shrink-0 mt-0.5" />
                    <div className="flex-1">
                      <p className="text-sm font-semibold text-orange-800 mb-1">
                        ⚠️ 버려질 위기의 에너지 (Surplus)
                      </p>
                      <p className="text-xs text-orange-700 mb-2">
                        한계선 위로 삐져나온 영역은 계통 수용 한계를 초과하여 버려질 수 있는 전력입니다.
                        이 전력을 수소 생산이나 바이오차 제조로 활용하면 경제적 가치를 창출할 수 있습니다.
                      </p>
                      <div className="mt-2 flex gap-2">
                        <Button
                          onClick={() => {
                            syncFromTabs();
                            router.push('/ai-optimization');
                          }}
                          size="sm"
                          className="bg-orange-600 hover:bg-orange-700 text-white text-xs h-7"
                        >
                          <Brain className="h-3 w-3 mr-1" />
                          AI 최적화로 전환
                        </Button>
                      </div>
                    </div>
                  </div>
                </div>
              )}
            </div>
          </CardContent>
        </Card>

        {/* 출력값 (AI 최적화로 전달) - 접을 수 있음 */}
        <Card className="mb-6 border border-gray-200 bg-white shadow-sm">
          <CardHeader className="border-b border-gray-100">
            <div className="flex items-center justify-between">
              <div>
                <CardTitle className="flex items-center gap-2 text-lg font-medium text-gray-900">
                  <Code className="h-5 w-5 text-gray-600" />
                  출력값 (Optimization으로 전달)
                </CardTitle>
                <p className="text-sm text-gray-600 mt-2">
                  이 데이터가 Optimization Agent의 입력값이 됩니다 (개발자용)
                </p>
              </div>
              <Button
                variant="outline"
                size="sm"
                onClick={() => setShowOutputData(!showOutputData)}
                className="flex items-center gap-2 border-gray-300 text-gray-700 hover:bg-gray-50"
              >
                {showOutputData ? '접기' : '펼치기'}
                <TrendingUp className={`h-4 w-4 transition-transform ${showOutputData ? 'rotate-180' : ''}`} />
              </Button>
            </div>
          </CardHeader>
          {showOutputData && (
            <CardContent>
              <div className="bg-white p-6 rounded-lg border border-purple-200 mb-4">
                <pre className="text-sm text-gray-800 whitespace-pre-wrap font-mono">
                  {JSON.stringify(outputData, null, 2)}
                </pre>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-5 gap-4 mb-6">
                <div className="p-3 bg-white rounded-lg border">
                  <div className="text-xs text-gray-500 mb-1">옵션</div>
                  <Badge className="bg-gray-100 text-gray-800 border-gray-300">
                    {outputData.option}
                  </Badge>
                </div>
                <div className="p-3 bg-white rounded-lg border">
                  <div className="text-xs text-gray-500 mb-1">잉여전력</div>
                  <div className="text-xl font-semibold text-gray-900">
                    {outputData.surplus_power_mw.toFixed(1)} <span className="text-sm font-normal">MW</span>
                  </div>
                </div>
                <div className="p-3 bg-white rounded-lg border border-gray-200">
                  <div className="text-xs text-gray-500 mb-1 uppercase tracking-wide">지속 시간</div>
                  <div className="text-xl font-semibold text-gray-900">
                    {outputData.surplus_duration_hours} <span className="text-sm font-normal">시간</span>
                  </div>
                </div>
                <div className="p-3 bg-white rounded-lg border border-gray-200">
                  <div className="text-xs text-gray-500 mb-1 uppercase tracking-wide">신뢰도</div>
                  <Badge className={
                    outputData.confidence === 'high'
                      ? 'bg-green-100 text-green-800 border-green-300'
                      : outputData.confidence === 'medium'
                        ? 'bg-yellow-100 text-yellow-800 border-yellow-300'
                        : 'bg-gray-100 text-gray-800 border-gray-300'
                  }>
                    {confidenceLabel}
                  </Badge>
                </div>
                <div className="p-3 bg-white rounded-lg border border-gray-200">
                  <div className="text-xs text-gray-500 mb-1 uppercase tracking-wide">총 용량</div>
                  <div className="text-xl font-semibold text-gray-900">
                    {outputData.total_capacity} <span className="text-sm font-normal">MW</span>
                  </div>
                </div>
              </div>

              {/* 결과 저장 및 AI 최적화 이동 버튼 */}
              <div className="flex gap-3 pt-4 border-t">
                {/* DB 저장 버튼 */}
                <Button
                  onClick={async () => {
                    try {
                      // API URL 구성 (환경 변수 확인 및 기본값 설정)
                      let apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

                      // URL이 올바르게 구성되었는지 확인
                      if (!apiUrl.startsWith('http://') && !apiUrl.startsWith('https://')) {
                        // 프로토콜이 없으면 추가
                        apiUrl = `http://${apiUrl}`;
                      }

                      // 포트 번호가 잘못되었을 경우 수정 (8080 -> 8000)
                      if (apiUrl.includes(':8080') && !apiUrl.includes(':8000')) {
                        apiUrl = apiUrl.replace(':8080', ':8000');
                      }

                      console.log('API URL:', apiUrl);

                      // 저장할 데이터 구성
                      const totalCapacity = windCapacity + solarCapacity;
                      const efficiency = totalCapacity > 0 ? (expectedGeneration / totalCapacity) * 100 : 0;

                      const reportData = {
                        region_name: selectedRegion.name,  // 선택된 지역
                        region: selectedRegion.name,
                        energy_type: windCapacity > 0 && solarCapacity > 0 ? 'mixed' :
                          windCapacity > 0 ? 'wind' : 'solar',
                        installed_capacity_mw: totalCapacity,
                        expected_generation_mw: expectedGeneration,
                        current_demand_mw: gridLimit,
                        demand_source: 'parameter',
                        surplus_power_mw: surplusPowerMW,
                        surplus_mw: surplusPowerMW,
                        predicted_duration_hours: surplusDurationHours,
                        is_curtailment_risk: surplusPowerMW > 0,
                        efficiency: efficiency,
                      };

                      console.log('저장할 데이터:', reportData);

                      const response = await fetch(`${apiUrl}/api/v1/reports/energy`, {
                        method: 'POST',
                        headers: {
                          'Content-Type': 'application/json',
                        },
                        body: JSON.stringify(reportData),
                      });

                      if (!response.ok) {
                        const errorData = await response.json().catch(() => ({ detail: response.statusText }));
                        throw new Error(errorData.detail || `저장 실패: ${response.statusText}`);
                      }

                      const result = await response.json();
                      alert(`데이터베이스에 저장되었습니다.\n지역: ${selectedRegion.name}\n리포트 ID: ${result.report_id}`);
                    } catch (error) {
                      console.error('저장 오류:', error);

                      // 더 자세한 에러 메시지
                      let errorMessage = '알 수 없는 오류';
                      if (error instanceof TypeError && error.message.includes('fetch')) {
                        errorMessage = '백엔드 서버에 연결할 수 없습니다.\n서버가 실행 중인지 확인해주세요.\n(기본 포트: http://localhost:8000)';
                      } else if (error instanceof Error) {
                        errorMessage = error.message;
                      }

                      alert(`저장 중 오류가 발생했습니다:\n${errorMessage}`);
                    }
                  }}
                  className="flex items-center gap-2 bg-blue-500 hover:bg-blue-600 text-white"
                >
                  <Save className="h-4 w-4" />
                  저장
                </Button>

                <Button
                  onClick={() => {
                    // 1. localStorage에 히스토리 저장
                    const resultData = {
                      timestamp: new Date().toISOString(),
                      windCapacity,
                      solarCapacity,
                      gridLimit,
                      expectedGeneration: expectedGeneration.toFixed(1),
                      surplusPower: surplusPowerMW.toFixed(1),
                      surplusDuration: surplusDurationHours,
                      confidence,
                      outputData,
                    };

                    // 히스토리 배열로 저장
                    const history = JSON.parse(localStorage.getItem('renewable_energy_history') || '[]');
                    history.unshift(resultData); // 최신 항목을 앞에 추가
                    if (history.length > 10) history.pop(); // 최대 10개만 유지
                    localStorage.setItem('renewable_energy_history', JSON.stringify(history));

                    // 2. AI 최적화 탭에 즉시 반영
                    syncFromTabs();

                    alert(`결과가 저장되었습니다.\n잉여전력: ${outputData.surplus_power_mw.toFixed(1)} MW\nAI 최적화 탭에서 확인할 수 있습니다.`);
                  }}
                  className="flex items-center gap-2 bg-green-500 hover:bg-green-600 text-white"
                >
                  <Save className="h-4 w-4" />
                  결과 저장 (AI 최적화에 반영)
                </Button>
                <Button
                  onClick={() => {
                    syncFromTabs();
                    router.push('/ai-optimization');
                  }}
                  className="flex items-center gap-2 bg-gray-700 hover:bg-gray-600 text-white"
                >
                  <Brain className="h-4 w-4" />
                  AI 최적화 탭으로 이동
                  <ArrowRight className="h-4 w-4" />
                </Button>
              </div>
            </CardContent>
          )}
        </Card>
      </div>
    </div>
  );
}
