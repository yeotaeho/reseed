# Seoeunjin.com 통합 API 서버

RE100, Green H2, Biochar, AI Orchestration 모든 도메인을 통합한 FastAPI 서버입니다.

## 아키텍처

```
app/
├── main.py                 # 통합 서버 진입점
├── api/                    # API 라우터
│   └── v1/
│       ├── report_router.py   # RE100 API
│       ├── h2_router.py        # Green H2 API
│       └── carbon_router.py    # Biochar API
└── domain/                 # 도메인별 비즈니스 로직
    ├── re100.seoeunjin.com/       # RE100 도메인
    │   ├── bases/                  # DB 연결 설정
    │   ├── enums/                  # 권역 코드
    │   ├── models/                 # ORM 모델
    │   ├── repository/             # DB 작업
    │   └── services/               # 스케줄러
    ├── greenh2.seoeunjin.com/     # Green H2 도메인
    ├── biochar.seoeunjin.com/     # Biochar 도메인
    └── ai.seoeunjin.com/          # AI Orchestration 도메인
```

## 설치 및 실행

### 1. 의존성 설치

```bash
# 프로젝트 루트에서
pip install -r requirements.txt
```

### 2. 환경 변수 설정

프로젝트 루트의 `.env` 파일에 다음을 설정:

```env
NEON_DATABASE_URL=postgresql://user:password@host.neon.tech/dbname?sslmode=require
```

### 3. 서버 실행

```bash
# 프로젝트 루트에서
python app/main.py

# 또는 uvicorn으로 직접 실행
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

## API 엔드포인트

### RE100 (재생에너지)
- `POST /api/v1/reports/energy/update` - 데이터 업데이트 (스케줄러)
- `POST /api/v1/reports/energy` - 즉시 저장
- `GET /api/v1/reports/energy` - 리포트 조회

### Green H2 (그린수소)
- `POST /api/v1/h2/market/update` - 데이터 업데이트 (스케줄러)
- `POST /api/v1/h2/market/save` - 즉시 저장
- `GET /api/v1/h2/market` - 지표 조회

### Biochar (바이오차)
- `POST /api/v1/carbon/market/update` - 데이터 업데이트 (스케줄러)
- `POST /api/v1/carbon/market/save` - 즉시 저장
- `GET /api/v1/carbon/market` - 지표 조회

### 헬스 체크
- `GET /` - 서버 상태 및 서비스 목록
- `GET /health` - 헬스 체크 (스케줄러 상태 포함)

## 스케줄러 동작 방식

1. **프론트엔드 → 백엔드**: `/update` 엔드포인트로 데이터 전송
2. **백엔드 저장**: 스케줄러가 최신 데이터를 메모리에 보관
3. **자동 저장**: 10분마다 자동으로 DB에 저장

## 포트 구성

- **통합 서버**: `8000` (모든 도메인)
  - 기존의 개별 포트 대신 단일 포트로 통합

## 데이터베이스

NeonDB (PostgreSQL)를 사용하며, 각 도메인별로 별도 테이블:
- `energy_status` (RE100)
- `h2_market_indicators` (Green H2)
- `carbon_market_indicators` (Biochar)

## 로깅

서버 시작 시 로그 출력 예시:
```
🚀 통합 API 서버 시작
  ✓ RE100 스케줄러 활성화 (10분 간격)
  ✓ Green H2 스케줄러 활성화 (10분 간격)
  ✓ Biochar 스케줄러 활성화 (10분 간격)
✅ 모든 서비스 준비 완료
```

## 프론트엔드 연동

Next.js 프론트엔드에서 사용 시:

```typescript
// .env.local 또는 .env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

```typescript
// API 호출 예시
const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/v1/reports/energy/update`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    region_name: '수도권',
    surplus_power_mw: 150.5,
    predicted_duration_hours: 6
  })
});
```

## 개발 모드

```bash
# 자동 재시작 활성화
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## 문제 해결

### Import 오류
- 도메인 폴더에 점(.)이 포함되어 있어 `sys.path`를 통해 경로 해결
- 각 라우터와 메인 파일에서 동적으로 경로 추가

### 스케줄러 미작동
- 로그에서 "스케줄러가 초기화되지 않았습니다" 오류 확인
- `lifespan` 함수에서 스케줄러 시작 확인

