'use client';

import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Sprout, Target, Lightbulb, Users, Code, Database, Cloud, Factory, TrendingUp } from 'lucide-react';

const techStack = [
  { 
    category: 'Frontend', 
    items: [
      'Next.js', 
      'React', 
      'TypeScript', 
      'Leaflet', 
      'Recharts', 
      'Zustand', 
      'React Query', 
      'Tailwind CSS', 
      'Lucide React'
    ] 
  },
  { 
    category: 'Backend & Gateway', 
    items: [
      'Spring Boot 4.0.1 + Java 21', 
      'Spring Security', 
      'AWS SDK for Timestream', 
      'Querydsl', 
      'Spring Data JPA', 
      'REDIS', 
      'Spring WebFlux', 
      'Jackson Datatype JSR310'
    ] 
  },
  { 
    category: 'AI', 
    items: [
      'FastAPI', 
      'Python', 
      'timm', 
      'PyTorch', 
      'ViT', 
      'RAG', 
      'Langchain', 
      'Llama', 
      'Ollama', 
      'Shapely', 
      'Numpy/Pandas', 
      'GeoPandas'
    ] 
  },
  { 
    category: 'DB & Infra', 
    items: [
      'PostgreSQL', 
      'Chroma DB', 
      'Neon DB', 
      'Upstash', 
      'Redis', 
      'Docker MiniKube', 
      'AWS (EC2, S3, ELASTIC)',
      'NCloud Kubernetes Service',
      'Jenkins',
      'Gradle'
    ] 
  },
];

const problems = [
  {
    title: '재생에너지 변동성',
    description: '재생에너지 변동성으로 인한 출력 제한·전력 손실 발생',
    icon: '⚡',
  },
  {
    title: '산업단지·데이터센터 전력 수요 급증',
    description: '산업단지와 데이터센터의 전력 수요가 급속히 증가하며 계통 부하 증가',
    icon: '🏭',
  },
  {
    title: '탄소배출권 가격 상승 + 내부 감축 한계',
    description: '탄소배출권 가격이 상승하는 가운데 기존 감축 방법의 한계 노출',
    icon: '📈',
  },
  {
    title: '폐기물·바이오매스 활용 저조',
    description: '음식물·가축분뇨·산림부산물 등 대량 바이오매스가 미활용 상태',
    icon: '🌾',
  },
  {
    title: '통합 관리 플랫폼 부재',
    description: '에너지·탄소 데이터를 통합적으로 관리하는 플랫폼 부재',
    icon: '🔌',
  },
];

const solutions = [
  {
    title: 'RE100 재생에너지 최적화',
    description: '실시간 모니터링 & AI 발전량 예측으로 출력제한 최소화',
    color: 'from-blue-500 to-cyan-500',
  },
  {
    title: 'Biochar CCUS',
    description: '바이오매스 → 바이오차 전환으로 탄소 영구 저장',
    color: 'from-green-500 to-emerald-500',
  },
  {
    title: 'Green H₂ 생산',
    description: '잉여전력 → 그린수소 전환으로 에너지 저장',
    color: 'from-hydrogen-500 to-blue-400',
  },
  {
    title: 'AI 통합 최적화',
    description: '재생에너지·수소·CCUS·산업 에너지 소비 통합 최적화',
    color: 'from-purple-500 to-pink-500',
  },
];

const features = [
  {
    icon: <Target className="h-8 w-8 text-seed-500" />,
    title: 'AI 기반 에너지·탄소 운영체계(OS)',
    description: '단일 설비가 아닌 전체 시스템을 통합 최적화하는 운영 플랫폼',
  },
  {
    icon: <Lightbulb className="h-8 w-8 text-yellow-500" />,
    title: 'AI 최적화 엔진',
    description: '머신러닝 기반 실시간 스케줄링 & LCA 분석',
  },
  {
    icon: <Database className="h-8 w-8 text-blue-500" />,
    title: '통합 데이터 관리',
    description: '에너지·탄소 데이터를 통합적으로 관리·분석',
  },
  {
    icon: <Cloud className="h-8 w-8 text-purple-500" />,
    title: '실시간 대시보드',
    description: '모든 시스템 통합 모니터링 & 알림',
  },
];

