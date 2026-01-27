# 최적화 에이전트 정확도 향상 가이드

## 📊 현재 정확도: 약 70-80% → 목표: 85-90%

## ✅ 적용된 개선사항

### 1. 수소 생산량 계산 개선
- `kg_per_mwh`의 의미 명확화 (이론 최대값)
- 효율 적용 방식 주석 추가
- 전력소비 기반 계산 대안 제시

### 2. 탄소 감축량 계산 개선
- 그리드 탄소 집약도(`grid_emission_factor`) 고려
- 실제 감축량 = 회색 수소 대비 감축량 - 그리드 전력 탄소 배출량
- 음수 방지 로직 추가

### 3. 비용 계산 개선
- `startup_cost`를 단순 비교에서 제외 (실제 운영 시 별도 처리 필요)
- 유지보수 비용을 시간 기준으로 명확화

### 4. 최종 판단 로직 개선
- 임계값(5%) 추가로 불필요한 행동 변경 방지
- 작은 차이일 때는 더 큰 수익 선택

## 🔧 정확도를 높이기 위해 필요한 추가 데이터

### 1. 시스템 상태 추적 (중요도: 높음)

**필요한 데이터:**
- 이전 상태 (IDLE, PRODUCE_H2, SELL_POWER)
- 마지막 기동 시간
- 현재 가동 시간

**용도:**
- `startup_cost`를 기동 시에만 발생하도록 처리
- 상태 전환 시 발생하는 추가 비용 계산
- 가동 시간에 따른 효율 변화 반영

**추가 방법:**
```python
# optimization_result 테이블에 추가할 필드
previous_action = Column(String(20), nullable=True)  # 이전 행동
last_startup_time = Column(DateTime, nullable=True)  # 마지막 기동 시간
current_runtime_hours = Column(Float, nullable=True)  # 현재 가동 시간
```

### 2. 시간대별 효율 변화 (중요도: 중간)

**필요한 데이터:**
- 시간대별 효율 곡선 (예: 기동 후 30분은 효율 80%, 이후 95%)
- 부하율에 따른 효율 변화
- 온도/습도 등 환경 요인

**용도:**
- 실제 생산량을 더 정확하게 계산
- 기동 직후 효율 저하 반영

**추가 방법:**
```python
# H2SystemConfig에 추가할 필드
startup_efficiency_pct = Column(Float, nullable=True, default=80.0)  # 기동 직후 효율
startup_duration_minutes = Column(Float, nullable=True, default=30.0)  # 기동 구간 지속 시간
load_factor_efficiency_curve = Column(String, nullable=True)  # 부하율-효율 곡선 (JSON)
```

### 3. 전력 품질 및 손실 (중요도: 중간)

**필요한 데이터:**
- 전력 변환 효율 (AC → DC)
- 전력 손실률 (케이블, 변압기 등)
- 전압/주파수 변동에 따른 효율 변화

**용도:**
- 실제 사용 전력을 더 정확하게 계산
- `usable_mw`에서 변환 손실 차감

**추가 방법:**
```python
# H2SystemConfig에 추가할 필드
power_conversion_efficiency = Column(Float, nullable=True, default=0.95)  # 전력 변환 효율 (AC→DC)
power_loss_rate = Column(Float, nullable=True, default=0.02)  # 전력 손실률 (2%)
```

### 4. 저장소 상태 및 제약 (중요도: 중간)

**필요한 데이터:**
- 현재 저장량 (kg)
- 저장소 가용 용량
- 저장소 운영 비용 (압축, 냉각 등)

**용도:**
- 저장소가 가득 차면 생산 중단 필요
- 저장소 운영 비용을 총 비용에 포함

**추가 방법:**
```python
# market_data 또는 별도 테이블에 추가
current_storage_kg = Column(Float, nullable=True)  # 현재 저장량
storage_operation_cost_per_kg = Column(Float, nullable=True, default=50.0)  # 저장소 운영 비용 (원/kg)
```

### 5. 시장 예측 데이터 (중요도: 중간)

**필요한 데이터:**
- 향후 6-24시간 SMP 예측
- 향후 6-24시간 수소 가격 예측
- 가격 변동성 지표

**용도:**
- 단순 현재 가격 비교가 아닌 예측 기반 최적화
- 리스크 고려한 의사결정

**추가 방법:**
```python
# H2MarketIndicator에 추가할 필드
smp_forecast_6h = Column(Float, nullable=True)  # 6시간 후 SMP 예측
smp_forecast_24h = Column(Float, nullable=True)  # 24시간 후 SMP 예측
h2_price_forecast_6h = Column(Float, nullable=True)  # 6시간 후 수소 가격 예측
price_volatility = Column(Float, nullable=True)  # 가격 변동성
```

### 6. 운영 제약 조건 (중요도: 낮음)

**필요한 데이터:**
- 최소 가동 시간 (기동 후 최소 운영 시간)
- 최대 일일 기동 횟수
- 정기 점검 일정

**용도:**
- 현실적인 운영 제약 반영
- 불필요한 기동/정지 방지

**추가 방법:**
```python
# H2SystemConfig에 추가할 필드
min_runtime_hours = Column(Float, nullable=True, default=2.0)  # 최소 가동 시간
max_daily_startups = Column(Integer, nullable=True, default=3)  # 최대 일일 기동 횟수
maintenance_schedule = Column(String, nullable=True)  # 정기 점검 일정 (JSON)
```

### 7. 지역별 그리드 탄소 집약도 (중요도: 낮음)

**필요한 데이터:**
- 지역별 실시간 그리드 탄소 집약도
- 시간대별 그리드 탄소 집약도 변화

**용도:**
- 지역별 실제 탄소 감축량 정확히 계산
- 재생에너지 비율이 높은 시간대 식별

**추가 방법:**
```python
# EnvironmentalIndicator에 추가할 필드
region_code = Column(String(10), nullable=True)  # 지역 코드
grid_emission_factor_realtime = Column(Float, nullable=True)  # 실시간 그리드 탄소 집약도
renewable_energy_ratio = Column(Float, nullable=True)  # 재생에너지 비율
```

## 📈 우선순위별 개선 계획

### Phase 1 (즉시 적용 가능)
1. ✅ 탄소 감축량 계산에 그리드 탄소 집약도 반영 (완료)
2. ✅ 최종 판단 로직에 임계값 추가 (완료)
3. ✅ 수소 생산량 계산 로직 명확화 (완료)

### Phase 2 (단기 개선)
1. 시스템 상태 추적 추가 (이전 상태, 기동 시간)
2. `startup_cost`를 기동 시에만 발생하도록 수정
3. 저장소 상태 및 제약 조건 반영

### Phase 3 (중기 개선)
1. 시간대별 효율 변화 반영
2. 전력 품질 및 손실 고려
3. 시장 예측 데이터 활용

### Phase 4 (장기 개선)
1. 운영 제약 조건 반영
2. 지역별 그리드 탄소 집약도 실시간 반영
3. 머신러닝 기반 예측 모델 통합

## 🎯 예상 정확도 향상

- 현재: 70-80%
- Phase 1 완료: 80-85% ✅
- Phase 2 완료: 85-88%
- Phase 3 완료: 88-92%
- Phase 4 완료: 92-95%

## 📝 참고사항

- 모든 개선사항은 점진적으로 적용 가능
- 실제 운영 데이터를 수집하여 검증 필요
- 산업 표준 및 실제 플랜트 데이터와 비교하여 보정 필요

