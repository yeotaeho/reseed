# RE100 도메인 계산 로직 개선 사항

## 개요

재생에너지 계산 로직의 정확도를 향상시키기 위해 다음 세 가지 주요 개선을 완료했습니다:

1. **잉여 지속 시간 추정**: 기상 예보 API 통합
2. **지역별 위도**: 지역별 실제 위도 데이터 적용
3. **구름량 영향**: 세밀한 계산 로직 구현

## 1. 기상청 API 통합

### 1.1 새로운 서비스: `weather_api_service.py`

기상청 단기예보 API를 활용하여 실시간 기상 데이터를 조회하는 서비스를 추가했습니다.

**주요 기능**:
- 지역별 기상청 격자 좌표 자동 조회
- 실시간 풍속, 하늘상태, 강수형태 조회
- 6시간 예보 데이터 활용
- 잉여 지속 시간 추정 (기상 예보 기반)

**API 엔드포인트**:
- 기상청 단기예보 API: `http://apis.data.go.kr/1360000/VilageFcstInfoService_2.0/getVilageFcst`

**환경 변수 설정** (`.env` 파일):
```env
# 기상청 API (프론트엔드와 백엔드 공유 - NEXT_PUBLIC_ 접두사 사용)
NEXT_PUBLIC_KMA_BASE_URL=http://apis.data.go.kr/1360000/VilageFcstInfoService_2.0
NEXT_PUBLIC_KMA_SERVICE_KEY=your_api_key_here

# 하위 호환성 (기존 변수명도 지원)
# KMA_API_BASE_URL=http://apis.data.go.kr/1360000/VilageFcstInfoService_2.0
# KMA_SERVICE_KEY=your_api_key_here
```

### 1.2 잉여 지속 시간 추정 개선

**이전**: 고정된 시간값 사용 (3시간, 2시간, 1시간)
```python
# 단순화된 모델
if wind_speed >= RATED_SPEED:
    duration_hours = 3.0
elif wind_speed >= 8.0:
    duration_hours = 2.0
else:
    duration_hours = 1.0
```

**개선 후**: 기상 예보 API 기반 동적 추정
```python
# 기상 예보 기반 추정
duration_hours = weather_api.estimate_surplus_duration(
    region=region,
    energy_type="wind",
    current_wind_speed=wind_speed,
    forecast_hours=6
)
```

**개선 효과**:
- 풍력: 예보 데이터에서 풍속이 유지되는 시간을 정확히 계산
- 태양광: 하늘상태와 강수형태를 고려한 지속 시간 추정
- API 실패 시 기존 모델로 자동 폴백

## 2. 지역별 위도 데이터 적용

### 2.1 지역별 위도 매핑 추가

`config.py`에 주요 지역의 실제 위도 데이터를 추가했습니다.

**주요 지역 위도 예시**:
- 서울: 37.5665°
- 부산: 35.1796°
- 대구: 35.8714°
- 제주: 33.4996°
- 강원도 태백시: 37.1641°

**전체 지역**: 약 50개 이상의 주요 지역 위도 데이터 포함

### 2.2 태양 고도각 계산 개선

**이전**: 모든 지역에 서울 위도(37.5°) 고정 사용
```python
def calculate_sun_angle(hour: int, latitude: float = 37.5):
    # 서울 위도 고정
```

**개선 후**: 지역별 실제 위도 자동 조회
```python
def calculate_sun_angle(hour: int, latitude: float = None, region: str = None):
    if latitude is None:
        if region:
            latitude = REGION_LATITUDE.get(region, None)
            # 부분 매칭도 지원
    if latitude is None:
        latitude = SOLAR_DEFAULT_LATITUDE  # 폴백
```

**개선 효과**:
- 지역별 정확한 태양 고도각 계산
- 위도 차이에 따른 일사량 차이 반영
- 제주도(33.5°)와 서울(37.5°) 간 약 4° 차이로 인한 정확도 향상

## 3. 구름량 영향 계산 개선

### 3.1 세밀한 구름량 계산

**이전**: 단순 계수 사용
```python
cloud_factor = 1.0 - (cloud_cover * 0.7)  # 구름 70% 영향
```

