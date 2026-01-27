'use client';

import { useEffect, useState, useMemo } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Label } from '@/components/ui/label';
import { Slider } from '@/components/ui/slider';
import { RadioGroup, RadioGroupItem } from '@/components/ui/radio-group';
import { Checkbox } from '@/components/ui/checkbox';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Input } from '@/components/ui/input';
import { useBiocharStore } from '@/store/biocharStore';
import { biocharMaterials } from '@/lib/mockData/biochar';
import { useEnergyStore } from '@/store/energyStore';
import { useOptimizationStore } from '@/store/optimizationStore';
import { useRouter } from 'next/navigation';
import { Leaf, Factory, TrendingUp, Sprout, CheckCircle, AlertTriangle, DollarSign, Shield, Settings, Brain, ArrowRight, Save, Info, Calculator, Code } from 'lucide-react';
import { Alert, AlertTitle, AlertDescription } from '@/components/ui/alert';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, ReferenceArea } from 'recharts';

export default function BiocharPage() {
  const router = useRouter();
  const {
    systemStatus,
    productionForecast,
    carbonRemovalImpact,
    biocharValue,
    fetchBiocharData,
    generateOptimizationOutput,
    calculateValueAndImpact,
    updateValueAndImpact,
  } = useBiocharStore();
  const { 
    optimizationInput: energyInput,
    forecast: energyForecast,
    recalculateForecast,
    startWeatherUpdateInterval,
    stopWeatherUpdateInterval,
  } = useEnergyStore();
  const { syncFromTabs } = useOptimizationStore();

  // 간단한 계산기용 상태
  const [simpleRawMaterial, setSimpleRawMaterial] = useState('forestry'); // 원료 종류
  const [simpleInputAmount, setSimpleInputAmount] = useState(200); // 투입량 (톤)
  const [simpleTemperature, setSimpleTemperature] = useState(500); // 열분해 온도
  const [calculationResult, setCalculationResult] = useState<{
    biocharProduced: number;
    carbonStorage: number;
    estimatedTime: number;
  } | null>(null);

  // 사용자 입력 요소 (운영 모드)
  const [operationMode, setOperationMode] = useState<'cdr' | 'agricultural' | 'mixed'>('mixed');
  const [biomassInput, setBiomassInput] = useState(10); // ton/day
  const [carbonCreditEnabled, setCarbonCreditEnabled] = useState(true); // 탄소 크레딧 발급
  const [soilAmendmentEnabled, setSoilAmendmentEnabled] = useState(false); // 토양 환원

  // 공정 모델 입력값 (필수 입력값 - 고정/환경)
  const [biomassType, setBiomassType] = useState('agricultural'); // 바이오매스 종류
  const [moistureContent, setMoistureContent] = useState(15); // 수분함량 (%)
  const [inputRate, setInputRate] = useState(416); // 투입량 (kg/h, 10 ton/day = 416 kg/h)

  // 공정 모델 입력값 (제어 가능한 입력값 - 최적화 대상)
  const [pyrolysisTemperature, setPyrolysisTemperature] = useState(500); // 열분해 온도 (°C)
  const [residenceTime, setResidenceTime] = useState(30); // 체류 시간 (min)
  const [heatingRate, setHeatingRate] = useState(10); // 가열 속도 (°C/min)
  const [oxygenSupply, setOxygenSupply] = useState<'anaerobic' | 'low-oxygen'>('anaerobic'); // 산소 유입 여부
  const [showCalculationDetails, setShowCalculationDetails] = useState(false); // 계산 근거 표시 여부
  const [showSimpleCalculator, setShowSimpleCalculator] = useState(false); // 간단 계산기 표시 여부
  const [showOutputData, setShowOutputData] = useState(false); // 출력값 표시 여부
  const [outputTimestamp, setOutputTimestamp] = useState<string>(''); // 출력 데이터 타임스탬프
  const [isClient, setIsClient] = useState(false); // 클라이언트 렌더링 여부

  // 바이오차 운영 모드별 탄소 가중치
  const carbonWeight = {
    cdr: 1.3, // 탄소 제거 우선
    mixed: 1.0, // 혼합
    agricultural: 0.6, // 농업 활용 우선
  };

  useEffect(() => {
    fetchBiocharData();
    // 전역 타이머 시작 (탭이 비활성화되어 있어도 계속 실행)
    startWeatherUpdateInterval();
    
    // 컴포넌트 언마운트 시 타이머는 계속 실행 (다른 탭에서도 사용)
    return () => {
      // 타이머는 전역이므로 여기서 정리하지 않음
    };
  }, [fetchBiocharData, startWeatherUpdateInterval]);

  // 재생에너지 탭의 예측 데이터 또는 사용자 입력값이 변경될 때마다 바이오차 생산 예측 재계산
  useEffect(() => {
    if (energyForecast && energyForecast.length > 0) {
      // 재생에너지 탭의 forecast를 바이오차 예측 형식으로 변환
      const excessPowerForecast = energyForecast.map(f => ({
        hour: f.hour,
        excessPower: f.excessPower || 0,
      }));
      
      // 공정 모델 기반 계산 (논문·실증 기반) - 먼저 계산
      const selectedMaterial = biocharMaterials.find(m => m.id === biomassType) || biocharMaterials[3];
      const baseYield = selectedMaterial.yield;
      const temperatureFactor = Math.max(0.8, 1 - (pyrolysisTemperature - 500) / 1000);
      const residenceTimeFactor = Math.min(1.1, 1 + (residenceTime - 30) / 200);
      const heatingRateFactor = Math.max(0.9, 1 - Math.abs(heatingRate - 10) / 50);
      const moistureCorrection = 1 - (moistureContent / 100) * 0.3;
      const calculatedBiocharYield = baseYield * temperatureFactor * residenceTimeFactor * heatingRateFactor * moistureCorrection;
      
      // 바이오차 생산 예측 재계산 (사용자 입력값 반영)
      const biocharStore = useBiocharStore.getState();
      // 사용자 입력값: 바이오매스 투입량과 공정 모델에서 계산된 전환율
      biocharStore.calculateForecast(excessPowerForecast, biomassInput, calculatedBiocharYield);
      
      // 생산 예측이 업데이트된 후 가치 및 영향 재계산
      // 약간의 지연을 두어 상태 업데이트 완료 보장
      setTimeout(() => {
        biocharStore.calculateValueAndImpact();
        biocharStore.generateOptimizationOutput();
        syncFromTabs();
      }, 50);
    }
  }, [energyForecast, biomassInput, biomassType, pyrolysisTemperature, residenceTime, heatingRate, moistureContent, syncFromTabs]);

  // 자동 입력 데이터 (재생에너지 탭에서 받은 값)
  // 재생에너지 탭의 forecast_excess_power를 우선 사용, 없으면 forecast 배열의 평균값 사용
  const calculateAverageExcessPower = () => {
    // 재생에너지 탭에서 직접 설정한 forecast_excess_power 값을 우선 사용
    if (energyInput?.forecast_excess_power !== undefined && energyInput.forecast_excess_power !== null) {
      return energyInput.forecast_excess_power;
    }
    // forecast_excess_power가 없으면 forecast 배열의 평균값 계산
    if (energyForecast && energyForecast.length > 0) {
      const totalExcess = energyForecast.reduce((sum, f) => sum + (f.excessPower || 0), 0);
      return totalExcess / energyForecast.length; // 평균 잉여 전력 (MW)
    }
    // 둘 다 없으면 기본값 사용
    return 90;
  };
  
  // 실시간 계산값들 - 입력값 변경 시 자동으로 재계산됨
  const surplusPowerMW = useMemo(() => calculateAverageExcessPower(), [energyForecast, energyInput?.forecast_excess_power]); // MW
  const surplusPowerMWh = surplusPowerMW; // MWh
  const pyrolysisCapacity = systemStatus.biomassInputCapacity; // ton/day (설비 최대 처리량)
  const powerAssistRequired = systemStatus.powerAssistRequired; // kWh/ton

  // 잉여전력으로 처리 가능한 바이오매스량 계산
  const availablePowerKWh = useMemo(() => surplusPowerMW * 1000, [surplusPowerMW]); // kWh
  const biomassProcessableByPower = useMemo(() => availablePowerKWh / powerAssistRequired, [availablePowerKWh, powerAssistRequired]); // ton (전력 기준 처리 가능량)

  // 1️⃣ 실제 생산 가능량 계산
  const biomassAvailable = systemStatus.biomassAvailable;
  const userBiomassInput = biomassInput; // 사용자 설정 바이오매스 투입량 (ton/day)
  
  // 최소값 계산: 바이오매스 투입량, 설비 최대 처리량, 전력 기반 처리 가능량
  const biocharActual = useMemo(() => {
    return biomassAvailable
      ? Math.min(
          userBiomassInput,
          pyrolysisCapacity,
          biomassProcessableByPower
        )
      : 0;
  }, [biomassAvailable, userBiomassInput, pyrolysisCapacity, biomassProcessableByPower]);
  
  // 공정 모델 기반 계산 (논문·실증 기반)
  const selectedMaterial = useMemo(() => biocharMaterials.find(m => m.id === biomassType) || biocharMaterials[3], [biomassType]); // 기본값: agricultural
  const baseYield = useMemo(() => selectedMaterial.yield, [selectedMaterial]); // 기본 수율 (%)
  
  // 온도 보정: 500-700°C에서 최적 (높을수록 수율 감소하지만 고정탄소 증가)
  const temperatureFactor = useMemo(() => Math.max(0.8, 1 - (pyrolysisTemperature - 500) / 1000), [pyrolysisTemperature]); // 500°C 기준
  const residenceTimeFactor = useMemo(() => Math.min(1.1, 1 + (residenceTime - 30) / 200), [residenceTime]); // 30min 기준
  const heatingRateFactor = useMemo(() => Math.max(0.9, 1 - Math.abs(heatingRate - 10) / 50), [heatingRate]); // 10°C/min 기준
  const moistureCorrection = useMemo(() => 1 - (moistureContent / 100) * 0.3, [moistureContent]); // 수분함량이 높을수록 수율 감소
  
  // 바이오차 수율 계산 (%)
  const biocharYield = useMemo(() => baseYield * temperatureFactor * residenceTimeFactor * heatingRateFactor * moistureCorrection, [baseYield, temperatureFactor, residenceTimeFactor, heatingRateFactor, moistureCorrection]);
  
  // 바이오차 생산량 = 바이오매스 × 수율
  const biocharOutput = useMemo(() => biocharActual * (biocharYield / 100), [biocharActual, biocharYield]); // ton/day

  // 고정탄소 비율: 온도에 따라 증가 (500°C: 60%, 700°C: 85%)
  const fixedCarbonRatio = useMemo(() => Math.min(0.85, 0.60 + (pyrolysisTemperature - 500) / 1000 * 0.25), [pyrolysisTemperature]);

  // 안정성 (H/C, O/C ratio): 온도가 높을수록 낮아짐 (더 안정적)
  // H/C ratio: 0.5-1.5 (낮을수록 안정적), O/C ratio: 0.1-0.5 (낮을수록 안정적)
  const hcRatio = useMemo(() => Math.max(0.5, 1.5 - (pyrolysisTemperature - 500) / 500), [pyrolysisTemperature]); // H/C ratio
  const ocRatio = useMemo(() => Math.max(0.1, 0.5 - (pyrolysisTemperature - 500) / 1000), [pyrolysisTemperature]); // O/C ratio
  
  // 에너지 소비량 계산 (kWh/ton): 온도, 투입량, 수분함량에 따라
  const baseEnergyConsumption = 50; // kWh/ton (기본값)
  const temperatureEnergy = useMemo(() => (pyrolysisTemperature - 500) / 100 * 0.5, [pyrolysisTemperature]); // 온도 증가당 에너지
  const moistureEnergy = useMemo(() => (moistureContent / 100) * 30, [moistureContent]); // 수분 건조 에너지
  const energyConsumptionPerTon = useMemo(() => baseEnergyConsumption + temperatureEnergy + moistureEnergy, [temperatureEnergy, moistureEnergy]); // kWh/ton
  const totalEnergyConsumption = useMemo(() => biocharActual * energyConsumptionPerTon, [biocharActual, energyConsumptionPerTon]); // kWh/day

  // 2️⃣ 탄소 제거 점수 계산
  // CO₂ 제거량 계산 (간소화: 바이오차 생산량 × 탄소 제거 계수)
  const carbonRemovalFactor = 2.18; // tCO₂/ton (바이오차 1톤당 CO₂ 제거량)
  const co2Removed = useMemo(() => biocharOutput * carbonRemovalFactor, [biocharOutput]); // tCO₂/day
  
  // 탄소 크레딧 가격
  const carbonCreditPrice = 150000; // 원/tCO₂
  const co2RemovedValue = useMemo(() => co2Removed * carbonCreditPrice, [co2Removed]); // 원 (탄소 크레딧 가치)
  
  // 바이오차 판매 가치 (토양 환원 시)
  const biocharPricePerTon = 200000; // 원/ton
  const biocharSaleValue = useMemo(() => soilAmendmentEnabled ? biocharOutput * biocharPricePerTon : 0, [soilAmendmentEnabled, biocharOutput]); // 원
  
  // 운영 비용
  const operatingCostPerTon = 200000; // 원/ton
  const operatingCost = useMemo(() => biocharOutput * operatingCostPerTon, [biocharOutput]); // 원
  
  // 경제 가치 계산
  // 공식: 탄소 크레딧 가치 + 바이오차 판매 가치 - 운영 비용
  // - 탄소 크레딧 가치: 탄소 크레딧 발급 활성화 시에만 포함
  // - 바이오차 판매 가치: 토양 환원 판매 활성화 시에만 포함
  // - 운영 비용: 항상 차감 (생산에 필요한 비용)
  const economicValue = useMemo(() => {
    return (carbonCreditEnabled ? co2RemovedValue : 0) + 
           (soilAmendmentEnabled ? biocharSaleValue : 0) - 
           operatingCost;
  }, [carbonCreditEnabled, co2RemovedValue, soilAmendmentEnabled, biocharSaleValue, operatingCost]);
  
  // 탄소 가중치 적용
  const currentCarbonWeight = carbonWeight[operationMode];
  const biocharScore = useMemo(() => economicValue * currentCarbonWeight, [economicValue, currentCarbonWeight, operationMode]); // 탄소 제거 점수

  // 컴포넌트에서 계산한 값들을 스토어에 반영 (입력값 변경 시)
  useEffect(() => {
    // 컴포넌트에서 계산한 실제 값들 - useMemo로 이미 계산된 값들을 사용
    if (biocharOutput > 0) {
      // 스토어에 직접 반영 (이미 계산된 값들 사용)
      updateValueAndImpact(
        biocharOutput, 
        co2Removed, 
        economicValue, // 이미 계산된 경제 가치
        carbonCreditEnabled ? co2RemovedValue : 0, // 이미 계산된 탄소 크레딧 가치
        soilAmendmentEnabled ? biocharSaleValue : 0, // 이미 계산된 바이오차 판매 가치
        operatingCost // 이미 계산된 운영 비용
      );
      
      // 최적화 출력 생성 및 동기화
      setTimeout(() => {
        syncFromTabs();
      }, 50);
    }
  }, [biocharOutput, co2Removed, economicValue, co2RemovedValue, biocharSaleValue, operatingCost, carbonCreditEnabled, soilAmendmentEnabled, updateValueAndImpact, syncFromTabs]);

  // 간단한 계산기 로직
  const calculateSimpleProduction = () => {
    const material = biocharMaterials.find(m => m.id === simpleRawMaterial) || biocharMaterials[0];
    const baseYield = material.yield / 100; // 수율
    
    // 온도에 따른 보정 (400-600°C가 최적)
    let tempFactor = 1.0;
    if (simpleTemperature < 400) {
      tempFactor = 0.7;
    } else if (simpleTemperature > 600) {
      tempFactor = 0.9;
    } else {
      tempFactor = 1.0;
    }
    
    // 바이오차 생산량 = 투입량 × 수율 × 온도보정
    const biocharProduced = simpleInputAmount * baseYield * tempFactor;
    
    // 탄소 저장량 = 바이오차 생산량 × 탄소 계수 (tCO₂eq)
    const carbonCoefficient = material.carbonContent / 100 * 3.67; // CO₂ 전환 계수
    const carbonStorage = biocharProduced * carbonCoefficient;
    
    // 예상 소요 시간 = 투입량 / 처리속도 (50톤/일 기준)
    const processingRate = 50; // 톤/일
    const estimatedTime = (simpleInputAmount / processingRate) * 24; // 시간
    
    setCalculationResult({
      biocharProduced: Math.round(biocharProduced * 100) / 100,
      carbonStorage: Math.round(carbonStorage * 100) / 100,
      estimatedTime: Math.round(estimatedTime * 10) / 10,
    });

    // 간단한 계산기의 값을 실제 생산량 계산에 사용되는 상태로 동기화
    // 이렇게 하면 오른쪽 패널의 실시간 반영 결과가 자동으로 업데이트됩니다
    setBiomassType(simpleRawMaterial);
    setBiomassInput(simpleInputAmount); // 톤/일로 설정
    setPyrolysisTemperature(simpleTemperature);
  };

  // 잉여전력 구간 찾기
  const excessPeriods = productionForecast.filter((f) => f.excessPowerMW > 0);
  const totalDailyBiochar = productionForecast.reduce((sum, f) => sum + f.biocharProduced, 0);

  // 출력값 생성 (Optimization Agent로 전달)
  // timestamp는 클라이언트에서만 생성 (hydration 오류 방지)
  useEffect(() => {
    setIsClient(true);
    setOutputTimestamp(new Date().toISOString());
  }, [biomassInput, operationMode, carbonCreditEnabled, soilAmendmentEnabled, pyrolysisTemperature, residenceTime, heatingRate, moistureContent, biomassType]);
  
  // 경제 가치 공식 계산
  const part1 = carbonCreditEnabled ? `(${co2Removed.toFixed(1)} × 150,000)` : '';
  const part2 = carbonCreditEnabled && soilAmendmentEnabled ? ' + ' : '';
  const part3 = soilAmendmentEnabled ? `(${biocharOutput.toFixed(1)} × 200,000)` : '';
  const part4 = (carbonCreditEnabled || soilAmendmentEnabled) ? ' - ' : '';
  const part5 = `(${biocharOutput.toFixed(1)} × 200,000) = ${Math.round(economicValue).toLocaleString()}`;
  const economicValueFormula = part1 + part2 + part3 + part4 + part5;
  
  // outputData 객체 정의 (AI 최적화로 전달) - 임시로 주석 처리하여 에러 확인
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const outputData: any = {
    option: 'biochar',
    timestamp: isClient ? (outputTimestamp || new Date().toISOString()) : '',
    available: biomassAvailable && biocharOutput > 0,
    biochar_actual: Math.round(biocharActual * 10) / 10,
    biochar_yield: Math.round(biocharYield * 10) / 10,
    biochar_output: Math.round(biocharOutput * 10) / 10,
    co2_removed: Math.round(co2Removed * 10) / 10,
    carbon_removal_factor: 2.18,
    fixed_carbon_ratio: Math.round(fixedCarbonRatio * 1000) / 10,
    hc_ratio: Math.round(hcRatio * 100) / 100,
    oc_ratio: Math.round(ocRatio * 100) / 100,
    economic_value: Math.round(economicValue),
    biochar_score: Math.round(biocharScore),
    carbon_credit_value: carbonCreditEnabled ? Math.round(co2RemovedValue) : 0,
    biochar_sale_value: soilAmendmentEnabled ? Math.round(biocharSaleValue) : 0,
    operating_cost: Math.round(operatingCost),
    energy_consumption_per_ton: Math.round(energyConsumptionPerTon * 10) / 10,
    total_energy_consumption: Math.round(totalEnergyConsumption),
    operation_mode: operationMode,
    carbon_weight: currentCarbonWeight,
    carbon_credit_enabled: carbonCreditEnabled,
    soil_amendment_enabled: soilAmendmentEnabled,
    input_parameters: {
      biomass_type: biomassType,
      biomass_input: biomassInput,
      moisture_content: moistureContent,
      pyrolysis_temperature: pyrolysisTemperature,
      residence_time: residenceTime,
      heating_rate: heatingRate,
      oxygen_supply: oxygenSupply,
    },
    constraints: {
      biomass_available: biomassAvailable,
      equipment_capacity: pyrolysisCapacity,
      power_based_capacity: Math.round(biomassProcessableByPower * 10) / 10,
      surplus_power_mw: Math.round(surplusPowerMW * 10) / 10,
      power_assist_required: powerAssistRequired,
    },
    calculation_basis: {
      biochar_actual_formula: 'Min(' + userBiomassInput + ', ' + pyrolysisCapacity + ', ' + (Math.round(biomassProcessableByPower * 10) / 10) + ') = ' + (Math.round(biocharActual * 10) / 10),
      biochar_yield_formula: baseYield.toFixed(1) + '% × ' + temperatureFactor.toFixed(2) + ' × ' + residenceTimeFactor.toFixed(2) + ' × ' + heatingRateFactor.toFixed(2) + ' × ' + moistureCorrection.toFixed(2) + ' = ' + biocharYield.toFixed(1) + '%',
      biochar_output_formula: biocharActual.toFixed(1) + ' × (' + biocharYield.toFixed(1) + '% / 100) = ' + biocharOutput.toFixed(1),
      co2_removed_formula: biocharOutput.toFixed(1) + ' × 2.18 = ' + co2Removed.toFixed(1),
      economic_value_formula: economicValueFormula,
      biochar_score_formula: Math.round(economicValue).toLocaleString() + ' × ' + currentCarbonWeight + ' = ' + Math.round(biocharScore).toLocaleString(),
    },
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="container mx-auto px-2 py-6 max-w-[98%]">
        {/* Header - 재생에너지 탭 스타일 */}
        <div className="mb-6 pb-4 border-b border-gray-200">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-bold text-gray-900 mb-1">바이오차 생산량 계산기</h1>
              <p className="text-sm text-gray-600">
                원료 특성과 공정 조건을 입력하여 예상 생산량과 탄소 저장량을 계산합니다
              </p>
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={() => setShowSimpleCalculator(!showSimpleCalculator)}
              className="flex items-center gap-2"
            >
              <Leaf className="h-4 w-4" />
              {showSimpleCalculator ? '간단 계산기 숨기기' : '간단 계산기 보기'}
            </Button>
          </div>
        </div>

        {/* 바이오차 생산량 계산기 (간단 버전) - 빠른 시뮬레이션용 */}
        <Card className="mb-8 border border-gray-200 shadow-sm bg-white">
          <CardHeader className="pb-6 border-b border-gray-100">
            <CardTitle className="text-xl font-medium text-gray-900 flex items-center gap-2">
              <Calculator className="h-5 w-5 text-foreground" />
              빠른 생산량 계산기 (시뮬레이션용)
            </CardTitle>
            <p className="text-xs text-gray-500 mt-2">
              💡 이 계산기는 빠른 시뮬레이션용입니다. 실제 운영 설정은 아래 "운영자 입력 설정" 섹션을 사용하세요.
            </p>
          </CardHeader>
          <CardContent className="pt-6">
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
              {/* 왼쪽 패널: 입력 필드 */}
              <div className="bg-gray-50 rounded-lg p-6 border border-gray-200">
                <div className="space-y-6">
                  <div>
                    <Label className="text-sm font-medium text-gray-700 mb-2.5 block">원료 종류</Label>
                    <Select value={simpleRawMaterial} onValueChange={setSimpleRawMaterial}>
                      <SelectTrigger className="bg-white border-gray-300 focus:border-emerald-500">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        {biocharMaterials.map((material) => (
                          <SelectItem key={material.id} value={material.id}>
                            {material.name} ({material.nameEn})
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  
                  <div>
                    <Label className="text-sm font-medium text-gray-700 mb-2.5 block">투입량 (톤)</Label>
                    <input
                      type="number"
                      value={simpleInputAmount}
                      onChange={(e) => setSimpleInputAmount(Number(e.target.value))}
                      className="w-full px-4 py-2.5 border border-gray-300 rounded-md focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500 focus:outline-none bg-white text-gray-900"
                      min="0"
                      max="1000"
                    />
                  </div>
                  
                  <div>
                    <Label className="text-sm font-medium text-gray-700 mb-3 block">
                      열분해 온도: <span className="text-gray-900 font-semibold">{simpleTemperature}°C</span>
                    </Label>
                    <Slider
                      value={[simpleTemperature]}
                      onValueChange={(value) => setSimpleTemperature(value[0])}
                      min={300}
                      max={700}
                      step={10}
                      className="w-full"
                    />
                    <div className="flex justify-between text-xs text-gray-500 mt-2.5">
                      <span>350°C</span>
                      <span className="text-foreground font-medium">최적: 400-600°C</span>
                      <span>700°C</span>
                    </div>
                  </div>
                  
                  <Button
                    onClick={calculateSimpleProduction}
                    className="w-full bg-gray-900 hover:bg-gray-800 text-white py-3 text-base font-medium rounded-md shadow-sm transition-colors flex items-center justify-center gap-2"
                  >
                    <Leaf className="h-4 w-4" />
                    생산량 계산
                  </Button>
                </div>
              </div>

              {/* 중앙 패널: 원료 특성 */}
              <div className="bg-gray-50 rounded-lg p-6 border border-gray-200">
                <h3 className="text-base font-semibold text-gray-900 mb-5">원료 특성</h3>
                <div className="space-y-4">
                  {(() => {
                    const material = biocharMaterials.find(m => m.id === simpleRawMaterial) || biocharMaterials[0];
                    return (
                      <>
                        <div className="bg-white rounded-md p-4 border border-gray-200">
                          <div className="text-xs text-gray-500 mb-1.5 uppercase tracking-wide">탄소 함량</div>
                          <div className="text-2xl font-semibold text-gray-900">
                            {material.carbonContent}%
                          </div>
                        </div>
                        <div className="bg-white rounded-md p-4 border border-gray-200">
                          <div className="text-xs text-gray-500 mb-1.5 uppercase tracking-wide">수율</div>
                          <div className="text-2xl font-semibold text-gray-900">
                            {material.yield}%
                          </div>
                        </div>
                        <div className="bg-white rounded-md p-4 border border-gray-200">
                          <div className="text-xs text-gray-500 mb-1.5 uppercase tracking-wide">단가</div>
                          <div className="text-2xl font-semibold text-gray-900">
                            {material.costPerTon.toLocaleString()}
                            <span className="text-sm text-gray-500 ml-1 font-normal">원/톤</span>
                          </div>
                        </div>
                      </>
                    );
                  })()}
                </div>
              </div>

              {/* 오른쪽 패널: 생산 결과 */}
              <div className="bg-gray-50 rounded-lg p-6 border border-gray-200">
                <h3 className="text-base font-semibold text-gray-900 mb-5">생산 결과</h3>
                {calculationResult ? (
                  <div className="space-y-4">
                    <div className="bg-white rounded-md p-4 border border-gray-200">
                      <div className="text-xs text-gray-500 mb-1.5 uppercase tracking-wide">바이오차 생산량</div>
                      <div className="text-2xl font-semibold text-gray-900">
                        {calculationResult.biocharProduced.toFixed(2)} 
                        <span className="text-sm text-gray-500 ml-1 font-normal">톤</span>
                      </div>
                    </div>
                    <div className="bg-white rounded-md p-4 border border-gray-200">
                      <div className="text-xs text-gray-500 mb-1.5 uppercase tracking-wide">탄소 저장량</div>
                      <div className="text-2xl font-semibold text-gray-900">
                        {calculationResult.carbonStorage.toFixed(2)}
                        <span className="text-sm text-gray-500 ml-1 font-normal">톤 CO₂eq</span>
                      </div>
                    </div>
                    <div className="bg-white rounded-md p-4 border border-gray-200">
                      <div className="text-xs text-gray-500 mb-1.5 uppercase tracking-wide">예상 소요 시간</div>
                      <div className="text-2xl font-semibold text-gray-900">
                        {calculationResult.estimatedTime.toFixed(1)}
                        <span className="text-sm text-gray-500 ml-1 font-normal">시간</span>
                      </div>
                    </div>
                  </div>
                ) : (
                  <div className="flex items-center justify-center h-full min-h-[280px]">
                    <div className="text-center text-gray-400">
                      <Factory className="h-10 w-10 mx-auto mb-3 opacity-40" />
                      <p className="text-sm text-gray-400">생산량 계산 버튼을 눌러주세요</p>
                    </div>
                  </div>
                )}
              </div>
            </div>
            
            {/* 산정 근거 및 산정 방법 */}
            {calculationResult && (
              <div className="mt-8 pt-6 border-t border-gray-200">
                <div className="flex items-center gap-2 mb-4">
                  <Info className="h-5 w-5 text-gray-600" />
                  <h3 className="text-base font-semibold text-gray-900">산정 근거 및 산정 방법</h3>
                </div>
                
                <div className="bg-gray-50 rounded-lg p-6 border border-gray-200 space-y-5">
                  {/* 바이오차 생산량 산정 */}
                  <div>
                    <h4 className="text-sm font-semibold text-gray-900 mb-2.5">1️⃣ 바이오차 생산량 산정</h4>
                    <div className="text-sm text-gray-700 space-y-1.5 pl-4 border-l-2 border-gray-300">
                      <p className="font-medium">계산식:</p>
                      <p className="font-mono text-xs bg-white px-3 py-2 rounded border border-gray-200">
                        바이오차 생산량 = 투입량 × 기본수율 × 온도보정계수
                      </p>
                      <div className="mt-2 space-y-1 text-xs text-gray-600">
                        <p>• 투입량: <span className="font-semibold text-gray-900">{simpleInputAmount} 톤</span></p>
                        <p>• 기본수율: <span className="font-semibold text-gray-900">
                          {biocharMaterials.find(m => m.id === simpleRawMaterial)?.yield || 0}%</span> (원료 종류에 따라 결정)</p>
                        <p>• 온도보정계수: 
                          {simpleTemperature < 400 ? (
                            <span className="font-semibold text-gray-900"> 0.7</span>
                          ) : simpleTemperature > 600 ? (
                            <span className="font-semibold text-gray-900"> 0.9</span>
                          ) : (
                            <span className="font-semibold text-gray-900"> 1.0</span>
                          )}
                          <span className="text-gray-500 ml-1">
                            ({simpleTemperature < 400 ? '400°C 미만' : simpleTemperature > 600 ? '600°C 초과' : '400-600°C 최적 구간'})
                          </span>
                        </p>
                        <p className="mt-2 pt-2 border-t border-gray-200">
                          <span className="font-semibold text-gray-900">최종 계산:</span> {simpleInputAmount} × {((biocharMaterials.find(m => m.id === simpleRawMaterial)?.yield || 0) / 100).toFixed(3)} × {simpleTemperature < 400 ? 0.7 : simpleTemperature > 600 ? 0.9 : 1.0} = <span className="font-semibold text-foreground">{calculationResult.biocharProduced.toFixed(2)} 톤</span>
                        </p>
                      </div>
                    </div>
                  </div>

                  {/* 탄소 저장량 산정 */}
                  <div>
                    <h4 className="text-sm font-semibold text-gray-900 mb-2.5">2️⃣ 탄소 저장량 산정</h4>
                    <div className="text-sm text-gray-700 space-y-1.5 pl-4 border-l-2 border-gray-300">
                      <p className="font-medium">계산식:</p>
                      <p className="font-mono text-xs bg-white px-3 py-2 rounded border border-gray-200">
                        탄소 저장량 = 바이오차 생산량 × 탄소함량(%) × CO₂ 전환계수(3.67)
                      </p>
                      <div className="mt-2 space-y-1 text-xs text-gray-600">
                        <p>• 바이오차 생산량: <span className="font-semibold text-gray-900">{calculationResult.biocharProduced.toFixed(2)} 톤</span></p>
                        <p>• 탄소함량: <span className="font-semibold text-gray-900">
                          {biocharMaterials.find(m => m.id === simpleRawMaterial)?.carbonContent || 0}%</span> (원료 종류에 따라 결정)</p>
                        <p>• CO₂ 전환계수: <span className="font-semibold text-gray-900">3.67</span>
                          <span className="text-gray-500 ml-1">(탄소 1톤 = CO₂ 3.67톤, IPCC 기준)</span>
                        </p>
                        <p className="mt-2 pt-2 border-t border-gray-200">
                          <span className="font-semibold text-gray-900">최종 계산:</span> {calculationResult.biocharProduced.toFixed(2)} × {((biocharMaterials.find(m => m.id === simpleRawMaterial)?.carbonContent || 0) / 100).toFixed(2)} × 3.67 = <span className="font-semibold text-foreground">{calculationResult.carbonStorage.toFixed(2)} 톤 CO₂eq</span>
                        </p>
                      </div>
                    </div>
                  </div>

                  {/* 예상 소요 시간 산정 */}
                  <div>
                    <h4 className="text-sm font-semibold text-gray-900 mb-2.5">3️⃣ 예상 소요 시간 산정</h4>
                    <div className="text-sm text-gray-700 space-y-1.5 pl-4 border-l-2 border-gray-300">
                      <p className="font-medium">계산식:</p>
                      <p className="font-mono text-xs bg-white px-3 py-2 rounded border border-gray-200">
                        예상 소요 시간 = (투입량 ÷ 처리속도) × 24시간
                      </p>
                      <div className="mt-2 space-y-1 text-xs text-gray-600">
                        <p>• 투입량: <span className="font-semibold text-gray-900">{simpleInputAmount} 톤</span></p>
                        <p>• 처리속도: <span className="font-semibold text-gray-900">50 톤/일</span>
                          <span className="text-gray-500 ml-1">(표준 바이오차 생산 설비 기준)</span>
                        </p>
                        <p className="mt-2 pt-2 border-t border-gray-200">
                          <span className="font-semibold text-gray-900">최종 계산:</span> ({simpleInputAmount} ÷ 50) × 24 = <span className="font-semibold text-foreground">{calculationResult.estimatedTime.toFixed(1)} 시간</span>
                        </p>
                      </div>
                    </div>
                  </div>

                  {/* 참고 사항 */}
                  <div className="mt-6 pt-4 border-t border-gray-300">
                    <h4 className="text-xs font-semibold text-gray-700 mb-2">📚 참고 사항</h4>
                    <ul className="text-xs text-gray-600 space-y-1.5 list-disc list-inside">
                      <li>온도보정: 400-600°C 구간이 최적 수율을 제공하며, 이 범위를 벗어나면 수율이 감소합니다.</li>
                      <li>탄소 저장량은 바이오차를 토양에 적용할 때의 장기 탄소 격리 효과를 의미합니다.</li>
                      <li>실제 생산량과 소요 시간은 설비 상태, 원료 품질, 운전 조건 등에 따라 달라질 수 있습니다.</li>
                      <li>CO₂ 전환계수 3.67은 IPCC(기후변화에 관한 정부간 협의체)의 표준값입니다.</li>
                    </ul>
                  </div>
                </div>
              </div>
            )}
          </CardContent>
        </Card>

        {/* 운영자 입력 섹션 - 2열 그리드 (왼쪽: 입력, 오른쪽: 영향 범위) */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
          {/* 왼쪽: 입력 설정 */}
          <Card className="border border-gray-200 bg-white shadow-sm">
            <CardHeader className="border-b border-gray-100">
              <CardTitle className="flex items-center gap-2 text-lg font-medium text-gray-900">
                <Settings className="h-5 w-5 text-gray-600" />
                운영자 입력 설정
              </CardTitle>
              <p className="text-sm text-gray-600 mt-2">
                바이오차 운영 방식을 설정하고 AI 최적화에 의사결정 신호를 전달합니다
              </p>
            </CardHeader>
            <CardContent className="pt-6">
            {/* 안내 섹션 */}
            <Alert className="mb-6 bg-muted border-border">
              <Info className="h-4 w-4 text-foreground" />
              <AlertTitle className="text-foreground font-semibold mb-2">💡 이 섹션의 목적</AlertTitle>
              <AlertDescription className="text-muted-foreground text-sm space-y-2">
                <p>
                  이 섹션은 <strong>AI 최적화 Agent에게 "바이오차를 얼마나 우선시해야 하는지"</strong>를 알려주는 핵심 설정입니다.
                </p>
                <p>
                  <strong>실무자가 해야 할 일:</strong> 오늘의 운영 목표에 맞춰 설정값을 조정하면, AI가 "잉여 전력을 수소/바이오차/저장 중 어디에 쓸지"를 결정할 때 이 값을 반영합니다.
                </p>
                <div className="mt-3 pt-3 border-t border-blue-200">
                  <p className="font-semibold mb-2">활용 예시:</p>
                  <ul className="list-disc list-inside space-y-1 text-xs">
                    <li>탄소배출권 확보가 급한 날 → "탄소 제거 우선" 모드로 설정 → AI가 바이오차에 더 많은 전력 배분</li>
                    <li>농업 시즌으로 바이오차 수요가 높은 날 → "농업 활용 우선" 모드로 설정 → AI가 바이오차 생산량 증가</li>
                    <li>탄소 크레딧 발급 안 할 때 → 체크박스 해제 → 경제 가치 계산에서 탄소 크레딧 가치 제외</li>
                  </ul>
                </div>
              </AlertDescription>
            </Alert>
            
            {/* 1️⃣ 바이오차 운영 모드 선택 */}
            <div className="space-y-4 mb-8">
              <div className="mb-4">
                <Label className="text-base font-semibold text-gray-900 mb-2 block">1️⃣ 바이오차 운영 모드</Label>
                <p className="text-sm text-gray-600 mb-3">
                  AI 최적화가 바이오차를 얼마나 우선시할지 결정하는 <strong>탄소 가중치(CarbonWeight)</strong>를 설정합니다.
                  이 값은 AI가 "잉여 전력을 수소 vs 바이오차 vs 저장" 중 선택할 때 사용됩니다.
                </p>
              </div>
              <RadioGroup 
                value={operationMode} 
                onValueChange={(value: 'cdr' | 'agricultural' | 'mixed') => setOperationMode(value)}
                className="grid grid-cols-3 gap-4"
              >
                <div className={`p-5 rounded-lg border ${operationMode === 'cdr' ? 'border-gray-900 bg-gray-50' : 'border-gray-200 bg-gray-50'} transition-all`}>
                  <div className="flex items-center space-x-2 mb-3">
                    <RadioGroupItem value="cdr" id="cdr" />
                    <Label htmlFor="cdr" className="font-semibold cursor-pointer text-gray-900">
                      탄소 제거 우선 (CDR Mode)
                    </Label>
                  </div>
                  <div className="ml-6 space-y-2">
                    <p className="text-xs font-medium text-gray-700">
                      CarbonWeight = <span className="font-bold text-gray-900">1.3</span> (탄소 제거 중시)
                    </p>
                    <p className="text-xs text-gray-600 leading-relaxed">
                      <strong>언제 사용:</strong> 탄소배출권 확보가 급하거나, CO₂ 제거 목표 달성이 최우선일 때
                      <br />
                      <strong>AI 동작:</strong> 바이오차 점수를 1.3배 높게 계산 → 수소/저장보다 바이오차에 더 많은 전력 배분
                      <br />
                      <strong>예시:</strong> 분기말 배출권 확보 목표 달성 직전, ESG 보고서 작성 시기
                    </p>
                  </div>
                </div>
                <div className={`p-5 rounded-lg border ${operationMode === 'mixed' ? 'border-gray-900 bg-gray-50' : 'border-gray-200 bg-gray-50'} transition-all`}>
                  <div className="flex items-center space-x-2 mb-3">
                    <RadioGroupItem value="mixed" id="mixed" />
                    <Label htmlFor="mixed" className="font-semibold cursor-pointer text-gray-900">
                      혼합 (Mixed)
                    </Label>
                  </div>
                  <div className="ml-6 space-y-2">
                    <p className="text-xs font-medium text-gray-700">
                      CarbonWeight = <span className="font-bold text-gray-900">1.0</span> (균형)
                    </p>
                    <p className="text-xs text-gray-600 leading-relaxed">
                      <strong>언제 사용:</strong> 평상시 기본 운영 모드, 탄소 제거와 농업 활용을 동시에 고려할 때
                      <br />
                      <strong>AI 동작:</strong> 바이오차 점수를 그대로 계산 → 경제성과 탄소 제거를 균형있게 고려
                      <br />
                      <strong>예시:</strong> 일반적인 일상 운영, 특별한 목표가 없을 때
                    </p>
                  </div>
                </div>
                <div className={`p-5 rounded-lg border ${operationMode === 'agricultural' ? 'border-gray-900 bg-gray-50' : 'border-gray-200 bg-gray-50'} transition-all`}>
                  <div className="flex items-center space-x-2 mb-3">
                    <RadioGroupItem value="agricultural" id="agricultural" />
                    <Label htmlFor="agricultural" className="font-semibold cursor-pointer text-gray-900">
                      농업 활용 우선
                    </Label>
                  </div>
                  <div className="ml-6 space-y-2">
                    <p className="text-xs font-medium text-gray-700">
                      CarbonWeight = <span className="font-bold text-gray-900">0.6</span> (농업 활용 중시)
                    </p>
                    <p className="text-xs text-gray-600 leading-relaxed">
                      <strong>언제 사용:</strong> 농업 시즌으로 바이오차 수요가 높거나, 토양 개량 용도 판매가 많을 때
                      <br />
                      <strong>AI 동작:</strong> 바이오차 점수를 0.6배로 낮게 계산 → 수소 생산이 더 유리하면 수소 우선 배분
                      <br />
                      <strong>예시:</strong> 봄/가을 농업 시즌, 바이오차 판매 계약이 많은 시기
                    </p>
                  </div>
                </div>
              </RadioGroup>
            </div>

            {/* 2️⃣ 바이오매스 투입량 */}
            <div className="space-y-4 mb-8 pt-6 border-t border-gray-200">
              <div className="mb-4">
                <Label className="text-base font-semibold text-gray-900 mb-2 block">2️⃣ 바이오매스 투입량 (일일 처리량)</Label>
                <p className="text-sm text-gray-600 mb-3">
                  오늘 처리할 바이오매스 양을 설정합니다. 이 값은 <strong>실제 생산 가능량의 상한선</strong>이 됩니다.
                  설비 최대 처리량, 전력 기반 처리 가능량과 비교하여 최소값이 실제 생산량이 됩니다.
                </p>
                <div className="bg-blue-50 border border-blue-200 rounded-lg p-3 mt-3">
                  <p className="text-xs text-blue-800">
                    <strong>💡 실무 활용:</strong> 바이오매스 재고 상황, 공급 계약량, 설비 상태를 고려하여 설정하세요.
                    실제로 처리 가능한 양보다 많이 설정하면, 설비 용량이나 전력 부족으로 실제 생산량은 줄어듭니다.
                  </p>
                </div>
                <div className="bg-amber-50 border border-amber-200 rounded-lg p-3 mt-3">
                  <p className="text-xs text-amber-800">
                    <strong>📊 실제 사업장 기준:</strong> 
                    <ul className="list-disc list-inside mt-1 space-y-0.5">
                      <li>중소규모: 5-50 ton/day</li>
                      <li>중규모: 50-200 ton/day</li>
                      <li>대규모: 200+ ton/day</li>
                    </ul>
                    슬라이더(최대 500 ton/day) 또는 직접 입력(최대 1000 ton/day)으로 설정할 수 있습니다.
                  </p>
                </div>
              </div>
              <div className="space-y-2">
                <div className="flex items-center gap-3">
                  <div className="flex-1">
                    <Slider
                      value={[biomassInput]}
                      onValueChange={(value) => setBiomassInput(value[0])}
                      min={0}
                      max={500}
                      step={1}
                      className="w-full"
                    />
                  </div>
                  <div className="w-32">
                    <Input
                      type="number"
                      value={biomassInput}
                      onChange={(e: React.ChangeEvent<HTMLInputElement>) => {
                        const val = Math.max(0, Math.min(1000, Number(e.target.value) || 0));
                        setBiomassInput(val);
                      }}
                      min={0}
                      max={1000}
                      step={1}
                      className="text-center"
                    />
                  </div>
                  <span className="text-sm text-gray-600 whitespace-nowrap">ton/day</span>
                </div>
                <div className="flex justify-between text-sm text-gray-600">
                  <span>0 ton/day</span>
                  <span className="font-semibold text-gray-900">{biomassInput} ton/day</span>
                  <span>500 ton/day</span>
                </div>
                <div className="mt-2 text-xs text-gray-500">
                  현재 설정값: <span className="font-semibold">{biomassInput} ton/day</span> 
                  → 최대 생산량 {biomassInput} ton/day (설비/전력 제약 시 감소 가능)
                </div>
                <div className="mt-2 text-xs text-amber-600">
                  💡 슬라이더로 조정하거나 직접 숫자를 입력할 수 있습니다. 대규모 설비(200+ ton/day)도 설정 가능합니다.
                </div>
              </div>
            </div>

            {/* 3️⃣ 바이오차 사용 목적 */}
            <div className="space-y-4 pt-6 border-t border-gray-200">
              <div className="mb-4">
                <Label className="text-base font-semibold text-gray-900 mb-2 block">3️⃣ 바이오차 사용 목적</Label>
                <p className="text-sm text-gray-600 mb-3">
                  생산된 바이오차를 어떻게 활용할지 설정합니다. 이는 <strong>경제 가치 계산</strong>에 직접 반영되어,
                  AI가 바이오차 생산의 수익성을 평가할 때 사용됩니다.
                </p>
              </div>
              <div className="space-y-4">
                <div className={`flex items-start space-x-3 p-4 rounded-lg border ${carbonCreditEnabled ? 'border-gray-900 bg-gray-50' : 'border-gray-200 bg-gray-50'} transition-all`}>
                  <Checkbox
                    id="carbon-credit"
                    checked={carbonCreditEnabled}
                    onCheckedChange={(checked) => setCarbonCreditEnabled(checked === true)}
                    className="mt-0.5"
                  />
                  <div className="flex-1">
                    <Label htmlFor="carbon-credit" className="font-semibold cursor-pointer text-gray-900 block mb-1.5">
                      탄소 크레딧 발급
                    </Label>
                    <p className="text-xs text-gray-600 leading-relaxed">
                      <strong>활용:</strong> 바이오차를 탄소 제거 용도로 인증받아 탄소 크레딧을 발급받을 때 선택
                      <br />
                      <strong>경제 가치 계산:</strong> CO₂ 제거량 × 탄소 크레딧 가격(150,000원/tCO₂) 추가
                      <br />
                      <strong>예시:</strong> Puro.earth, Verra 등 탄소 제거 인증 플랫폼에 등록한 경우
                      <br />
                      <span className="text-foreground font-medium">
                        현재 설정: {carbonCreditEnabled ? '발급 예정 → 경제 가치에 탄소 크레딧 가치 포함' : '발급 안 함 → 탄소 크레딧 가치 제외'}
                      </span>
                    </p>
                  </div>
                </div>
                <div className={`flex items-start space-x-3 p-4 rounded-lg border ${soilAmendmentEnabled ? 'border-gray-900 bg-gray-50' : 'border-gray-200 bg-gray-50'} transition-all`}>
                  <Checkbox
                    id="soil-amendment"
                    checked={soilAmendmentEnabled}
                    onCheckedChange={(checked) => setSoilAmendmentEnabled(checked === true)}
                    className="mt-0.5"
                  />
                  <div className="flex-1">
                    <Label htmlFor="soil-amendment" className="font-semibold cursor-pointer text-gray-900 block mb-1.5">
                      토양 환원 (판매)
                    </Label>
                    <p className="text-xs text-gray-600 leading-relaxed">
                      <strong>활용:</strong> 바이오차를 농업용 토양 개량제로 판매할 때 선택
                      <br />
                      <strong>경제 가치 계산:</strong> 바이오차 생산량 × 판매 단가(200,000원/톤) 추가
                      <br />
                      <strong>예시:</strong> 농가/농협에 바이오차 판매 계약이 있는 경우
                      <br />
                      <span className="text-foreground font-medium">
                        현재 설정: {soilAmendmentEnabled ? '판매 예정 → 경제 가치에 판매 가치 포함' : '판매 안 함 → 판매 가치 제외'}
                      </span>
                    </p>
                  </div>
                </div>
              </div>
              <div className="bg-amber-50 border border-amber-200 rounded-lg p-4 mt-4">
                <p className="text-xs text-amber-800">
                  <strong>⚠️ 중요:</strong> 두 옵션을 모두 체크할 수 있습니다. 예를 들어, 바이오차의 일부는 탄소 크레딧 발급용으로, 나머지는 토양 환원 판매용으로 활용할 경우 
                  두 옵션 모두 체크하면 경제 가치가 더 높게 계산되어 AI가 바이오차 생산을 더 우선시할 수 있습니다.
                </p>
              </div>
            </div>
            </CardContent>
          </Card>

          {/* 오른쪽: 설정값의 영향 범위 및 실시간 반영 결과 */}
          <Card className="border border-gray-200 bg-white shadow-sm">
            <CardHeader className="border-b border-gray-100">
              <CardTitle className="flex items-center gap-2 text-lg font-medium text-gray-900">
                <TrendingUp className="h-5 w-5 text-gray-600" />
                설정값의 영향 범위 및 실시간 반영 결과
              </CardTitle>
              <p className="text-sm text-gray-600 mt-2">
                왼쪽에서 설정한 값들이 어떤 결과에 영향을 미치는지 실시간으로 확인합니다
              </p>
            </CardHeader>
            <CardContent className="pt-6">
              <div>
              
              {/* 1. 운영 모드의 영향 */}
              <div className="bg-blue-50 rounded-lg p-5 border border-blue-200 mb-4">
                <h4 className="text-sm font-semibold text-blue-900 mb-3 flex items-center gap-2">
                  <Settings className="h-4 w-4" />
                  1️⃣ 운영 모드 → 영향받는 값
                </h4>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
                  <div className="bg-white rounded-lg p-3 border border-blue-300">
                    <p className="text-xs text-gray-600 mb-1">현재 선택 모드</p>
                    <p className="text-base font-semibold text-gray-900">
                      {operationMode === 'cdr' ? '탄소 제거 우선' : operationMode === 'mixed' ? '혼합' : '농업 활용 우선'}
                    </p>
                    <p className="text-xs text-gray-500 mt-1">CarbonWeight: <span className="font-semibold text-blue-700">{carbonWeight[operationMode]}</span></p>
                  </div>
                  <div className="bg-white rounded-lg p-3 border border-blue-300">
                    <p className="text-xs text-gray-600 mb-1">영향받는 값: 바이오차 점수 (Biochar_Score)</p>
                    <p className="text-base font-semibold text-gray-900">
                      {(biocharScore / 1000000).toFixed(1)}M 원
                    </p>
                    <p className="text-xs text-gray-500 mt-1">
                      = 경제 가치 ({Math.round(economicValue).toLocaleString()} 원) × {carbonWeight[operationMode]}
                    </p>
                    <div className="mt-2 pt-2 border-t border-gray-200">
                      <p className="text-xs text-amber-700">
                        💡 모드 변경 시: 점수가 <strong>{carbonWeight[operationMode] === 1.3 ? '1.3배' : carbonWeight[operationMode] === 0.6 ? '0.6배' : '그대로'}</strong> 계산됩니다
                      </p>
                    </div>
                  </div>
                </div>
              </div>

              {/* 2. 바이오매스 투입량의 영향 */}
              <div className="bg-emerald-50 rounded-lg p-5 border border-emerald-200 mb-4">
                <h4 className="text-sm font-semibold text-emerald-900 mb-3 flex items-center gap-2">
                  <Leaf className="h-4 w-4" />
                  2️⃣ 바이오매스 투입량 → 영향받는 값
                </h4>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
                  <div className="bg-white rounded-lg p-3 border border-emerald-300">
                    <p className="text-xs text-gray-600 mb-1">현재 설정값</p>
                    <p className="text-base font-semibold text-gray-900">{biomassInput} ton/day</p>
                  </div>
                  <div className="bg-white rounded-lg p-3 border border-emerald-300">
                    <p className="text-xs text-gray-600 mb-1">실제 생산 가능량</p>
                    <p className="text-base font-semibold text-gray-900">{biocharActual.toFixed(1)} ton/day</p>
                    <p className="text-xs text-gray-500 mt-1">
                      Min(사용자 설정: {biomassInput}, 설비 용량: {pyrolysisCapacity}, 전력 기반: {biomassProcessableByPower.toFixed(1)})
                    </p>
                    <div className="mt-2 pt-2 border-t border-gray-200">
                      <p className="text-xs text-amber-700">
                        {biocharActual === biomassInput && '✅ 사용자 설정값이 제한 요인입니다'}
                        {biocharActual === pyrolysisCapacity && '⚠️ 설비 최대 처리량이 제한 요인입니다 (물리적 한계)'}
                        {biocharActual === biomassProcessableByPower && '⚠️ 전력 기반 처리 가능량이 제한 요인입니다 (잉여 전력 부족)'}
                      </p>
                    </div>
                  </div>
                  <div className="bg-white rounded-lg p-3 border border-emerald-300">
                    <p className="text-xs text-gray-600 mb-1">최종 바이오차 생산량</p>
                    <p className="text-base font-semibold text-gray-900">{biocharOutput.toFixed(1)} ton/day</p>
                    <p className="text-xs text-gray-500 mt-1">
                      = {biocharActual.toFixed(1)} × {biocharYield.toFixed(1)}%
                    </p>
                    <div className="mt-2 pt-2 border-t border-gray-200">
                      <p className="text-xs text-amber-700">
                        💡 투입량 증가 시: 생산량이 증가하지만 설비/전력 제약에 따라 제한될 수 있습니다
                      </p>
                    </div>
                  </div>
                </div>
              </div>

              {/* 3. 바이오차 사용 목적의 영향 */}
              <div className="bg-purple-50 rounded-lg p-5 border border-purple-200">
                <h4 className="text-sm font-semibold text-purple-900 mb-3 flex items-center gap-2">
                  <DollarSign className="h-4 w-4" />
                  3️⃣ 바이오차 사용 목적 → 영향받는 값
                </h4>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
                  <div className="bg-white rounded-lg p-3 border border-purple-300">
                    <div className="flex items-center gap-2 mb-2">
                      <div className={`h-4 w-4 rounded border-2 flex items-center justify-center ${carbonCreditEnabled ? 'bg-gray-900 border-gray-900' : 'bg-white border-gray-300'}`}>
                        {carbonCreditEnabled && <CheckCircle className="h-3 w-3 text-white" />}
                      </div>
                      <p className="text-xs font-semibold text-gray-900">탄소 크레딧 발급</p>
                      <span className={`text-xs px-2 py-0.5 rounded ${carbonCreditEnabled ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-500'}`}>
                        {carbonCreditEnabled ? '활성' : '비활성'}
                      </span>
                    </div>
                    <p className="text-xs text-gray-600 mb-2">가격: 150,000원/tCO₂</p>
                    <div className="bg-gray-50 rounded p-2">
                      <p className="text-xs text-gray-600">현재 추가 가치</p>
                      <p className="text-base font-semibold text-gray-900">
                        {carbonCreditEnabled ? Math.round(co2RemovedValue).toLocaleString() : '0'} 원
                      </p>
                      <p className="text-xs text-gray-500 mt-1">
                        = {co2Removed.toFixed(1)} tCO₂ × 150,000원
                      </p>
                    </div>
                  </div>
                  <div className="bg-white rounded-lg p-3 border border-purple-300">
                    <div className="flex items-center gap-2 mb-2">
                      <div className={`h-4 w-4 rounded border-2 flex items-center justify-center ${soilAmendmentEnabled ? 'bg-gray-900 border-gray-900' : 'bg-white border-gray-300'}`}>
                        {soilAmendmentEnabled && <CheckCircle className="h-3 w-3 text-white" />}
                      </div>
                      <p className="text-xs font-semibold text-gray-900">토양 환원 (판매)</p>
                      <span className={`text-xs px-2 py-0.5 rounded ${soilAmendmentEnabled ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-500'}`}>
                        {soilAmendmentEnabled ? '활성' : '비활성'}
                      </span>
                    </div>
                    <p className="text-xs text-gray-600 mb-2">가격: 200,000원/톤</p>
                    <div className="bg-gray-50 rounded p-2">
                      <p className="text-xs text-gray-600">현재 추가 가치</p>
                      <p className="text-base font-semibold text-gray-900">
                        {soilAmendmentEnabled ? Math.round(biocharSaleValue).toLocaleString() : '0'} 원
                      </p>
                      <p className="text-xs text-gray-500 mt-1">
                        = {biocharOutput.toFixed(1)} 톤 × 200,000원
                      </p>
                    </div>
                  </div>
                </div>
                <div className="bg-white rounded-lg p-4 border-2 border-purple-400">
                  <p className="text-xs text-gray-600 mb-2 font-semibold">최종 경제 가치 계산</p>
                  <div className="space-y-1 text-xs font-mono text-gray-700">
                    <p>경제 가치 = </p>
                    <p className="ml-4">
                      {carbonCreditEnabled ? `(${co2Removed.toFixed(1)} tCO₂ × 150,000원)` : ''}
                      {carbonCreditEnabled && soilAmendmentEnabled ? ' + ' : ''}
                      {soilAmendmentEnabled ? `(${biocharOutput.toFixed(1)} 톤 × 200,000원)` : ''}
                      {(carbonCreditEnabled || soilAmendmentEnabled) ? ' - ' : ''}
                      ({biocharOutput.toFixed(1)} 톤 × 200,000원 운영비용)
                    </p>
                    <p className="text-base font-bold text-purple-900 mt-2">
                      = {Math.round(economicValue).toLocaleString()} 원
                    </p>
                    {economicValue !== 0 && (
                      <p className="text-xs text-gray-500 mt-1">
                        → 이 값에 CarbonWeight({carbonWeight[operationMode]})를 곱하면 Biochar_Score = {(biocharScore / 1000000).toFixed(1)}M 원
                      </p>
                    )}
                  </div>
                  <div className="mt-3 pt-3 border-t border-gray-200">
                    <p className="text-xs text-amber-700">
                      💡 <strong>체크박스 변경 시:</strong> 
                      {!carbonCreditEnabled && !soilAmendmentEnabled && ' 둘 다 해제하면 경제 가치가 음수(운영 비용만)가 되어 바이오차 생산이 비경제적이 됩니다.'}
                      {carbonCreditEnabled && soilAmendmentEnabled && ' 둘 다 활성화하면 경제 가치가 최대화되어 AI가 바이오차를 더 우선시합니다.'}
                      {carbonCreditEnabled && !soilAmendmentEnabled && ' 탄소 크레딧만 활성화하면 CO₂ 제거 가치만 반영됩니다.'}
                      {!carbonCreditEnabled && soilAmendmentEnabled && ' 토양 환원만 활성화하면 판매 가치만 반영됩니다.'}
                    </p>
                  </div>
                </div>
              </div>

              {/* 종합 요약 */}
              <div className="mt-6 bg-gray-900 rounded-lg p-5 text-white">
                <h4 className="text-sm font-semibold mb-3">🎯 AI 최적화에 전달되는 최종 신호</h4>
                <div className="space-y-2 text-sm">
                  <div className="flex justify-between items-center">
                    <span className="text-gray-300">바이오차 점수 (Biochar_Score)</span>
                    <span className="text-xl font-bold text-emerald-400">
                      {(biocharScore / 1000000).toFixed(1)}M 원
                    </span>
                  </div>
                  <div className="text-xs text-gray-400 font-mono bg-gray-800 rounded p-2 mt-2">
                    = {Math.round(economicValue).toLocaleString()} 원 (경제 가치) × {carbonWeight[operationMode]} (CarbonWeight)
                  </div>
                  <p className="text-xs text-gray-400 mt-3">
                    이 값이 높을수록 AI가 잉여 전력을 바이오차 생산에 더 많이 배분합니다.
                    현재 설정으로는 {biocharScore > 0 ? '바이오차 생산이 경제적' : '바이오차 생산이 비경제적'}입니다.
                  </p>
                </div>
              </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* 시스템 현황 섹션 - 자동 입력 데이터 + 바이오차 시스템 상태 통합 */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
          {/* 자동 입력 데이터 */}
          <Card className="border border-gray-200 bg-white shadow-sm">
            <CardHeader className="border-b border-gray-100 pb-4">
              <CardTitle className="flex items-center gap-2 text-base font-semibold text-gray-900">
                <Leaf className="h-4 w-4 text-gray-600" />
                자동 입력 데이터
              </CardTitle>
              <p className="text-xs text-gray-600 mt-1">
                재생에너지 탭에서 자동 전달
              </p>
            </CardHeader>
          <CardContent className="pt-6">
            {/* 안내 섹션 */}
            <Alert className="mb-6 bg-emerald-50 border-emerald-200">
              <Info className="h-4 w-4 text-foreground" />
              <AlertTitle className="text-emerald-900 font-semibold mb-2">💡 이 섹션의 목적</AlertTitle>
              <AlertDescription className="text-emerald-800 text-sm space-y-2">
                <p>
                  이 섹션은 <strong>재생에너지 탭에서 자동으로 전달받은 데이터</strong>를 보여줍니다.
                  이 값들은 실무자가 수동으로 입력하는 것이 아니라, 재생에너지 탭에서 계산된 결과값입니다.
                </p>
                <p>
                  <strong>⚠️ 중요:</strong> 이 값들은 실제 생산 가능량 계산의 <strong>핵심 제약 조건</strong>입니다.
                  바이오차 생산량은 사용자 설정값, 설비 용량, 그리고 <strong>이 잉여 전력량</strong> 중 최소값으로 결정됩니다.
                </p>
                <div className="mt-3 pt-3 border-t border-emerald-200">
                  <p className="font-semibold mb-2">값의 출처:</p>
                  <ul className="list-disc list-inside space-y-1 text-xs">
                    <li><strong>잉여 전력:</strong> 재생에너지 탭에서 기상 데이터와 설비 용량을 바탕으로 예측한 잉여 전력량</li>
                    <li><strong>설비 최대 처리량:</strong> 바이오차 시스템 상태의 투입 용량 (설비 명세서 기준)</li>
                    <li>재생에너지 탭에서 값을 받아오지 못하면 기본값(잉여 전력 90 MW)이 사용됩니다</li>
                  </ul>
                </div>
              </AlertDescription>
            </Alert>
            
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-6">
              <div className="p-5 bg-gray-50 rounded-lg border border-gray-200">
                <div className="flex items-center justify-between mb-3">
                  <div className="text-sm text-gray-500 font-medium">잉여 전력</div>
                  <div className="text-xs text-gray-400 bg-white px-2 py-1 rounded border border-gray-200">
                    재생에너지 탭 → 자동 전달
                  </div>
                </div>
                <div className="text-2xl font-semibold text-gray-900 mb-3">
                  {surplusPowerMW.toFixed(1)} <span className="text-base text-gray-500 font-normal">MW</span>
                </div>
                <div className="text-xs text-gray-600 leading-relaxed space-y-1.5">
                  <p>
                    <strong>의미:</strong> 재생에너지 탭에서 예측한 잉여 전력량
                  </p>
                  <p>
                    <strong>출처:</strong> 재생에너지 탭의 "예측 잉여전력" 값과 동일 (실시간 연동)
                  </p>
                  <p>
                    <strong>계산:</strong> 예측 총 발전량 - 계통 제한 = 잉여 전력 (MW)
                  </p>
                  <p>
                    <strong>사용처:</strong> 이 전력으로 바이오차 생산에 필요한 전력을 공급 (전력 기반 처리 가능량 계산에 사용)
                  </p>
                  <div className="mt-3 pt-3 border-t border-gray-200">
                    <p className="font-semibold text-gray-900 mb-1">전력 기준 처리 가능량 계산:</p>
                    <p className="text-xs font-mono bg-white px-2 py-1 rounded border border-gray-200">
                      {surplusPowerMW.toFixed(1)} MW × 1000 = {availablePowerKWh.toFixed(0)} kWh
                      <br />
                      {availablePowerKWh.toFixed(0)} kWh ÷ {powerAssistRequired} kWh/톤 = {biomassProcessableByPower.toFixed(1)} 톤
                    </p>
                    <p className="text-xs text-gray-500 mt-1">
                      즉, 잉여 전력으로 최대 <span className="font-semibold text-gray-900">{biomassProcessableByPower.toFixed(1)} ton/day</span> 바이오매스 처리 가능
                    </p>
                  </div>
                </div>
              </div>
              <div className="p-5 bg-gray-50 rounded-lg border border-gray-200">
                <div className="flex items-center justify-between mb-3">
                  <div className="text-sm text-gray-500 font-medium">설비 최대 처리량</div>
                  <div className="text-xs text-gray-400 bg-white px-2 py-1 rounded border border-gray-200">
                    시스템 상태 → 자동 전달
                  </div>
                </div>
                <div className="text-2xl font-semibold text-gray-900 mb-3">
                  {pyrolysisCapacity} <span className="text-base text-gray-500 font-normal">ton/day</span>
                </div>
                <div className="text-xs text-gray-600 leading-relaxed space-y-1.5">
                  <p>
                    <strong>의미:</strong> 바이오차 생산 설비가 하루에 처리할 수 있는 최대 바이오매스 양
                  </p>
                  <p>
                    <strong>출처:</strong> "바이오차 시스템 상태" 섹션의 "투입 용량" 값과 동일
                  </p>
                  <p>
                    <strong>사용처:</strong> 실제 생산량 계산 시 물리적 상한선 역할
                  </p>
                  <div className="mt-3 pt-3 border-t border-gray-200">
                    <p className="font-semibold text-gray-900 mb-1">설비 용량 제약:</p>
                    <p className="text-xs text-gray-700">
                      설비 최대 처리량은 <span className="font-semibold">{pyrolysisCapacity} ton/day</span>이므로,
                      아무리 많은 바이오매스를 투입하려고 해도 이 값 이상 생산할 수 없습니다.
                    </p>
                  </div>
                </div>
              </div>
            </div>
            
            {/* 실제 생산량 계산에 어떻게 사용되는지 설명 */}
            <div className="bg-blue-50 rounded-lg p-5 border border-blue-200">
              <h3 className="text-sm font-semibold text-gray-900 mb-3 flex items-center gap-2">
                <Info className="h-4 w-4 text-blue-600" />
                이 값들이 실제 생산량 계산에 어떻게 사용되는가?
              </h3>
              <div className="text-xs text-gray-700 space-y-3">
                <div>
                  <p className="font-semibold text-gray-900 mb-1">실제 생산 가능량은 다음 3가지 중 최소값으로 결정됩니다:</p>
                  <div className="bg-white rounded-md p-3 border border-gray-200 mt-2 space-y-2">
                    <div className="flex items-start gap-2">
                      <span className="font-semibold text-gray-900">1.</span>
                      <div className="flex-1">
                        <span>사용자 설정 바이오매스 투입량: </span>
                        <span className="font-semibold text-gray-900">{biomassInput} ton/day</span>
                        <span className="text-gray-500 ml-1">(운영자 입력 설정에서 설정)</span>
                      </div>
                    </div>
                    <div className="flex items-start gap-2">
                      <span className="font-semibold text-gray-900">2.</span>
                      <div className="flex-1">
                        <span>설비 최대 처리량: </span>
                        <span className="font-semibold text-gray-900">{pyrolysisCapacity} ton/day</span>
                        <span className="text-gray-500 ml-1">(이 섹션의 값, 물리적 한계)</span>
                      </div>
                    </div>
                    <div className="flex items-start gap-2">
                      <span className="font-semibold text-gray-900">3.</span>
                      <div className="flex-1">
                        <span>전력 기반 처리 가능량: </span>
                        <span className="font-semibold text-gray-900">{biomassProcessableByPower.toFixed(1)} ton/day</span>
                        <span className="text-gray-500 ml-1">(이 섹션의 잉여 전력 값으로 계산)</span>
                        <div className="text-xs text-gray-500 mt-1 ml-4">
                          계산: {surplusPowerMW.toFixed(1)} MW × 1000 = {availablePowerKWh.toFixed(0)} kWh
                          <br />
                          {availablePowerKWh.toFixed(0)} kWh ÷ {powerAssistRequired} kWh/톤 = {biomassProcessableByPower.toFixed(1)} 톤
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
                <div className="pt-3 border-t border-blue-200">
                  <p className="font-semibold text-gray-900 mb-2">최종 실제 생산 가능량:</p>
                  <div className="bg-white rounded-md p-3 border border-gray-200 font-mono text-xs">
                    <p className="text-gray-700">
                      Min({biomassInput}, {pyrolysisCapacity}, {biomassProcessableByPower.toFixed(1)}) = 
                      <span className="font-semibold text-foreground ml-1">{biocharActual.toFixed(1)} ton/day</span>
                    </p>
                    <p className="text-gray-500 mt-1">
                      (바이오매스 가용: {systemStatus.biomassAvailable ? '가용' : '불가용'})
                    </p>
                  </div>
                  <p className="text-xs text-gray-600 mt-2">
                    <strong>💡 핵심:</strong> 잉여 전력이 적으면 전력 기반 처리 가능량이 병목이 되어 
                    설비 용량이나 사용자 설정값보다 적게 생산될 수 있습니다.
                  </p>
                </div>
              </div>
            </div>
          </CardContent>
          </Card>
        </div>

        {/* 결과 및 분석 섹션 - 계산 결과 */}
        <Card className="mb-6 border-l-4 border-l-gray-900 bg-white shadow-sm">
            <CardHeader className="border-b border-gray-100 pb-4">
              <div className="flex items-center justify-between">
                <CardTitle className="flex items-center gap-2 text-base font-semibold text-gray-900">
                  <TrendingUp className="h-4 w-4 text-gray-600" />
                  계산 결과
                </CardTitle>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setShowCalculationDetails(!showCalculationDetails)}
                  className="flex items-center gap-2 border-gray-300 text-gray-700 hover:bg-gray-50"
                >
                  <Info className="h-4 w-4" />
                  {showCalculationDetails ? '산정 근거 숨기기' : '산정 근거 보기'}
                </Button>
              </div>
            </CardHeader>
            <CardContent className="pt-6">
              {/* 계산 산정 근거 설명 */}
              {showCalculationDetails && (
                <Alert className="mb-6 bg-muted border-border">
                  <Info className="h-4 w-4 text-blue-600" />
                  <AlertTitle className="text-blue-900 font-semibold">📊 계산 산정 근거</AlertTitle>
                  <AlertDescription className="text-blue-800 mt-2 space-y-2">
                    <div>
                      <strong>1️⃣ 실제 생산 가능량:</strong> 바이오매스 투입량, 설비 최대 처리량, 전력 기반 처리 가능량 중 최소값을 선택합니다.
                      <br />
                      <span className="text-xs text-blue-700">계산식: Biochar_Actual = Min(바이오매스 투입량, 설비 최대 처리량, 전력 기반 처리 가능량)</span>
                    </div>
                  </AlertDescription>
                </Alert>
              )}
              
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6 pt-6">
              <div className="p-5 bg-gray-50 rounded-lg border border-gray-200">
                <div className="text-sm text-gray-600 mb-2.5 font-medium">1️⃣ 실제 생산 가능량</div>
                <div className="text-xl font-semibold text-gray-900 mb-2">
                  Biochar_Actual = {biocharOutput.toFixed(1)} <span className="text-base text-gray-500 font-normal">ton/day</span>
                </div>
                <div className="text-xs text-gray-500 mt-2 leading-relaxed">
                  Min(바이오매스 투입량 ({userBiomassInput} ton), 설비 최대 처리량 ({pyrolysisCapacity} ton), 전력 기반 처리 가능량 ({biomassProcessableByPower.toFixed(1)} ton))
                  <br />
                  = {biocharActual.toFixed(1)} ton
                  <br />
                  바이오차 생산량 = {biocharActual.toFixed(1)} × {biocharYield.toFixed(1)}% (공정 모델) = {biocharOutput.toFixed(1)} ton
                </div>
              </div>
              <div className="p-5 bg-gray-50 rounded-lg border border-gray-200">
                <div className="text-sm text-gray-600 mb-2.5 font-medium">2️⃣ 탄소 제거 점수 (Optimization용)</div>
                <div className="text-xl font-semibold text-gray-900 mb-2">
                  Biochar_Score = {(biocharScore / 1000000).toFixed(1)}M <span className="text-base text-gray-500 font-normal">원</span>
                </div>
                <div className="text-xs text-gray-500 mt-2 leading-relaxed">
                  (CO₂ 제거량 ({co2Removed.toFixed(1)} tCO₂) × 크레딧 가격 ({carbonCreditPrice.toLocaleString()} 원)) × CarbonWeight ({currentCarbonWeight})
                  <br />
                  = ({co2RemovedValue.toLocaleString()} 원) × {currentCarbonWeight} = {biocharScore.toLocaleString()} 원
                  <br />
                  탄소 제거를 얼마나 중요하게 볼지가 반영됨
                </div>
              </div>
            </div>

            {/* 공정 모델 출력값 (목표) */}
            <div className="pt-6 border-t border-gray-200">
              <Label className="text-base font-medium mb-4 block text-gray-900">공정 모델 출력값 (목표)</Label>
              <div className="grid grid-cols-1 md:grid-cols-5 gap-4 mb-6">
                <div className="p-4 bg-gray-50 rounded-lg border border-gray-200">
                  <div className="text-xs text-gray-500 mb-1.5 uppercase tracking-wide">바이오차 수율</div>
                  <div className="text-xl font-semibold text-gray-900">
                    {biocharYield.toFixed(1)}%
                  </div>
                  <div className="text-xs text-gray-500 mt-1.5">
                    온도: {pyrolysisTemperature}°C, 체류: {residenceTime}분
                  </div>
                </div>
                <div className="p-4 bg-gray-50 rounded-lg border border-gray-200">
                  <div className="text-xs text-gray-500 mb-1.5 uppercase tracking-wide">고정탄소 비율</div>
                  <div className="text-xl font-semibold text-gray-900">
                    {(fixedCarbonRatio * 100).toFixed(1)}%
                  </div>
                  <div className="text-xs text-gray-500 mt-1.5">
                    온도에 따라 증가
                  </div>
                </div>
                <div className="p-4 bg-gray-50 rounded-lg border border-gray-200">
                  <div className="text-xs text-gray-500 mb-1.5 uppercase tracking-wide">안정성 (H/C)</div>
                  <div className="text-xl font-semibold text-gray-900">
                    {hcRatio.toFixed(2)}
                  </div>
                  <div className="text-xs text-gray-500 mt-1.5">
                    낮을수록 안정적
                  </div>
                </div>
                <div className="p-4 bg-gray-50 rounded-lg border border-gray-200">
                  <div className="text-xs text-gray-500 mb-1.5 uppercase tracking-wide">안정성 (O/C)</div>
                  <div className="text-xl font-semibold text-gray-900">
                    {ocRatio.toFixed(2)}
                  </div>
                  <div className="text-xs text-gray-500 mt-1.5">
                    낮을수록 안정적
                  </div>
                </div>
                <div className="p-4 bg-gray-50 rounded-lg border border-gray-200">
                  <div className="text-xs text-gray-500 mb-1.5 uppercase tracking-wide">에너지 소비량</div>
                  <div className="text-xl font-semibold text-gray-900">
                    {totalEnergyConsumption.toFixed(0)} <span className="text-sm font-normal">kWh/일</span>
                  </div>
                  <div className="text-xs text-gray-500 mt-1.5">
                    {energyConsumptionPerTon.toFixed(1)} kWh/톤
                  </div>
                </div>
              </div>

              {/* 결과 저장 버튼 */}
              <div className="flex gap-3 pt-4 border-t">
                <Button
                  onClick={() => {
                    // 1. 최신 가치 및 영향 재계산 후 최적화 출력 생성
                    calculateValueAndImpact();
                    generateOptimizationOutput();
                    
                    // 2. localStorage에 히스토리 저장
                    const resultData = {
                      timestamp: new Date().toISOString(),
                      operationMode,
                      biomassInput,
                      biomassType,
                      moistureContent,
                      inputRate,
                      pyrolysisTemperature,
                      residenceTime,
                      heatingRate,
                      oxygenSupply,
                      carbonCreditEnabled,
                      soilAmendmentEnabled,
                      biocharOutput: biocharOutput.toFixed(1),
                      co2Removed: co2Removed.toFixed(1),
                      biocharYield: biocharYield.toFixed(1),
                      fixedCarbonRatio: (fixedCarbonRatio * 100).toFixed(1),
                      hcRatio: hcRatio.toFixed(2),
                      ocRatio: ocRatio.toFixed(2),
                      energyConsumption: totalEnergyConsumption.toFixed(0),
                      economicValue: Math.round(economicValue),
                      outputData,
                    };
                    
                    // 히스토리 배열로 저장
                    const history = JSON.parse(localStorage.getItem('biochar_history') || '[]');
                    history.unshift(resultData);
                    if (history.length > 10) history.pop();
                    localStorage.setItem('biochar_history', JSON.stringify(history));
                    
                    // 3. AI 최적화 탭에 즉시 반영 (약간의 지연을 두어 상태 업데이트 완료 보장)
                    setTimeout(() => {
                      syncFromTabs();
                      alert(`결과가 저장되었습니다.\n바이오차 생산량: ${outputData.biochar_output} 톤\nCO₂ 제거량: ${outputData.co2_removed} tCO₂\nAI 최적화 탭에서 확인할 수 있습니다.`);
                    }, 100);
                  }}
                  className="flex items-center gap-2 bg-gray-900 hover:bg-gray-800 text-white"
                >
                  <Save className="h-4 w-4" />
                  결과 저장 (AI 최적화에 반영)
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* 결과 및 분석 섹션 - 바이오차 시스템 상태 + 그래프 */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
          {/* 바이오차 시스템 상태 */}
          <Card className="lg:col-span-2 border border-gray-200 bg-white shadow-sm">
            <CardHeader className="border-b border-gray-100 pb-4">
              <CardTitle className="flex items-center gap-2 text-base font-semibold text-gray-900">
                <Sprout className="h-4 w-4 text-gray-600" />
                바이오차 시스템 상태
              </CardTitle>
              <p className="text-xs text-gray-600 mt-1">
                설비 용량 및 전환율 정보
              </p>
            </CardHeader>
            <CardContent className="pt-6">
              {/* 안내 섹션 */}
              <Alert className="mb-6 bg-muted border-border">
                <Info className="h-4 w-4 text-blue-600" />
                <AlertTitle className="text-blue-900 font-semibold mb-2">💡 이 섹션의 목적</AlertTitle>
                <AlertDescription className="text-blue-800 text-sm space-y-2">
                  <p>
                    이 섹션은 <strong>바이오차 생산 설비의 현재 상태와 용량</strong>을 보여줍니다.
                    이 값들은 실무자가 입력한 설정값(바이오매스 투입량, 공정 조건 등)과 함께
                    실제 생산 가능량을 계산할 때 사용됩니다.
                  </p>
                  <p>
                    <strong>💡 중요:</strong> 이 값들은 설비의 물리적 한계와 시스템 설정에 따른 것입니다.
                    실제 생산량은 사용자가 설정한 "바이오매스 투입량"과 이 값들 중 최소값을 기준으로 계산됩니다.
                  </p>
                  <div className="mt-3 pt-3 border-t border-blue-200">
                    <p className="font-semibold mb-2">값의 출처:</p>
                    <ul className="list-disc list-inside space-y-1 text-xs">
                      <li>이 값들은 시스템 초기 설정값이며, 실제 운영 데이터로 업데이트될 수 있습니다</li>
                      <li>설비 용량, 전환율은 실제 바이오차 생산 설비의 명세서를 기준으로 합니다</li>
                      <li>바이오차 출력 = 투입 용량 × 전환율 / 100 으로 자동 계산됩니다</li>
                    </ul>
                  </div>
                </AlertDescription>
              </Alert>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-6">
              <div className="space-y-3">
                <div>
                  <Label className="text-sm font-semibold text-gray-900 mb-1 block">바이오매스 종류</Label>
                  <p className="text-xs text-gray-600 mb-2">원료의 종류를 선택하면 탄소함량, 수율, 단가가 자동으로 설정됩니다</p>
                </div>
                <Select value={biomassType} onValueChange={setBiomassType}>
                  <SelectTrigger className="bg-white">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {biocharMaterials.map((material) => (
                      <SelectItem key={material.id} value={material.id}>
                        {material.name} ({material.nameEn})
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                <div className="bg-gray-50 rounded-md p-3 border border-gray-200">
                  <p className="text-xs text-gray-600 mb-1">선택된 원료 정보:</p>
                  <p className="text-xs font-medium text-gray-900">
                    탄소함량: {biocharMaterials.find(m => m.id === biomassType)?.carbonContent || 0}% | 
                    수율: {biocharMaterials.find(m => m.id === biomassType)?.yield || 0}%
                  </p>
                </div>
              </div>
              <div className="space-y-3">
                <div>
                  <Label className="text-sm font-semibold text-gray-900 mb-1 block">수분함량</Label>
                  <p className="text-xs text-gray-600 mb-2">원료에 포함된 수분 비율. 수분이 많을수록 바이오차 수율이 감소합니다</p>
                </div>
                <Slider
                  value={[moistureContent]}
                  onValueChange={(value) => setMoistureContent(value[0])}
                  min={0}
                  max={50}
                  step={1}
                  className="w-full"
                />
                <div className="flex justify-between text-xs text-gray-600">
                  <span>0%</span>
                  <span className="font-semibold text-gray-900">{moistureContent}%</span>
                  <span>50%</span>
                </div>
                <div className="bg-gray-50 rounded-md p-3 border border-gray-200">
                  <p className="text-xs text-gray-600">
                    <strong>영향:</strong> 수분함량 {moistureContent}% → 수율 보정계수 {(1 - (moistureContent / 100) * 0.3).toFixed(2)}
                    <br />
                    <span className="text-amber-600">수분이 많으면 건조에 에너지가 더 필요하고 수율이 감소합니다</span>
                  </p>
                </div>
              </div>
              <div className="space-y-3">
                <div>
                  <Label className="text-sm font-semibold text-gray-900 mb-1 block">투입량 (시간당)</Label>
                  <p className="text-xs text-gray-600 mb-2">설비에 시간당 투입하는 바이오매스 양 (kg/h). 일일 투입량 = {inputRate} kg/h × 24h = {(inputRate * 24 / 1000).toFixed(1)} ton/day</p>
                </div>
                <Slider
                  value={[inputRate]}
                  onValueChange={(value) => setInputRate(value[0])}
                  min={100}
                  max={1000}
                  step={10}
                  className="w-full"
                />
                <div className="flex justify-between text-xs text-gray-600">
                  <span>100 kg/h</span>
                  <span className="font-semibold text-gray-900">{inputRate} kg/h</span>
                  <span>1000 kg/h</span>
                </div>
                <div className="bg-gray-50 rounded-md p-3 border border-gray-200">
                  <p className="text-xs text-gray-600">
                    <strong>일일 투입량:</strong> {(inputRate * 24 / 1000).toFixed(1)} ton/day
                    <br />
                    <span className="text-gray-500">설비 용량과 비교하여 실제 생산량 결정에 사용됩니다</span>
                  </p>
                </div>
              </div>
            </div>
            
            {/* 공정 모델 입력값 섹션 */}
            <div className="pt-6 border-t border-gray-200">
              <div className="mb-4">
                <h3 className="text-base font-semibold text-gray-900 flex items-center gap-2 mb-2">
                  <Factory className="h-4 w-4 text-gray-600" />
                  공정 모델 입력값
                </h3>
                <p className="text-xs text-gray-600">
                  원료 특성 및 공정 조건 설정
                </p>
              </div>
              
              {/* 필수 입력값 */}
              <div className="mb-6">
                {/* 안내 섹션 */}
                <Alert className="mb-6 bg-purple-50 border-purple-200">
                  <Info className="h-4 w-4 text-purple-600" />
                  <AlertTitle className="text-purple-900 font-semibold mb-2">💡 이 섹션의 목적</AlertTitle>
                  <AlertDescription className="text-purple-800 text-sm space-y-2">
                    <p>
                      이 섹션은 <strong>실무자가 직접 제어할 수 있는 공정 변수</strong>를 설정합니다.
                      AI 최적화 Agent가 "이 변수들을 어떻게 조정해야 최적의 결과를 얻을 수 있는지"를 계산할 때 사용됩니다.
                    </p>
                    <p>
                      <strong>⚠️ 중요한 점:</strong> 이 변수들은 AI가 최적화할 대상이지만, LLM이 임의로 창작하는 것이 아닙니다.
                      논문과 실증 데이터를 바탕으로 한 물리적/화학적 공정 모델에 따라 계산됩니다.
                    </p>
                    <div className="mt-3 pt-3 border-t border-purple-200">
                      <p className="font-semibold mb-2">실무 활용:</p>
                      <ul className="list-disc list-inside space-y-1 text-xs">
                        <li>온도, 체류시간 등을 조정하면 바이오차 수율과 품질이 달라짐 → 최적 조건 찾기</li>
                        <li>현재 설정값이 계산 결과에 어떻게 영향을 미치는지 실시간으로 확인 가능</li>
                        <li>AI 최적화 탭에서 이 값들을 자동으로 조정하여 최적의 생산 조건 도출</li>
                      </ul>
                    </div>
                  </AlertDescription>
                </Alert>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="space-y-3">
                <div>
                  <Label className="text-sm font-semibold text-gray-900 mb-1 block">열분해 온도</Label>
                  <p className="text-xs text-gray-600 mb-2">
                    바이오매스를 가열하는 최종 온도. 온도가 높을수록 수율은 감소하지만 고정탄소 비율과 안정성은 증가합니다
                  </p>
                </div>
                <Slider
                  value={[pyrolysisTemperature]}
                  onValueChange={(value) => setPyrolysisTemperature(value[0])}
                  min={300}
                  max={700}
                  step={10}
                  className="w-full"
                />
                <div className="flex justify-between text-xs text-gray-600 mb-2">
                  <span>300°C</span>
                  <span className="font-semibold text-gray-900">{pyrolysisTemperature}°C</span>
                  <span>800°C</span>
                </div>
                <div className="bg-gray-50 rounded-md p-3 border border-gray-200">
                  <p className="text-xs text-gray-600 mb-1">
                    <strong>현재 영향:</strong>
                  </p>
                  <ul className="text-xs text-gray-600 space-y-0.5">
                    <li>• 수율 보정계수: {(Math.max(0.8, 1 - (pyrolysisTemperature - 500) / 1000)).toFixed(2)}</li>
                    <li>• 고정탄소 비율: {(Math.min(0.85, 0.60 + (pyrolysisTemperature - 500) / 1000 * 0.25) * 100).toFixed(1)}%</li>
                    <li className={pyrolysisTemperature >= 400 && pyrolysisTemperature <= 600 ? 'text-foreground font-medium' : 'text-amber-600'}>
                      {pyrolysisTemperature >= 400 && pyrolysisTemperature <= 600 ? '✓ 최적 범위 (400-600°C)' : '⚠ 최적 범위 벗어남'}
                    </li>
                  </ul>
                </div>
              </div>
              <div className="space-y-3">
                <div>
                  <Label className="text-sm font-semibold text-gray-900 mb-1 block">체류 시간</Label>
                  <p className="text-xs text-gray-600 mb-2">
                    바이오매스가 반응로에 머무는 시간. 체류 시간이 길수록 열분해가 충분히 진행되어 수율이 증가합니다
                  </p>
                </div>
                <Slider
                  value={[residenceTime]}
                  onValueChange={(value) => setResidenceTime(value[0])}
                  min={10}
                  max={120}
                  step={5}
                  className="w-full"
                />
                <div className="flex justify-between text-xs text-gray-600 mb-2">
                  <span>10 min</span>
                  <span className="font-semibold text-gray-900">{residenceTime} min</span>
                  <span>120 min</span>
                </div>
                <div className="bg-gray-50 rounded-md p-3 border border-gray-200">
                  <p className="text-xs text-gray-600 mb-1">
                    <strong>현재 영향:</strong>
                  </p>
                  <ul className="text-xs text-gray-600 space-y-0.5">
                    <li>• 수율 보정계수: {(Math.min(1.1, 1 + (residenceTime - 30) / 200)).toFixed(2)}</li>
                    <li>• 체류 시간 증가 → 생산 속도는 느려지지만 수율 향상</li>
                    <li className={residenceTime >= 30 ? 'text-foreground font-medium' : 'text-amber-600'}>
                      {residenceTime >= 30 ? '✓ 권장 범위 (30분 이상)' : '⚠ 짧은 체류 시간 → 수율 감소'}
                    </li>
                  </ul>
                </div>
              </div>
              <div className="space-y-3">
                <div>
                  <Label className="text-sm font-semibold text-gray-900 mb-1 block">가열 속도</Label>
                  <p className="text-xs text-gray-600 mb-2">
                    온도를 올리는 속도. 10°C/min 근처가 최적이며, 너무 빠르거나 느리면 수율이 감소할 수 있습니다
                  </p>
                </div>
                <Slider
                  value={[heatingRate]}
                  onValueChange={(value) => setHeatingRate(value[0])}
                  min={5}
                  max={50}
                  step={1}
                  className="w-full"
                />
                <div className="flex justify-between text-xs text-gray-600 mb-2">
                  <span>5°C/min</span>
                  <span className="font-semibold text-gray-900">{heatingRate}°C/min</span>
                  <span>50°C/min</span>
                </div>
                <div className="bg-gray-50 rounded-md p-3 border border-gray-200">
                  <p className="text-xs text-gray-600 mb-1">
                    <strong>현재 영향:</strong>
                  </p>
                  <ul className="text-xs text-gray-600 space-y-0.5">
                    <li>• 수율 보정계수: {(Math.max(0.9, 1 - Math.abs(heatingRate - 10) / 50)).toFixed(2)}</li>
                    <li>• 최적값: 10°C/min (이론적 최적점)</li>
                    <li className={Math.abs(heatingRate - 10) <= 5 ? 'text-foreground font-medium' : 'text-gray-600'}>
                      {Math.abs(heatingRate - 10) <= 5 ? '✓ 최적 범위 (5-15°C/min)' : `현재: ${heatingRate}°C/min`}
                    </li>
                  </ul>
                </div>
              </div>
              <div className="space-y-3">
                <div>
                  <Label className="text-sm font-semibold text-gray-900 mb-1 block">산소 유입 여부</Label>
                  <p className="text-xs text-gray-600 mb-2">
                    열분해 공정 시 산소 유입 여부. 무산소 조건이 일반적으로 더 높은 수율과 탄소 저장량을 제공합니다
                  </p>
                </div>
                <RadioGroup value={oxygenSupply} onValueChange={(value: 'anaerobic' | 'low-oxygen') => setOxygenSupply(value)}>
                  <div className="space-y-2">
                    <div className={`flex items-center space-x-2 p-3 rounded border ${oxygenSupply === 'anaerobic' ? 'border-gray-900 bg-gray-50' : 'border-gray-200 bg-gray-50'} transition-all`}>
                      <RadioGroupItem value="anaerobic" id="anaerobic" />
                      <div className="flex-1">
                        <Label htmlFor="anaerobic" className="text-sm cursor-pointer font-medium text-gray-900">무산소 (Anaerobic)</Label>
                        <p className="text-xs text-gray-600 mt-0.5">산소 차단 조건. 일반적으로 더 높은 수율</p>
                      </div>
                    </div>
                    <div className={`flex items-center space-x-2 p-3 rounded border ${oxygenSupply === 'low-oxygen' ? 'border-gray-900 bg-gray-50' : 'border-gray-200 bg-gray-50'} transition-all`}>
                      <RadioGroupItem value="low-oxygen" id="low-oxygen" />
                      <div className="flex-1">
                        <Label htmlFor="low-oxygen" className="text-sm cursor-pointer font-medium text-gray-900">저산소 (Low Oxygen)</Label>
                        <p className="text-xs text-gray-600 mt-0.5">소량 산소 유입 조건. 특정 용도에서 사용</p>
                      </div>
                    </div>
                  </div>
                </RadioGroup>
                <div className="bg-gray-50 rounded-md p-3 border border-gray-200">
                  <p className="text-xs text-gray-600">
                    <strong>권장:</strong> 무산소 조건이 바이오차 생산에 일반적으로 유리합니다.
                    산소가 있으면 바이오매스가 타버려 수율이 감소할 수 있습니다.
                  </p>
                </div>
              </div>
                </div>
              </div>
            
              {/* 현재 설정값의 영향 요약 */}
              <div className="mt-6 pt-6 border-t border-gray-200">
                <h3 className="text-sm font-semibold text-gray-900 mb-4">📊 현재 설정값의 예상 영향</h3>
                <div className="bg-gray-50 rounded-lg p-5 border border-gray-200 grid grid-cols-1 md:grid-cols-3 gap-4">
                  <div>
                    <p className="text-xs text-gray-600 mb-1">예상 바이오차 수율</p>
                    <p className="text-lg font-semibold text-gray-900">
                      {(() => {
                        const material = biocharMaterials.find(m => m.id === biomassType) || biocharMaterials[3];
                        const baseYield = material.yield;
                        const tempFactor = Math.max(0.8, 1 - (pyrolysisTemperature - 500) / 1000);
                        const residenceFactor = Math.min(1.1, 1 + (residenceTime - 30) / 200);
                        const heatingFactor = Math.max(0.9, 1 - Math.abs(heatingRate - 10) / 50);
                        const moistureCorr = 1 - (moistureContent / 100) * 0.3;
                        const finalYield = baseYield * tempFactor * residenceFactor * heatingFactor * moistureCorr;
                        return `${finalYield.toFixed(1)}%`;
                      })()}
                    </p>
                    <p className="text-xs text-gray-500 mt-1">
                      (기본 {biocharMaterials.find(m => m.id === biomassType)?.yield || 0}%에서 보정 적용)
                    </p>
                  </div>
                  <div>
                    <p className="text-xs text-gray-600 mb-1">고정탄소 비율</p>
                    <p className="text-lg font-semibold text-gray-900">
                      {(Math.min(0.85, 0.60 + (pyrolysisTemperature - 500) / 1000 * 0.25) * 100).toFixed(1)}%
                    </p>
                    <p className="text-xs text-gray-500 mt-1">
                      (온도 {pyrolysisTemperature}°C 기준)
                    </p>
                  </div>
                  <div>
                    <p className="text-xs text-gray-600 mb-1">에너지 소비량</p>
                    <p className="text-lg font-semibold text-gray-900">
                      {(50 + (pyrolysisTemperature - 500) / 100 * 0.5 + (moistureContent / 100) * 30).toFixed(1)} kWh/톤
                    </p>
                    <p className="text-xs text-gray-500 mt-1">
                      (온도 + 수분 건조 에너지 포함)
                    </p>
                  </div>
                </div>
              </div>
            </div>
          </CardContent>
          </Card>

          {/* 바이오차 생산 예측 그래프 */}
          <Card className="border border-gray-200 bg-white shadow-sm">
            <CardHeader className="border-b border-gray-100 pb-4">
              <CardTitle className="text-base font-semibold text-gray-900 flex items-center gap-2">
                <TrendingUp className="h-4 w-4 text-gray-600" />
                생산 예측
              </CardTitle>
              <p className="text-xs text-gray-600 mt-1">
                시간대별 생산량 예측
              </p>
            </CardHeader>
          <CardContent className="pt-6">
            {/* 안내 섹션 */}
            <Alert className="mb-6 bg-muted border-border">
              <Info className="h-4 w-4 text-blue-600" />
              <AlertTitle className="text-blue-900 font-semibold mb-2">💡 이 그래프의 의미</AlertTitle>
              <AlertDescription className="text-blue-800 text-sm space-y-2">
                <p>
                  이 그래프는 <strong>시간대별로 얼마나 바이오차를 생산할 수 있는지</strong>를 보여줍니다.
                  재생에너지 탭에서 예측한 잉여 전력이 있을 때만 바이오차 생산이 가능합니다.
                </p>
                <p>
                  <strong>그래프가 보여주는 것:</strong>
                </p>
                <ul className="list-disc list-inside space-y-1 text-xs ml-2">
                  <li>각 시간대(6시~17시)별 예상 바이오차 생산량 (ton)</li>
                  <li>잉여 전력이 있는 시간대만 생산 가능 (0이 아닌 값)</li>
                  <li>일일 총 생산 가능량의 시각적 분포</li>
                </ul>
                <div className="mt-3 pt-3 border-t border-blue-200">
                  <p className="font-semibold mb-2">계산 방식:</p>
                  <div className="text-xs space-y-1 bg-white p-3 rounded border border-blue-200">
                    <p><strong>1단계:</strong> 각 시간대의 잉여 전력 확인 (재생에너지 탭에서 받음)</p>
                    <p><strong>2단계:</strong> 잉여 전력으로 처리 가능한 바이오매스량 계산</p>
                    <p className="font-mono text-xs text-gray-700 ml-2">
                      전력 기반 처리량 = (잉여 전력 MW × 1000) ÷ 50 kWh/톤
                    </p>
                    <p><strong>3단계:</strong> 실제 처리량 = Min(바이오매스 가용량, 전력 기반 처리량)</p>
                    <p><strong>4단계:</strong> 바이오차 생산량 = 실제 처리량 × 전환율(30%)</p>
                  </div>
                </div>
              </AlertDescription>
            </Alert>

            {/* 그래프 */}
            <ResponsiveContainer width="100%" height={400}>
              <AreaChart data={productionForecast} margin={{ top: 10, right: 30, left: 0, bottom: 20 }}>
                <defs>
                  <linearGradient id="colorBiochar" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#22c55e" stopOpacity={0.8}/>
                    <stop offset="95%" stopColor="#22c55e" stopOpacity={0.1}/>
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                <XAxis 
                  dataKey="hour" 
                  label={{ value: '시간 (Hour)', position: 'insideBottom', offset: -5 }}
                  domain={['dataMin', 'dataMax']}
                  tick={{ fill: '#6b7280' }}
                />
                <YAxis 
                  label={{ value: '바이오차 생산량 (ton)', angle: -90, position: 'insideLeft' }}
                  domain={[0, 'auto']}
                  tick={{ fill: '#6b7280' }}
                />
                <Tooltip 
                  formatter={(value: number) => [`${value.toFixed(2)} ton`, '바이오차 생산량']}
                  labelFormatter={(label) => {
                    const forecast = productionForecast.find(f => f.hour === label);
                    if (forecast) {
                      return `${label}시 - 잉여 전력: ${forecast.excessPowerMW.toFixed(1)} MW, 처리량: ${forecast.biomassProcessed.toFixed(2)} ton`;
                    }
                    return `${label}시`;
                  }}
                  contentStyle={{ backgroundColor: '#fff', border: '1px solid #e5e7eb', borderRadius: '8px' }}
                />
                <Legend 
                  wrapperStyle={{ paddingTop: '20px' }}
                  iconType="rect"
                />
                <Area 
                  type="monotone" 
                  dataKey="biocharProduced" 
                  stroke="#22c55e" 
                  strokeWidth={2}
                  fill="url(#colorBiochar)"
                  name="바이오차 생산량"
                />
              </AreaChart>
            </ResponsiveContainer>

            {/* 그래프 요약 정보 */}
            <div className="mt-6 grid grid-cols-1 md:grid-cols-4 gap-4">
              <div className="bg-gray-50 rounded-lg p-4 border border-gray-200">
                <div className="text-xs text-gray-500 mb-1.5 font-medium">일일 총 생산량</div>
                <div className="text-xl font-semibold text-gray-900">
                  {productionForecast.reduce((sum, f) => sum + f.biocharProduced, 0).toFixed(2)} <span className="text-sm text-gray-500 font-normal">ton</span>
                </div>
                <div className="text-xs text-gray-400 mt-1">
                  예측 총합 (6-17시)
                </div>
              </div>
              <div className="bg-gray-50 rounded-lg p-4 border border-gray-200">
                <div className="text-xs text-gray-500 mb-1.5 font-medium">생산 가능 시간대</div>
                <div className="text-xl font-semibold text-gray-900">
                  {productionForecast.filter(f => f.biocharProduced > 0).length} <span className="text-sm text-gray-500 font-normal">시간</span>
                </div>
                <div className="text-xs text-gray-400 mt-1">
                  잉여 전력이 있는 시간
                </div>
              </div>
              <div className="bg-gray-50 rounded-lg p-4 border border-gray-200">
                <div className="text-xs text-gray-500 mb-1.5 font-medium">최대 시간당 생산량</div>
                <div className="text-xl font-semibold text-gray-900">
                  {Math.max(...productionForecast.map(f => f.biocharProduced), 0).toFixed(2)} <span className="text-sm text-gray-500 font-normal">ton/h</span>
                </div>
                <div className="text-xs text-gray-400 mt-1">
                  피크 생산 시간대
                </div>
              </div>
              <div className="bg-gray-50 rounded-lg p-4 border border-gray-200">
                <div className="text-xs text-gray-500 mb-1.5 font-medium">평균 시간당 생산량</div>
                <div className="text-xl font-semibold text-gray-900">
                  {productionForecast.length > 0 
                    ? (productionForecast.reduce((sum, f) => sum + f.biocharProduced, 0) / productionForecast.length).toFixed(2)
                    : '0.00'
                  } <span className="text-sm text-gray-500 font-normal">ton/h</span>
                </div>
                <div className="text-xs text-gray-400 mt-1">
                  전체 시간 평균
                </div>
              </div>
            </div>

            {/* 계산 기준 안내 */}
            <div className="mt-6 bg-gray-50 rounded-lg p-4 border border-gray-200">
              <h3 className="text-sm font-semibold text-gray-900 mb-3">⚙️ 이 그래프의 계산 기준</h3>
              <div className="text-xs text-gray-700 space-y-2">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <p className="font-medium text-gray-900 mb-1">데이터 출처:</p>
                    <ul className="space-y-0.5 text-gray-600 list-disc list-inside ml-2">
                      <li>재생에너지 탭의 잉여 전력 예측 데이터</li>
                      <li>시간대: 6시 ~ 17시 (12시간)</li>
                      <li>예측 주기: 1시간 단위</li>
                    </ul>
                  </div>
                  <div>
                    <p className="font-medium text-gray-900 mb-1">계산에 사용된 값:</p>
                    <ul className="space-y-0.5 text-gray-600 list-disc list-inside ml-2">
                      <li>사용자 설정 바이오매스 투입량: {biomassInput} ton/day (시간당: {(biomassInput / 24).toFixed(2)} ton/h)</li>
                      <li>설비 최대 처리량: {systemStatus.biomassInputCapacity} ton/day (시간당: {(systemStatus.biomassInputCapacity / 24).toFixed(2)} ton/h)</li>
                      <li>사용자 공정 조건 반영 전환율: {biocharYield.toFixed(1)}% (온도: {pyrolysisTemperature}°C, 체류: {residenceTime}분, 수분: {moistureContent}%)</li>
                      <li>전력 보조 필요량: {systemStatus.powerAssistRequired} kWh/톤</li>
                    </ul>
                  </div>
                </div>
                <div className="mt-3 pt-3 border-t border-gray-300">
                  <p className="font-medium text-gray-900 mb-1">✅ 현재 상태:</p>
                  <p className="text-gray-600">
                    이 그래프는 <strong>재생에너지 탭의 예측 데이터</strong>와 <strong>사용자가 입력한 바이오매스 투입량 및 공정 조건</strong>을 모두 반영하여 계산됩니다.
                    따라서 사용자가 바이오매스 투입량, 온도, 체류시간, 가열속도, 수분함량 등을 변경하면 그래프가 실시간으로 업데이트됩니다.
                  </p>
                </div>
              </div>
            </div>

            {/* 그래프 해석 가이드 */}
            <div className="mt-6 bg-amber-50 border border-amber-200 rounded-lg p-4">
              <h3 className="text-sm font-semibold text-amber-900 mb-3">📖 그래프 해석 가이드</h3>
              <div className="text-xs text-amber-800 space-y-2">
                <div>
                  <strong>그래프가 0인 시간대:</strong> 해당 시간대에 잉여 전력이 없어 바이오차 생산이 불가능합니다.
                  재생에너지 발전량이 계통 수용 한계보다 낮은 경우입니다.
                </div>
                <div>
                  <strong>그래프가 높은 시간대:</strong> 해당 시간대에 잉여 전력이 충분하여 바이오차 생산량이 많습니다.
                  일반적으로 태양광 발전이 활발한 오후 시간대(10-15시)에 해당합니다.
                </div>
                <div>
                  <strong>생산량이 낮은 경우:</strong> 잉여 전력이 적거나, 설비 용량 제약으로 인해 생산량이 제한됩니다.
                  운영자가 설정한 바이오매스 투입량보다 실제 생산량이 적을 수 있습니다.
                </div>
                <div className="mt-3 pt-3 border-t border-amber-200">
                  <strong>💡 실무 활용:</strong> 이 그래프를 보고 어느 시간대에 바이오차 생산을 집중할지, 
                  전력이 부족한 시간대에는 다른 운영 계획을 세울 수 있습니다.
                </div>
              </div>
            </div>
          </CardContent>
          </Card>
        </div>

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
              {isClient ? (
                <pre className="text-sm text-gray-800 whitespace-pre-wrap font-mono">
                  {JSON.stringify(outputData, null, 2)}
                </pre>
              ) : (
                <div className="text-sm text-gray-500">로딩 중...</div>
              )}
            </div>
            <div className="grid grid-cols-1 md:grid-cols-5 gap-4 mb-6">
              <div className="p-3 bg-white rounded-lg border">
                <div className="text-xs text-gray-500 mb-1">옵션</div>
                <Badge className="bg-gray-100 text-gray-800 border-gray-300">
                  {outputData.option}
                </Badge>
              </div>
              <div className="p-3 bg-white rounded-lg border">
                <div className="text-xs text-gray-500 mb-1">바이오차 생산량</div>
                <div className="text-xl font-semibold text-gray-900">
                  {outputData.biochar_output} 톤
                </div>
              </div>
              <div className="p-3 bg-white rounded-lg border border-gray-200">
                <div className="text-xs text-gray-500 mb-1 uppercase tracking-wide">CO₂ 제거량</div>
                <div className="text-xl font-semibold text-gray-900">
                  {outputData.co2_removed} <span className="text-sm font-normal">tCO₂</span>
                </div>
              </div>
              <div className="p-3 bg-white rounded-lg border border-gray-200">
                <div className="text-xs text-gray-500 mb-1 uppercase tracking-wide">경제 가치</div>
                <div className="text-xl font-semibold text-gray-900">
                  {(outputData.economic_value / 1000).toFixed(0)}K <span className="text-sm font-normal">원</span>
                </div>
              </div>
              <div className="p-3 bg-white rounded-lg border border-gray-200">
                <div className="text-xs text-gray-500 mb-1 uppercase tracking-wide">탄소 가중치</div>
                <div className="text-xl font-semibold text-gray-900">
                  {outputData.carbon_weight}
                </div>
              </div>
            </div>
            
            {/* 결과 저장 및 AI 최적화 이동 버튼 */}
            <div className="flex gap-3 pt-4 border-t">
              <Button
                onClick={() => {
                  // 1. 최신 가치 및 영향 재계산 후 최적화 출력 생성
                  calculateValueAndImpact();
                  generateOptimizationOutput();
                  
                  // 2. localStorage에 히스토리 저장
                  const resultData = {
                    timestamp: new Date().toISOString(),
                    operationMode,
                    biomassInput,
                    biomassType,
                    moistureContent,
                    inputRate,
                    pyrolysisTemperature,
                    residenceTime,
                    heatingRate,
                    oxygenSupply,
                    carbonCreditEnabled,
                    soilAmendmentEnabled,
                    biocharOutput: biocharOutput.toFixed(1),
                    co2Removed: co2Removed.toFixed(1),
                    biocharYield: biocharYield.toFixed(1),
                    fixedCarbonRatio: (fixedCarbonRatio * 100).toFixed(1),
                    hcRatio: hcRatio.toFixed(2),
                    ocRatio: ocRatio.toFixed(2),
                    energyConsumption: totalEnergyConsumption.toFixed(0),
                    economicValue: Math.round(economicValue),
                    outputData,
                  };
                  
                  // 히스토리 배열로 저장
                  const history = JSON.parse(localStorage.getItem('biochar_history') || '[]');
                  history.unshift(resultData); // 최신 항목을 앞에 추가
                  if (history.length > 10) history.pop(); // 최대 10개만 유지
                  localStorage.setItem('biochar_history', JSON.stringify(history));
                  
                  // 3. AI 최적화 탭에 즉시 반영 (약간의 지연을 두어 상태 업데이트 완료 보장)
                  setTimeout(() => {
                    syncFromTabs();
                    alert(`결과가 저장되었습니다.\n바이오차 생산량: ${outputData.biochar_output} ton\nCO₂ 제거량: ${outputData.co2_removed} tCO₂\nAI 최적화 탭에서 확인할 수 있습니다.`);
                  }, 100);
                }}
                className="flex items-center gap-2 bg-green-500 hover:bg-green-600 text-white"
              >
                <Save className="h-4 w-4" />
                결과 저장 (AI 최적화에 반영)
              </Button>
              <Button
                onClick={async () => {
                  try {
                    let apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
                    
                    // 포트 8080을 8000으로 자동 수정
                    if (apiUrl.includes(':8080')) {
                      apiUrl = apiUrl.replace(':8080', ':8000');
                      console.log('API URL 포트 자동 수정: 8080 → 8000');
                    }
                    
                    console.log('실시간 탄소배출권 가격 조회 중...');
                    
                    // 1. 실시간 탄소배출권 가격 조회
                    const priceResponse = await fetch(`${apiUrl}/api/v1/carbon/environmental/current-price`, {
                      method: 'GET',
                      headers: {
                        'Content-Type': 'application/json',
                      },
                    });
                    
                    if (!priceResponse.ok) {
                      throw new Error(`가격 조회 실패: ${priceResponse.status}`);
                    }
                    
                    const priceData = await priceResponse.json();
                    console.log('실시간 탄소배출권 가격 조회 성공:', priceData);
                    
                    const carbonPrice = priceData.carbon_credit_price_ton;
                    
                    // 2. 실제 가격으로 저장
                    const requestData = {
                      carbon_credit_price_ton: carbonPrice,
                    };
                    
                    console.log('저장 요청 데이터:', requestData);
                    console.log('API URL:', apiUrl);
                    
                    const response = await fetch(`${apiUrl}/api/v1/carbon/environmental/save`, {
                      method: 'POST',
                      headers: {
                        'Content-Type': 'application/json',
                      },
                      body: JSON.stringify(requestData),
                    });
                    
                    if (!response.ok) {
                      const errorData = await response.json().catch(() => ({ detail: 'Unknown error' }));
                      throw new Error(errorData.detail || `HTTP error! status: ${response.status}`);
                    }
                    
                    const result = await response.json();
                    console.log('저장 성공:', result);
                    
                    alert(`데이터가 성공적으로 저장되었습니다!\n탄소배출권 가격: ${carbonPrice.toFixed(2)}원/tCO₂eq (실시간)`);
                  } catch (error) {
                    console.error('저장 실패:', error);
                    alert(`데이터 저장에 실패했습니다.\n오류: ${error instanceof Error ? error.message : String(error)}`);
                  }
                }}
                className="flex items-center gap-2 bg-blue-500 hover:bg-blue-600 text-white"
              >
                <Save className="h-4 w-4" />
                저장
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
