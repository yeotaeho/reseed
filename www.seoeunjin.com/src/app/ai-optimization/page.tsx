'use client';

import { useEffect, useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { useOptimizationStore } from '@/store/optimizationStore';
import { useHydrogenStore } from '@/store/hydrogenStore';
import { useBiocharStore } from '@/store/biocharStore';
import { Brain, TrendingUp, Target, AlertCircle, CheckCircle, Zap, Droplet, Leaf, Battery } from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, Cell } from 'recharts';

export default function AIOptimizationPage() {
  const { decision, input, fetchOptimizationData } = useOptimizationStore();
  const { electrolyzerStatus, hydrogenPrice } = useHydrogenStore();
  const { systemStatus, carbonRemovalImpact, biocharValue } = useBiocharStore();

  // localStorage에서 읽어온 데이터를 state로 관리 (hydration 오류 방지)
  const [hydrogenHistory, setHydrogenHistory] = useState<any>(null);
  const [biocharHistory, setBiocharHistory] = useState<any>(null);
  const [isClient, setIsClient] = useState(false);

  useEffect(() => {
    fetchOptimizationData();
    setIsClient(true);
    
    // 클라이언트에서만 localStorage 읽기
    try {
      const h2History = JSON.parse(localStorage.getItem('hydrogen_history') || '[]');
      const biocharHist = JSON.parse(localStorage.getItem('biochar_history') || '[]');
      setHydrogenHistory(h2History[0] || null);
      setBiocharHistory(biocharHist[0] || null);
    } catch (error) {
      console.error('Failed to read from localStorage:', error);
    }
  }, [fetchOptimizationData]);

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
    <div className="min-h-screen bg-gradient-to-br from-purple-50 via-white to-blue-50">
      <div className="container mx-auto px-4 py-8">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-4xl font-bold text-gray-800 mb-2">AI 최적화 (Optimization Agent)</h1>
          <p className="text-gray-600">
            잉여 전력을 돈·탄소·제약 조건 기준으로 수치화해 가장 합리적인 선택을 자동으로 내립니다.
          </p>
          <p className="text-sm text-gray-500 mt-2">
            📌 Optimization Agent는 예측도 안 하고, 설명도 안 합니다. 오직 "지금 이 전력을 어디에 쓰는 게 최적인지" 결정만 합니다.
          </p>
        </div>

        {/* 입력값 표시 (재생에너지 탭에서 받은 값) */}
        {input && (
          <Card className="mb-8 border-2 border-blue-300 bg-blue-50/30">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <TrendingUp className="h-5 w-5 text-blue-600" />
                📥 입력값 (재생에너지 탭에서 저장된 값)
              </CardTitle>
              <p className="text-sm text-gray-600 mt-2">
                재생에너지 탭에서 저장된 계산 결과가 여기에 반영됩니다
              </p>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                <div className="p-3 bg-white rounded-lg border">
                  <div className="text-xs text-gray-500 mb-1">잉여전력</div>
                  <div className="text-xl font-bold text-purple-600">
                    {(input.SurplusPower / 1000).toFixed(1)} MW
                  </div>
                  <div className="text-xs text-gray-400 mt-1">
                    ({input.SurplusPower.toLocaleString()} kWh)
                  </div>
                </div>
                <div className="p-3 bg-white rounded-lg border">
                  <div className="text-xs text-gray-500 mb-1">지속 시간</div>
                  <div className="text-xl font-bold text-blue-600">
                    {input.ForecastSurplus} 시간
                  </div>
                </div>
                <div className="p-3 bg-white rounded-lg border">
                  <div className="text-xs text-gray-500 mb-1">전력 판매 가격</div>
                  <div className="text-xl font-bold text-green-600">
                    {input.SMP} 원/kWh
                  </div>
                </div>
                <div className="p-3 bg-white rounded-lg border">
                  <div className="text-xs text-gray-500 mb-1">바이오매스 가용</div>
                  <Badge className={input.BiomassAvailable ? 'bg-green-100 text-green-800 border-green-300' : 'bg-red-100 text-red-800 border-red-300'}>
                    {input.BiomassAvailable ? '가능' : '불가능'}
                  </Badge>
                </div>
              </div>
            </CardContent>
          </Card>
        )}

        {/* 그린수소 및 바이오차 결과 표시 */}
        <Card className="mb-8 border-2 border-blue-300 bg-blue-50/30">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <TrendingUp className="h-5 w-5 text-blue-600" />
              📥 그린수소 및 바이오차 탭에서 저장된 결과
            </CardTitle>
            <p className="text-sm text-gray-600 mt-2">
              그린수소와 바이오차 탭에서 저장된 계산 결과가 여기에 반영됩니다
            </p>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              {/* 그린수소 결과 */}
              <div className="p-4 bg-white rounded-lg border-2 border-blue-200">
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

        {/* ① 오늘의 AI 결정 요약 */}
        {decision && (
          <Card className="mb-8 border-2 border-purple-300 bg-white">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Target className="h-5 w-5 text-purple-600" />
                🎯 AI Decision Summary
              </CardTitle>
              <p className="text-sm text-gray-600 mt-2">
                AI가 지금 왜 이 결정을 했는지 숫자로 보여주는 곳
              </p>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
                <div className={`p-6 rounded-lg border-2 ${decision.decision.sell > 0 ? 'border-purple-500 bg-purple-50' : 'border-gray-200 bg-gray-50'}`}>
                  <div className="flex items-center gap-2 mb-2">
                    <Zap className={`h-5 w-5 ${decision.decision.sell > 0 ? 'text-purple-600' : 'text-gray-400'}`} />
                    <span className="text-sm text-gray-600">전력 판매</span>
                  </div>
                  <div className={`text-3xl font-bold ${decision.decision.sell > 0 ? 'text-purple-600' : 'text-gray-400'}`}>
                    {(decision.decision.sell * 100).toFixed(0)}%
                  </div>
                </div>
                <div className={`p-6 rounded-lg border-2 ${decision.decision.hydrogen > 0 ? 'border-blue-500 bg-blue-50' : 'border-gray-200 bg-gray-50'}`}>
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
              <CardTitle>📊 Decision Score Comparison</CardTitle>
              <p className="text-sm text-gray-600 mt-2">
                AI가 고른 이유가 한 눈에 보입니다 (백만원 단위, 탄소 가중치 포함)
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
          <Card className="mb-8 border-l-4 border-l-orange-500 bg-orange-50/30">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <AlertCircle className="h-5 w-5 text-orange-600" />
                ⚠️ Decision Drivers
              </CardTitle>
              <p className="text-sm text-gray-600 mt-2">
                선택 불가 옵션 제거 및 결정 트리거
              </p>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {/* Reason Codes */}
                <div>
                  <h4 className="font-semibold text-gray-700 mb-3">결정 이유</h4>
                  <div className="flex flex-wrap gap-2">
                    {decision.reason_codes.map((code, index) => (
                      <Badge 
                        key={index}
                        className="bg-purple-100 text-purple-800 border-purple-300 px-3 py-1"
                      >
                        <CheckCircle className="h-3 w-3 mr-1 inline" />
                        {reasonCodeMap[code] || code}
                      </Badge>
                    ))}
                  </div>
                </div>
                
                {/* Constraints */}
                <div className="pt-4 border-t border-orange-200">
                  <h4 className="font-semibold text-gray-700 mb-3">제약 조건 체크</h4>
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                    <div className={`p-3 rounded-lg ${decision.scores.hydrogen === -Infinity ? 'bg-red-50 border border-red-200' : 'bg-green-50 border border-green-200'}`}>
                      <div className="flex items-center gap-2 mb-1">
                        {decision.scores.hydrogen === -Infinity ? (
                          <AlertCircle className="h-4 w-4 text-red-600" />
                        ) : (
                          <CheckCircle className="h-4 w-4 text-green-600" />
                        )}
                        <span className="text-sm font-medium">수소 저장 포화</span>
                      </div>
                      <span className={`text-xs ${decision.scores.hydrogen === -Infinity ? 'text-red-600' : 'text-green-600'}`}>
                        {decision.scores.hydrogen === -Infinity ? '불가능' : '가능'}
                      </span>
                    </div>
                    <div className={`p-3 rounded-lg ${decision.scores.biochar === -Infinity ? 'bg-red-50 border border-red-200' : 'bg-green-50 border border-green-200'}`}>
                      <div className="flex items-center gap-2 mb-1">
                        {decision.scores.biochar === -Infinity ? (
                          <AlertCircle className="h-4 w-4 text-red-600" />
                        ) : (
                          <CheckCircle className="h-4 w-4 text-green-600" />
                        )}
                        <span className="text-sm font-medium">바이오매스 가용</span>
                      </div>
                      <span className={`text-xs ${decision.scores.biochar === -Infinity ? 'text-red-600' : 'text-green-600'}`}>
                        {decision.scores.biochar === -Infinity ? '없음' : '충분'}
                      </span>
                    </div>
                    <div className={`p-3 rounded-lg ${decision.scores.storage === -Infinity ? 'bg-red-50 border border-red-200' : 'bg-green-50 border border-green-200'}`}>
                      <div className="flex items-center gap-2 mb-1">
                        {decision.scores.storage === -Infinity ? (
                          <AlertCircle className="h-4 w-4 text-red-600" />
                        ) : (
                          <CheckCircle className="h-4 w-4 text-green-600" />
                        )}
                        <span className="text-sm font-medium">배터리 저장 포화</span>
                      </div>
                      <span className={`text-xs ${decision.scores.storage === -Infinity ? 'text-red-600' : 'text-green-600'}`}>
                        {decision.scores.storage === -Infinity ? '불가능' : '가능'}
                      </span>
                    </div>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        )}

        {/* Optimization Agent 출력 값 */}
        {decision && (
          <Card className="mb-8 border-2 border-purple-300 bg-purple-50/30">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Brain className="h-5 w-5 text-purple-600" />
                Optimization Agent 출력 (고정 포맷)
              </CardTitle>
              <p className="text-sm text-gray-600 mt-2">
                설명은 절대 안 함 → Reporting Agent 몫
              </p>
            </CardHeader>
            <CardContent>
              <div className="bg-white p-6 rounded-lg border border-purple-200">
                <pre className="text-sm text-gray-800 whitespace-pre-wrap font-mono overflow-x-auto">
                  {JSON.stringify(decision, null, 2)}
                </pre>
              </div>
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  );
}