**개선 후**: 기상청 하늘상태 코드 기반 세밀한 계산
```python
# 하늘상태별 감소율
if sky_code == 1:  # 맑음
    sky_reduction = 0.0
elif sky_code == 3:  # 구름많음
    sky_reduction = 0.3  # 30% 감소
elif sky_code == 4:  # 흐림
    sky_reduction = 0.6  # 60% 감소

# 강수형태별 추가 감소
if pty_code == 1:  # 비
    precip_reduction = 0.5  # 50% 추가 감소
elif pty_code == 3:  # 눈
    precip_reduction = 0.7  # 70% 추가 감소
```

### 3.2 설정 가능한 감소율

`config.py`에서 각 조건별 감소율을 환경 변수로 설정 가능:

```env
# 하늘상태별 감소율
RE100_SKY_CLEAR_REDUCTION=0.0      # 맑음
RE100_SKY_CLOUDY_REDUCTION=0.3     # 구름많음
RE100_SKY_OVERCAST_REDUCTION=0.6   # 흐림

# 강수형태별 감소율
RE100_PRECIP_RAIN_REDUCTION=0.5    # 비
RE100_PRECIP_SNOW_REDUCTION=0.7    # 눈
RE100_PRECIP_SLEET_REDUCTION=0.6   # 비/눈
RE100_PRECIP_SHOWER_REDUCTION=0.4  # 소나기
```

**개선 효과**:
- 하늘상태와 강수형태를 구분하여 정확한 일사량 감소 계산
- 맑음/구름많음/흐림에 따른 차등 적용
- 비, 눈 등 강수형태에 따른 추가 감소 반영

## 4. 통합 개선 효과

### 4.1 계산 정확도 향상

**이전**: ±20-30% 오차 범위
**개선 후**: ±10-15% 오차 범위 예상 (기상 예보 API 사용 시)

### 4.2 주요 개선 사항

1. **실시간 기상 데이터 반영**: 고정값 대신 실제 기상 예보 활용
2. **지역별 정확도 향상**: 지역별 위도 적용으로 태양 고도각 계산 정확도 향상
3. **세밀한 기상 조건 반영**: 하늘상태, 강수형태를 구분하여 계산

### 4.3 하위 호환성

- 기상 예보 API 실패 시 기존 모델로 자동 폴백
- `cloud_cover` 파라미터는 여전히 지원 (하위 호환)
- 지역 위도가 없으면 기본값(서울) 사용

## 5. 사용 방법

### 5.1 환경 변수 설정

`.env` 파일에 기상청 API 키 추가:
```env
# 프론트엔드와 백엔드 공유 (NEXT_PUBLIC_ 접두사 사용)
NEXT_PUBLIC_KMA_BASE_URL=http://apis.data.go.kr/1360000/VilageFcstInfoService_2.0
NEXT_PUBLIC_KMA_SERVICE_KEY=your_api_key_here
```

### 5.2 API 키 발급

1. [공공데이터포털](https://www.data.go.kr/) 접속
2. "기상청_단기예보" 검색
3. "활용신청" 후 승인 대기 (1-2일)
4. 인증키(Decoding) 복사하여 `.env`에 설정

### 5.3 코드 사용 예시

```python
from services.surplus_service import SurplusService

# 기상 예보 기반 계산 (자동)
result = surplus_service.calculate_solar_surplus(
    region="서울",
    irradiance=800.0,
    cloud_cover=0.3  # 하위 호환용, 기상 예보가 있으면 무시됨
)

# 지역별 위도 자동 적용
# 태양 고도각 계산 시 "서울" 지역의 실제 위도(37.5665°) 사용
```

## 6. 향후 개선 계획

1. **장기 예보 통합**: 중기예보 API를 활용한 더 긴 기간 예측
2. **머신러닝 모델**: 과거 데이터 기반 예측 모델 구축
3. **실시간 보정**: 실제 발전량 데이터와 비교하여 모델 보정
4. **불확실성 정량화**: 예측값의 신뢰구간 제공

## 7. 참고 자료

- [기상청 단기예보 API 문서](https://www.data.go.kr/data/15084084/fileData.do)
- [공공데이터포털](https://www.data.go.kr/)
- [RE100 계산 정확성 검토 문서](./CALCULATION_ACCURACY.md)

