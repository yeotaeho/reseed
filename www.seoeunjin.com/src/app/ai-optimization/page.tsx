'use client';

import { useEffect, useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { useOptimizationStore } from '@/store/optimizationStore';
import { useHydrogenStore } from '@/store/hydrogenStore';
import { useBiocharStore } from '@/store/biocharStore';
import { useEnergyStore } from '@/store/energyStore';
import { TrendingUp, Target, AlertCircle, CheckCircle, Zap, Droplet, Leaf, Battery, Database, Download, FileJson, FileSpreadsheet, Code, ChevronDown, ChevronUp, Info, Save } from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, Cell, PieChart, Pie, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar } from 'recharts';

export default function AIOptimizationPage() {
  const { decision, input, fetchOptimizationData, syncFromTabs } = useOptimizationStore();
  const { electrolyzerStatus, hydrogenPrice, optimizationInput: hydrogenOptimizationInput } = useHydrogenStore();
  const { systemStatus, carbonRemovalImpact, biocharValue, optimizationInput: biocharOptimizationInput } = useBiocharStore();
  const { optimizationInput: energyOptimizationInput, selectedRegion } = useEnergyStore();

  // localStorage에서 읽어온 데이터를 state로 관리 (hydration 오류 방지)
  const [hydrogenHistory, setHydrogenHistory] = useState<any>(null);
  const [biocharHistory, setBiocharHistory] = useState<any>(null);
  const [energyHistory, setEnergyHistory] = useState<any>(null);
  const [isClient, setIsClient] = useState(false);

  // 학습 데이터 생성 관련 state
  const [showTrainingData, setShowTrainingData] = useState<boolean>(false);
  const [showInputData, setShowInputData] = useState<boolean>(false);
  const [showOutputData, setShowOutputData] = useState<boolean>(false);

  useEffect(() => {
    fetchOptimizationData();
    setIsClient(true);

    // 클라이언트에서만 localStorage 읽기
    try {
      const h2History = JSON.parse(localStorage.getItem('hydrogen_history') || '[]');
      const biocharHist = JSON.parse(localStorage.getItem('biochar_history') || '[]');
      const energyHist = JSON.parse(localStorage.getItem('renewable_energy_history') || '[]');
      setHydrogenHistory(h2History[0] || null);
      setBiocharHistory(biocharHist[0] || null);
      setEnergyHistory(energyHist[0] || null);
    } catch (error) {
      console.error('Failed to read from localStorage:', error);
    }
  }, [fetchOptimizationData]);

  // 다른 탭의 데이터 변경 시 자동으로 최적화 재계산
  useEffect(() => {
    if (isClient && (energyOptimizationInput || hydrogenOptimizationInput || biocharOptimizationInput)) {
      syncFromTabs();
    }
  }, [energyOptimizationInput, hydrogenOptimizationInput, biocharOptimizationInput, isClient, syncFromTabs]);

  // 페이지 포커스 시 최신 데이터 동기화
  useEffect(() => {
    const handleFocus = () => {
      if (isClient) {
        syncFromTabs();
      }
    };

    window.addEventListener('focus', handleFocus);
    return () => window.removeEventListener('focus', handleFocus);
  }, [isClient, syncFromTabs]);

  // 옵션별 점수 데이터 (Bar Chart용)
  const scoreData = decision ? [
    {
      option: '전력 판매',
      score: decision.scores.sell === -Infinity ? 0 : decision.scores.sell / 1000000, // 백만원 단위로 정규화
      color: '#94a3b8',
      selected: decision.decision.sell > 0,
    },
    {
      option: '수소',
      score: decision.scores.hydrogen === -Infinity ? 0 : decision.scores.hydrogen / 1000000,
      color: '#0ea5e9',
      selected: decision.decision.hydrogen > 0,
    },
    {
      option: '바이오차',
      score: decision.scores.biochar === -Infinity ? 0 : decision.scores.biochar / 1000000,
      color: '#22c55e',
      selected: decision.decision.biochar > 0,
    },
    {
      option: '저장',
      score: decision.scores.storage === -Infinity ? 0 : decision.scores.storage / 1000000,
      color: '#fb923c',
      selected: decision.decision.storage > 0,
    },
  ] : [];

  // Reason codes 한글 변환
  const reasonCodeMap: Record<string, string> = {
    'HIGH_SMP': 'SMP 높음',
    'LOW_SMP': 'SMP 낮음',
    'HIGH_H2_VALUE': '수소 가치 높음',
    'H2_STORAGE_AVAILABLE': '수소 저장 가능',
    'HIGH_CARBON_VALUE': '탄소 크레딧 가치 높음',
    'BIOMASS_AVAILABLE': '바이오매스 충분',
    'HIGH_FUTURE_SMP': '미래 SMP 예상 높음',
    'BATTERY_CAPACITY_AVAILABLE': '배터리 용량 여유',
    'BALANCED_OPTIMIZATION': '균형 최적화',
    'NO_VALID_OPTIONS': '유효한 옵션 없음',
  };

  return (
    <div className="min-h-screen bg-background">
      <div className="container mx-auto px-4 py-8">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-4xl font-bold text-foreground mb-2">에너지 최적화</h1>
          <p className="text-muted-foreground">
            잉여 전력을 경제성·탄소 감축·제약 조건을 종합 고려하여 최적의 배분 비율을 자동으로 산정합니다.
          </p>
        </div>

        {/* 입력값 표시 (재생에너지 탭에서 받은 값) */}
        {input && (
          <Card className="mb-8 border border-border bg-card">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <TrendingUp className="h-5 w-5 text-foreground" />
                입력 데이터
              </CardTitle>
              <p className="text-sm text-muted-foreground mt-2">
                재생에너지 탭에서 계산된 잉여 전력 정보
              </p>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                <div className="p-3 bg-white rounded-lg border">
                  <div className="text-xs text-gray-500 mb-1">잉여전력</div>
                  <div className="text-xl font-bold text-foreground">
                    {(input.SurplusPower / 1000).toFixed(1)} MW
                  </div>
                  <div className="text-xs text-muted-foreground mt-1">
                    ({input.SurplusPower.toLocaleString()} kWh)
                  </div>
                </div>
                <div className="p-3 bg-white rounded-lg border">
                  <div className="text-xs text-muted-foreground mb-1">지속 시간</div>
                  <div className="text-xl font-bold text-foreground">
                    {input.ForecastSurplus} 시간
                  </div>
                </div>
                <div className="p-3 bg-white rounded-lg border">
                  <div className="text-xs text-muted-foreground mb-1">전력 판매 가격</div>
                  <div className="text-xl font-bold text-foreground">
                    {input.SMP} 원/kWh
                  </div>
                </div>
                <div className="p-3 bg-white rounded-lg border">
                  <div className="text-xs text-gray-500 mb-1">바이오매스 가용</div>
                  <Badge className={input.BiomassAvailable ? 'bg-primary/10 text-primary border-primary/20' : 'bg-destructive/10 text-destructive border-destructive/20'}>
                    {input.BiomassAvailable ? '가능' : '불가능'}
                  </Badge>
                </div>
              </div>
            </CardContent>
          </Card>
        )}

        {/* 그린수소 및 바이오차 결과 표시 */}
        <Card className="mb-8 border border-border bg-card">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <TrendingUp className="h-5 w-5 text-foreground" />
              수소·바이오차 데이터
            </CardTitle>
            <p className="text-sm text-muted-foreground mt-2">
              각 탭에서 계산된 생산 가능량 및 경제성 평가
            </p>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              {/* 그린수소 결과 */}
              <div className="p-4 bg-card rounded-lg border border-border">
                <h3 className="font-semibold text-blue-700 mb-3 flex items-center gap-2">
                  <Droplet className="h-5 w-5" />
                  그린수소 결과
                </h3>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <div className="text-xs text-gray-600 mb-1">최대 H₂ 생산량</div>
                    <div className="text-lg font-bold text-blue-600">
                      {isClient ? (hydrogenHistory?.maxH2Kg || 0) : 0} kg
                    </div>
                  </div>
                  <div>
                    <div className="text-xs text-gray-600 mb-1">H2_Score</div>
                    <div className="text-lg font-bold text-purple-600">
                      {isClient ? (hydrogenHistory?.h2Score ? `${(hydrogenHistory.h2Score / 1000000).toFixed(1)}M 원` : '0M 원') : '0M 원'}
                    </div>
                  </div>
                  <div>
                    <div className="text-xs text-gray-600 mb-1">우선순위 가중치</div>
                    <div className="text-lg font-bold text-orange-600">
                      {isClient ? (hydrogenHistory?.h2Priority || 1.0) : 1.0}
                    </div>
                  </div>
                  <div>
                    <div className="text-xs text-gray-600 mb-1">수소 단가</div>
                    <div className="text-lg font-bold text-green-600">
                      {hydrogenPrice?.toLocaleString() || '7,000'} 원/kg
                    </div>
                  </div>
                </div>
              </div>

              {/* 바이오차 결과 */}
              <div className="p-4 bg-white rounded-lg border-2 border-green-200">
                <h3 className="font-semibold text-green-700 mb-3 flex items-center gap-2">
                  <Leaf className="h-5 w-5" />
                  바이오차 결과
                </h3>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <div className="text-xs text-gray-600 mb-1">바이오차 생산량</div>
                    <div className="text-lg font-bold text-green-600">
                      {isClient ? (biocharHistory?.biocharOutput || 0) : 0} 톤/일
                    </div>
                  </div>
                  <div>
                    <div className="text-xs text-gray-600 mb-1">CO₂ 제거량</div>
                    <div className="text-lg font-bold text-green-600">
                      {isClient ? (biocharHistory?.co2Removed || 0) : 0} tCO₂
                    </div>
                  </div>
                  <div>
                    <div className="text-xs text-gray-600 mb-1">바이오차 수율</div>
                    <div className="text-lg font-bold text-blue-600">
                      {isClient ? (biocharHistory?.biocharYield || 0) : 0}%
                    </div>
                  </div>
                  <div>
                    <div className="text-xs text-gray-600 mb-1">탄소 가중치</div>
                    <div className="text-lg font-bold text-orange-600">
                      {isClient ? (biocharHistory?.outputData?.carbon_weight || 1.0) : 1.0}
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* 잉여전력 활용 시각화 */}
        {decision && input && input.SurplusPower > 0 && (
          <Card className="mb-8 border border-gray-200 bg-white shadow-sm">
            <CardHeader className="border-b border-gray-100">
              <CardTitle className="flex items-center gap-2 text-lg font-medium text-gray-900">
                <Zap className="h-5 w-5 text-gray-600" />
                잉여전력 활용
              </CardTitle>
              <p className="text-sm text-gray-600 mt-2">
                AI 최적화 결과에 따른 잉여전력 배분 현황
              </p>
            </CardHeader>
            <CardContent>
              <div className="mb-4">
                <div className="text-sm text-gray-600 mb-2">
                  총 잉여전력: <span className="font-semibold text-gray-900">{(input.SurplusPower / 1000).toFixed(1)} MW</span>
                  <span className="text-gray-500 ml-2">({input.SurplusPower.toLocaleString()} kWh)</span>
                </div>
              </div>
              <div className="bg-white rounded-lg p-5 border border-gray-200 space-y-4">
                {/* 수소 생산 */}
                {decision.decision.hydrogen > 0 && (
                  <div className="space-y-2">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <Droplet className="h-4 w-4 text-blue-600" />
                        <span className="text-sm font-medium text-gray-900">수소 생산</span>
                      </div>
                      <span className="text-sm font-semibold text-gray-900">
                        {(decision.decision.hydrogen * 100).toFixed(1)}%
                      </span>
                    </div>
                    <div className="w-full bg-gray-200 rounded-full h-3">
                      <div
                        className="bg-blue-600 h-3 rounded-full transition-all duration-500"
                        style={{ width: `${decision.decision.hydrogen * 100}%` }}
                      />
                    </div>
                    <p className="text-xs text-gray-500">
                      {((input.SurplusPower / 1000) * decision.decision.hydrogen).toFixed(1)} MW → 수소 생산
                    </p>
                  </div>
                )}

                {/* 바이오차 */}
                {decision.decision.biochar > 0 && (
                  <div className="space-y-2">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <Leaf className="h-4 w-4 text-emerald-600" />
                        <span className="text-sm font-medium text-gray-900">바이오차</span>
                      </div>
                      <span className="text-sm font-semibold text-gray-900">
                        {(decision.decision.biochar * 100).toFixed(1)}%
                      </span>
                    </div>
                    <div className="w-full bg-gray-200 rounded-full h-3">
                      <div
                        className="bg-emerald-600 h-3 rounded-full transition-all duration-500"
                        style={{ width: `${decision.decision.biochar * 100}%` }}
                      />
                    </div>
                    <p className="text-xs text-gray-500">
                      {((input.SurplusPower / 1000) * decision.decision.biochar).toFixed(1)} MW → 바이오차 생산
                    </p>
                  </div>
                )}

                {/* 배터리 저장 */}
                {decision.decision.storage > 0 && (
                  <div className="space-y-2">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <Battery className="h-4 w-4 text-orange-600" />
                        <span className="text-sm font-medium text-gray-900">배터리 저장</span>
                      </div>
                      <span className="text-sm font-semibold text-gray-900">
                        {(decision.decision.storage * 100).toFixed(1)}%
                      </span>
                    </div>
                    <div className="w-full bg-gray-200 rounded-full h-3">
                      <div
                        className="bg-orange-600 h-3 rounded-full transition-all duration-500"
                        style={{ width: `${decision.decision.storage * 100}%` }}
                      />
                    </div>
                    <p className="text-xs text-gray-500">
                      {((input.SurplusPower / 1000) * decision.decision.storage).toFixed(1)} MW → 배터리 충전
                    </p>
                  </div>
                )}

                {/* 전력 판매 (잉여전력이 판매로 가는 경우) */}
                {decision.decision.sell > 0 && (
                  <div className="space-y-2">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <Zap className="h-4 w-4 text-purple-600" />
                        <span className="text-sm font-medium text-gray-900">전력 판매</span>
                      </div>
                      <span className="text-sm font-semibold text-gray-900">
                        {(decision.decision.sell * 100).toFixed(1)}%
                      </span>
                    </div>
                    <div className="w-full bg-gray-200 rounded-full h-3">
                      <div
                        className="bg-purple-600 h-3 rounded-full transition-all duration-500"
                        style={{ width: `${decision.decision.sell * 100}%` }}
                      />
                    </div>
                    <p className="text-xs text-gray-500">
                      {((input.SurplusPower / 1000) * decision.decision.sell).toFixed(1)} MW → 전력 판매
                    </p>
                  </div>
                )}

                {/* 배분이 없는 경우 */}
                {decision.decision.hydrogen === 0 && decision.decision.biochar === 0 && decision.decision.storage === 0 && decision.decision.sell === 0 && (
                  <div className="text-center py-4 text-sm text-gray-500">
                    현재 배분된 옵션이 없습니다. 제약 조건을 확인해주세요.
                  </div>
                )}

                {/* 배분 근거 설명 */}
                <div className="mt-6 pt-6 border-t border-border bg-muted/30 rounded-lg p-4">
                  <h5 className="text-sm font-semibold text-foreground mb-3">배분 근거</h5>
                  {decision && (() => {
                    const validScores = [
                      { name: '전력 판매', score: decision.scores.sell, ratio: decision.decision.sell },
                      { name: '그린수소', score: decision.scores.hydrogen, ratio: decision.decision.hydrogen },
                      { name: '바이오차', score: decision.scores.biochar, ratio: decision.decision.biochar },
                      { name: '배터리 저장', score: decision.scores.storage, ratio: decision.decision.storage },
                    ].filter(item => item.score !== -Infinity);

                    const maxScore = Math.max(...validScores.map(s => s.score));
                    const threshold = maxScore * 0.95;
                    const closeOptions = validScores.filter(s => s.score >= threshold);
                    const isSingleChoice = closeOptions.length === 1;

                    return (
                      <div className="space-y-3 text-sm">
                        <div>
                          <div className="flex items-center justify-between mb-2">
                            <span className="font-medium text-foreground">최고 점수 옵션</span>
                            <span className="text-muted-foreground">{validScores.find(s => s.score === maxScore)?.name}</span>
                          </div>
                          <div className="text-xs text-muted-foreground">
                            최고 점수: {(maxScore / 1000000).toLocaleString('ko-KR')}M 원 (백만원 단위)
                          </div>
                        </div>

                        <div>
                          <span className="font-medium text-foreground">결정 방식: </span>
                          <span className="text-muted-foreground">
                            {isSingleChoice
                              ? `단일 선택 (최고 점수 옵션 압도적 우위)`
                              : `분할 배분 (${closeOptions.length}개 옵션 점수 근접, 점수 비율 기반 배분)`}
                          </span>
                        </div>

                        <div>
                          <span className="font-medium text-foreground">옵션별 점수:</span>
                          <div className="mt-2 grid grid-cols-2 gap-2 text-xs">
                            {validScores.map((item, idx) => (
                              <div key={idx} className="flex justify-between">
                                <span className="text-muted-foreground">{item.name}</span>
                                <span className={item.score === maxScore ? 'font-semibold text-primary' : 'text-foreground'}>
                                  {(item.score / 1000000).toLocaleString('ko-KR')}M 원
                                  {item.ratio > 0 && ` (${(item.ratio * 100).toFixed(1)}%)`}
                                </span>
                              </div>
                            ))}
                          </div>
                        </div>

                        {!isSingleChoice && (
                          <div className="text-xs text-muted-foreground pt-2 border-t border-border">
                            * 분할 기준: 최고 점수의 95% 이상인 옵션들을 점수 비율에 따라 배분
                          </div>
                        )}
                      </div>
                    );
                  })()}
                </div>
              </div>
            </CardContent>
          </Card>
        )}

        {/* ① 오늘의 AI 결정 요약 */}
        {decision && (
          <Card className="mb-8 border border-border bg-card">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Target className="h-5 w-5 text-foreground" />
                최적화 결과
              </CardTitle>
              <p className="text-sm text-muted-foreground mt-2">
                잉여 전력 배분 비율 및 각 옵션별 의사결정 비율
              </p>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
                <div className={`p-6 rounded-lg border ${decision.decision.sell > 0 ? 'border-primary bg-primary/5' : 'border-border bg-muted'}`}>
                  <div className="flex items-center gap-2 mb-2">
                    <Zap className={`h-5 w-5 ${decision.decision.sell > 0 ? 'text-purple-600' : 'text-gray-400'}`} />
                    <span className="text-sm text-gray-600">전력 판매</span>
                  </div>
                  <div className={`text-3xl font-bold ${decision.decision.sell > 0 ? 'text-purple-600' : 'text-gray-400'}`}>
                    {(decision.decision.sell * 100).toFixed(0)}%
                  </div>
                </div>
                <div className={`p-6 rounded-lg border ${decision.decision.hydrogen > 0 ? 'border-primary bg-primary/5' : 'border-border bg-muted'}`}>
                  <div className="flex items-center gap-2 mb-2">
                    <Droplet className={`h-5 w-5 ${decision.decision.hydrogen > 0 ? 'text-blue-600' : 'text-gray-400'}`} />
                    <span className="text-sm text-gray-600">그린수소</span>
                  </div>
                  <div className={`text-3xl font-bold ${decision.decision.hydrogen > 0 ? 'text-blue-600' : 'text-gray-400'}`}>
                    {(decision.decision.hydrogen * 100).toFixed(0)}%
                  </div>
                </div>
                <div className={`p-6 rounded-lg border-2 ${decision.decision.biochar > 0 ? 'border-green-500 bg-green-50' : 'border-gray-200 bg-gray-50'}`}>
                  <div className="flex items-center gap-2 mb-2">
                    <Leaf className={`h-5 w-5 ${decision.decision.biochar > 0 ? 'text-green-600' : 'text-gray-400'}`} />
                    <span className="text-sm text-gray-600">바이오차</span>
                  </div>
                  <div className={`text-3xl font-bold ${decision.decision.biochar > 0 ? 'text-green-600' : 'text-gray-400'}`}>
                    {(decision.decision.biochar * 100).toFixed(0)}%
                  </div>
                </div>
                <div className={`p-6 rounded-lg border-2 ${decision.decision.storage > 0 ? 'border-orange-500 bg-orange-50' : 'border-gray-200 bg-gray-50'}`}>
                  <div className="flex items-center gap-2 mb-2">
                    <Battery className={`h-5 w-5 ${decision.decision.storage > 0 ? 'text-orange-600' : 'text-gray-400'}`} />
                    <span className="text-sm text-gray-600">배터리 저장</span>
                  </div>
                  <div className={`text-3xl font-bold ${decision.decision.storage > 0 ? 'text-orange-600' : 'text-gray-400'}`}>
                    {(decision.decision.storage * 100).toFixed(0)}%
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        )}

        {/* ② 옵션별 점수 비교 (Bar Chart) */}
        {decision && (
          <Card className="mb-8">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Target className="h-5 w-5 text-foreground" />
                옵션별 평가 점수
              </CardTitle>
              <p className="text-sm text-muted-foreground mt-2">
                각 옵션의 종합 평가 점수 비교 (백만원 단위, 탄소 가중치 포함)
              </p>
            </CardHeader>
            <CardContent>
              <ResponsiveContainer width="100%" height={400}>
                <BarChart data={scoreData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="option" />
                  <YAxis label={{ value: '점수 (백만원)', angle: -90, position: 'insideLeft' }} />
                  <Tooltip
                    formatter={(value: number) => `${value.toFixed(1)}M 원`}
                  />
                  <Legend />
                  <Bar dataKey="score">
                    {scoreData.map((entry, index) => (
                      <Cell
                        key={`cell-${index}`}
                        fill={entry.selected ? entry.color : '#94a3b8'}
                        stroke={entry.selected ? entry.color : '#94a3b8'}
                        strokeWidth={entry.selected ? 3 : 1}
                      />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
              <div className="mt-4 grid grid-cols-2 md:grid-cols-4 gap-4">
                {scoreData.map((item) => (
                  <div key={item.option} className="text-center">
                    <div className={`text-2xl font-bold ${item.selected ? 'text-purple-600' : 'text-gray-400'}`}>
                      {item.score.toFixed(1)}
                    </div>
                    <div className="text-sm text-gray-600 mt-1">{item.option}</div>
                    {item.selected && (
                      <Badge className="mt-2 bg-purple-100 text-purple-800 border-purple-300">선택됨</Badge>
                    )}
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        )}

        {/* ③ 제약 조건 & 트리거 */}
        {decision && (
          <Card className="mb-8 border border-border bg-card">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <AlertCircle className="h-5 w-5 text-foreground" />
                의사결정 요인
              </CardTitle>
              <p className="text-sm text-muted-foreground mt-2">
                최적화 과정에서 고려된 주요 결정 요인 및 제약 조건
              </p>
            </CardHeader>
            <CardContent>
              <div className="space-y-8">
                {/* 의사결정 요인 카테고리별 분류 및 그래프 */}
                <div>
                  <h4 className="text-sm font-medium text-muted-foreground mb-4 uppercase tracking-wide">의사결정 요인 분포</h4>
                  {(() => {
                    // reason_codes를 카테고리별로 분류
                    const categories = {
                      '전력 시장': decision.reason_codes.filter(code => code.includes('SMP')).length,
                      '수소': decision.reason_codes.filter(code => code.includes('H2') || code.includes('HYDROGEN')).length,
                      '바이오차': decision.reason_codes.filter(code => code.includes('CARBON') || code.includes('BIOMASS')).length,
                      '배터리': decision.reason_codes.filter(code => code.includes('BATTERY') || code.includes('STORAGE') || code.includes('FUTURE')).length,
                      '기타': decision.reason_codes.filter(code => !code.includes('SMP') && !code.includes('H2') && !code.includes('HYDROGEN') && !code.includes('CARBON') && !code.includes('BIOMASS') && !code.includes('BATTERY') && !code.includes('STORAGE') && !code.includes('FUTURE')).length,
                    };

                    const chartData = Object.entries(categories)
                      .filter(([_, count]) => count > 0)
                      .map(([name, value]) => ({ name, value }));

                    return (
                      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                        {/* Pie Chart */}
                        <div>
                          <ResponsiveContainer width="100%" height={200}>
                            <PieChart>
                              <Pie
                                data={chartData}
                                cx="50%"
                                cy="50%"
                                labelLine={false}
                                label={({ name, percent }) => `${name}: ${(percent * 100).toFixed(0)}%`}
                                outerRadius={80}
                                fill="#8884d8"
                                dataKey="value"
                              >
                                {chartData.map((entry, index) => (
                                  <Cell key={`cell-${index}`} fill={['#3b82f6', '#22c55e', '#f59e0b', '#ef4444', '#94a3b8'][index % 5]} />
                                ))}
                              </Pie>
                              <Tooltip />
                            </PieChart>
                          </ResponsiveContainer>
                        </div>

                        {/* Bar Chart */}
                        <div>
                          <ResponsiveContainer width="100%" height={200}>
                            <BarChart data={chartData} layout="vertical">
                              <CartesianGrid strokeDasharray="3 3" />
                              <XAxis type="number" />
                              <YAxis dataKey="name" type="category" width={80} />
                              <Tooltip />
                              <Bar dataKey="value" radius={[0, 4, 4, 0]}>
                                {chartData.map((entry, index) => (
                                  <Cell key={`cell-${index}`} fill={['#3b82f6', '#22c55e', '#f59e0b', '#ef4444', '#94a3b8'][index % 5]} />
                                ))}
                              </Bar>
                            </BarChart>
                          </ResponsiveContainer>
                        </div>
                      </div>
                    );
                  })()}
                </div>

                {/* 주요 결정 요인 목록 */}
                <div>
                  <h4 className="text-sm font-medium text-muted-foreground mb-4 uppercase tracking-wide">주요 결정 요인</h4>
                  <div className="flex flex-wrap gap-2">
                    {decision.reason_codes.map((code, index) => (
                      <div
                        key={index}
                        className="inline-flex items-center gap-2 px-4 py-2 rounded-md bg-muted border border-border text-foreground text-sm"
                      >
                        <CheckCircle className="h-3.5 w-3.5 text-primary" />
                        <span>{reasonCodeMap[code] || code}</span>
                      </div>
                    ))}
                  </div>
                </div>

                {/* 제약 조건 - 레이더 차트 */}
                <div className="pt-6 border-t border-border">
                  <h4 className="text-sm font-medium text-muted-foreground mb-4 uppercase tracking-wide">제약 조건 평가</h4>
                  <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                    {/* 레이더 차트 */}
                    <div>
                      <ResponsiveContainer width="100%" height={250}>
                        <RadarChart data={[
                          {
                            category: '수소 저장',
                            value: decision.scores.hydrogen === -Infinity ? 0 : 100,
                            fullMark: 100,
                          },
                          {
                            category: '바이오매스',
                            value: decision.scores.biochar === -Infinity ? 0 : 100,
                            fullMark: 100,
                          },
                          {
                            category: '배터리 저장',
                            value: decision.scores.storage === -Infinity ? 0 : 100,
                            fullMark: 100,
                          },
                        ]}>
                          <PolarGrid />
                          <PolarAngleAxis dataKey="category" />
                          <PolarRadiusAxis angle={90} domain={[0, 100]} />
                          <Radar name="제약 조건 상태" dataKey="value" stroke="#3b82f6" fill="#3b82f6" fillOpacity={0.6} />
                        </RadarChart>
                      </ResponsiveContainer>
                    </div>

                    {/* 제약 조건 상세 */}
                    <div className="space-y-3">
                      <div className={`p-4 rounded-lg border ${decision.scores.hydrogen === -Infinity ? 'border-destructive/30 bg-destructive/5' : 'border-border bg-card'}`}>
                        <div className="flex items-center justify-between mb-2">
                          <span className="text-sm font-medium text-foreground">수소 저장 용량</span>
                          {decision.scores.hydrogen === -Infinity ? (
                            <AlertCircle className="h-4 w-4 text-destructive" />
                          ) : (
                            <CheckCircle className="h-4 w-4 text-primary" />
                          )}
                        </div>
                        <span className={`text-xs font-medium ${decision.scores.hydrogen === -Infinity ? 'text-destructive' : 'text-muted-foreground'}`}>
                          {decision.scores.hydrogen === -Infinity ? '제한됨' : '여유 있음'}
                        </span>
                      </div>
                      <div className={`p-4 rounded-lg border ${decision.scores.biochar === -Infinity ? 'border-destructive/30 bg-destructive/5' : 'border-border bg-card'}`}>
                        <div className="flex items-center justify-between mb-2">
                          <span className="text-sm font-medium text-foreground">바이오매스 가용성</span>
                          {decision.scores.biochar === -Infinity ? (
                            <AlertCircle className="h-4 w-4 text-destructive" />
                          ) : (
                            <CheckCircle className="h-4 w-4 text-primary" />
                          )}
                        </div>
                        <span className={`text-xs font-medium ${decision.scores.biochar === -Infinity ? 'text-destructive' : 'text-muted-foreground'}`}>
                          {decision.scores.biochar === -Infinity ? '부족' : '충분'}
                        </span>
                      </div>
                      <div className={`p-4 rounded-lg border ${decision.scores.storage === -Infinity ? 'border-destructive/30 bg-destructive/5' : 'border-border bg-card'}`}>
                        <div className="flex items-center justify-between mb-2">
                          <span className="text-sm font-medium text-foreground">배터리 저장 용량</span>
                          {decision.scores.storage === -Infinity ? (
                            <AlertCircle className="h-4 w-4 text-destructive" />
                          ) : (
                            <CheckCircle className="h-4 w-4 text-primary" />
                          )}
                        </div>
                        <span className={`text-xs font-medium ${decision.scores.storage === -Infinity ? 'text-destructive' : 'text-muted-foreground'}`}>
                          {decision.scores.storage === -Infinity ? '제한됨' : '여유 있음'}
                        </span>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        )}

        {/* 학습 데이터 생성 섹션 */}
        {decision && input && (
          <Card className="mb-8 border border-border bg-card">
            <CardHeader className="border-b border-border">
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle className="flex items-center gap-2">
                    <Database className="h-5 w-5 text-foreground" />
                    학습 데이터 생성
                  </CardTitle>
                  <p className="text-sm text-muted-foreground mt-2">
                    재생에너지/그린수소/바이오차 탭의 입력값과 최적화 결과를 학습 데이터 형식으로 변환
                  </p>
                </div>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setShowTrainingData(!showTrainingData)}
                  className="flex items-center gap-2"
                >
                  {showTrainingData ? '접기' : '펼치기'}
                  {showTrainingData ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
                </Button>
              </div>
            </CardHeader>
            {showTrainingData && (
              <CardContent className="space-y-6">
                {/* 입력 데이터 (각 탭에서 받은 값) */}
                <div>
                  <div className="flex items-center justify-between mb-3">
                    <h3 className="text-sm font-semibold text-foreground flex items-center gap-2">
                      <Code className="h-4 w-4" />
                      입력 데이터 (Input)
                    </h3>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => setShowInputData(!showInputData)}
                      className="text-xs"
                    >
                      {showInputData ? '접기' : '펼치기'}
                    </Button>
                  </div>
                  {showInputData && (
                    <div className="bg-muted p-4 rounded-lg border border-border mb-4">
                      <div className="space-y-4">
                        {/* 재생에너지 탭 입력 - 전체 데이터 */}
                        <div>
                          <h4 className="text-xs font-semibold text-muted-foreground mb-2 uppercase">재생에너지 탭 (전체 출력값)</h4>
                          <div className="space-y-2 mb-2">
                            <div className="bg-card p-3 rounded border border-border">
                              <div className="text-xs font-semibold text-muted-foreground mb-1">1. OptimizationInput (최적화 알고리즘용)</div>
                              <pre className="text-xs text-foreground whitespace-pre-wrap font-mono overflow-x-auto">
                                {JSON.stringify(energyOptimizationInput || {
                                  timestamp: new Date().toISOString(),
                                  forecast_excess_power: 0,
                                  wind_suitability: 'moderate',
                                  solar_suitability: 'moderate',
                                  confidence_score: 0.5,
                                  surplus_duration_hours: 0,
                                }, null, 2)}
                              </pre>
                            </div>
                            <div className="bg-card p-3 rounded border border-border">
                              <div className="text-xs font-semibold text-muted-foreground mb-1">2. 전체 OutputData (저장된 전체 데이터)</div>
                              <pre className="text-xs text-foreground whitespace-pre-wrap font-mono overflow-x-auto">
                                {JSON.stringify(energyHistory?.outputData || {
                                  option: 'renewable_energy',
                                  surplus_power_mw: 0,
                                  surplus_power_kwh: 0,
                                  surplus_duration_hours: 0,
                                  wind_capacity: 0,
                                  solar_capacity: 0,
                                  current_wind_generation: 0,
                                  current_solar_generation: 0,
                                  wind_suitability: 'moderate',
                                  solar_suitability: 'moderate',
                                }, null, 2)}
                              </pre>
                            </div>
                          </div>
                          <p className="text-xs text-muted-foreground mt-1">
                            💡 재생에너지 탭에서 "결과 저장" 버튼을 눌러야 이 데이터가 업데이트됩니다.
                          </p>
                        </div>

                        {/* 그린수소 탭 입력 - 전체 데이터 */}
                        <div>
                          <h4 className="text-xs font-semibold text-muted-foreground mb-2 uppercase">그린수소 탭 (전체 출력값)</h4>
                          <div className="space-y-2 mb-2">
                            <div className="bg-card p-3 rounded border border-border">
                              <div className="text-xs font-semibold text-muted-foreground mb-1">1. HydrogenOptimizationInput (최적화 알고리즘용)</div>
                              <pre className="text-xs text-foreground whitespace-pre-wrap font-mono overflow-x-auto">
                                {JSON.stringify(hydrogenOptimizationInput || {
                                  option: 'green_hydrogen',
                                  max_consumable_power: 0,
                                  h2_yield_kg_per_mwh: 0,
                                  economic_value_score: 0,
                                  carbon_reduction_score: 0,
                                  constraints: { storage_limit: false },
                                }, null, 2)}
                              </pre>
                            </div>
                            <div className="bg-card p-3 rounded border border-border">
                              <div className="text-xs font-semibold text-muted-foreground mb-1">2. 전체 OutputData (저장된 전체 데이터)</div>
                              <pre className="text-xs text-foreground whitespace-pre-wrap font-mono overflow-x-auto">
                                {JSON.stringify(hydrogenHistory?.outputData || {
                                  option: 'hydrogen',
                                  max_h2_kg: 0,
                                  daily_h2_production_kg: 0,
                                  economic_value: 0,
                                  h2_price: 0,
                                  electrolyzer_type: 'alkaline',
                                  electrolyzer_efficiency: 0,
                                  h2_conversion_efficiency: 0,
                                  h2_yield_kg_per_mwh: 0,
                                  usable_power_mw: 0,
                                  surplus_power_mw: 0,
                                  h2_storage_level: 0,
                                  h2_storage_capacity: 0,
                                  constraints: {},
                                }, null, 2)}
                              </pre>
                            </div>
                          </div>
                          <p className="text-xs text-muted-foreground mt-1">
                            💡 그린수소 탭에서 "결과 저장" 버튼을 눌러야 이 데이터가 업데이트됩니다.
                          </p>
                        </div>

                        {/* 바이오차 탭 입력 - 전체 데이터 */}
                        <div>
                          <h4 className="text-xs font-semibold text-muted-foreground mb-2 uppercase">바이오차 탭 (전체 출력값)</h4>
                          <div className="space-y-2 mb-2">
                            <div className="bg-card p-3 rounded border border-border">
                              <div className="text-xs font-semibold text-muted-foreground mb-1">1. BiocharOptimizationInput (최적화 알고리즘용)</div>
                              <pre className="text-xs text-foreground whitespace-pre-wrap font-mono overflow-x-auto">
                                {JSON.stringify(biocharOptimizationInput || {
                                  option: 'biochar',
                                  carbon_removal_score: 0,
                                  economic_value_score: 0,
                                  operational_feasibility: false,
                                  constraints: { biomass_availability: false },
                                }, null, 2)}
                              </pre>
                            </div>
                            <div className="bg-card p-3 rounded border border-border">
                              <div className="text-xs font-semibold text-muted-foreground mb-1">2. 전체 OutputData (저장된 전체 데이터)</div>
                              <pre className="text-xs text-foreground whitespace-pre-wrap font-mono overflow-x-auto">
                                {JSON.stringify(biocharHistory?.outputData || {
                                  option: 'biochar',
                                  operation_mode: 'mixed',
                                  biomass_input: 0,
                                  pyrolysis_temperature: 0,
                                  biochar_yield: 0,
                                  carbon_removal_tco2: 0,
                                  economic_value: 0,
                                  carbon_credit_value: 0,
                                  biochar_sale_value: 0,
                                  operating_cost: 0,
                                  net_value: 0,
                                  biochar_score: 0,
                                  surplus_power_mw: 0,
                                  forecast_surplus_hours: 0,
                                  smp: 0,
                                  power_based_capacity: 0,
                                  equipment_capacity: 0,
                                  biomass_available: false,
                                  max_power_input_mw: 0,
                                  conversion_efficiency: 0,
                                  carbon_removal_factor: 0,
                                  carbon_credit_price: 0,
                                  biochar_operating_cost: 0,
                                }, null, 2)}
                              </pre>
                            </div>
                          </div>
                          <p className="text-xs text-muted-foreground mt-1">
                            💡 바이오차 탭에서 "결과 저장" 버튼을 눌러야 이 데이터가 업데이트됩니다.
                          </p>
                        </div>

                        {/* 통합 입력 (OptimizationInput) - 최적화 알고리즘에 실제로 전달되는 통합 데이터 */}
                        <div>
                          <h4 className="text-xs font-semibold text-muted-foreground mb-2 uppercase">통합 입력 (OptimizationInput)</h4>
                          <p className="text-xs text-muted-foreground mb-2">
                            위 세 탭의 데이터를 통합하여 최적화 알고리즘에 전달되는 최종 입력값
                          </p>
                          <div className="bg-card p-3 rounded border border-border">
                            <pre className="text-xs text-foreground whitespace-pre-wrap font-mono overflow-x-auto">
                              {JSON.stringify(input, null, 2)}
                            </pre>
                          </div>
                        </div>
                      </div>
                    </div>
                  )}
                </div>

                {/* 출력 데이터 (최적화 결과) */}
                <div>
                  <div className="flex items-center justify-between mb-3">
                    <h3 className="text-sm font-semibold text-foreground flex items-center gap-2">
                      <Target className="h-4 w-4" />
                      출력 데이터 (Output)
                    </h3>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => setShowOutputData(!showOutputData)}
                      className="text-xs"
                    >
                      {showOutputData ? '접기' : '펼치기'}
                    </Button>
                  </div>
                  {showOutputData && (
                    <div className="bg-muted p-4 rounded-lg border border-border mb-4">
                      <div className="bg-card p-3 rounded border border-border">
                        <pre className="text-xs text-foreground whitespace-pre-wrap font-mono overflow-x-auto">
                          {JSON.stringify(decision, null, 2)}
                        </pre>
                      </div>
                    </div>
                  )}
                </div>

                {/* 학습 데이터 형식 (입력-출력 쌍) */}
                <div>
                  <h3 className="text-sm font-semibold text-foreground mb-3 flex items-center gap-2">
                    <Database className="h-4 w-4" />
                    학습 데이터 형식 (Training Data Format)
                  </h3>
                  <p className="text-xs text-muted-foreground mb-3">
                    각 탭의 전체 출력값과 최적화 결과를 포함한 완전한 학습 데이터 형식
                  </p>
                  <div className="bg-muted p-4 rounded-lg border border-border mb-4">
                    <div className="bg-card p-3 rounded border border-border">
                      <pre className="text-xs text-foreground whitespace-pre-wrap font-mono overflow-x-auto">
                        {JSON.stringify({
                          id: `training_${Date.now()}`,
                          timestamp: new Date().toISOString(),
                          // 각 탭의 원본 출력값 (전체 데이터)
                          source_inputs: {
                            renewable_energy: energyOptimizationInput || null,
                            green_hydrogen: hydrogenOptimizationInput || null,
                            biochar: biocharOptimizationInput || null,
                          },
                          // 통합된 최적화 입력값
                          integrated_input: input,
                          // 최적화 알고리즘 출력값
                          output: {
                            decision: decision.decision,
                            reason_codes: decision.reason_codes,
                            scores: decision.scores,
                            values: decision.values,
                          },
                          // 메타데이터
                          metadata: {
                            carbon_weight: 100000,
                            source_tabs_available: {
                              renewable_energy: !!energyOptimizationInput,
                              green_hydrogen: !!hydrogenOptimizationInput,
                              biochar: !!biocharOptimizationInput,
                            },
                          },
                        }, null, 2)}
                      </pre>
                    </div>
                  </div>
                </div>

                {/* 저장 및 다운로드 버튼 */}
                <div className="flex gap-3 pt-4 border-t border-border">
                  <Button
                    onClick={async () => {
                      try {
                        let apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

                        // 포트 8080을 8000으로 자동 수정
                        if (apiUrl.includes(':8080')) {
                          apiUrl = apiUrl.replace(':8080', ':8000');
                          console.log('API URL 포트 자동 수정: 8080 → 8000');
                        }

                        // 지역 코드 결정 (selectedRegion에서 가져오거나 기본값 사용)
                        let regionCode = 'KR-SU'; // 기본값: 수도권
                        if (selectedRegion) {
                          // 지역명을 region_code로 변환하는 매핑
                          const regionMap: Record<string, string> = {
                            '수도권': 'KR-SU',
                            '강원': 'KR-GW',
                            '충청': 'KR-CC',
                            '호남': 'KR-HN',
                            '경남': 'KR-GN',
                            '제주': 'KR-JJ',
                          };
                          regionCode = regionMap[selectedRegion] || 'KR-SU';
                        }

                        console.log('최적화 실행 요청:', { region_code: regionCode });

                        // 최적화 실행 API 호출
                        const response = await fetch(`${apiUrl}/api/v1/optimization/run`, {
                          method: 'POST',
                          headers: {
                            'Content-Type': 'application/json',
                          },
                          body: JSON.stringify({
                            region_code: regionCode,
                          }),
                        });

                        if (!response.ok) {
                          const errorData = await response.json().catch(() => ({ detail: 'Unknown error' }));
                          throw new Error(errorData.detail || `HTTP error! status: ${response.status}`);
                        }

                        const result = await response.json();
                        console.log('최적화 실행 및 저장 성공:', result);

                        alert(`최적화 결과가 성공적으로 저장되었습니다!\n지역: ${selectedRegion || '수도권'}\n행동: ${result.result?.action || 'N/A'}\n예상 수익: ${result.result?.expected_profit?.toLocaleString() || 0}원`);
                      } catch (error) {
                        console.error('최적화 실행 및 저장 실패:', error);
                        alert(`최적화 실행 및 저장에 실패했습니다.\n오류: ${error instanceof Error ? error.message : String(error)}\n\n참고: 최적화를 실행하려면 다음 데이터가 필요합니다:\n- H2 시스템 설정\n- 최신 시장 데이터 (SMP, H2 가격)\n- 환경 설정 및 탄소배출권 가격`);
                      }
                    }}
                    className="flex items-center gap-2 bg-blue-500 hover:bg-blue-600 text-white"
                  >
                    <Save className="h-4 w-4" />
                    저장
                  </Button>
                  <Button
                    onClick={() => {
                      const trainingData = {
                        id: `training_${Date.now()}`,
                        timestamp: new Date().toISOString(),
                        // 각 탭의 원본 출력값 (전체 데이터)
                        source_inputs: {
                          renewable_energy: energyOptimizationInput || null,
                          green_hydrogen: hydrogenOptimizationInput || null,
                          biochar: biocharOptimizationInput || null,
                        },
                        // 통합된 최적화 입력값
                        integrated_input: input,
                        // 최적화 알고리즘 출력값
                        output: {
                          decision: decision.decision,
                          reason_codes: decision.reason_codes,
                          scores: decision.scores,
                          values: decision.values,
                        },
                        // 메타데이터
                        metadata: {
                          carbon_weight: 100000,
                          source_tabs_available: {
                            renewable_energy: !!energyOptimizationInput,
                            green_hydrogen: !!hydrogenOptimizationInput,
                            biochar: !!biocharOptimizationInput,
                          },
                        },
                      };

                      const blob = new Blob([JSON.stringify(trainingData, null, 2)], { type: 'application/json' });
                      const url = URL.createObjectURL(blob);
                      const a = document.createElement('a');
                      a.href = url;
                      a.download = `training_data_${Date.now()}.json`;
                      a.click();
                      URL.revokeObjectURL(url);
                    }}
                    className="flex items-center gap-2"
                    variant="outline"
                  >
                    <FileJson className="h-4 w-4" />
                    JSON 다운로드 (전체 데이터)
                  </Button>
                  <Button
                    onClick={() => {
                      // CSV 형식으로 변환 - 각 탭의 전체 데이터 포함
                      const csvRows = [
                        // 헤더 (각 탭의 주요 필드 + 통합 입력 + 출력)
                        [
                          // 재생에너지 탭
                          're_forecast_excess_power',
                          're_surplus_duration_hours',
                          're_wind_suitability',
                          're_solar_suitability',
                          're_confidence_score',
                          // 그린수소 탭
                          'h2_max_consumable_power',
                          'h2_yield_kg_per_mwh',
                          'h2_economic_value_score',
                          'h2_carbon_reduction_score',
                          'h2_storage_limit',
                          // 바이오차 탭
                          'biochar_carbon_removal_score',
                          'biochar_economic_value_score',
                          'biochar_operational_feasibility',
                          'biochar_biomass_available',
                          // 통합 입력
                          'surplus_power_kwh',
                          'smp',
                          'h2_conversion_efficiency',
                          'h2_price',
                          'h2_storage_level',
                          'biomass_available',
                          'biochar_conversion_rate',
                          'carbon_credit_price',
                          // 출력
                          'decision_sell',
                          'decision_hydrogen',
                          'decision_biochar',
                          'decision_storage',
                          'score_sell',
                          'score_hydrogen',
                          'score_biochar',
                          'score_storage',
                          'value_sell',
                          'value_hydrogen',
                          'value_biochar',
                          'value_storage',
                          'reason_codes',
                        ].join(','),
                        // 데이터
                        [
                          // 재생에너지 탭
                          energyOptimizationInput?.forecast_excess_power || 0,
                          energyOptimizationInput?.surplus_duration_hours || 0,
                          energyOptimizationInput?.wind_suitability || 'unknown',
                          energyOptimizationInput?.solar_suitability || 'unknown',
                          energyOptimizationInput?.confidence_score || 0,
                          // 그린수소 탭
                          hydrogenOptimizationInput?.max_consumable_power || 0,
                          hydrogenOptimizationInput?.h2_yield_kg_per_mwh || 0,
                          hydrogenOptimizationInput?.economic_value_score || 0,
                          hydrogenOptimizationInput?.carbon_reduction_score || 0,
                          hydrogenOptimizationInput?.constraints?.storage_limit ? 1 : 0,
                          // 바이오차 탭
                          biocharOptimizationInput?.carbon_removal_score || 0,
                          biocharOptimizationInput?.economic_value_score || 0,
                          biocharOptimizationInput?.operational_feasibility ? 1 : 0,
                          biocharOptimizationInput?.constraints?.biomass_availability ? 1 : 0,
                          // 통합 입력
                          input.SurplusPower,
                          input.SMP,
                          input.H2_ConversionEfficiency,
                          input.H2_Price,
                          input.H2_StorageLevel,
                          input.BiomassAvailable ? 1 : 0,
                          input.Biochar_ConversionRate,
                          input.CarbonCreditPrice,
                          // 출력
                          decision.decision.sell,
                          decision.decision.hydrogen,
                          decision.decision.biochar,
                          decision.decision.storage,
                          decision.scores.sell === -Infinity ? 0 : decision.scores.sell,
                          decision.scores.hydrogen === -Infinity ? 0 : decision.scores.hydrogen,
                          decision.scores.biochar === -Infinity ? 0 : decision.scores.biochar,
                          decision.scores.storage === -Infinity ? 0 : decision.scores.storage,
                          decision.values.sell,
                          decision.values.hydrogen,
                          decision.values.biochar,
                          decision.values.storage,
                          decision.reason_codes.join(';'),
                        ].join(','),
                      ];

                      const csvContent = csvRows.join('\n');
                      const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
                      const url = URL.createObjectURL(blob);
                      const a = document.createElement('a');
                      a.href = url;
                      a.download = `training_data_${Date.now()}.csv`;
                      a.click();
                      URL.revokeObjectURL(url);
                    }}
                    className="flex items-center gap-2"
                    variant="outline"
                  >
                    <FileSpreadsheet className="h-4 w-4" />
                    CSV 다운로드 (전체 데이터)
                  </Button>
                </div>

                {/* 더미 데이터 생성 안내 */}
                <div className="bg-primary/5 border border-primary/20 rounded-lg p-4">
                  <h4 className="text-sm font-semibold text-foreground mb-2 flex items-center gap-2">
                    <Info className="h-4 w-4" />
                    더미 데이터 생성 방법
                  </h4>
                  <div className="text-xs text-muted-foreground space-y-2">
                    <p>
                      • 각 탭(재생에너지, 그린수소, 바이오차)에서 다양한 시나리오를 설정하고 "결과 저장" 버튼을 클릭하세요.
                    </p>
                    <p>
                      • 각 시나리오마다 위의 "JSON 다운로드" 또는 "CSV 다운로드" 버튼을 눌러 학습 데이터를 수집하세요.
                    </p>
                    <p>
                      • 수집된 데이터를 모아서 머신러닝 모델 학습에 사용할 수 있습니다.
                    </p>
                    <p className="text-primary font-semibold mt-2">
                      💡 권장: 다양한 시나리오(잉여전력 0~200MW, SMP 50~150원/kWh, 바이오매스 유/무 등)를 생성하여 데이터셋을 구축하세요.
                    </p>
                  </div>
                </div>
              </CardContent>
            )}
          </Card>
        )}
      </div>
    </div>
  );
}