export default function AboutPage() {
  return (
    <div className="min-h-screen bg-gradient-to-br from-seed-50 via-white to-hydrogen-50">
      <div className="container mx-auto px-4 py-8">
        {/* Hero Section */}
        <div className="text-center mb-16">
          <div className="flex justify-center mb-6">
            <Sprout className="h-20 w-20 text-seed-500 animate-leaf-sway" />
          </div>
          <h1 className="text-5xl font-bold mb-4">
            <span className="bg-gradient-to-r from-seed-600 to-hydrogen-500 bg-clip-text text-transparent">
              RE:SEED
            </span>
          </h1>
          <p className="text-2xl text-gray-700 font-semibold mb-4">
            AI 기반 에너지·탄소 통합 최적화 플랫폼
          </p>
          <p className="text-lg text-gray-600 max-w-4xl mx-auto leading-relaxed mb-6">
            <strong>국내 고재생에너지·고산업 밀집 지역 전반에 적용 가능한</strong>
            <br />
            재생에너지·수소·CCUS·산업 에너지 소비를 통합 최적화하는<br />
            AI 기반 에너지·탄소 운영 플랫폼
          </p>
          <div className="inline-block px-6 py-3 bg-purple-100 text-purple-800 rounded-lg font-medium mt-4">
            ✅ 단일 설비 솔루션이 아닌 통합 운영체계(OS)
          </div>
        </div>

        {/* National Problem Section */}
        <section className="mb-16">
          <h2 className="text-3xl font-bold text-gray-800 mb-4 text-center">
            대한민국이 직면한 문제
          </h2>
          <p className="text-center text-gray-600 mb-8 max-w-3xl mx-auto">
            대한민국은 재생에너지 확대, 산업단지 전력 수요 증가,
            탄소배출권 비용 상승이라는 삼중 압력에 직면해 있습니다.
          </p>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {problems.map((problem, idx) => (
              <Card key={idx} className="hover:shadow-lg transition-shadow">
                <CardContent className="p-6">
                  <div className="text-4xl mb-4">{problem.icon}</div>
                  <h3 className="text-xl font-bold text-gray-900 mb-2">{problem.title}</h3>
                  <p className="text-gray-600">{problem.description}</p>
                </CardContent>
              </Card>
            ))}
          </div>
        </section>

        {/* Solution Section */}
        <section className="mb-16">
          <h2 className="text-3xl font-bold text-gray-800 mb-8 text-center">
            RE:SEED 통합 솔루션
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            {solutions.map((solution, idx) => (
              <Card key={idx} className="hover:shadow-xl transition-all duration-300 overflow-hidden">
                <div className={`h-2 bg-gradient-to-r ${solution.color}`}></div>
                <CardContent className="p-6">
                  <h3 className="text-lg font-bold text-gray-900 mb-3">{solution.title}</h3>
                  <p className="text-sm text-gray-600">{solution.description}</p>
                </CardContent>
              </Card>
            ))}
          </div>
        </section>

        {/* Features Section */}
        <section className="mb-16">
          <h2 className="text-3xl font-bold text-gray-800 mb-8 text-center">
            핵심 기능
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {features.map((feature, idx) => (
              <Card key={idx} className="hover:shadow-lg transition-shadow">
                <CardContent className="p-6 flex items-start space-x-4">
                  <div className="flex-shrink-0">{feature.icon}</div>
                  <div>
                    <h3 className="text-lg font-bold text-gray-900 mb-2">{feature.title}</h3>
                    <p className="text-gray-600">{feature.description}</p>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        </section>

        {/* System Architecture */}
        <section className="mb-16">
          <h2 className="text-3xl font-bold text-gray-800 mb-8 text-center">
            시스템 구조
          </h2>
          <Card>
            <CardContent className="p-8">
              <div className="flex flex-col items-center space-y-6">
                {/* Layer 1: Data Sources */}
                <div className="w-full">
                  <h3 className="text-center font-bold text-gray-700 mb-4">데이터 수집</h3>
                  <div className="flex justify-center space-x-4 flex-wrap gap-2">
                    <div className="px-4 py-2 bg-blue-100 rounded-lg text-sm font-medium">기상청 API</div>
                    <div className="px-4 py-2 bg-blue-100 rounded-lg text-sm font-medium">NASA 위성</div>
                    <div className="px-4 py-2 bg-blue-100 rounded-lg text-sm font-medium">JAXA EO</div>
                    <div className="px-4 py-2 bg-blue-100 rounded-lg text-sm font-medium">에너지공단</div>
                    <div className="px-4 py-2 bg-blue-100 rounded-lg text-sm font-medium">산업단지 데이터</div>
                  </div>
                </div>

                <div className="text-gray-400">↓</div>

                {/* Layer 2: AI Processing */}
                <div className="w-full">
                  <h3 className="text-center font-bold text-gray-700 mb-4">AI 처리</h3>
                  <div className="flex justify-center space-x-4 flex-wrap gap-2">
                    <div className="px-4 py-2 bg-purple-100 rounded-lg text-sm font-medium">발전량 예측</div>
                    <div className="px-4 py-2 bg-purple-100 rounded-lg text-sm font-medium">최적화 알고리즘</div>
                    <div className="px-4 py-2 bg-purple-100 rounded-lg text-sm font-medium">LCA 분석</div>
                    <div className="px-4 py-2 bg-purple-100 rounded-lg text-sm font-medium">탄소 배출 분석</div>
                  </div>
                </div>

                <div className="text-gray-400">↓</div>

                {/* Layer 3: Applications */}
                <div className="w-full">
                  <h3 className="text-center font-bold text-gray-700 mb-4">통합 플랫폼</h3>
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                    <div className="p-4 bg-gradient-to-br from-hydrogen-100 to-blue-100 rounded-lg text-center">
                      <div className="font-bold text-sm mb-1">RE100</div>
                      <div className="text-xs text-gray-600">재생에너지</div>
                    </div>
                    <div className="p-4 bg-gradient-to-br from-seed-100 to-green-100 rounded-lg text-center">
                      <div className="font-bold text-sm mb-1">Biochar</div>
                      <div className="text-xs text-gray-600">탄소저장</div>
                    </div>
                    <div className="p-4 bg-gradient-to-br from-blue-100 to-cyan-100 rounded-lg text-center">
                      <div className="font-bold text-sm mb-1">Green H₂</div>
                      <div className="text-xs text-gray-600">수소생산</div>
                    </div>
                    <div className="p-4 bg-gradient-to-br from-orange-100 to-red-100 rounded-lg text-center">
                      <div className="font-bold text-sm mb-1">Flood Risk</div>
                      <div className="text-xs text-gray-600">위험분석</div>
                    </div>
                  </div>
                </div>

                <div className="text-gray-400">↓</div>

                {/* Layer 4: Outcome */}
                <div className="px-8 py-4 bg-gradient-to-r from-seed-500 to-hydrogen-500 rounded-lg text-white text-center">
                  <div className="font-bold text-lg">에너지·탄소 통합 최적화 달성</div>
                  <div className="text-sm mt-1">재생에너지·수소·CCUS·산업 에너지 소비 통합 운영</div>
                </div>
              </div>
            </CardContent>
          </Card>
        </section>

        {/* Tech Stack */}
        <section className="mb-16">
          <h2 className="text-3xl font-bold text-gray-800 mb-8 text-center">
            RE:SEED 종합 기술스택
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            {techStack.map((stack, idx) => (
              <Card key={idx} className="hover:shadow-lg transition-shadow">
                <CardHeader>
                  <CardTitle className="text-lg flex items-center">
                    <Code className="h-5 w-5 mr-2 text-seed-600" />
                    {stack.category}
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <ul className="space-y-2">
                    {stack.items.map((item, i) => (
                      <li key={i} className="text-sm text-gray-700 flex items-start">
                        <span className="w-2 h-2 bg-seed-500 rounded-full mr-2 mt-2 flex-shrink-0"></span>
                        <span className="flex-1">{item}</span>
                      </li>
                    ))}
                  </ul>
                </CardContent>
              </Card>
            ))}
          </div>
        </section>

        {/* 외부 감축 포트폴리오 */}
        <section className="mb-16">
          <h2 className="text-3xl font-bold text-gray-800 mb-8 text-center">
            RE:Seed 기반 외부 감축 포트폴리오
          </h2>
          <Card className="bg-gradient-to-br from-green-50 via-white to-blue-50 border-2 border-green-300">
            <CardContent className="p-8">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-6">
                <div className="p-6 bg-white rounded-lg border-2 border-green-200 shadow-md">
                  <div className="text-4xl mb-4">🌾</div>
                  <h3 className="text-xl font-bold text-gray-900 mb-3">폐기물·바이오매스 → 바이오차</h3>
                  <p className="text-gray-700 mb-2">영구 탄소 제거</p>
                  <div className="text-sm text-gray-600">
                    음식물·가축분뇨·산림부산물을 바이오차로 전환하여 탄소를 영구 저장
                  </div>
                </div>
                <div className="p-6 bg-white rounded-lg border-2 border-blue-200 shadow-md">
                  <div className="text-4xl mb-4">⚡</div>
                  <h3 className="text-xl font-bold text-gray-900 mb-3">재생에너지 잉여 → 그린수소 생산</h3>
                  <p className="text-gray-700 mb-2">에너지 저장 및 탄소 감축</p>
                  <div className="text-sm text-gray-600">
                    잉여 재생에너지를 그린수소로 전환하여 산업에 공급
                  </div>
                </div>
                <div className="p-6 bg-white rounded-lg border-2 border-purple-200 shadow-md">
                  <div className="text-4xl mb-4">🏭</div>
                  <h3 className="text-xl font-bold text-gray-900 mb-3">산업 연계</h3>
                  <ul className="text-gray-700 space-y-2 text-sm">
                    <li>• 수소 공급</li>
                    <li>• 탄소배출권 확보</li>
                    <li>• Scope 3 감축 기여</li>
                  </ul>
                </div>
              </div>
              <div className="text-center p-6 bg-gradient-to-r from-green-500 to-blue-500 rounded-lg text-white">
                <div className="text-2xl font-bold mb-2">연간 수만 톤 단위 Carbon Removal 확보 가능</div>
                <div className="text-sm opacity-90">
                  RE:Seed 플랫폼을 통해 대규모 탄소 제거 포트폴리오 구축
                </div>
              </div>
            </CardContent>
          </Card>
        </section>

        {/* MRV & 배출권 관점 */}
        <section className="mb-16">
          <h2 className="text-3xl font-bold text-gray-800 mb-8 text-center">
            MRV & 배출권 관점
          </h2>
          <Card className="border-2 border-purple-300 bg-purple-50/30">
            <CardContent className="p-8">
              <div className="mb-6">
                <h3 className="text-2xl font-bold text-gray-900 mb-4 text-center">
                  자동 MRV 시스템 관리
                </h3>
                <p className="text-center text-gray-700 mb-6">
                  RE:Seed는 다음 항목들을 자동 MRV 시스템으로 관리하여<br />
                  국내 ETS, 글로벌 Carbon Removal 인증, 내부 ESG 보고까지 한 번에 대응 가능합니다.
                </p>
              </div>
              
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
                <div className="p-5 bg-white rounded-lg border border-green-300 shadow-sm">
                  <div className="text-3xl mb-3 text-center">📊</div>
                  <h4 className="font-bold text-gray-900 mb-2 text-center">바이오차 생산량</h4>
                  <p className="text-sm text-gray-600 text-center">실시간 모니터링 및 자동 기록</p>
                </div>
                <div className="p-5 bg-white rounded-lg border border-green-300 shadow-sm">
                  <div className="text-3xl mb-3 text-center">🌱</div>
                  <h4 className="font-bold text-gray-900 mb-2 text-center">토양 환원량</h4>
                  <p className="text-sm text-gray-600 text-center">바이오차 토양 적용량 추적</p>
                </div>
                <div className="p-5 bg-white rounded-lg border border-blue-300 shadow-sm">
                  <div className="text-3xl mb-3 text-center">💧</div>
                  <h4 className="font-bold text-gray-900 mb-2 text-center">수소 생산·사용량</h4>
                  <p className="text-sm text-gray-600 text-center">그린수소 생산 및 공급량 관리</p>
                </div>
                <div className="p-5 bg-white rounded-lg border border-green-300 shadow-sm">
                  <div className="text-3xl mb-3 text-center">🌍</div>
                  <h4 className="font-bold text-gray-900 mb-2 text-center">CO₂ 제거량</h4>
                  <p className="text-sm text-gray-600 text-center">탄소 제거 및 감축량 정량화</p>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mt-8">
                <Card className="bg-gradient-to-br from-blue-50 to-blue-100 border-2 border-blue-300">
                  <CardContent className="p-6 text-center">
                    <div className="text-4xl mb-3">🇰🇷</div>
                    <h4 className="font-bold text-gray-900 mb-2">국내 ETS</h4>
                    <p className="text-sm text-gray-700">
                      한국 배출권거래제(K-ETS) 기준에 맞는 데이터 자동 생성
                    </p>
                  </CardContent>
                </Card>
                <Card className="bg-gradient-to-br from-green-50 to-green-100 border-2 border-green-300">
                  <CardContent className="p-6 text-center">
                    <div className="text-4xl mb-3">🌐</div>
                    <h4 className="font-bold text-gray-900 mb-2">글로벌 Carbon Removal 인증</h4>
                    <p className="text-sm text-gray-700">
                      Puro.earth, Verra 등 국제 인증 기준 준수 데이터 제공
                    </p>
                  </CardContent>
                </Card>
                <Card className="bg-gradient-to-br from-purple-50 to-purple-100 border-2 border-purple-300">
                  <CardContent className="p-6 text-center">
                    <div className="text-4xl mb-3">📋</div>
                    <h4 className="font-bold text-gray-900 mb-2">내부 ESG 보고</h4>
                    <p className="text-sm text-gray-700">
                      기업 ESG 보고서 작성에 필요한 데이터 자동 정리
                    </p>
                  </CardContent>
                </Card>
              </div>

              <div className="mt-8 p-6 bg-gradient-to-r from-purple-500 to-green-500 rounded-lg text-white text-center">
                <div className="text-xl font-bold mb-2">
                  한 번에 대응 가능한 통합 MRV 시스템
                </div>
                <div className="text-sm opacity-90">
                  모든 탄소 관련 데이터를 자동으로 수집·검증·보고하여<br />
                  다양한 인증 및 보고 요구사항을 효율적으로 충족
                </div>
              </div>
            </CardContent>
          </Card>
        </section>

        {/* Impact Stats */}
        <section className="mb-16">
          <h2 className="text-3xl font-bold text-gray-800 mb-8 text-center">
            예상 효과 (전국 적용시)
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <Card className="bg-gradient-to-br from-green-50 to-seed-50">
              <CardContent className="p-8 text-center">
                <div className="text-4xl font-bold text-seed-600 mb-2">-35%</div>
                <div className="text-gray-700 font-medium">출력제한 감소</div>
                <div className="text-sm text-gray-600 mt-2">연간 수백억원 손실 방지</div>
              </CardContent>
            </Card>
            <Card className="bg-gradient-to-br from-blue-50 to-hydrogen-50">
              <CardContent className="p-8 text-center">
                <div className="text-4xl font-bold text-hydrogen-600 mb-2">+120톤</div>
                <div className="text-gray-700 font-medium">일일 CO₂ 감축</div>
                <div className="text-sm text-gray-600 mt-2">지역별 확장 가능</div>
              </CardContent>
            </Card>
            <Card className="bg-gradient-to-br from-purple-50 to-pink-50">
              <CardContent className="p-8 text-center">
                <div className="text-4xl font-bold text-purple-600 mb-2">100%</div>
                <div className="text-gray-700 font-medium">바이오매스 활용</div>
                <div className="text-sm text-gray-600 mt-2">폐기물 → 자원화</div>
              </CardContent>
            </Card>
          </div>
        </section>

        {/* Contact */}
        <section className="text-center">
          <Card className="bg-gradient-to-r from-seed-500 to-hydrogen-500 text-white">
            <CardContent className="p-8">
              <h2 className="text-2xl font-bold mb-4">함께 만드는 탄소중립 대한민국</h2>
              <p className="mb-6">RE:SEED 플랫폼으로 지속가능한 미래를 실현합니다</p>
              <div className="flex justify-center space-x-4">
                <div className="px-6 py-3 bg-white text-seed-600 rounded-lg font-medium">
                  프로젝트 문의
                </div>
                <div className="px-6 py-3 bg-white/20 backdrop-blur rounded-lg font-medium">
                  데모 요청
                </div>
              </div>
            </CardContent>
          </Card>
        </section>
      </div>
    </div>
  );
}
