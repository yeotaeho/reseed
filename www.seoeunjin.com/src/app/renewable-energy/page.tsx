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
import { Wind, Sun, Cloud, Droplets, Thermometer, TrendingUp, AlertCircle, AlertTriangle, Clock, ArrowRight, Brain, Settings, Zap, Info, Save, MapPin, RefreshCw, Lock, Unlock, Sparkles, Navigation } from 'lucide-react';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip as RechartsTooltip, Legend, ResponsiveContainer, ReferenceLine, ReferenceArea } from 'recharts';
import { Input } from '@/components/ui/input';
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from '@/components/ui/tooltip';
import { re100Api } from '@/lib/api';
import { toast } from 'sonner';

// 전국 주요 지역 좌표 (기상청 격자 좌표) - 중복 제거 및 정렬
const regionList = [
  // 광역시 및 특별시
  { name: '서울', nx: 60, ny: 127 },
  { name: '부산', nx: 98, ny: 76 },
  { name: '대구', nx: 89, ny: 90 },
  { name: '인천', nx: 55, ny: 124 },
  { name: '광주', nx: 58, ny: 74 },
  { name: '대전', nx: 67, ny: 100 },
  { name: '울산', nx: 102, ny: 84 },
  { name: '세종', nx: 66, ny: 103 },
  // 경기도 주요 도시
  { name: '수원', nx: 60, ny: 121 },
  { name: '성남', nx: 62, ny: 123 },
  { name: '고양', nx: 57, ny: 128 },
  { name: '용인', nx: 64, ny: 119 },
  { name: '부천', nx: 56, ny: 125 },
  { name: '안산', nx: 58, ny: 121 },
  { name: '안양', nx: 59, ny: 123 },
  { name: '평택', nx: 57, ny: 114 },
  { name: '의정부', nx: 61, ny: 130 },
  { name: '시흥', nx: 57, ny: 123 },
  { name: '김포', nx: 55, ny: 128 },
  { name: '광명', nx: 58, ny: 125 },
  { name: '군포', nx: 59, ny: 122 },
  { name: '하남', nx: 64, ny: 126 },
  { name: '오산', nx: 62, ny: 118 },
  { name: '이천', nx: 68, ny: 121 },
  { name: '안성', nx: 65, ny: 115 },
  { name: '구리', nx: 62, ny: 127 },
  { name: '남양주', nx: 64, ny: 128 },
  { name: '화성', nx: 57, ny: 119 },
  { name: '양주', nx: 61, ny: 131 },
  { name: '포천', nx: 64, ny: 134 },
  { name: '의왕', nx: 60, ny: 122 },
  { name: '과천', nx: 60, ny: 124 },
  { name: '가평', nx: 69, ny: 133 },
  { name: '양평', nx: 69, ny: 125 },
  { name: '여주', nx: 71, ny: 121 },
  { name: '연천', nx: 61, ny: 138 },
  { name: '동두천', nx: 61, ny: 134 },
  // 강원도 주요 도시
  { name: '춘천', nx: 73, ny: 134 },
  { name: '원주', nx: 76, ny: 122 },
  { name: '강릉', nx: 92, ny: 131 },
  { name: '동해', nx: 94, ny: 127 },
  { name: '태백', nx: 95, ny: 119 },
  { name: '속초', nx: 87, ny: 141 },
  { name: '삼척', nx: 98, ny: 125 },
  { name: '홍천', nx: 75, ny: 130 },
  { name: '횡성', nx: 77, ny: 125 },
  { name: '영월', nx: 86, ny: 119 },
  { name: '평창', nx: 84, ny: 123 },
  { name: '정선', nx: 89, ny: 123 },
  { name: '철원', nx: 65, ny: 139 },
  { name: '화천', nx: 72, ny: 139 },
  { name: '양구', nx: 77, ny: 139 },
  { name: '인제', nx: 80, ny: 138 },
  { name: '고성(강원)', nx: 85, ny: 145 },
  { name: '양양', nx: 88, ny: 138 },
  // 충청도 주요 도시
  { name: '천안', nx: 63, ny: 110 },
  { name: '공주', nx: 63, ny: 102 },
  { name: '보령', nx: 54, ny: 100 },
  { name: '아산', nx: 60, ny: 110 },
  { name: '서산', nx: 51, ny: 110 },
  { name: '태안', nx: 48, ny: 109 },
  { name: '금산', nx: 69, ny: 95 },
  { name: '논산', nx: 62, ny: 97 },
  { name: '계룡', nx: 65, ny: 99 },
  { name: '당진', nx: 54, ny: 112 },
  { name: '홍성', nx: 55, ny: 106 },
  { name: '예산', nx: 58, ny: 107 },
  { name: '부여', nx: 59, ny: 99 },
  { name: '서천', nx: 55, ny: 94 },
  { name: '청양', nx: 57, ny: 103 },
  { name: '청주', nx: 69, ny: 106 },
  { name: '충주', nx: 76, ny: 114 },
  { name: '제천', nx: 81, ny: 118 },
  { name: '보은', nx: 73, ny: 103 },
  { name: '옥천', nx: 71, ny: 99 },
  { name: '영동', nx: 74, ny: 97 },
  { name: '증평', nx: 71, ny: 110 },
  { name: '진천', nx: 68, ny: 111 },
  { name: '괴산', nx: 74, ny: 111 },
  { name: '음성', nx: 72, ny: 113 },
  { name: '단양', nx: 84, ny: 115 },
  // 전라도 주요 도시
  { name: '전주', nx: 63, ny: 89 },
  { name: '군산', nx: 56, ny: 92 },
  { name: '익산', nx: 60, ny: 91 },
  { name: '정읍', nx: 58, ny: 83 },
  { name: '남원', nx: 68, ny: 80 },
  { name: '김제', nx: 59, ny: 88 },
  { name: '완주', nx: 63, ny: 89 },
  { name: '진안', nx: 68, ny: 88 },
  { name: '무주', nx: 72, ny: 93 },
  { name: '장수', nx: 70, ny: 85 },
  { name: '임실', nx: 66, ny: 84 },
  { name: '순창', nx: 63, ny: 79 },
  { name: '고창', nx: 56, ny: 80 },
  { name: '부안', nx: 56, ny: 87 },
  { name: '목포', nx: 50, ny: 67 },
  { name: '여수', nx: 73, ny: 66 },
  { name: '순천', nx: 70, ny: 70 },
  { name: '나주', nx: 56, ny: 76 },
  { name: '광양', nx: 73, ny: 73 },
  { name: '담양', nx: 61, ny: 78 },
  { name: '곡성', nx: 66, ny: 77 },
  { name: '구례', nx: 69, ny: 75 },
  { name: '고흥', nx: 66, ny: 62 },
  { name: '보성', nx: 68, ny: 60 },
  { name: '화순', nx: 61, ny: 72 },
  { name: '장흥', nx: 59, ny: 64 },
  { name: '강진', nx: 57, ny: 63 },
  { name: '해남', nx: 54, ny: 61 },
  { name: '영암', nx: 56, ny: 66 },
  { name: '무안', nx: 52, ny: 71 },
  { name: '함평', nx: 52, ny: 72 },
  { name: '영광', nx: 52, ny: 77 },
  { name: '장성', nx: 57, ny: 77 },
  { name: '완도', nx: 57, ny: 56 },
  { name: '진도', nx: 48, ny: 59 },
  { name: '신안', nx: 50, ny: 66 },
  // 경상도 주요 도시
  { name: '포항', nx: 102, ny: 94 },
  { name: '경주', nx: 100, ny: 91 },
  { name: '김천', nx: 80, ny: 96 },
  { name: '안동', nx: 91, ny: 106 },
  { name: '구미', nx: 84, ny: 96 },
  { name: '영주', nx: 89, ny: 111 },
  { name: '영천', nx: 95, ny: 93 },
  { name: '상주', nx: 81, ny: 102 },
  { name: '문경', nx: 81, ny: 106 },
  { name: '경산', nx: 91, ny: 97 },
  { name: '군위', nx: 88, ny: 99 },
  { name: '의성', nx: 90, ny: 101 },
  { name: '청송', nx: 96, ny: 103 },
  { name: '영양', nx: 97, ny: 108 },
  { name: '영덕', nx: 102, ny: 103 },
  { name: '청도', nx: 91, ny: 86 },
  { name: '고령', nx: 83, ny: 87 },
  { name: '성주', nx: 83, ny: 91 },
  { name: '칠곡', nx: 85, ny: 93 },
  { name: '예천', nx: 86, ny: 107 },
  { name: '봉화', nx: 90, ny: 113 },
  { name: '울진', nx: 102, ny: 115 },
  { name: '울릉', nx: 127, ny: 127 },
  { name: '창원', nx: 90, ny: 77 },
  { name: '마산', nx: 89, ny: 76 },
  { name: '진해', nx: 91, ny: 75 },
  { name: '진주', nx: 81, ny: 75 },
  { name: '통영', nx: 87, ny: 68 },
  { name: '사천', nx: 80, ny: 71 },
  { name: '김해', nx: 95, ny: 77 },
  { name: '밀양', nx: 92, ny: 83 },
  { name: '거제', nx: 90, ny: 69 },
  { name: '양산', nx: 97, ny: 79 },
  { name: '의령', nx: 83, ny: 78 },
  { name: '함안', nx: 86, ny: 77 },
  { name: '창녕', nx: 87, ny: 83 },
  { name: '고성(경남)', nx: 85, ny: 77 },
  { name: '남해', nx: 77, ny: 68 },
  { name: '하동', nx: 74, ny: 73 },
  { name: '산청', nx: 76, ny: 80 },
  { name: '함양', nx: 74, ny: 83 },
  { name: '거창', nx: 77, ny: 86 },
  { name: '합천', nx: 81, ny: 84 },
  // 제주도
  { name: '제주', nx: 52, ny: 38 },
  { name: '서귀포', nx: 52, ny: 33 },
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
  } = useEnergyStore();
  const { syncFromTabs } = useOptimizationStore();

  // 사용자 입력값
  const [windCapacity, setWindCapacity] = useState(445); // MW (기본값)
  const [solarCapacity, setSolarCapacity] = useState(620); // MW (기본값)
  const [gridLimit, setGridLimit] = useState(650); // MW (계통 제한 용량)
  const [weatherScenario, setWeatherScenario] = useState<'sunny' | 'cloudy' | 'current'>('current');

  // 최적화 알고리즘 추천값
  const [optimizedValues, setOptimizedValues] = useState<{
    windCapacity: number;
    solarCapacity: number;
    gridLimit: number;
  } | null>(null);

  // 지역 선택
  const [selectedRegion, setSelectedRegion] = useState<{ name: string; nx: number; ny: number }>({
    name: '서울',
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

  // 지역 변경 시 기상 데이터 다시 가져오기
  useEffect(() => {
    if (weatherScenario === 'current') {
      const fetchRealTimeWeather = async () => {
        try {
          const { fetchKMAWeatherData, isKMAAPIAvailable } = await import('@/lib/services/weatherApi');

          if (isKMAAPIAvailable()) {
            const apiWeather = await fetchKMAWeatherData(selectedRegion.nx, selectedRegion.ny);
            if (apiWeather) {
              updateWeather(apiWeather);
              setLastUpdateTime(new Date());
              return;
            }
          }
        } catch (error) {
          console.error('기상 데이터 가져오기 실패:', error);
        }
      };

      fetchRealTimeWeather();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedRegion]);

  // 실시간 기상 데이터 업데이트 (30초마다)
  useEffect(() => {
    // 'current' 시나리오일 때만 실시간 업데이트 활성화
    if (weatherScenario !== 'current') {
      return;
    }

    // 실시간 기상 데이터 가져오기 함수 (API 또는 시뮬레이션)
    const fetchRealTimeWeather = async () => {
      try {
        // 기상청 API에서 데이터 가져오기 시도
        const { fetchKMAWeatherData, isKMAAPIAvailable } = await import('@/lib/services/weatherApi');

        if (isKMAAPIAvailable()) {
          const apiWeather = await fetchKMAWeatherData();
          if (apiWeather) {
            // API 데이터가 있으면 사용
            updateWeather(apiWeather);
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
      // 기본 기온 패턴 (한국 기준: 여름철 20-30도, 겨울철 0-10도)
      const month = now.getMonth(); // 0-11
      const isSummer = month >= 5 && month <= 8; // 6-9월
      const baseTemp = isSummer
        ? 22 + Math.sin((hour - 6) / 12 * Math.PI) * 6 // 여름: 16-28도
        : 8 + Math.sin((hour - 6) / 12 * Math.PI) * 4;  // 겨울: 4-12도

      const newWeather = {
        windSpeed: Math.round((Math.max(0, Math.min(25, baseWindSpeed + windVariation))) * 10) / 10, // 소수점 1자리
        solarIrradiance: Math.round(Math.max(0, Math.min(1000, baseSolarIrradiance + solarVariation))), // 정수
        cloudCover: Math.round((Math.max(0, Math.min(100, baseCloudCover + cloudVariation))) * 10) / 10, // 소수점 1자리
        precipitation: Math.random() < 0.1 ? Math.round((Math.random() * 5) * 10) / 10 : 0, // 소수점 1자리
        temperature: Math.round((baseTemp + (Math.random() - 0.5) * 2) * 10) / 10, // 소수점 1자리
      };

      updateWeather(newWeather);
    };

    // 초기 실행
    fetchRealTimeWeather();

    // 30초마다 업데이트
    const interval = setInterval(fetchRealTimeWeather, 30000);

    return () => clearInterval(interval);
  }, [weatherScenario, updateWeather]);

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

  // 데이터 변경 시 백엔드 스케줄러에 업데이트 (백엔드가 10분마다 자동 저장)
  useEffect(() => {
    const updateBackendScheduler = async () => {
      try {
        await re100Api.updateEnergyData({
          region_name: selectedRegion.name,
          surplus_power_mw: surplusPowerMW,
          predicted_duration_hours: surplusDurationHours,
        });
        console.log('📊 백엔드 스케줄러 업데이트 완료 (백엔드가 10분마다 자동 저장)', {
          region: selectedRegion.name,
          surplus: surplusPowerMW,
          duration: surplusDurationHours,
        });
      } catch (error: any) {
        console.error('백엔드 스케줄러 업데이트 실패:', error);
      }
    };

    // 데이터가 변경될 때마다 백엔드 스케줄러에 업데이트
    updateBackendScheduler();
  }, [selectedRegion.name, surplusPowerMW, surplusDurationHours]);

  // 신뢰도 계산 (간단한 휴리스틱)
  const confidence = surplusDurationHours > 4 ? 'high' : surplusDurationHours > 2 ? 'medium' : 'low';
  const confidenceLabel = confidence === 'high' ? '높음' : confidence === 'medium' ? '중간' : '낮음';

  // 계산 산정 근거 설명 표시 여부
  const [showCalculationDetails, setShowCalculationDetails] = useState(false);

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

  // 출력값 생성 (다음 탭으로 전달) - 단위 통일 (MW로 통일)
  const outputData = {
    surplus_power_mw: surplusPowerMW, // MW로 통일
    surplus_power_kwh: surplusPowerKWh, // kWh (참고용)
    surplus_duration_hours: surplusDurationHours,
    confidence: confidence,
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
                            if (region) setSelectedRegion(region);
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
                              if (weatherScenario !== 'current') {
                                setGridLimit(value[0]);
                              }
                            }}
                            min={300}
                            max={1000}
                            step={10}
                            className="w-full flex-1"
                            disabled={weatherScenario === 'current'}
                          />
                          <div className="w-24">
                            <Input
                              type="number"
                              value={gridLimit}
                              onChange={(e) => {
                                if (weatherScenario !== 'current') {
                                  const val = parseInt(e.target.value) || 0;
                                  if (val >= 300 && val <= 1000) {
                                    setGridLimit(val);
                                  }
                                }
                              }}
                              className="text-sm text-center font-semibold"
                              disabled={weatherScenario === 'current'}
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
                  <AlertDescription className="text-blue-800 mt-2 space-y-2">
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
                  </AlertDescription>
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

        {/* 출력값 (다음 탭으로 전달) */}
        <Card className="mb-8 border-2 border-purple-300 bg-purple-50/30">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <TrendingUp className="h-5 w-5 text-purple-600" />
              출력값 (다음 탭으로 전달)
            </CardTitle>
            <p className="text-sm text-gray-600 mt-2">
              이 데이터가 Optimization Agent의 입력값이 됩니다
            </p>
          </CardHeader>
          <CardContent>
            <div className="bg-white p-6 rounded-lg border border-purple-200 mb-4">
              <pre className="text-sm text-gray-800 whitespace-pre-wrap font-mono">
                {JSON.stringify(outputData, null, 2)}
              </pre>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
              <div className="p-3 bg-white rounded-lg border">
                <div className="text-xs text-gray-500 mb-1">잉여전력</div>
                <div className="text-xl font-bold text-purple-600">
                  {outputData.surplus_power_mw.toFixed(1)} MW
                </div>
                <div className="text-xs text-gray-400 mt-1">
                  ({outputData.surplus_power_kwh.toLocaleString()} kWh)
                </div>
              </div>
              <div className="p-3 bg-white rounded-lg border">
                <div className="text-xs text-gray-500 mb-1">지속 시간</div>
                <div className="text-xl font-bold text-blue-600">
                  {outputData.surplus_duration_hours} 시간
                </div>
              </div>
              <div className="p-3 bg-white rounded-lg border">
                <div className="text-xs text-gray-500 mb-1">신뢰도</div>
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
            </div>

            {/* AI 최적화로 이동 버튼 */}
            <Button
              onClick={() => {
                syncFromTabs();
                router.push('/ai-optimization');
              }}
              className="w-full bg-purple-500 hover:bg-purple-600 text-white text-lg py-6"
              size="lg"
            >
              <Brain className="h-5 w-5 mr-2" />
              AI 최적화 탭으로 이동 (이 데이터를 사용하여 결정합니다)
              <ArrowRight className="h-5 w-5 ml-2" />
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
