'use client';

import { useEffect, useState } from 'react';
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
import { Droplet, Zap, Settings, AlertCircle, FlaskConical, TrendingUp, Brain, ArrowRight, Save, CheckCircle } from 'lucide-react';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, ReferenceArea } from 'recharts';
import { greenh2Api } from '@/lib/api';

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
  const { optimizationInput: energyInput } = useEnergyStore();
  const { syncFromTabs } = useOptimizationStore();

  // 사용자 입력 요소
  const [productionMode, setProductionMode] = useState<'aggressive' | 'balanced' | 'conservative'>('balanced');
  const [maxOperationRate, setMaxOperationRate] = useState(100); // % (수전해 최대 가동률)
  const [storageLimitThreshold, setStorageLimitThreshold] = useState(90); // % (저장 한계 임계치)

  // 수소 생산 모드별 가중치
  const priorityWeight = {
    aggressive: 1.2,
    balanced: 1.0,
    conservative: 0.7,
  };

  useEffect(() => {
    fetchHydrogenData();
  }, [fetchHydrogenData]);

  useEffect(() => {
    generateOptimizationOutput();
  }, [generateOptimizationOutput]);

  // 자동 입력 데이터 (재생에너지 탭에서 받은 값)
  const surplusPowerMW = energyInput?.forecast_excess_power || 90; // MW
  const surplusPowerKWh = surplusPowerMW * 1000; // kWh
  const smp = 80; // 원/kWh (기본값)
  const h2Price = hydrogenPrice || 7000; // 원/kg

  // 1️⃣ 실가동 가능한 수소 생산량 계산
  const electrolyzerMaxMW = electrolyzerStatus.maxPowerInputMW; // MW
  const efficiencyKWhPerKg = electrolyzerStatus.efficiency; // kWh/kg-H₂
  const efficiencyKgPerMWh = 1000 / efficiencyKWhPerKg; // kg/MWh

  // 사용자 제한을 고려한 최대 전력 입력
  const maxPowerWithUserLimit = electrolyzerMaxMW * (maxOperationRate / 100); // MW

  // 잉여전력 대비 실제 사용 가능한 전력
  const usablePowerMW = Math.min(surplusPowerMW, maxPowerWithUserLimit); // MW

  // 저장 한계 체크 (간소화: 저장 한계 임계치 초과 시 사용 불가)
  const storageRemainingPercent = 100 - (storageLimitThreshold); // 남은 저장 용량 %
  const isStorageAvailable = storageRemainingPercent > 10; // 최소 10% 여유 필요

  // 실가동 가능한 수소 생산량 (kg)
  const h2CapacityLimited = isStorageAvailable
    ? (usablePowerMW * 1000 * efficiencyKgPerMWh) / 1000 // MWh → kg 변환
    : 0;

  const maxH2Kg = Math.round(h2CapacityLimited);

  // 2️⃣ 수소 선택 점수 계산 (Optimization용)
  const h2Value = maxH2Kg * h2Price; // 원 (경제 가치)
  const h2Priority = priorityWeight[productionMode];
  const h2Score = h2Value * h2Priority; // 수소 선택 점수

  // 잉여전력 구간 찾기
  const excessPeriods = productionForecast.filter((f) => f.excessPowerMW > 0);

  // 출력값 생성 (Optimization으로 전달)
  const outputData = {
    option: 'hydrogen',
    available: isStorageAvailable && maxH2Kg > 0,
    max_h2_kg: maxH2Kg,
    economic_value: Math.round(h2Value),
    priority_weight: h2Priority,
    constraints: {
      storage_limit: !isStorageAvailable,
    },
  };

  // 백엔드 스케줄러에 데이터 업데이트 (값 변경 시 + 페이지 로드 시)
  useEffect(() => {
    const updateH2BackendScheduler = async () => {
      try {
        await greenh2Api.updateH2MarketData({
          region_name: "서울",  // 기본값 (필요시 사용자 선택 지역으로 변경 가능)
          smp_price: smp,
          h2_price: h2Price,
        });
        console.log('📊 수소 시장 데이터 백엔드 스케줄러 업데이트 완료 (백엔드가 10분마다 자동 저장)', {
          smp: smp,
          h2_price: h2Price,
        });
      } catch (error: any) {
        console.error('수소 시장 데이터 백엔드 스케줄러 업데이트 실패:', error);
      }
    };

    // 페이지 로드 시 즉시 전송 + 데이터가 변경될 때마다 업데이트
    updateH2BackendScheduler();
  }, [smp, h2Price]);

  return (
    <div className="min-h-screen bg-gradient-to-br from-hydrogen-50 via-white to-blue-50">
      <div className="container mx-auto px-4 py-8">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-4xl font-bold text-gray-800 mb-2">그린수소 (Green Hydrogen)</h1>
          <p className="text-gray-600">
            수소 설비 운영자가 오늘 수소를 얼마나, 언제, 어느 정도로 돌릴지를 AI와 함께 결정하는 탭
          </p>
          <p className="text-sm text-gray-500 mt-2">
            📌 운영 제어 + 시뮬레이션 탭 - 결정에 영향을 주는 신호를 만듭니다
          </p>
        </div>

        {/* 운영자 입력 섹션 */}
        <Card className="mb-8 border-2 border-blue-300 bg-white">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Settings className="h-5 w-5 text-blue-600" />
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
                <div className={`p-4 rounded-lg border-2 ${productionMode === 'aggressive' ? 'border-orange-500 bg-orange-50' : 'border-gray-200 bg-gray-50'}`}>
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
                <div className={`p-4 rounded-lg border-2 ${productionMode === 'balanced' ? 'border-blue-500 bg-blue-50' : 'border-gray-200 bg-gray-50'}`}>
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
                <div className={`p-4 rounded-lg border-2 ${productionMode === 'conservative' ? 'border-green-500 bg-green-50' : 'border-gray-200 bg-gray-50'}`}>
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
                  <span className="font-bold text-blue-600">{maxOperationRate}%</span>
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
        <Card className="mb-8 border-2 border-blue-200 bg-white">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Zap className="h-5 w-5 text-blue-600" />
              자동 입력 데이터 (재생에너지 탭에서 받은 값)
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="p-4 bg-blue-50 rounded-lg border border-blue-200">
                <div className="text-sm text-gray-600 mb-2">잉여 전력</div>
                <div className="text-2xl font-bold text-blue-600">
                  {surplusPowerMW.toFixed(1)} MW
                </div>
              </div>
              <div className="p-4 bg-yellow-50 rounded-lg border border-yellow-200">
                <div className="text-sm text-gray-600 mb-2">SMP (전력 판매 가격)</div>
                <div className="text-2xl font-bold text-yellow-600">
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
              <div className="p-4 bg-blue-50 rounded-lg border border-blue-200">
                <div className="flex items-center gap-2 mb-2">
                  <Zap className="h-5 w-5 text-blue-600" />
                  <span className="text-sm text-gray-600">최대 처리 전력</span>
                </div>
                <div className="text-2xl font-bold text-gray-900">
                  {electrolyzerStatus.maxPowerInputMW} <span className="text-base text-gray-600">MW</span>
                </div>
              </div>
              <div className="p-4 bg-yellow-50 rounded-lg border border-yellow-200">
                <div className="flex items-center gap-2 mb-2">
                  <TrendingUp className="h-5 w-5 text-yellow-600" />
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
                  = Min({surplusPowerMW.toFixed(1)} MW, {maxPowerWithUserLimit.toFixed(1)} MW, {isStorageAvailable ? '가용' : '제한'})
                </div>
              </div>
              <div className="p-4 bg-white rounded-lg border-2 border-purple-200">
                <div className="text-sm text-gray-600 mb-2">2️⃣ 수소 선택 점수 (Optimization용)</div>
                <div className="text-2xl font-bold text-purple-600 mb-1">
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
                    <stop offset="5%" stopColor="#0ea5e9" stopOpacity={0.8} />
                    <stop offset="95%" stopColor="#0ea5e9" stopOpacity={0.1} />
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
                <Badge className="bg-blue-100 text-blue-800 border-blue-300">
                  수소
                </Badge>
              </div>
              <div className="p-3 bg-white rounded-lg border">
                <div className="text-xs text-gray-500 mb-1">최대 H₂ 생산량</div>
                <div className="text-xl font-bold text-purple-600">
                  {outputData.max_h2_kg} kg
                </div>
              </div>
              <div className="p-3 bg-white rounded-lg border">
                <div className="text-xs text-gray-500 mb-1">경제 가치</div>
                <div className="text-xl font-bold text-green-600">
                  {(outputData.economic_value / 1000).toFixed(0)}K 원
                </div>
              </div>
              <div className="p-3 bg-white rounded-lg border">
                <div className="text-xs text-gray-500 mb-1">우선순위 가중치</div>
                <div className="text-xl font-bold text-orange-600">
                  {outputData.priority_weight}
                </div>
              </div>
              <div className="p-3 bg-white rounded-lg border">
                <div className="text-xs text-gray-500 mb-1">저장 한계</div>
                <Badge className={outputData.constraints.storage_limit ? 'bg-orange-100 text-orange-800 border-orange-300' : 'bg-green-100 text-green-800 border-green-300'}>
                  {outputData.constraints.storage_limit ? '예' : '아니오'}
                </Badge>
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
