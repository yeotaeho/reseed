# 기상청 API 테스트 가이드

## 1단계: 환경 변수 확인

`.env.local` 파일이 프로젝트 루트에 있고 다음 내용이 포함되어 있는지 확인하세요:

```env
NEXT_PUBLIC_KMA_SERVICE_KEY=발급받은_API_키
NEXT_PUBLIC_KMA_BASE_URL=http://apis.data.go.kr/1360000/VilageFcstInfoService_2.0
NEXT_PUBLIC_KMA_NX=60
NEXT_PUBLIC_KMA_NY=127
```

## 2단계: 개발 서버 재시작

**중요**: `.env.local` 파일을 수정한 후에는 반드시 개발 서버를 재시작해야 합니다.

```bash
# 현재 실행 중인 서버 중지 (Ctrl + C)
# 그 다음 다시 시작
npm run dev
```

## 3단계: 브라우저 콘솔 확인

1. 브라우저에서 재생에너지 탭으로 이동
2. 개발자 도구 열기 (F12)
3. Console 탭 확인
4. 다음 메시지들을 확인하세요:

### ✅ API가 정상 작동하는 경우:
```
🌤️ 기상청 API 호출 시작...
📡 API 요청: { baseDate: '20240119', baseTime: '1400', nx: 60, ny: 127 }
✅ 기상청 API 응답 성공: { totalCount: 100, itemsCount: 100 }
📊 파싱된 기상 데이터: { windSpeed: 2.5, solarIrradiance: 850, ... }
```

### ❌ API 키가 없는 경우:
```
⚠️ 기상청 API 키가 설정되지 않았습니다. Mock 데이터를 사용합니다.
```

### ❌ API 오류가 발생하는 경우:
```
❌ 기상청 API 오류: (오류코드): 오류메시지
❌ 기상청 API 호출 실패: { message: '...', ... }
```

## 4단계: UI에서 확인

재생에너지 탭에서:

1. **"현재 기상 (실시간)"** 버튼이 선택되어 있는지 확인
2. **기상 관측 데이터** 섹션에서:
   - "정보출처: 기상청 단기예보 API (실시간)" 표시 확인
   - 실제 기온, 풍속 등이 표시되는지 확인
3. **실시간 모니터링** 배지가 표시되는지 확인

## 5단계: 일반적인 문제 해결

### 문제 1: API 키가 인식되지 않음
- **해결**: 개발 서버 재시작 확인
- `.env.local` 파일이 프로젝트 루트에 있는지 확인
- 파일 이름이 정확히 `.env.local`인지 확인 (`.env.local.txt` 아님)

### 문제 2: "SERVICE_KEY_IS_NOT_REGISTERED" 오류
- **원인**: API 키가 잘못되었거나 아직 승인되지 않음
- **해결**: 
  - 공공데이터포털에서 API 키가 승인되었는지 확인
  - 인증키(Decoding)를 사용하는지 확인 (Encoding 아님)

### 문제 3: "NO_DATA" 오류
- **원인**: 해당 시간대에 데이터가 없음
- **해결**: 
  - 기상청은 3시간마다 예보 발표 (02, 05, 08, 11, 14, 17, 20, 23시)
  - 발표 시간 직후에 다시 시도

### 문제 4: CORS 오류
- **원인**: 브라우저에서 직접 API 호출 시 발생
- **해결**: Next.js API Route를 통해 프록시 설정 (필요시)

## 6단계: API 직접 테스트 (선택사항)

브라우저에서 다음 URL로 직접 테스트할 수 있습니다:

```
http://apis.data.go.kr/1360000/VilageFcstInfoService_2.0/getVilageFcst?
serviceKey=YOUR_API_KEY&
pageNo=1&
numOfRows=10&
dataType=JSON&
base_date=20240119&
base_time=1400&
nx=60&
ny=127
```

`YOUR_API_KEY`를 실제 API 키로 교체하세요.

## 참고사항

- 기상청 API는 무료이지만 일일 호출 제한이 있을 수 있습니다
- API 응답은 약 1-2초 소요될 수 있습니다
- 실시간 업데이트는 30초마다 자동으로 실행됩니다
- API가 실패하면 자동으로 Mock 데이터로 전환됩니다
