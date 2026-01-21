# 기상청 API 연동 가이드

## 1단계: 공공데이터포털 API 키 발급

### 1.1 회원가입 및 로그인
1. [공공데이터포털](https://www.data.go.kr/) 접속
2. 회원가입 (무료)
3. 로그인

### 1.2 API 신청
1. 검색창에 "기상청_단기예보" 검색
2. **"기상청_단기예보 ((구)_동네예보) 조회서비스"** 선택
3. "활용신청" 클릭
4. 신청 정보 입력:
   - 활용목적: "재생에너지 발전량 예측을 위한 기상 데이터 활용"
   - 활용내용: "실시간 기상 데이터 수집 및 예보 정보 활용"
5. 승인 대기 (보통 1-2일 소요, 무료)

### 1.3 API 키 확인
1. 마이페이지 > "활용신청 현황" 이동
2. 승인된 서비스에서 **인증키(Decoding)** 복사
   - 예: `xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx`

## 2단계: 환경 변수 설정

### 2.1 `.env.local` 파일 생성
프로젝트 루트에 `.env.local` 파일 생성:

```env
# 기상청 API
NEXT_PUBLIC_KMA_SERVICE_KEY=your_api_key_here
NEXT_PUBLIC_KMA_BASE_URL=http://apis.data.go.kr/1360000/VilageFcstInfoService_2.0

# 지역 코드 (예: 서울)
NEXT_PUBLIC_KMA_NX=60
NEXT_PUBLIC_KMA_NY=127
```

### 2.2 지역 코드 찾기
- [기상청 격자 좌표 변환기](https://www.weather.go.kr/w/index.do) 사용
- 또는 아래 링크에서 확인: https://www.data.go.kr/tcs/dss/selectApiDataDetailView.do?publicDataPk=15084084

주요 지역 코드 예시:
- 서울: nx=60, ny=127
- 부산: nx=98, ny=76
- 제주: nx=52, ny=38

## 3단계: API 서비스 구현

`src/lib/services/weatherApi.ts` 파일을 생성하여 API 호출 로직 구현

## 4단계: 통합

기존 `energyStore.ts`와 `renewable-energy/page.tsx`에 통합

## API 엔드포인트 정보

### 단기예보 조회
- **URL**: `http://apis.data.go.kr/1360000/VilageFcstInfoService_2.0/getVilageFcst`
- **Method**: GET
- **필수 파라미터**:
  - `serviceKey`: 인증키
  - `pageNo`: 페이지 번호 (1)
  - `numOfRows`: 한 페이지 결과 수 (100)
  - `dataType`: 응답 타입 (JSON)
  - `base_date`: 발표일자 (YYYYMMDD)
  - `base_time`: 발표시각 (HHmm, 0200, 0500, 0800, 1100, 1400, 1700, 2000, 2300)
  - `nx`: 예보지점 X 좌표
  - `ny`: 예보지점 Y 좌표

### 응답 데이터 항목
- `TMP`: 기온 (℃)
- `REH`: 습도 (%)
- `SKY`: 하늘상태 (1:맑음, 3:구름많음, 4:흐림)
- `PTY`: 강수형태 (0:없음, 1:비, 2:비/눈, 3:눈, 4:소나기)
- `POP`: 강수확률 (%)
- `WSD`: 풍속 (m/s)
- `VEC`: 풍향 (deg)

## 참고 자료
- [공공데이터포털 API 가이드](https://www.data.go.kr/tcs/dss/selectApiDataDetailView.do?publicDataPk=15084084)
- [기상청 API 명세서](https://www.data.go.kr/tcs/dss/selectFileDataDetailView.do?publicDataPk=15084084)
