'use client';

import { useEffect, useState, useMemo } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Label } from '@/components/ui/label';
import { Slider } from '@/components/ui/slider';
import { RadioGroup, RadioGroupItem } from '@/components/ui/radio-group';
import { useHydrogenStore } from '@/store/hydrogenStore';
import { useEnergyStore } from '@/store/energyStore';
import { useOptimizationStore } from '@/store/optimizationStore';
import { useRouter } from 'next/navigation';
import { Droplet, Zap, Settings, AlertCircle, FlaskConical, TrendingUp, Brain, ArrowRight, Save, CheckCircle, Calculator, Info, Code } from 'lucide-react';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, ReferenceArea, BarChart, Bar, Cell } from 'recharts';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Input } from '@/components/ui/input';
import { calculateHydrogenProduction, electrolyzerTypes, hydrogenUseCases, calculateEconomics } from '@/lib/mockData/hydrogen';

export default function GreenHydrogenPage() {
  const router = useRouter();
  const {
    electrolyzerStatus,
    productionForecast,
    hydrogenValue,
    optimizationInput,
    hydrogenPrice,
    fetchHydrogenData,
    generateOptimizationOutput,
  } = useHydrogenStore();
  const { 
    optimizationInput: energyInput,
    startWeatherUpdateInterval,
    stopWeatherUpdateInterval,
    selectedRegion,
  } = useEnergyStore();
  const { syncFromTabs } = useOptimizationStore();

  // 사용자 입력 요소
  const [productionMode, setProductionMode] = useState<'aggressive' | 'balanced' | 'conservative'>('balanced');
  const [maxOperationRate, setMaxOperationRate] = useState(100); // % (수전해 최대 가동률)
  const [storageLimitThreshold, setStorageLimitThreshold] = useState(90); // % (저장 한계 임계치)
  
  // 시뮬레이터 입력값 (초기값은 기본값으로 설정, useEffect에서 업데이트)
  const [simulatorElectrolyzerType, setSimulatorElectrolyzerType] = useState<string>('aem');
  const [simulatorSurplusPower, setSimulatorSurplusPower] = useState<number>(90); // 기본값
  const [simulatorElectricityPrice, setSimulatorElectricityPrice] = useState<number>(80); // 기본값
  
  // 출력값 표시 여부 (접기/펼치기)
  const [showOutputData, setShowOutputData] = useState<boolean>(false);

  // 수소 생산 모드별 가중치
  const priorityWeight = {
    aggressive: 1.2,
    balanced: 1.0,
    conservative: 0.7,
  };

  useEffect(() => {
    fetchHydrogenData();
    // 전역 타이머 시작 (탭이 비활성화되어 있어도 계속 실행)
    startWeatherUpdateInterval();
    
    // 컴포넌트 언마운트 시 타이머는 계속 실행 (다른 탭에서도 사용)
    return () => {
      // 타이머는 전역이므로 여기서 정리하지 않음
    };
  }, [fetchHydrogenData, startWeatherUpdateInterval]);

  // 자동 입력 데이터 (재생에너지 탭에서 받은 값)
  // 잉여전력이 0이면 0을 사용 (기본값 90 사용하지 않음)
  const surplusPowerMW = useMemo(() => {
    const power = energyInput?.forecast_excess_power;
    return power !== undefined && power !== null ? power : 0; // 0이면 0, 없으면 0
  }, [energyInput?.forecast_excess_power]);
  const surplusPowerKWh = useMemo(() => surplusPowerMW * 1000, [surplusPowerMW]); // kWh
  const smp = 80; // 원/kWh (기본값)
  const h2Price = hydrogenPrice || 7000; // 원/kg

  // 재생에너지 탭에서 받은 잉여전력 값으로 시뮬레이터 초기값 업데이트
  useEffect(() => {
    if (surplusPowerMW > 0) {
      setSimulatorSurplusPower(surplusPowerMW);
    }
    setSimulatorElectricityPrice(smp);
  }, [surplusPowerMW, smp]);

  // 1️⃣ 실가동 가능한 수소 생산량 계산
  const electrolyzerMaxMW = electrolyzerStatus.maxPowerInputMW; // MW
  const efficiencyKWhPerKg = electrolyzerStatus.efficiency; // kWh/kg-H₂
  const efficiencyKgPerMWh = useMemo(() => 1000 / efficiencyKWhPerKg, [efficiencyKWhPerKg]); // kg/MWh
  
  // 사용자 제한을 고려한 최대 전력 입력
  const maxPowerWithUserLimit = useMemo(() => electrolyzerMaxMW * (maxOperationRate / 100), [electrolyzerMaxMW, maxOperationRate]); // MW
  
  // 잉여전력 대비 실제 사용 가능한 전력
  const usablePowerMW = useMemo(() => {
    if (surplusPowerMW <= 0) return 0; // 잉여전력이 0이면 사용 불가
    return Math.min(surplusPowerMW, maxPowerWithUserLimit); // MW
  }, [surplusPowerMW, maxPowerWithUserLimit]);
  
  // 저장 한계 체크 (간소화: 저장 한계 임계치 초과 시 사용 불가)
  const storageRemainingPercent = useMemo(() => 100 - storageLimitThreshold, [storageLimitThreshold]); // 남은 저장 용량 %
  const isStorageAvailable = useMemo(() => storageRemainingPercent > 10, [storageRemainingPercent]); // 최소 10% 여유 필요
  
  // 실가동 가능한 수소 생산량 (kg)
  const h2CapacityLimited = useMemo(() => {
    if (!isStorageAvailable || usablePowerMW <= 0) return 0;
    return (usablePowerMW * 1000 * efficiencyKgPerMWh) / 1000; // MWh → kg 변환
  }, [isStorageAvailable, usablePowerMW, efficiencyKgPerMWh]);
  
  const maxH2Kg = useMemo(() => Math.round(h2CapacityLimited), [h2CapacityLimited]);

  // 2️⃣ 수소 선택 점수 계산 (Optimization용)
  const h2Value = useMemo(() => maxH2Kg * h2Price, [maxH2Kg, h2Price]); // 원 (경제 가치)
  const h2Priority = useMemo(() => priorityWeight[productionMode], [productionMode]);
  const h2Score = useMemo(() => h2Value * h2Priority, [h2Value, h2Priority]); // 수소 선택 점수

  // 잉여전력 구간 찾기
  const excessPeriods = productionForecast.filter((f) => f.excessPowerMW > 0);

  // 시뮬레이터 계산 결과
  const simulatorResult = calculateHydrogenProduction(
    simulatorElectrolyzerType,
    simulatorSurplusPower,
    simulatorElectricityPrice
  );
  const selectedElectrolyzer = electrolyzerTypes.find(e => e.id === simulatorElectrolyzerType);

  // 수전해 방식 비교 데이터 (그래프용)
  const electrolyzerComparisonData = useMemo(() => {
    return electrolyzerTypes.map(type => ({
      name: type.name,
      nameKo: type.nameKo,
      효율: type.efficiency,
      설비비: type.capex,
      isSelected: type.id === simulatorElectrolyzerType,
    }));
  }, [simulatorElectrolyzerType]);

  // 경제성 분석 계산 (실제 값과 연동)
  const economicAnalysis = useMemo(() => {
    if (surplusPowerMW <= 0 || !selectedElectrolyzer) {
      return null;
    }
    return calculateEconomics(
      usablePowerMW, // 실제 사용 가능한 전력 (MW)
      simulatorElectrolyzerType,
      simulatorElectricityPrice,
      h2Price
    );
  }, [surplusPowerMW, usablePowerMW, simulatorElectrolyzerType, simulatorElectricityPrice, h2Price, selectedElectrolyzer]);

  // 활용 시나리오 계산 (실제 생산량과 연동)
  const useCaseResults = useMemo(() => {
    if (maxH2Kg <= 0) return null;
    return hydrogenUseCases.map(useCase => {
      let output = 0;
      let unit = '';
      if (useCase.id === 'fuel-cell' && 'outputKWh' in useCase) {
        output = maxH2Kg * (useCase.efficiency / 100) * (useCase.outputKWh || 0);
        unit = 'kWh';
      } else if (useCase.id === 'mobility' && 'range' in useCase) {
        output = maxH2Kg * (useCase.efficiency / 100) * (useCase.range || 0);
        unit = 'km';
      } else if (useCase.id === 'industry') {
        output = maxH2Kg * (useCase.efficiency / 100);
        unit = 'kg';
      } else if (useCase.id === 'energy-storage') {
        output = maxH2Kg * (useCase.efficiency / 100);
        unit = 'kg';
      }
      return {
        ...useCase,
        output: Math.round(output * 100) / 100,
        unit,
        inputH2: maxH2Kg,
      };
    });
  }, [maxH2Kg]);

  // 출력값 생성 (Optimization으로 전달) - 옵티미제이션 탭에 필요한 모든 데이터 포함
  const outputData = useMemo(() => {
    // H2 변환 효율 계산 (kg/kWh)
    const h2ConversionEfficiency = selectedElectrolyzer ? (1 / selectedElectrolyzer.powerConsumption) : 0.0192;
    // H2 yield (kg/MWh)
    const h2YieldKgPerMWh = selectedElectrolyzer ? (1000 / selectedElectrolyzer.powerConsumption) : 19.2;
    
    return {
      // 기본 옵션 정보
      option: 'hydrogen',
      available: isStorageAvailable && maxH2Kg > 0,
      
      // 수소 생산량
      max_h2_kg: maxH2Kg,
      daily_h2_production_kg: maxH2Kg, // 일일 생산량
      
      // 경제성 정보
      economic_value: Math.round(h2Value),
      h2_price: h2Price, // 원/kg
      priority_weight: h2Priority,
      
      // 수전해 시스템 정보
      electrolyzer_type: simulatorElectrolyzerType,
      electrolyzer_name: selectedElectrolyzer?.nameKo || 'N/A',
      electrolyzer_efficiency: selectedElectrolyzer?.efficiency || 0, // %
      electrolyzer_power_consumption: selectedElectrolyzer?.powerConsumption || 0, // kWh/kg
      h2_conversion_efficiency: h2ConversionEfficiency, // kg/kWh
      h2_yield_kg_per_mwh: h2YieldKgPerMWh, // kg/MWh
      
      // 전력 정보
      usable_power_mw: usablePowerMW,
      surplus_power_mw: surplusPowerMW,
      electricity_price: simulatorElectricityPrice, // 원/kWh
      
      // 저장소 정보
      h2_storage_level: storageRemainingPercent, // %
      h2_storage_capacity: 10000, // kg (기본값)
      
      // 제약 조건
      constraints: {
        storage_limit: !isStorageAvailable,
        power_limit: surplusPowerMW <= 0,
        electrolyzer_limit: usablePowerMW < maxPowerWithUserLimit,
      },
      
      // 운영 설정
      production_mode: productionMode,
      max_operation_rate: maxOperationRate, // %
      storage_limit_threshold: storageLimitThreshold, // %
      
      // 탄소 감축 정보 (간소화)
      carbon_reduction_kg_co2: maxH2Kg * 10, // 회색 수소 대비 (1kg H₂ = 10kg CO₂)
    };
  }, [
    isStorageAvailable,
    maxH2Kg,
    h2Value,
    h2Price,
    h2Priority,
    simulatorElectrolyzerType,
    selectedElectrolyzer,
    usablePowerMW,
    surplusPowerMW,
    simulatorElectricityPrice,
    storageRemainingPercent,
    maxPowerWithUserLimit,
    productionMode,
    maxOperationRate,
    storageLimitThreshold,
  ]);

  return (
    <div className="min-h-screen bg-background">
      <div className="container mx-auto px-4 py-8">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-4xl font-bold text-foreground mb-2">그린수소 (Green Hydrogen)</h1>
          <p className="text-muted-foreground">
            수소 설비 운영자가 오늘 수소를 얼마나, 언제, 어느 정도로 돌릴지를 AI와 함께 결정하는 탭
          </p>
          <p className="text-sm text-muted-foreground/70 mt-2">
            운영 제어 + 시뮬레이션 탭 - 결정에 영향을 주는 신호를 만듭니다
          </p>
        </div>

        {/* 그린수소 생산 시뮬레이터 */}
        <Card className="mb-8 border border-gray-200 bg-white shadow-sm">
          <CardHeader className="border-b border-gray-100">
            <CardTitle className="flex items-center gap-2 text-lg font-medium text-gray-900">
              <Calculator className="h-5 w-5 text-gray-600" />
              그린수소 생산 시뮬레이터
            </CardTitle>
            <p className="text-sm text-gray-600 mt-2">
              수전해 방식과 입력 조건에 따른 수소 생산량, 비용, 탄소 감축량을 계산합니다
            </p>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              {/* 입력 설정 */}
              <div className="space-y-4">
                <h3 className="text-base font-semibold text-gray-900 mb-4">입력 설정</h3>
                
                <div className="space-y-2">
                  <Label className="text-sm font-semibold text-gray-900">수전해 방식</Label>
                  <Select value={simulatorElectrolyzerType} onValueChange={setSimulatorElectrolyzerType}>
                    <SelectTrigger className="w-full">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {electrolyzerTypes.map((type) => (
                        <SelectItem key={type.id} value={type.id}>
                          {type.nameKo} ({type.name})
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>

                <div className="space-y-2">
                  <Label className="text-sm font-semibold text-gray-900">잉여전력 (MW)</Label>
                  <Input
                    type="number"
                    value={simulatorSurplusPower}
                    onChange={(e) => setSimulatorSurplusPower(Number(e.target.value))}
                    className="w-full"
                    min="0"
                  />
                  <p className="text-xs text-gray-500">
                    * 재생에너지 탭에서 받은 값: {surplusPowerMW.toFixed(1)} MW
                  </p>
                </div>

                <div className="space-y-2">
                  <Label className="text-sm font-semibold text-gray-900">전기 단가 (원/kWh)</Label>
                  <Input
                    type="number"
                    value={simulatorElectricityPrice}
                    onChange={(e) => setSimulatorElectricityPrice(Number(e.target.value))}
                    className="w-full"
                    min="0"
                  />
                  <p className="text-xs text-gray-500">
                    * SMP 평균: 약 80원/kWh
                  </p>
                </div>
              </div>

              {/* AEM 특성 */}
              {selectedElectrolyzer && (
                <div className="space-y-4">
                  <h3 className="text-base font-semibold text-gray-900 mb-4">{selectedElectrolyzer.nameKo} 특성</h3>
                  
                  <div className="space-y-3">
                    <div className="p-3 bg-muted rounded-lg border border-border">
                      <div className="text-xs text-gray-600 mb-1">효율</div>
                      <div className="text-xl font-bold text-gray-900">{selectedElectrolyzer.efficiency}%</div>
                    </div>
                    <div className="p-3 bg-muted rounded-lg border border-border">
                      <div className="text-xs text-muted-foreground mb-1">전력 소비</div>
                      <div className="text-xl font-bold text-foreground">{selectedElectrolyzer.powerConsumption} kWh/kg H₂</div>
                    </div>
                    <div className="p-3 bg-muted rounded-lg border border-border">
                      <div className="text-xs text-muted-foreground mb-1">설비비 (CAPEX)</div>
                      <div className="text-xl font-bold text-foreground">{selectedElectrolyzer.capex}억원/MW</div>
                    </div>
                    <div className="p-3 bg-muted rounded-lg border border-border">
                      <div className="text-xs text-gray-600 mb-1">수명</div>
                      <div className="text-xl font-bold text-gray-900">{selectedElectrolyzer.lifespan}년</div>
                    </div>
                  </div>
                </div>
              )}

              {/* 생산 결과 */}
              <div className="space-y-4">
                <h3 className="text-base font-semibold text-gray-900 mb-4">생산 결과</h3>
                
                <div className="space-y-3">
                  <div className="p-4 bg-card rounded-lg border border-border">
                    <div className="text-xs text-muted-foreground mb-1">수소 생산량</div>
                    <div className="text-2xl font-bold text-foreground">
                      {simulatorResult.outputKg.toLocaleString()} kg
                    </div>
                  </div>
                  <div className="p-4 bg-card rounded-lg border border-border">
                    <div className="text-xs text-muted-foreground mb-1">생산 비용</div>
                    <div className="text-2xl font-bold text-foreground">
                      {simulatorResult.productionCost.toLocaleString()} 원/kg
                    </div>
                  </div>
                  <div className="p-4 bg-card rounded-lg border border-border">
                    <div className="text-xs text-muted-foreground mb-1">탄소 감축량</div>
                    <div className="text-2xl font-bold text-foreground">
                      {simulatorResult.carbonReduction.toLocaleString()} kg CO₂
                    </div>
                    <p className="text-xs text-muted-foreground mt-1">(그레이수소 대비)</p>
                  </div>
                </div>
              </div>
            </div>

            {/* 산정 근거 및 출처 */}
            <div className="mt-6 pt-6 border-t border-gray-200">
              <div className="bg-gray-50 rounded-lg p-4 border border-gray-200">
                <div className="flex items-start gap-2 mb-3">
                  <Info className="h-5 w-5 text-gray-600 flex-shrink-0 mt-0.5" />
                  <div className="flex-1">
                    <h4 className="text-sm font-semibold text-gray-900 mb-2">산정 근거 및 출처</h4>
                    
                    <div className="space-y-2 text-xs text-gray-700">
                      <div>
                        <strong>1. 수소 생산량 계산:</strong>
                        <p className="ml-4 mt-1">
                          수소 생산량 (kg) = (잉여전력 (MW) × 1000) / 전력 소비 (kWh/kg H₂) × 효율 (%)
                          <br />
                          = ({simulatorSurplusPower} MW × 1000) / {selectedElectrolyzer?.powerConsumption} kWh/kg × ({selectedElectrolyzer?.efficiency}% / 100)
                          <br />
                          = {simulatorResult.outputKg.toLocaleString()} kg
                        </p>
                      </div>
                      
                      <div>
                        <strong>2. 생산 비용 계산:</strong>
                        <p className="ml-4 mt-1">
                          생산 비용 (원/kg) = (전력 비용 + 유지보수 비용) / 수소 생산량
                          <br />
                          전력 비용 = {simulatorSurplusPower} MW × 1000 × {simulatorElectricityPrice} 원/kWh
                          <br />
                          유지보수 비용 = (OPEX {selectedElectrolyzer?.opex}억원/년) / (365일 × 24시간)
                          <br />
                          = {simulatorResult.productionCost.toLocaleString()} 원/kg
                        </p>
                      </div>
                      
                      <div>
                        <strong>3. 탄소 감축량 계산:</strong>
                        <p className="ml-4 mt-1">
                          탄소 감축량 (kg CO₂) = 수소 생산량 (kg) × 10 kg CO₂/kg H₂
                          <br />
                          * 그레이수소(천연가스 개질) 대비: 약 10 kg CO₂/kg H₂ 배출
                          <br />
                          = {simulatorResult.outputKg.toLocaleString()} kg × 10 = {simulatorResult.carbonReduction.toLocaleString()} kg CO₂
                        </p>
                      </div>
                      
                      <div className="mt-4 pt-3 border-t border-gray-300">
                        <strong>출처:</strong>
                        <ul className="ml-4 mt-1 space-y-1 list-disc list-inside">
                          <li>수전해 효율 및 전력 소비: IEA (2023), "The Future of Hydrogen"</li>
                          <li>AEM 특성: Carmo et al. (2022), "Anion Exchange Membrane Water Electrolysis"</li>
                          <li>설비비(CAPEX): IRENA (2022), "Green Hydrogen Cost Reduction"</li>
                          <li>탄소 감축 계수: IPCC (2021), "AR6 Climate Change 2021" - 그레이수소 배출계수 10 kg CO₂/kg H₂</li>
                          <li>SMP 평균: 한국전력거래소 (2023), 전력시장 운영 현황</li>
                        </ul>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* 운영자 입력 섹션 */}
        <Card className="mb-8 border border-border bg-card">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Settings className="h-5 w-5 text-foreground" />
              운영자 입력 설정
            </CardTitle>
            <p className="text-sm text-gray-600 mt-2">
              수소 생산 운영 방식을 설정하고 AI에 신호를 전달합니다
            </p>
          </CardHeader>
          <CardContent>
            {/* 1️⃣ 수소 생산 모드 선택 */}
            <div className="space-y-4 mb-6">
              <Label className="text-base font-semibold">1️⃣ 수소 생산 모드 선택</Label>
              <RadioGroup 
                value={productionMode} 
                onValueChange={(value: 'aggressive' | 'balanced' | 'conservative') => setProductionMode(value)}
                className="grid grid-cols-3 gap-4"
              >
                <div className={`p-4 rounded-lg border ${productionMode === 'aggressive' ? 'border-primary bg-primary/5' : 'border-border bg-muted'}`}>
                  <div className="flex items-center space-x-2 mb-2">
                    <RadioGroupItem value="aggressive" id="aggressive" />
                    <Label htmlFor="aggressive" className="font-semibold cursor-pointer">
                      적극 생산 (Aggressive)
                    </Label>
                  </div>
                  <p className="text-xs text-gray-600 ml-6">
                    H₂ priority = 1.2 (수소 우선)
                  </p>
                </div>
                <div className={`p-4 rounded-lg border ${productionMode === 'balanced' ? 'border-primary bg-primary/5' : 'border-border bg-muted'}`}>
                  <div className="flex items-center space-x-2 mb-2">
                    <RadioGroupItem value="balanced" id="balanced" />
                    <Label htmlFor="balanced" className="font-semibold cursor-pointer">
                      균형 (Balanced)
                    </Label>
                  </div>
                  <p className="text-xs text-gray-600 ml-6">
                    H₂ priority = 1.0 (기본)
                  </p>
                </div>
                <div className={`p-4 rounded-lg border ${productionMode === 'conservative' ? 'border-primary bg-primary/5' : 'border-border bg-muted'}`}>
                  <div className="flex items-center space-x-2 mb-2">
                    <RadioGroupItem value="conservative" id="conservative" />
                    <Label htmlFor="conservative" className="font-semibold cursor-pointer">
                      최소 생산 (Conservative)
                    </Label>
                  </div>
                  <p className="text-xs text-gray-600 ml-6">
                    H₂ priority = 0.7 (저조도)
                  </p>
                </div>
              </RadioGroup>
            </div>

            {/* 2️⃣ 수전해 최대 가동률 */}
            <div className="space-y-3 mb-6 pt-6 border-t">
              <Label className="text-base font-semibold">2️⃣ 수전해 최대 가동률</Label>
              <div className="space-y-2">
                <Slider
                  value={[maxOperationRate]}
                  onValueChange={(value) => setMaxOperationRate(value[0])}
                  min={0}
                  max={100}
                  step={5}
                  className="w-full"
                />
                <div className="flex justify-between text-sm text-gray-600">
                  <span>0%</span>
                  <span className="font-bold text-foreground">{maxOperationRate}%</span>
                  <span>100%</span>
                </div>
                <p className="text-xs text-gray-500 mt-1">
                  "오늘은 설비 {maxOperationRate}%까지만 돌릴래"
                </p>
              </div>
            </div>

            {/* 3️⃣ 저장 한계 설정 */}
            <div className="space-y-3 pt-6 border-t">
              <Label className="text-base font-semibold">3️⃣ 저장 한계 설정 (안전 임계치)</Label>
              <div className="space-y-2">
                <Slider
                  value={[storageLimitThreshold]}
                  onValueChange={(value) => setStorageLimitThreshold(value[0])}
                  min={50}
                  max={100}
                  step={5}
                  className="w-full"
                />
                <div className="flex justify-between text-sm text-gray-600">
                  <span>50%</span>
                  <span className="font-bold text-red-600">{storageLimitThreshold}%</span>
                  <span>100%</span>
                </div>
                <p className="text-xs text-gray-500 mt-1">
                  "이 이상이면 수소 안 만들기"
                </p>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* 자동 입력 데이터 */}
        <Card className="mb-8 border border-border bg-card">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Zap className="h-5 w-5 text-foreground" />
              자동 입력 데이터 (재생에너지 탭에서 받은 값)
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="p-4 bg-muted rounded-lg border border-border">
                <div className="text-sm text-gray-600 mb-2">잉여 전력</div>
                <div className="text-2xl font-bold text-foreground">
                  {surplusPowerMW > 0 ? `${surplusPowerMW.toFixed(1)} MW` : '0 MW'}
                </div>
                {surplusPowerMW === 0 && (
                  <div className="text-xs text-amber-600 mt-1">
                    ⚠️ 잉여전력이 0이면 수소 생산이 불가능합니다
                  </div>
                )}
              </div>
              <div className="p-4 bg-muted rounded-lg border border-border">
                <div className="text-sm text-gray-600 mb-2">SMP (전력 판매 가격)</div>
                <div className="text-2xl font-bold text-foreground">
                  {smp} 원/kWh
                </div>
              </div>
              <div className="p-4 bg-green-50 rounded-lg border border-green-200">
                <div className="text-sm text-gray-600 mb-2">수소 단가</div>
                <div className="text-2xl font-bold text-green-600">
                  {h2Price.toLocaleString()} 원/kg
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* 수전해 시스템 상태 */}
        <Card className="mb-8 border-2 border-hydrogen-300 bg-white">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <FlaskConical className="h-5 w-5 text-hydrogen-600" />
              수전해 시스템 상태
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
              <div className="p-4 bg-hydrogen-50 rounded-lg border border-hydrogen-200">
                <div className="flex items-center gap-2 mb-2">
                  <CheckCircle className={`h-5 w-5 ${electrolyzerStatus.isAvailable ? 'text-green-600' : 'text-gray-400'}`} />
                  <span className="text-sm text-gray-600">가동 상태</span>
                </div>
                <div className="text-2xl font-bold text-gray-900">
                  {electrolyzerStatus.isAvailable ? '가동 가능' : '가동 불가'}
                </div>
              </div>
              <div className="p-4 bg-muted rounded-lg border border-border">
                <div className="flex items-center gap-2 mb-2">
                  <Zap className="h-5 w-5 text-foreground" />
                  <span className="text-sm text-gray-600">최대 처리 전력</span>
                </div>
                <div className="text-2xl font-bold text-gray-900">
                  {electrolyzerStatus.maxPowerInputMW} <span className="text-base text-gray-600">MW</span>
                </div>
              </div>
              <div className="p-4 bg-muted rounded-lg border border-border">
                <div className="flex items-center gap-2 mb-2">
                  <TrendingUp className="h-5 w-5 text-foreground" />
                  <span className="text-sm text-gray-600">효율</span>
                </div>
                <div className="text-2xl font-bold text-gray-900">
                  {electrolyzerStatus.efficiency} <span className="text-base text-gray-600">kWh/kg-H₂</span>
                </div>
              </div>
              <div className="p-4 bg-green-50 rounded-lg border border-green-200">
                <div className="flex items-center gap-2 mb-2">
                  <Droplet className="h-5 w-5 text-green-600" />
                  <span className="text-sm text-gray-600">Potential H₂</span>
                </div>
                <div className="text-2xl font-bold text-gray-900">
                  {electrolyzerStatus.potentialHydrogenPerHour} <span className="text-base text-gray-600">kg/h</span>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* 계산 결과 */}
        <Card className="mb-8 border-l-4 border-l-green-600 bg-green-50/30">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <TrendingUp className="h-5 w-5 text-green-600" />
              계산 결과
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
              <div className="p-4 bg-white rounded-lg border-2 border-green-200">
                <div className="text-sm text-gray-600 mb-2">1️⃣ 실가동 가능한 수소 생산량</div>
                <div className="text-2xl font-bold text-green-600 mb-1">
                  H2_Capacity_Limited = {maxH2Kg} kg
                </div>
                <div className="text-xs text-gray-500 mt-2">
                  Min(잉여전력 × 효율, 수전해 최대 × 사용자 제한, 저장 여유)
                  <br />
                  = Min({surplusPowerMW > 0 ? `${surplusPowerMW.toFixed(1)} MW` : '0 MW (잉여전력 없음)'}, {maxPowerWithUserLimit.toFixed(1)} MW, {isStorageAvailable ? '가용' : '제한'})
                  {surplusPowerMW === 0 && (
                    <div className="text-amber-600 mt-1 font-semibold">
                      → 잉여전력이 0이므로 수소 생산량 = 0 kg
                    </div>
                  )}
                </div>
              </div>
              <div className="p-4 bg-card rounded-lg border border-border">
                <div className="text-sm text-gray-600 mb-2">2️⃣ 수소 선택 점수 (Optimization용)</div>
                <div className="text-2xl font-bold text-foreground mb-1">
                  H2_Score = {(h2Score / 1000000).toFixed(1)}M 원
                </div>
                <div className="text-xs text-gray-500 mt-2">
                  H2_Value ({Math.round(h2Value / 1000)}K 원) × H2_priority ({h2Priority})
                  <br />
                  수소를 우선할지 말지 AI에 전달하는 신호
                </div>
              </div>
            </div>

            {/* 결과 저장 버튼 */}
            <div className="flex gap-3 pt-4 border-t">
              <Button
                onClick={() => {
                  // localStorage에 히스토리 저장
                  const resultData = {
                    timestamp: new Date().toISOString(),
                    productionMode,
                    maxOperationRate,
                    storageLimitThreshold,
                    surplusPowerMW,
                    smp,
                    h2Price,
                    maxH2Kg,
                    h2Value,
                    h2Priority,
                    h2Score,
                    outputData,
                  };
                  
                  // 히스토리 배열로 저장
                  const history = JSON.parse(localStorage.getItem('hydrogen_history') || '[]');
                  history.unshift(resultData);
                  if (history.length > 10) history.pop();
                  localStorage.setItem('hydrogen_history', JSON.stringify(history));
                  
                  // AI 최적화 탭에 즉시 반영
                  syncFromTabs();
                  
                  alert(`결과가 저장되었습니다.\n수소 생산량: ${maxH2Kg} kg\nH2_Score: ${(h2Score / 1000000).toFixed(1)}M 원\nAI 최적화 탭에서 확인할 수 있습니다.`);
                }}
                className="flex items-center gap-2 bg-green-500 hover:bg-green-600 text-white"
              >
                <Save className="h-4 w-4" />
                결과 저장 (AI 최적화에 반영)
              </Button>
            </div>
          </CardContent>
        </Card>

        {/* 수소 생산 예측 그래프 */}
        <Card className="mb-8">
          <CardHeader>
            <CardTitle>📈 수소 생산 예측</CardTitle>
            <p className="text-sm text-gray-600 mt-2">
              사용자 설정에 따른 실제 생산 가능량 시뮬레이션
            </p>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={400}>
              <AreaChart data={productionForecast}>
                <defs>
                  <linearGradient id="colorHydrogen" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#0ea5e9" stopOpacity={0.8}/>
                    <stop offset="95%" stopColor="#0ea5e9" stopOpacity={0.1}/>
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis 
                  dataKey="hour" 
                  label={{ value: '시간 (Hour)', position: 'insideBottom', offset: -5 }}
                />
                <YAxis 
                  label={{ value: '수소 생산량 (kg)', angle: -90, position: 'insideLeft' }}
                  domain={[0, 'auto']}
                />
                <Tooltip 
                  formatter={(value: number) => [`${value.toFixed(1)} kg`, '수소 생산량']}
                  labelFormatter={(label) => `${label}시`}
                />
                <Legend />
                <Area 
                  type="monotone" 
                  dataKey="hydrogenProductionKg" 
                  stroke="#0ea5e9" 
                  fill="url(#colorHydrogen)"
                  name="수소 생산량"
                />
              </AreaChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        {/* 수전해 방식 비교 */}
        <Card className="mb-8 border border-border bg-card">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <FlaskConical className="h-5 w-5 text-foreground" />
              수전해 방식 비교
            </CardTitle>
            <p className="text-sm text-muted-foreground mt-2">
              각 수전해 방식의 효율과 설비비를 비교합니다. 현재 선택된 방식은 강조 표시됩니다.
            </p>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={400}>
              <BarChart data={electrolyzerComparisonData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis 
                  dataKey="name" 
                  label={{ value: '수전해 방식', position: 'insideBottom', offset: -5 }}
                />
                <YAxis 
                  yAxisId="left"
                  label={{ value: '효율 (%)', angle: -90, position: 'insideLeft' }}
                  domain={[0, 100]}
                />
                <YAxis 
                  yAxisId="right"
                  orientation="right"
                  label={{ value: '설비비 (억원/MW)', angle: 90, position: 'insideRight' }}
                  domain={[0, 25]}
                />
                <Tooltip 
                  formatter={(value: number, name: string) => {
                    if (name === '효율') return `${value}%`;
                    if (name === '설비비') return `${value} 억원/MW`;
                    return value;
                  }}
                  labelFormatter={(label) => `수전해 방식: ${label}`}
                />
                <Legend />
                <Bar 
                  yAxisId="left"
                  dataKey="효율" 
                  fill="#0ea5e9"
                  name="효율 (%)"
                >
                  {electrolyzerComparisonData.map((entry, index) => (
                    <Cell 
                      key={`cell-${index}`} 
                      fill={entry.isSelected ? '#22c55e' : '#0ea5e9'}
                      stroke={entry.isSelected ? '#16a34a' : '#0284c7'}
                      strokeWidth={entry.isSelected ? 2 : 1}
                    />
                  ))}
                </Bar>
                <Bar 
                  yAxisId="right"
                  dataKey="설비비" 
                  fill="#fb923c"
                  name="설비비 (억원/MW)"
                >
                  {electrolyzerComparisonData.map((entry, index) => (
                    <Cell 
                      key={`cell-cost-${index}`} 
                      fill={entry.isSelected ? '#f97316' : '#fb923c'}
                      stroke={entry.isSelected ? '#ea580c' : '#f97316'}
                      strokeWidth={entry.isSelected ? 2 : 1}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
            <div className="mt-4 grid grid-cols-2 md:grid-cols-4 gap-4">
              {electrolyzerTypes.map(type => (
                <div 
                  key={type.id}
                  className={`p-3 rounded-lg border-2 ${
                    type.id === simulatorElectrolyzerType 
                      ? 'border-primary bg-primary/5' 
                      : 'border-border bg-card'
                  }`}
                >
                  <div className="text-sm font-semibold text-foreground mb-1">
                    {type.nameKo}
                  </div>
                  <div className="text-xs text-muted-foreground">
                    효율: {type.efficiency}%
                  </div>
                  <div className="text-xs text-muted-foreground">
                    설비비: {type.capex} 억원/MW
                  </div>
                  {type.id === simulatorElectrolyzerType && (
                    <Badge className="mt-2 bg-primary text-primary-foreground">
                      현재 선택됨
                    </Badge>
                  )}
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        {/* 그린수소 활용 시나리오 */}
        <Card className="mb-8 border border-border bg-card">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Droplet className="h-5 w-5 text-foreground" />
              그린수소 활용 시나리오
            </CardTitle>
            <p className="text-sm text-muted-foreground mt-2">
              현재 생산 가능한 수소량({maxH2Kg > 0 ? `${maxH2Kg} kg` : '0 kg'})을 각 활용 방안에 적용한 결과입니다.
            </p>
          </CardHeader>
          <CardContent>
            {useCaseResults ? (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                {useCaseResults.map((useCase) => (
                  <div 
                    key={useCase.id}
                    className="p-4 rounded-lg border border-border bg-card"
                  >
                    <div className="text-sm font-semibold text-foreground mb-2">
                      {useCase.name}
                    </div>
                    <div className="text-xs text-muted-foreground mb-3">
                      {useCase.nameEn}
                    </div>
                    <div className="space-y-2">
                      <div className="flex justify-between items-center">
                        <span className="text-xs text-muted-foreground">효율</span>
                        <span className="text-sm font-semibold text-foreground">{useCase.efficiency}%</span>
                      </div>
                      {useCase.id === 'fuel-cell' && (
                        <div className="flex justify-between items-center">
                          <span className="text-xs text-muted-foreground">출력</span>
                          <span className="text-sm font-semibold text-primary">
                            {useCase.output.toLocaleString()} {useCase.unit}
                          </span>
                        </div>
                      )}
                      {useCase.id === 'mobility' && (
                        <div className="flex justify-between items-center">
                          <span className="text-xs text-muted-foreground">주행거리</span>
                          <span className="text-sm font-semibold text-primary">
                            {useCase.output.toLocaleString()} {useCase.unit}
                          </span>
                        </div>
                      )}
                      {(useCase.id === 'industry' || useCase.id === 'energy-storage') && (
                        <div className="flex justify-between items-center">
                          <span className="text-xs text-muted-foreground">활용량</span>
                          <span className="text-sm font-semibold text-primary">
                            {useCase.output.toLocaleString()} {useCase.unit}
                          </span>
                        </div>
                      )}
                      <div className="pt-2 border-t border-border">
                        <div className="text-xs text-muted-foreground">
                          입력: {useCase.inputH2.toLocaleString()} kg H₂
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-center py-8 text-muted-foreground">
                잉여전력이 없거나 수소 생산량이 0입니다. 재생에너지 탭에서 잉여전력을 확인해주세요.
              </div>
            )}
          </CardContent>
        </Card>

        {/* 경제성 분석 */}
        <Card className="mb-8 border border-border bg-card">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <TrendingUp className="h-5 w-5 text-foreground" />
              경제성 분석
            </CardTitle>
            <p className="text-sm text-muted-foreground mt-2">
              현재 설정된 조건({selectedElectrolyzer?.nameKo || 'N/A'}, {usablePowerMW.toFixed(1)} MW)을 기준으로 계산된 경제성 지표입니다.
            </p>
          </CardHeader>
          <CardContent>
            {economicAnalysis ? (
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                <div className="p-6 rounded-lg border-2 border-primary bg-primary/5">
                  <div className="text-sm text-muted-foreground mb-2">균등화 수소비용 (LCH)</div>
                  <div className="text-3xl font-bold text-primary mb-1">
                    {economicAnalysis.lch.toLocaleString()}
                  </div>
                  <div className="text-xs text-muted-foreground">원/kg</div>
                </div>
                <div className="p-6 rounded-lg border-2 border-orange-500 bg-orange-50">
                  <div className="text-sm text-muted-foreground mb-2">회수기간 (Payback Period)</div>
                  <div className="text-3xl font-bold text-orange-600 mb-1">
                    {economicAnalysis.paybackPeriod.toFixed(1)}
                  </div>
                  <div className="text-xs text-muted-foreground">년</div>
                </div>
                <div className="p-6 rounded-lg border-2 border-green-500 bg-green-50">
                  <div className="text-sm text-muted-foreground mb-2">내부수익률 (IRR)</div>
                  <div className="text-3xl font-bold text-green-600 mb-1">
                    {economicAnalysis.irr.toFixed(1)}
                  </div>
                  <div className="text-xs text-muted-foreground">%</div>
                </div>
              </div>
            ) : (
              <div className="text-center py-8 text-muted-foreground">
                잉여전력이 없거나 수전해 방식을 선택하지 않아 경제성 분석을 수행할 수 없습니다.
              </div>
            )}
            {economicAnalysis && (
              <div className="mt-6 p-4 bg-muted rounded-lg border border-border">
                <div className="text-sm font-semibold text-foreground mb-3">계산 조건</div>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-xs">
                  <div>
                    <span className="text-muted-foreground">수전해 용량:</span>
                    <span className="ml-2 font-semibold text-foreground">{usablePowerMW.toFixed(1)} MW</span>
                  </div>
                  <div>
                    <span className="text-muted-foreground">수전해 방식:</span>
                    <span className="ml-2 font-semibold text-foreground">{selectedElectrolyzer?.nameKo}</span>
                  </div>
                  <div>
                    <span className="text-muted-foreground">전기 단가:</span>
                    <span className="ml-2 font-semibold text-foreground">{simulatorElectricityPrice} 원/kWh</span>
                  </div>
                  <div>
                    <span className="text-muted-foreground">수소 판매가:</span>
                    <span className="ml-2 font-semibold text-foreground">{h2Price.toLocaleString()} 원/kg</span>
                  </div>
                </div>
              </div>
            )}
          </CardContent>
        </Card>

        {/* 출력값 (Optimization으로 전달) - 접을 수 있음 */}
        <Card className="mb-8 border border-border bg-card">
          <CardHeader className="border-b border-border">
            <div className="flex items-center justify-between">
              <div>
                <CardTitle className="flex items-center gap-2">
                  <Code className="h-5 w-5 text-foreground" />
                  출력값 (Optimization으로 전달)
                </CardTitle>
                <p className="text-sm text-muted-foreground mt-2">
                  이 데이터가 Optimization Agent의 입력값이 됩니다 (개발자용)
                </p>
              </div>
              <Button
                variant="outline"
                size="sm"
                onClick={() => setShowOutputData(!showOutputData)}
                className="flex items-center gap-2"
              >
                {showOutputData ? '접기' : '펼치기'}
                <TrendingUp className={`h-4 w-4 transition-transform ${showOutputData ? 'rotate-180' : ''}`} />
              </Button>
            </div>
          </CardHeader>
          {showOutputData && (
          <CardContent>
            <div className="bg-muted p-6 rounded-lg border border-border mb-4">
              <pre className="text-sm text-foreground whitespace-pre-wrap font-mono">
                {JSON.stringify(outputData, null, 2)}
              </pre>
            </div>
            
            {/* 주요 데이터 요약 */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
              <div className="p-4 bg-card rounded-lg border border-border">
                <div className="text-xs text-muted-foreground mb-1">옵션</div>
                <Badge className="bg-primary/10 text-primary border-primary/20">
                  {outputData.option}
                </Badge>
              </div>
              <div className="p-4 bg-card rounded-lg border border-border">
                <div className="text-xs text-muted-foreground mb-1">최대 H₂ 생산량</div>
                <div className="text-xl font-bold text-foreground">
                  {outputData.max_h2_kg} kg
                </div>
                <div className="text-xs text-muted-foreground mt-1">
                  일일 생산량: {outputData.daily_h2_production_kg} kg
                </div>
              </div>
              <div className="p-4 bg-card rounded-lg border border-border">
                <div className="text-xs text-muted-foreground mb-1">경제 가치</div>
                <div className="text-xl font-bold text-primary">
                  {(outputData.economic_value / 1000).toFixed(0)}K 원
                </div>
                <div className="text-xs text-muted-foreground mt-1">
                  수소 단가: {outputData.h2_price.toLocaleString()} 원/kg
                </div>
              </div>
              <div className="p-4 bg-card rounded-lg border border-border">
                <div className="text-xs text-muted-foreground mb-1">우선순위 가중치</div>
                <div className="text-xl font-bold text-orange-600">
                  {outputData.priority_weight}
                </div>
                <div className="text-xs text-muted-foreground mt-1">
                  모드: {outputData.production_mode}
                </div>
              </div>
            </div>
            
            {/* 수전해 시스템 정보 */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
              <div className="p-4 bg-card rounded-lg border border-border">
                <div className="text-xs text-muted-foreground mb-1">수전해 방식</div>
                <div className="text-sm font-semibold text-foreground">
                  {outputData.electrolyzer_name}
                </div>
                <div className="text-xs text-muted-foreground mt-1">
                  효율: {outputData.electrolyzer_efficiency}%
                </div>
              </div>
              <div className="p-4 bg-card rounded-lg border border-border">
                <div className="text-xs text-muted-foreground mb-1">H₂ 변환 효율</div>
                <div className="text-sm font-semibold text-foreground">
                  {outputData.h2_conversion_efficiency.toFixed(4)} kg/kWh
                </div>
                <div className="text-xs text-muted-foreground mt-1">
                  {outputData.h2_yield_kg_per_mwh.toFixed(1)} kg/MWh
                </div>
              </div>
              <div className="p-4 bg-card rounded-lg border border-border">
                <div className="text-xs text-muted-foreground mb-1">사용 가능 전력</div>
                <div className="text-sm font-semibold text-foreground">
                  {outputData.usable_power_mw.toFixed(1)} MW
                </div>
                <div className="text-xs text-muted-foreground mt-1">
                  잉여전력: {outputData.surplus_power_mw.toFixed(1)} MW
                </div>
              </div>
              <div className="p-4 bg-card rounded-lg border border-border">
                <div className="text-xs text-muted-foreground mb-1">저장소 상태</div>
                <div className="text-sm font-semibold text-foreground">
                  {outputData.h2_storage_level.toFixed(1)}% 여유
                </div>
                <Badge className={`mt-1 ${outputData.constraints.storage_limit ? 'bg-destructive/10 text-destructive border-destructive/20' : 'bg-primary/10 text-primary border-primary/20'}`}>
                  {outputData.constraints.storage_limit ? '저장 한계' : '정상'}
                </Badge>
              </div>
            </div>
            
            {/* 제약 조건 및 운영 설정 */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
              <div className="p-4 bg-card rounded-lg border border-border">
                <div className="text-xs text-muted-foreground mb-2">제약 조건</div>
                <div className="space-y-1">
                  <div className="flex items-center justify-between text-xs">
                    <span className="text-muted-foreground">저장 한계:</span>
                    <Badge variant={outputData.constraints.storage_limit ? 'destructive' : 'default'} className="text-xs">
                      {outputData.constraints.storage_limit ? '예' : '아니오'}
                    </Badge>
                  </div>
                  <div className="flex items-center justify-between text-xs">
                    <span className="text-muted-foreground">전력 부족:</span>
                    <Badge variant={outputData.constraints.power_limit ? 'destructive' : 'default'} className="text-xs">
                      {outputData.constraints.power_limit ? '예' : '아니오'}
                    </Badge>
                  </div>
                  <div className="flex items-center justify-between text-xs">
                    <span className="text-muted-foreground">설비 제한:</span>
                    <Badge variant={outputData.constraints.electrolyzer_limit ? 'destructive' : 'default'} className="text-xs">
                      {outputData.constraints.electrolyzer_limit ? '예' : '아니오'}
                    </Badge>
                  </div>
                </div>
              </div>
              <div className="p-4 bg-card rounded-lg border border-border">
                <div className="text-xs text-muted-foreground mb-2">운영 설정</div>
                <div className="space-y-1 text-xs">
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">생산 모드:</span>
                    <span className="font-semibold text-foreground">{outputData.production_mode}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">최대 가동률:</span>
                    <span className="font-semibold text-foreground">{outputData.max_operation_rate}%</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">저장 임계치:</span>
                    <span className="font-semibold text-foreground">{outputData.storage_limit_threshold}%</span>
                  </div>
                </div>
              </div>
              <div className="p-4 bg-card rounded-lg border border-border">
                <div className="text-xs text-muted-foreground mb-2">탄소 감축</div>
                <div className="text-sm font-semibold text-foreground">
                  {outputData.carbon_reduction_kg_co2.toLocaleString()} kg CO₂
                </div>
                <div className="text-xs text-muted-foreground mt-1">
                  회색 수소 대비 감축량
                </div>
              </div>
            </div>
            
            {/* 결과 저장 및 AI 최적화 이동 버튼 */}
            <div className="flex gap-3 pt-4 border-t">
              <Button
                onClick={() => {
                  // energyStore에 저장 후 AI 최적화 탭에 반영
                  syncFromTabs();
                  alert(`결과가 저장되었습니다.\n수소 생산량: ${outputData.max_h2_kg} kg\nAI 최적화 탭에서 확인할 수 있습니다.`);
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
                    
                    console.log('실시간 가격 조회 중...');
                    
                    // 1. 실시간 SMP와 H2 가격 조회
                    const priceResponse = await fetch(`${apiUrl}/api/v1/h2/market/current-prices?region_name=${encodeURIComponent(selectedRegion)}`, {
                      method: 'GET',
                      headers: {
                        'Content-Type': 'application/json',
                      },
                    });
                    
                    if (!priceResponse.ok) {
                      throw new Error(`가격 조회 실패: ${priceResponse.status}`);
                    }
                    
                    const priceData = await priceResponse.json();
                    console.log('실시간 가격 조회 성공:', priceData);
                    
                    // 실제 가격 사용 (조회 실패 시 기본값 사용)
                    const actualSmpPrice = priceData.smp_price || smp;
                    const actualH2Price = priceData.h2_price || h2Price;
                    
                    // 2. 실제 가격으로 저장
                    const requestData = {
                      region_name: selectedRegion,
                      smp_price: actualSmpPrice,
                      h2_price: actualH2Price,
                    };
                    
                    console.log('저장 요청 데이터:', requestData);
                    console.log('API URL:', apiUrl);
                    
                    const response = await fetch(`${apiUrl}/api/v1/h2/market/save`, {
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
                    
                    alert(`데이터가 성공적으로 저장되었습니다!\n지역: ${selectedRegion}\nSMP: ${actualSmpPrice.toFixed(2)}원/kWh (실시간)\n수소 가격: ${actualH2Price.toFixed(0)}원/kg (실시간)`);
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
                className="flex items-center gap-2 bg-primary hover:bg-primary/90 text-white"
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
