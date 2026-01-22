# 한국전력거래소 API 연동 가이드

RE:SEED 플랫폼에 한국전력거래소의 실시간 전력 수급 현황 API를 연동하여 정확한 잉여 전력 계산을 수행하는 방법을 설명합니다.

## 1단계: 공공데이터포털 API 키 발급

### 1.1 회원가입 및 로그인
1. [공공데이터포털](https://www.data.go.kr/) 접속
2. 회원가입 (무료)
3. 로그인

### 1.2 API 신청
1. 검색창에 **"한국전력거래소_현재전력수급현황"** 또는 **"전력수급현황"** 검색
2. **"한국전력거래소_현재전력수급현황 조회서비스"** 선택
3. "활용신청" 클릭
4. 신청 정보 입력:
   - 활용목적: "재생에너지 잉여 전력 계산을 위한 실시간 전력 수요 데이터 활용"
   - 활용내용: "실시간 전력 수급 현황 데이터 수집 및 지역별 전력 수요 계산"
5. 승인 대기 (보통 1-2일 소요, 무료)

### 1.3 API 키 확인
1. 마이페이지 > "활용신청 현황" 이동
2. 승인된 서비스에서 **인증키(Decoding)** 복사
   - 예: `xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx`

## 2단계: 환경 변수 설정

### 2.1 `.env` 파일 생성/수정
프로젝트 루트 디렉토리에 `.env` 파일을 생성하거나 기존 파일을 엽니다.

```env
# 한국전력거래소 API
KEPCO_SERVICE_KEY=your_api_key_here
KEPCO_API_BASE_URL=http://apis.data.go.kr/B552552/ElctyPwrsplcPrcInfoService/getElctyPwrsplcPrcInfo
```

**참고**: 
- `KEPCO_SERVICE_KEY`: 공공데이터포털에서 발급받은 인증키 (Decoding 키 사용)
- `KEPCO_API_BASE_URL`: API 기본 URL (변경되지 않으면 기본값 사용 가능)

### 2.2 API 엔드포인트 정보

한국전력거래소 API는 다음과 같은 정보를 제공합니다:
- **현재 전력 수요** (MW)
- **현재 전력 공급** (MW)
- **예비율** (%)
- **최대 전력** (MW)

## 3단계: 기능 확인

### 3.1 실시간 전력 수요 자동 조회

API를 호출할 때 `current_demand` 파라미터를 생략하면 자동으로 한국전력거래소 API에서 실시간 전력 수요를 조회합니다.

**예시:**
```bash
# 풍력 발전 잉여 전력 계산 (실시간 전력 수요 자동 조회)
GET /api/v1/surplus/wind/강원도%20태백시?wind_speed=12.5

# 태양광 발전 잉여 전력 계산 (실시간 전력 수요 자동 조회)
GET /api/v1/surplus/solar/경기도%20안산시?irradiance=800&cloud_cover=0.2
```

### 3.2 지역별 전력 수요 매핑

시스템은 전국 전력 수요를 조회한 후, 지역별 비율을 적용하여 지역별 전력 수요를 계산합니다.

**지원 지역:**
- 수도권: 서울, 경기도, 인천
- 강원권: 강원도, 강원도 태백시, 강원도 춘천시, 강원도 원주시
- 충청권: 충청북도, 충청남도, 대전, 세종
- 전라권: 전라북도, 전라남도, 광주
- 경상권: 경상북도, 경상남도, 부산, 대구, 울산
- 제주권: 제주도, 제주

**지역 매칭 로직:**
1. 정확한 지역명 매칭 시도
2. 부분 매칭 시도 (예: "강원도 태백시" → "강원도" 매칭)
3. 매칭 실패 시 기본 비율 사용 (전국의 약 0.4%)

### 3.3 캐시 및 기본값 처리

**캐시 시스템:**
- 전력 수요 데이터는 **5분간 캐시**됩니다
- 동일한 요청 시 캐시된 데이터를 사용하여 API 호출을 최소화합니다

**기본값 처리:**
- API 호출 실패 시 기본값 사용 (전국 기준 약 75GW)
- 지역별 기본 비율 적용 (약 0.4%)

## 4단계: API 테스트

### 4.1 API 키 확인
```python
from app.domain.re100.services.kepco_api_service import KepcoAPIService

# 전국 전력 수요 조회
national_demand = KepcoAPIService.get_national_demand()
print(f"전국 전력 수요: {national_demand:.2f} MW")

# 지역별 전력 수요 조회
regional_demand = KepcoAPIService.get_regional_demand("서울")
print(f"서울 전력 수요: {regional_demand:.2f} MW")
```

### 4.2 잉여 전력 계산 API 테스트

**실시간 전력 수요 사용:**
```bash
curl "http://localhost:8000/api/v1/surplus/wind/강원도%20태백시?wind_speed=12.5&use_realtime_demand=true"
```

**수동 전력 수요 지정:**
```bash
curl "http://localhost:8000/api/v1/surplus/wind/강원도%20태백시?wind_speed=12.5&current_demand=300&use_realtime_demand=false"
```

## 5단계: 응답 데이터 확인

API 응답에는 `demand_source` 필드가 포함되어 전력 수요 데이터의 출처를 확인할 수 있습니다:

- `"realtime_api"`: 한국전력거래소 API에서 실시간 조회
- `"parameter"`: API 호출 시 제공된 파라미터 사용
- `"parameter_or_default"`: API 실패 시 기본값 사용

**응답 예시:**
```json
{
  "region": "강원도 태백시",
  "energy_type": "wind",
  "installed_capacity_mw": 50.0,
  "expected_generation_mw": 45.0,
  "current_demand_mw": 75.0,
  "demand_source": "realtime_api",
  "surplus_mw": 0.0,
  "surplus_duration_hours": 0.0,
  "is_curtailment_risk": false,
  "efficiency": 90.0,
  "saved_to_db": false,
  "report_id": null,
  "timestamp": "2024-01-15T14:30:00"
}
```

## 문제 해결

### API 키 오류
- **증상**: "KEPCO_SERVICE_KEY가 설정되지 않았습니다" 경고
- **해결**: `.env` 파일에 `KEPCO_SERVICE_KEY` 설정 확인

### API 호출 실패
- **증상**: "한국전력거래소 API 호출 실패" 에러
- **해결**: 
  1. 인터넷 연결 확인
  2. API 키 유효성 확인
  3. API 서비스 상태 확인 (공공데이터포털)
  4. 기본값으로 자동 대체되므로 기능은 정상 작동

### 지역 매칭 실패
- **증상**: "지역의 전력 수요 비율을 찾을 수 없습니다" 경고
- **해결**: 
  1. 지역명 확인 (정확한 지역명 사용)
  2. `kepco_api_service.py`의 `REGION_DEMAND_RATIO`에 지역 추가

## 참고 자료

- [공공데이터포털 - 한국전력거래소 API](https://www.data.go.kr/)
- [한국전력거래소 전력통계](https://www.kpx.or.kr/)
