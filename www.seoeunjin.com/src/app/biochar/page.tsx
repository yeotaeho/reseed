'use client';

import { useEffect, useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Label } from '@/components/ui/label';
import { Slider } from '@/components/ui/slider';
import { RadioGroup, RadioGroupItem } from '@/components/ui/radio-group';
import { Checkbox } from '@/components/ui/checkbox';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { useBiocharStore } from '@/store/biocharStore';
import { biocharMaterials } from '@/lib/mockData/biochar';
import { useEnergyStore } from '@/store/energyStore';
import { useOptimizationStore } from '@/store/optimizationStore';
import { useRouter } from 'next/navigation';
import { Leaf, Factory, TrendingUp, Sprout, CheckCircle, AlertTriangle, DollarSign, Shield, Settings, Brain, ArrowRight, Save, Info } from 'lucide-react';
import { Alert, AlertTitle, AlertDescription } from '@/components/ui/alert';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, ReferenceArea } from 'recharts';
import { biocharApi } from '@/lib/api';

export default function BiocharPage() {
  const router = useRouter();
  const {
    systemStatus,
    productionForecast,
    carbonRemovalImpact,
    biocharValue,
    fetchBiocharData,
    generateOptimizationOutput,
  } = useBiocharStore();
  const { optimizationInput: energyInput } = useEnergyStore();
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

  // 바이오차 운영 모드별 탄소 가중치
  const carbonWeight = {
    cdr: 1.3, // 탄소 제거 우선
    mixed: 1.0, // 혼합
    agricultural: 0.6, // 농업 활용 우선
  };

  useEffect(() => {
    fetchBiocharData();
  }, [fetchBiocharData]);

  useEffect(() => {
    generateOptimizationOutput();
  }, [generateOptimizationOutput]);

  // 자동 입력 데이터 (재생에너지 탭에서 받은 값)
  const surplusPowerMW = energyInput?.forecast_excess_power || 90; // MW
  const surplusPowerMWh = surplusPowerMW; // MWh
  const pyrolysisCapacity = systemStatus.biomassInputCapacity; // ton/day (설비 최대 처리량)
  const powerAssistRequired = systemStatus.powerAssistRequired; // kWh/ton

  // 잉여전력으로 처리 가능한 바이오매스량 계산
  const availablePowerKWh = surplusPowerMW * 1000; // kWh
  const biomassProcessableByPower = availablePowerKWh / powerAssistRequired; // ton (전력 기준 처리 가능량)

  // 1️⃣ 실제 생산 가능량 계산
  const biomassAvailable = systemStatus.biomassAvailable;
  const userBiomassInput = biomassInput; // 사용자 설정 바이오매스 투입량 (ton/day)

  // 최소값 계산: 바이오매스 투입량, 설비 최대 처리량, 전력 기반 처리 가능량
  const biocharActual = biomassAvailable
    ? Math.min(
      userBiomassInput,
      pyrolysisCapacity,
      biomassProcessableByPower
    )
    : 0;

  // 공정 모델 기반 계산 (논문·실증 기반)
  const selectedMaterial = biocharMaterials.find(m => m.id === biomassType) || biocharMaterials[3]; // 기본값: agricultural
  const baseYield = selectedMaterial.yield; // 기본 수율 (%)

  // 온도 보정: 500-700°C에서 최적 (높을수록 수율 감소하지만 고정탄소 증가)
  const temperatureFactor = Math.max(0.8, 1 - (pyrolysisTemperature - 500) / 1000); // 500°C 기준
  const residenceTimeFactor = Math.min(1.1, 1 + (residenceTime - 30) / 200); // 30min 기준
  const heatingRateFactor = Math.max(0.9, 1 - Math.abs(heatingRate - 10) / 50); // 10°C/min 기준
  const moistureCorrection = 1 - (moistureContent / 100) * 0.3; // 수분함량이 높을수록 수율 감소

  // 바이오차 수율 계산 (%)
  const biocharYield = baseYield * temperatureFactor * residenceTimeFactor * heatingRateFactor * moistureCorrection;

  // 바이오차 생산량 = 바이오매스 × 수율
  const biocharOutput = biocharActual * (biocharYield / 100); // ton/day

  // 고정탄소 비율: 온도에 따라 증가 (500°C: 60%, 700°C: 85%)
  const fixedCarbonRatio = Math.min(0.85, 0.60 + (pyrolysisTemperature - 500) / 1000 * 0.25);

  // 안정성 (H/C, O/C ratio): 온도가 높을수록 낮아짐 (더 안정적)
  // H/C ratio: 0.5-1.5 (낮을수록 안정적), O/C ratio: 0.1-0.5 (낮을수록 안정적)
  const hcRatio = Math.max(0.5, 1.5 - (pyrolysisTemperature - 500) / 500); // H/C ratio
  const ocRatio = Math.max(0.1, 0.5 - (pyrolysisTemperature - 500) / 1000); // O/C ratio

  // 에너지 소비량 계산 (kWh/ton): 온도, 투입량, 수분함량에 따라
  const baseEnergyConsumption = 50; // kWh/ton (기본값)
  const temperatureEnergy = (pyrolysisTemperature - 500) / 100 * 0.5; // 온도 증가당 에너지
  const moistureEnergy = (moistureContent / 100) * 30; // 수분 건조 에너지
  const energyConsumptionPerTon = baseEnergyConsumption + temperatureEnergy + moistureEnergy; // kWh/ton
  const totalEnergyConsumption = biocharActual * energyConsumptionPerTon; // kWh/day

  // 2️⃣ 탄소 제거 점수 계산
  // CO₂ 제거량 계산 (간소화: 바이오차 생산량 × 탄소 제거 계수)
  const carbonRemovalFactor = 2.18; // tCO₂/ton (바이오차 1톤당 CO₂ 제거량)
  const co2Removed = biocharOutput * carbonRemovalFactor; // tCO₂/day

  // 탄소 크레딧 가격
  const carbonCreditPrice = 150000; // 원/tCO₂
  const co2RemovedValue = co2Removed * carbonCreditPrice; // 원 (탄소 크레딧 가치)

  // 백엔드 스케줄러에 데이터 업데이트 (값 변경 시 + 페이지 로드 시)
  useEffect(() => {
    const updateCarbonBackendScheduler = async () => {
      try {
        await biocharApi.updateCarbonMarketData({
          region_name: "서울",  // 기본값
          carbon_credit_price: carbonCreditPrice,
        });
        console.log('📊 탄소 시장 데이터 백엔드 스케줄러 업데이트 완료 (백엔드가 10분마다 자동 저장)', {
          carbon_credit_price: carbonCreditPrice,
        });
      } catch (error: any) {
        console.error('탄소 시장 데이터 백엔드 스케줄러 업데이트 실패:', error);
      }
    };

    // 페이지 로드 시 즉시 전송 + 데이터가 변경될 때마다 업데이트
    updateCarbonBackendScheduler();
  }, [carbonCreditPrice]);

  // 바이오차 판매 가치 (토양 환원 시)
  const biocharPricePerTon = 200000; // 원/ton
  const biocharSaleValue = soilAmendmentEnabled ? biocharOutput * biocharPricePerTon : 0; // 원

  // 운영 비용
  const operatingCostPerTon = 200000; // 원/ton
  const operatingCost = biocharOutput * operatingCostPerTon; // 원

  // 경제 가치 (탄소 크레딧 + 바이오차 판매 - 운영 비용)
  const economicValue = carbonCreditEnabled
    ? (co2RemovedValue + biocharSaleValue - operatingCost)
    : (biocharSaleValue - operatingCost);

  // 탄소 가중치 적용
  const currentCarbonWeight = carbonWeight[operationMode];
  const biocharScore = economicValue * currentCarbonWeight; // 탄소 제거 점수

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
  };

  // 잉여전력 구간 찾기
  const excessPeriods = productionForecast.filter((f) => f.excessPowerMW > 0);
  const totalDailyBiochar = productionForecast.reduce((sum, f) => sum + f.biocharProduced, 0);

  // 출력값 생성 (Optimization으로 전달)
  const outputData = {
    option: 'biochar',
    available: biomassAvailable && biocharOutput > 0,
    biochar_ton: Math.round(biocharOutput * 10) / 10, // 소수점 1자리
    co2_removed: Math.round(co2Removed * 10) / 10, // 소수점 1자리
    economic_value: Math.round(economicValue),
    carbon_weight: currentCarbonWeight,
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-seed-50 via-white to-green-50">
      <div className="container mx-auto px-4 py-8">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-4xl font-bold text-gray-800 mb-2">바이오차 (Biochar)</h1>
          <p className="text-gray-600">
            탄소 제거 사업 운영자가 오늘 바이오차를 돌릴지 말지, 얼마나 돌릴지를 정하는 탭
          </p>
          <p className="text-sm text-gray-500 mt-2">
            📌 CDR 운영 컨트롤 탭 - 탄소 제거를 얼마나 중요하게 볼지 정하는 신호를 만듭니다
          </p>
        </div>

        {/* 바이오차 생산량 계산기 (간단 버전) */}
        <Card className="mb-8 border-2 border-green-400 shadow-lg bg-gradient-to-br from-green-50 to-white">
          <CardHeader className="pb-4">
            <CardTitle className="text-2xl text-green-700 flex items-center gap-2">
              <Leaf className="h-6 w-6" />
              바이오차 생산량 계산기
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              {/* 왼쪽 패널: 입력 필드 */}
              <div className="bg-green-50 rounded-xl p-6 border-2 border-green-200">
                <div className="space-y-5">
                  <div>
                    <Label className="text-sm font-semibold text-gray-700 mb-2 block">원료 종류</Label>
                    <Select value={simpleRawMaterial} onValueChange={setSimpleRawMaterial}>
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
                  </div>

                  <div>
                    <Label className="text-sm font-semibold text-gray-700 mb-2 block">투입량 (톤)</Label>
                    <input
                      type="number"
                      value={simpleInputAmount}
                      onChange={(e) => setSimpleInputAmount(Number(e.target.value))}
                      className="w-full px-4 py-2 border-2 border-green-200 rounded-lg focus:border-green-400 focus:outline-none bg-white"
                      min="0"
                      max="1000"
                    />
                  </div>

                  <div>
                    <Label className="text-sm font-semibold text-gray-700 mb-3 block">
                      열분해 온도: {simpleTemperature}°C
                    </Label>
                    <Slider
                      value={[simpleTemperature]}
                      onValueChange={(value) => setSimpleTemperature(value[0])}
                      min={350}
                      max={700}
                      step={10}
                      className="w-full"
                    />
                    <div className="flex justify-between text-xs text-gray-600 mt-2">
                      <span>350°C</span>
                      <span className="text-green-600 font-semibold">최적: 400-600°C</span>
                      <span>700°C</span>
                    </div>
                  </div>

                  <Button
                    onClick={calculateSimpleProduction}
                    className="w-full bg-green-600 hover:bg-green-700 text-white py-6 text-lg font-semibold rounded-xl shadow-md flex items-center justify-center gap-2"
                  >
                    <Leaf className="h-5 w-5" />
                    생산량 계산
                  </Button>
                </div>
              </div>

              {/* 중앙 패널: 원료 특성 */}
              <div className="bg-green-50 rounded-xl p-6 border-2 border-green-200">
                <h3 className="text-lg font-bold text-green-700 mb-4">원료 특성</h3>
                <div className="space-y-4">
                  {(() => {
                    const material = biocharMaterials.find(m => m.id === simpleRawMaterial) || biocharMaterials[0];
                    return (
                      <>
                        <div className="bg-white rounded-lg p-4 border border-green-200">
                          <div className="text-sm text-gray-600 mb-1">탄소 함량</div>
                          <div className="text-3xl font-bold text-green-600">
                            {material.carbonContent}%
                          </div>
                        </div>
                        <div className="bg-white rounded-lg p-4 border border-green-200">
                          <div className="text-sm text-gray-600 mb-1">수율</div>
                          <div className="text-3xl font-bold text-green-600">
                            {material.yield}%
                          </div>
                        </div>
                        <div className="bg-white rounded-lg p-4 border border-green-200">
                          <div className="text-sm text-gray-600 mb-1">단가</div>
                          <div className="text-3xl font-bold text-green-600">
                            {material.costPerTon.toLocaleString()}
                            <span className="text-base text-gray-600 ml-1">원/톤</span>
                          </div>
                        </div>
                      </>
                    );
                  })()}
                </div>
              </div>

              {/* 오른쪽 패널: 생산 결과 */}
              <div className="bg-green-50 rounded-xl p-6 border-2 border-green-200">
                <h3 className="text-lg font-bold text-green-700 mb-4">생산 결과</h3>
                {calculationResult ? (
                  <div className="space-y-4">
                    <div className="bg-white rounded-lg p-4 border border-green-200">
                      <div className="text-sm text-gray-600 mb-1">바이오차 생산량</div>
                      <div className="text-3xl font-bold text-green-600">
                        {calculationResult.biocharProduced.toFixed(2)}
                        <span className="text-base text-gray-600 ml-1">톤</span>
                      </div>
                    </div>
                    <div className="bg-white rounded-lg p-4 border border-green-200">
                      <div className="text-sm text-gray-600 mb-1">탄소 저장량</div>
                      <div className="text-3xl font-bold text-green-600">
                        {calculationResult.carbonStorage.toFixed(2)}
                        <span className="text-base text-gray-600 ml-1">톤 CO₂eq</span>
                      </div>
                    </div>
                    <div className="bg-white rounded-lg p-4 border border-green-200">
                      <div className="text-sm text-gray-600 mb-1">예상 소요 시간</div>
                      <div className="text-3xl font-bold text-green-600">
                        {calculationResult.estimatedTime.toFixed(1)}
                        <span className="text-base text-gray-600 ml-1">시간</span>
                      </div>
                    </div>
                  </div>
                ) : (
                  <div className="flex items-center justify-center h-full">
                    <div className="text-center text-gray-400">
                      <Factory className="h-12 w-12 mx-auto mb-3 opacity-50" />
                      <p className="text-sm">생산량 계산 버튼을<br />눌러주세요</p>
                    </div>
                  </div>
                )}
              </div>
            </div>
          </CardContent>
        </Card>

        {/* 운영자 입력 섹션 */}
        <Card className="mb-8 border-2 border-green-300 bg-white">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Settings className="h-5 w-5 text-green-600" />
              운영자 입력 설정
            </CardTitle>
            <p className="text-sm text-gray-600 mt-2">
              바이오차 운영 방식을 설정하고 AI에 신호를 전달합니다
            </p>
          </CardHeader>
          <CardContent>
            {/* 1️⃣ 바이오차 운영 모드 선택 */}
            <div className="space-y-4 mb-6">
              <Label className="text-base font-semibold">1️⃣ 바이오차 운영 모드</Label>
              <RadioGroup
                value={operationMode}
                onValueChange={(value: 'cdr' | 'agricultural' | 'mixed') => setOperationMode(value)}
                className="grid grid-cols-3 gap-4"
              >
                <div className={`p-4 rounded-lg border-2 ${operationMode === 'cdr' ? 'border-green-500 bg-green-50' : 'border-gray-200 bg-gray-50'}`}>
                  <div className="flex items-center space-x-2 mb-2">
                    <RadioGroupItem value="cdr" id="cdr" />
                    <Label htmlFor="cdr" className="font-semibold cursor-pointer">
                      탄소 제거 우선 (CDR Mode)
                    </Label>
                  </div>
                  <p className="text-xs text-gray-600 ml-6">
                    CarbonWeight = 1.3 (탄소 제거 중시)
                  </p>
                </div>
                <div className={`p-4 rounded-lg border-2 ${operationMode === 'mixed' ? 'border-blue-500 bg-blue-50' : 'border-gray-200 bg-gray-50'}`}>
                  <div className="flex items-center space-x-2 mb-2">
                    <RadioGroupItem value="mixed" id="mixed" />
                    <Label htmlFor="mixed" className="font-semibold cursor-pointer">
                      혼합 (Mixed)
                    </Label>
                  </div>
                  <p className="text-xs text-gray-600 ml-6">
                    CarbonWeight = 1.0 (균형)
                  </p>
                </div>
                <div className={`p-4 rounded-lg border-2 ${operationMode === 'agricultural' ? 'border-yellow-500 bg-yellow-50' : 'border-gray-200 bg-gray-50'}`}>
                  <div className="flex items-center space-x-2 mb-2">
                    <RadioGroupItem value="agricultural" id="agricultural" />
                    <Label htmlFor="agricultural" className="font-semibold cursor-pointer">
                      농업 활용 우선
                    </Label>
                  </div>
                  <p className="text-xs text-gray-600 ml-6">
                    CarbonWeight = 0.6 (농업 활용 중시)
                  </p>
                </div>
              </RadioGroup>
            </div>

            {/* 2️⃣ 바이오매스 투입량 */}
            <div className="space-y-3 mb-6 pt-6 border-t">
              <Label className="text-base font-semibold">2️⃣ 바이오매스 투입량</Label>
              <div className="space-y-2">
                <Slider
                  value={[biomassInput]}
                  onValueChange={(value) => setBiomassInput(value[0])}
                  min={0}
                  max={20}
                  step={0.5}
                  className="w-full"
                />
                <div className="flex justify-between text-sm text-gray-600">
                  <span>0 ton/day</span>
                  <span className="font-bold text-green-600">{biomassInput} ton/day</span>
                  <span>20 ton/day</span>
                </div>
              </div>
            </div>

            {/* 3️⃣ 바이오차 사용 목적 */}
            <div className="space-y-3 pt-6 border-t">
              <Label className="text-base font-semibold">3️⃣ 바이오차 사용 목적</Label>
              <div className="space-y-4">
                <div className="flex items-center space-x-2 p-3 rounded-lg border border-gray-200 bg-gray-50">
                  <Checkbox
                    id="carbon-credit"
                    checked={carbonCreditEnabled}
                    onCheckedChange={(checked) => setCarbonCreditEnabled(checked === true)}
                  />
                  <Label htmlFor="carbon-credit" className="font-medium cursor-pointer">
                    탄소 크레딧 발급
                  </Label>
                </div>
                <div className="flex items-center space-x-2 p-3 rounded-lg border border-gray-200 bg-gray-50">
                  <Checkbox
                    id="soil-amendment"
                    checked={soilAmendmentEnabled}
                    onCheckedChange={(checked) => setSoilAmendmentEnabled(checked === true)}
                  />
                  <Label htmlFor="soil-amendment" className="font-medium cursor-pointer">
                    토양 환원
                  </Label>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* 자동 입력 데이터 */}
        <Card className="mb-8 border-2 border-green-200 bg-white">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Leaf className="h-5 w-5 text-green-600" />
              자동 입력 데이터 (재생에너지 탭에서 받은 값)
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="p-4 bg-green-50 rounded-lg border border-green-200">
                <div className="text-sm text-gray-600 mb-2">잉여 전력</div>
                <div className="text-2xl font-bold text-green-600">
                  {surplusPowerMW.toFixed(1)} MW
                </div>
              </div>
              <div className="p-4 bg-blue-50 rounded-lg border border-blue-200">
                <div className="text-sm text-gray-600 mb-2">설비 최대 처리량</div>
                <div className="text-2xl font-bold text-blue-600">
                  {pyrolysisCapacity} ton/day
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* 공정 모델 입력값 (필수 입력값 - 고정/환경) */}
        <Card className="mb-8 border-2 border-blue-300 bg-white">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Factory className="h-5 w-5 text-blue-600" />
              공정 모델 입력값 (필수 입력값 - 고정/환경)
            </CardTitle>
            <p className="text-sm text-gray-600 mt-2">
              논문·실증에서 거의 공통으로 나오는 변수들
            </p>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
              <div className="space-y-2">
                <Label className="text-sm font-semibold">바이오매스 종류</Label>
                <Select value={biomassType} onValueChange={setBiomassType}>
                  <SelectTrigger>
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
              <div className="space-y-2">
                <Label className="text-sm font-semibold">수분함량</Label>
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
                  <span className="font-bold text-blue-600">{moistureContent}%</span>
                  <span>50%</span>
                </div>
              </div>
              <div className="space-y-2">
                <Label className="text-sm font-semibold">투입량</Label>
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
                  <span className="font-bold text-blue-600">{inputRate} kg/h</span>
                  <span>1000 kg/h</span>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* 공정 모델 입력값 (제어 가능한 입력값 - 최적화 대상) */}
        <Card className="mb-8 border-2 border-purple-300 bg-white">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Settings className="h-5 w-5 text-purple-600" />
              공정 모델 입력값 (제어 가능한 입력값 - 최적화 대상)
            </CardTitle>
            <p className="text-sm text-gray-600 mt-2">
              이게 최적화 대상 변수지, LLM이 창작할 대상 ❌
            </p>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              <div className="space-y-2">
                <Label className="text-sm font-semibold">열분해 온도</Label>
                <Slider
                  value={[pyrolysisTemperature]}
                  onValueChange={(value) => setPyrolysisTemperature(value[0])}
                  min={400}
                  max={800}
                  step={10}
                  className="w-full"
                />
                <div className="flex justify-between text-xs text-gray-600">
                  <span>400°C</span>
                  <span className="font-bold text-purple-600">{pyrolysisTemperature}°C</span>
                  <span>800°C</span>
                </div>
              </div>
              <div className="space-y-2">
                <Label className="text-sm font-semibold">체류 시간</Label>
                <Slider
                  value={[residenceTime]}
                  onValueChange={(value) => setResidenceTime(value[0])}
                  min={10}
                  max={120}
                  step={5}
                  className="w-full"
                />
                <div className="flex justify-between text-xs text-gray-600">
                  <span>10 min</span>
                  <span className="font-bold text-purple-600">{residenceTime} min</span>
                  <span>120 min</span>
                </div>
              </div>
              <div className="space-y-2">
                <Label className="text-sm font-semibold">가열 속도</Label>
                <Slider
                  value={[heatingRate]}
                  onValueChange={(value) => setHeatingRate(value[0])}
                  min={5}
                  max={50}
                  step={1}
                  className="w-full"
                />
                <div className="flex justify-between text-xs text-gray-600">
                  <span>5°C/min</span>
                  <span className="font-bold text-purple-600">{heatingRate}°C/min</span>
                  <span>50°C/min</span>
                </div>
              </div>
              <div className="space-y-2">
                <Label className="text-sm font-semibold">산소 유입 여부</Label>
                <RadioGroup value={oxygenSupply} onValueChange={(value: 'anaerobic' | 'low-oxygen') => setOxygenSupply(value)}>
                  <div className="space-y-2">
                    <div className="flex items-center space-x-2 p-2 rounded border border-gray-200">
                      <RadioGroupItem value="anaerobic" id="anaerobic" />
                      <Label htmlFor="anaerobic" className="text-sm cursor-pointer">무산소</Label>
                    </div>
                    <div className="flex items-center space-x-2 p-2 rounded border border-gray-200">
                      <RadioGroupItem value="low-oxygen" id="low-oxygen" />
                      <Label htmlFor="low-oxygen" className="text-sm cursor-pointer">저산소</Label>
                    </div>
                  </div>
                </RadioGroup>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* 바이오차 시스템 상태 */}
        <Card className="mb-8 border-2 border-seed-300 bg-white">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Sprout className="h-5 w-5 text-seed-600" />
              바이오차 시스템 상태
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
              <div className="p-4 bg-green-50 rounded-lg border border-green-200">
                <div className="flex items-center gap-2 mb-2">
                  <CheckCircle className={`h-5 w-5 ${systemStatus.biomassAvailable ? 'text-green-600' : 'text-gray-400'}`} />
                  <span className="text-sm text-gray-600">바이오매스 가용</span>
                </div>
                <div className="text-2xl font-bold text-gray-900">
                  {systemStatus.biomassAvailable ? '가용' : '불가용'}
                </div>
              </div>
              <div className="p-4 bg-blue-50 rounded-lg border border-blue-200">
                <div className="flex items-center gap-2 mb-2">
                  <Factory className="h-5 w-5 text-blue-600" />
                  <span className="text-sm text-gray-600">투입 용량</span>
                </div>
                <div className="text-2xl font-bold text-gray-900">
                  {systemStatus.biomassInputCapacity} <span className="text-base text-gray-600">ton/day</span>
                </div>
              </div>
              <div className="p-4 bg-yellow-50 rounded-lg border border-yellow-200">
                <div className="flex items-center gap-2 mb-2">
                  <TrendingUp className="h-5 w-5 text-yellow-600" />
                  <span className="text-sm text-gray-600">전환율</span>
                </div>
                <div className="text-2xl font-bold text-gray-900">
                  {systemStatus.conversionRate} <span className="text-base text-gray-600">%</span>
                </div>
              </div>
              <div className="p-4 bg-seed-50 rounded-lg border border-seed-200">
                <div className="flex items-center gap-2 mb-2">
                  <Leaf className="h-5 w-5 text-seed-600" />
                  <span className="text-sm text-gray-600">바이오차 출력</span>
                </div>
                <div className="text-2xl font-bold text-gray-900">
                  {systemStatus.biocharOutput} <span className="text-base text-gray-600">ton/day</span>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* 계산 결과 */}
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
                    <strong>1️⃣ 실제 생산 가능량:</strong> 바이오매스 투입량, 설비 최대 처리량, 전력 기반 처리 가능량 중 최소값을 선택합니다.
                    <br />
                    <span className="text-xs text-blue-700">계산식: Biochar_Actual = Min(바이오매스 투입량, 설비 최대 처리량, 전력 기반 처리 가능량)</span>
                    <br />
                    <span className="text-xs text-blue-700">바이오차 생산량 = Biochar_Actual × 바이오차 수율(공정 모델 기반)</span>
                  </div>
                  <div>
                    <strong>2️⃣ 바이오차 수율 (공정 모델):</strong> 바이오매스 종류의 기본 수율에 온도, 체류 시간, 가열 속도, 수분함량 보정을 적용합니다.
                    <br />
                    <span className="text-xs text-blue-700">계산식: 수율 = 기본수율 × 온도보정 × 체류시간보정 × 가열속도보정 × 수분보정</span>
                    <br />
                    <span className="text-xs text-blue-700">온도보정: 500°C 기준으로 높을수록 수율 감소하지만 고정탄소 증가</span>
                  </div>
                  <div>
                    <strong>3️⃣ 고정탄소 비율:</strong> 열분해 온도에 따라 증가합니다 (500°C: 60%, 700°C: 85%).
                    <br />
                    <span className="text-xs text-blue-700">계산식: 고정탄소 비율 = 0.60 + (온도 - 500) / 1000 × 0.25</span>
                  </div>
                  <div>
                    <strong>4️⃣ 안정성 (H/C, O/C ratio):</strong> 온도가 높을수록 낮아져 더 안정적입니다.
                    <br />
                    <span className="text-xs text-blue-700">H/C ratio: 0.5-1.5 (낮을수록 안정적), O/C ratio: 0.1-0.5 (낮을수록 안정적)</span>
                  </div>
                  <div>
                    <strong>5️⃣ 탄소 제거 점수:</strong> CO₂ 제거량 × 탄소 크레딧 가격 × 탄소 가중치(CarbonWeight)를 곱합니다.
                    <br />
                    <span className="text-xs text-blue-700">계산식: Biochar_Score = (CO₂ 제거량 × 크레딧 가격) × CarbonWeight</span>
                    <br />
                    <span className="text-xs text-blue-700">CarbonWeight는 운영 모드에 따라 다름 (CDR Mode: 1.3, Mixed: 1.0, Agricultural: 0.6)</span>
                  </div>
                  <div>
                    <strong>6️⃣ 에너지 소비량:</strong> 기본 에너지 소비량에 온도 증가분과 수분 건조 에너지를 더합니다.
                    <br />
                    <span className="text-xs text-blue-700">계산식: 에너지 소비량 = 기본값(50 kWh/ton) + 온도 증가분 + 수분 건조 에너지</span>
                  </div>
                </AlertDescription>
              </Alert>
            )}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
              <div className="p-4 bg-white rounded-lg border-2 border-green-200">
                <div className="text-sm text-gray-600 mb-2">1️⃣ 실제 생산 가능량</div>
                <div className="text-2xl font-bold text-green-600 mb-1">
                  Biochar_Actual = {biocharOutput.toFixed(1)} ton/day
                </div>
                <div className="text-xs text-gray-500 mt-2">
                  Min(바이오매스 투입량 ({userBiomassInput} ton), 설비 최대 처리량 ({pyrolysisCapacity} ton), 전력 기반 처리 가능량 ({biomassProcessableByPower.toFixed(1)} ton))
                  <br />
                  = {biocharActual.toFixed(1)} ton
                  <br />
                  바이오차 생산량 = {biocharActual.toFixed(1)} × {biocharYield.toFixed(1)}% (공정 모델) = {biocharOutput.toFixed(1)} ton
                </div>
              </div>
              <div className="p-4 bg-white rounded-lg border-2 border-purple-200">
                <div className="text-sm text-gray-600 mb-2">2️⃣ 탄소 제거 점수 (Optimization용)</div>
                <div className="text-2xl font-bold text-purple-600 mb-1">
                  Biochar_Score = {(biocharScore / 1000000).toFixed(1)}M 원
                </div>
                <div className="text-xs text-gray-500 mt-2">
                  (CO₂ 제거량 ({co2Removed.toFixed(1)} tCO₂) × 크레딧 가격 ({carbonCreditPrice.toLocaleString()} 원)) × CarbonWeight ({currentCarbonWeight})
                  <br />
                  = ({co2RemovedValue.toLocaleString()} 원) × {currentCarbonWeight} = {biocharScore.toLocaleString()} 원
                  <br />
                  탄소 제거를 얼마나 중요하게 볼지가 반영됨
                </div>
              </div>
            </div>

            {/* 공정 모델 출력값 (목표) */}
            <div className="pt-6 border-t border-green-300">
              <Label className="text-base font-semibold mb-4 block">공정 모델 출력값 (목표)</Label>
              <div className="grid grid-cols-1 md:grid-cols-5 gap-4 mb-6">
                <div className="p-3 bg-white rounded-lg border border-green-200">
                  <div className="text-xs text-gray-600 mb-1">바이오차 수율</div>
                  <div className="text-xl font-bold text-green-600">
                    {biocharYield.toFixed(1)}%
                  </div>
                  <div className="text-xs text-gray-500 mt-1">
                    온도: {pyrolysisTemperature}°C, 체류: {residenceTime}분
                  </div>
                </div>
                <div className="p-3 bg-white rounded-lg border border-blue-200">
                  <div className="text-xs text-gray-600 mb-1">고정탄소 비율</div>
                  <div className="text-xl font-bold text-blue-600">
                    {(fixedCarbonRatio * 100).toFixed(1)}%
                  </div>
                  <div className="text-xs text-gray-500 mt-1">
                    온도에 따라 증가
                  </div>
                </div>
                <div className="p-3 bg-white rounded-lg border border-purple-200">
                  <div className="text-xs text-gray-600 mb-1">안정성 (H/C)</div>
                  <div className="text-xl font-bold text-purple-600">
                    {hcRatio.toFixed(2)}
                  </div>
                  <div className="text-xs text-gray-500 mt-1">
                    낮을수록 안정적
                  </div>
                </div>
                <div className="p-3 bg-white rounded-lg border border-orange-200">
                  <div className="text-xs text-gray-600 mb-1">안정성 (O/C)</div>
                  <div className="text-xl font-bold text-orange-600">
                    {ocRatio.toFixed(2)}
                  </div>
                  <div className="text-xs text-gray-500 mt-1">
                    낮을수록 안정적
                  </div>
                </div>
                <div className="p-3 bg-white rounded-lg border border-yellow-200">
                  <div className="text-xs text-gray-600 mb-1">에너지 소비량</div>
                  <div className="text-xl font-bold text-yellow-600">
                    {totalEnergyConsumption.toFixed(0)} kWh/일
                  </div>
                  <div className="text-xs text-gray-500 mt-1">
                    {energyConsumptionPerTon.toFixed(1)} kWh/톤
                  </div>
                </div>
              </div>

              {/* 결과 저장 버튼 */}
              <div className="flex gap-3 pt-4 border-t">
                <Button
                  onClick={() => {
                    // 1. localStorage에 히스토리 저장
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

                    // 2. AI 최적화 탭에 즉시 반영
                    syncFromTabs();

                    alert(`결과가 저장되었습니다.\n바이오차 생산량: ${outputData.biochar_ton} 톤\nCO₂ 제거량: ${outputData.co2_removed} tCO₂\nAI 최적화 탭에서 확인할 수 있습니다.`);
                  }}
                  className="flex items-center gap-2 bg-green-500 hover:bg-green-600 text-white"
                >
                  <Save className="h-4 w-4" />
                  결과 저장 (AI 최적화에 반영)
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* 바이오차 생산 예측 그래프 */}
        <Card className="mb-8">
          <CardHeader>
            <CardTitle>📊 바이오차 생산 예측</CardTitle>
            <p className="text-sm text-gray-600 mt-2">
              사용자 설정에 따른 실제 생산 가능량 시뮬레이션
            </p>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={400}>
              <AreaChart data={productionForecast}>
                <defs>
                  <linearGradient id="colorBiochar" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#22c55e" stopOpacity={0.8} />
                    <stop offset="95%" stopColor="#22c55e" stopOpacity={0.1} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis
                  dataKey="hour"
                  label={{ value: '시간 (Hour)', position: 'insideBottom', offset: -5 }}
                />
                <YAxis
                  label={{ value: '바이오차 생산량 (ton)', angle: -90, position: 'insideLeft' }}
                  domain={[0, 'auto']}
                />
                <Tooltip
                  formatter={(value: number) => [`${value.toFixed(2)} ton`, '바이오차 생산량']}
                  labelFormatter={(label) => `${label}시`}
                />
                <Legend />
                <Area
                  type="monotone"
                  dataKey="biocharProduced"
                  stroke="#22c55e"
                  fill="url(#colorBiochar)"
                  name="바이오차 생산량"
                />
              </AreaChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        {/* 출력값 (Optimization으로 전달) */}
        <Card className="mb-8 border-2 border-purple-300 bg-purple-50/30">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <TrendingUp className="h-5 w-5 text-purple-600" />
              출력값 (Optimization으로 전달)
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
            <div className="grid grid-cols-1 md:grid-cols-5 gap-4 mb-6">
              <div className="p-3 bg-white rounded-lg border">
                <div className="text-xs text-gray-500 mb-1">옵션</div>
                <Badge className="bg-green-100 text-green-800 border-green-300">
                  {outputData.option}
                </Badge>
              </div>
              <div className="p-3 bg-white rounded-lg border">
                <div className="text-xs text-gray-500 mb-1">바이오차 생산량</div>
                <div className="text-xl font-bold text-purple-600">
                  {outputData.biochar_ton} 톤
                </div>
              </div>
              <div className="p-3 bg-white rounded-lg border">
                <div className="text-xs text-gray-500 mb-1">CO₂ 제거량</div>
                <div className="text-xl font-bold text-green-600">
                  {outputData.co2_removed} tCO₂
                </div>
              </div>
              <div className="p-3 bg-white rounded-lg border">
                <div className="text-xs text-gray-500 mb-1">경제 가치</div>
                <div className="text-xl font-bold text-blue-600">
                  {(outputData.economic_value / 1000).toFixed(0)}K 원
                </div>
              </div>
              <div className="p-3 bg-white rounded-lg border">
                <div className="text-xs text-gray-500 mb-1">탄소 가중치</div>
                <div className="text-xl font-bold text-orange-600">
                  {outputData.carbon_weight}
                </div>
              </div>
            </div>

            {/* 결과 저장 및 AI 최적화 이동 버튼 */}
            <div className="flex gap-3 pt-4 border-t">
              <Button
                onClick={() => {
                  // 1. localStorage에 히스토리 저장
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

                  // 2. AI 최적화 탭에 즉시 반영
                  syncFromTabs();

                  alert(`결과가 저장되었습니다.\n바이오차 생산량: ${outputData.biochar_ton} ton\nCO₂ 제거량: ${outputData.co2_removed} tCO₂\nAI 최적화 탭에서 확인할 수 있습니다.`);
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
                className="flex items-center gap-2 bg-purple-500 hover:bg-purple-600 text-white"
              >
                <Brain className="h-4 w-4" />
                AI 최적화 탭으로 이동
                <ArrowRight className="h-4 w-4" />
              </Button>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
