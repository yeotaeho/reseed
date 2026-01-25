# Green H2 데이터 구조 가이드

## 📋 개요

Green H2 도메인의 데이터베이스는 **3가지 테이블**로 구성되어 있습니다:

1. **`h2_system_configs`**: 설비 설정 (거의 변하지 않는 상수)
2. **`h2_market_indicators`**: 시장 지표 (매 시간 변하는 가격 데이터)
3. **`h2_simulation_results`**: 에이전트 의사결정 결과

---

## 🗄️ 테이블 구조

### 1. `h2_system_configs` - 설비 설정

**목적**: 수전해 설비의 카탈로그 스펙과 운영 비용을 저장합니다.

| 컬럼명 | 타입 | 설명 | 기본값 |
|--------|------|------|--------|
| `id` | Integer | Primary Key | - |
| `config_name` | String(50) | 설정 이름 (예: "jeju_demo_plant") | - |
| `region_code` | String(10) | 권역 코드 (예: "KR-JJ") | - |
| `system_limit_mw` | Float | 설비 최대 용량 (MW) | 3.3 |
| `kg_per_mwh` | Float | MWh당 수소 생산량 (kg/MWh) | 18.5 |
| `efficiency_pct` | Float | 가동 효율 (%) | 95.0 |
| `water_cost_per_kg` | Float | 물 비용 (원/kg) | 100.0 |
| `maintenance_cost_per_hour` | Float | 유지보수 비용 (원/시간) | 0.0 |
| `startup_cost` | Float | 기동 비용 (원) | 50000.0 |
| `storage_limit_kg` | Float | 저장 한계 (kg) | 10000.0 |
| `is_active` | Boolean | 현재 사용 중 여부 | True |
| `created_at` | DateTime | 생성 시각 | - |
| `updated_at` | DateTime | 수정 시각 | - |
| `description` | String(200) | 설명 | - |

**사용 예시**:
```python
# 활성화된 설정 조회
config = repo.get_active_config(region_code="KR-JJ")
print(f"설비 용량: {config.system_limit_mw} MW")
print(f"생산 계수: {config.kg_per_mwh} kg/MWh")
```

---

### 2. `h2_market_indicators` - 시장 지표

**목적**: 매 시간 변하는 전력/수소 가격과 잉여전력 데이터를 저장합니다.

| 컬럼명 | 타입 | 설명 | 수집 방법 |
|--------|------|------|-----------|
| `id` | Integer | Primary Key | - |
| `timestamp` | DateTime | 데이터 시각 | - |
| `region_code` | String(10) | 권역 코드 | - |
| `smp_price` | Float | 계통한계가격 (원/kWh) | **API (공공데이터)** |
| `h2_price` | Float | 수소 판매가격 (원/kg) | **크롤링** |
| `surplus_mw` | Float | 잉여전력 (MW) | **CSV 또는 API** |

**데이터 수집 주기**:
- `h2_price`: 5분마다 크롤링 (스케줄러)
- `smp_price`: 1시간마다 API 호출 (스케줄러)
- `surplus_mw`: 향후 추가 예정

**사용 예시**:
```python
# 최신 시장 데이터 조회
market = repo.get_latest_indicator(region_code="KR-JJ")
print(f"SMP: {market.smp_price}원/kWh")
print(f"수소가격: {market.h2_price}원/kg")
```

---

### 3. `h2_simulation_results` - 시뮬레이션 결과

**목적**: 에이전트의 의사결정 과정과 결과를 저장합니다.

| 컬럼명 | 타입 | 설명 |
|--------|------|------|
| `id` | Integer | Primary Key |
| `timestamp` | DateTime | 의사결정 시각 |
| `region_code` | String(10) | 권역 코드 |
| `config_id` | Integer | 사용한 시스템 설정 ID (FK) |
| `market_indicator_id` | Integer | 사용한 시장 데이터 ID (FK) |
| **계산된 중간값** | | |
| `usable_mw` | Float | 실제 사용 가능 전력 (MW) |
| `h2_production_kg` | Float | 생산 가능한 수소량 (kg) |
| `water_used_ton` | Float | 사용된 물 (ton) |
| **경제성** | | |
| `production_cost` | Float | 생산 비용 (원) |
| `h2_revenue` | Float | 수소 판매 시 수익 (원) |
| `power_revenue` | Float | 전력 판매 시 수익 (원) |
| **의사결정** | | |
| `action` | String(20) | 선택한 행동 ("produce_h2", "sell_power", "store", "idle") |
| `expected_profit` | Float | 예상 수익 (원) |
| `actual_profit` | Float | 실제 수익 (사후 검증용) |
| **환경 지표** | | |
| `carbon_reduction_kg` | Float | 탄소 감축량 (kg CO2) |
| `carbon_value` | Float | 탄소 감축 가치 (원) |
| **저장소 상태** | | |
| `storage_before_kg` | Float | 행동 전 저장량 (kg) |
| `storage_after_kg` | Float | 행동 후 저장량 (kg) |
| `notes` | String(200) | 특이사항 메모 |

**사용 예시**:
```python
# 에이전트 의사결정 결과 저장
result = repo.create_simulation_result(
    region_code="KR-JJ",
    config_id=config.id,
    market_indicator_id=market.id,
    action="produce_h2",
    usable_mw=3.0,
    h2_production_kg=52.7,  # 3.0 * 18.5 * 0.95
    expected_profit=150000,
)
```

---

## 🚀 초기 설정 방법

### 1단계: 테이블 생성 및 초기 데이터 입력

```bash
# torch313 가상환경 활성화
conda activate torch313

# 초기화 스크립트 실행
python app/domain/greenh2.seoeunjin.com/scripts/init_system_config.py
```

이 스크립트는 다음을 수행합니다:
- 3개의 테이블 생성
- 제주 실증 플랜트 기본 설정 추가 (`jeju_demo_plant`)
- 대형 플랜트 설정 추가 (`large_plant_10mw`, 비활성)

### 2단계: 서버 실행

```bash
python app/main.py
```

서버가 시작되면 자동으로:
- **5분마다**: 수소 가격 크롤링 → `h2_market_indicators` 저장
- **1시간마다**: SMP API 호출 → `h2_market_indicators` 저장

---

## 📊 에이전트 로직 예시

```python
from bases.greenh2_bases import SessionLocal
from repository.h2_repository import H2Repository

def agent_decision_loop():
    """에이전트 의사결정 루프"""
    db = SessionLocal()
    repo = H2Repository(db)
    
    try:
        # 1. 설정 불러오기
        config = repo.get_active_config(region_code="KR-JJ")
        
        # 2. 최신 시장 데이터 가져오기
        market = repo.get_latest_indicator(region_code="KR-JJ")
        
        # 3. 계산
        surplus_mw = market.surplus_mw or 5.0  # 임시값
        usable_mw = min(surplus_mw, config.system_limit_mw)
        
        h2_production_kg = usable_mw * config.kg_per_mwh * (config.efficiency_pct / 100)
        
        # 4. 경제성 비교
        water_cost = h2_production_kg * config.water_cost_per_kg
        h2_revenue = h2_production_kg * market.h2_price
        power_revenue = usable_mw * market.smp_price * 1000  # kWh 변환
        
        profit_h2 = h2_revenue - water_cost
        profit_power = power_revenue
        
        # 5. 의사결정
        if profit_h2 > profit_power:
            action = "produce_h2"
            expected_profit = profit_h2
        else:
            action = "sell_power"
            expected_profit = profit_power
        
        # 6. 결과 저장
        result = repo.create_simulation_result(
            region_code="KR-JJ",
            config_id=config.id,
            market_indicator_id=market.id,
            action=action,
            usable_mw=usable_mw,
            h2_production_kg=h2_production_kg if action == "produce_h2" else 0,
            production_cost=water_cost,
            h2_revenue=h2_revenue,
            power_revenue=power_revenue,
            expected_profit=expected_profit,
        )
        
        print(f"의사결정: {action}, 예상 수익: {expected_profit:,.0f}원")
        
    finally:
        db.close()
```

---

## 🔧 설정 변경 방법

### 설비 용량 변경 (3.3MW → 10MW)

```python
db = SessionLocal()
repo = H2Repository(db)

# 기존 설정 비활성화
old_config = repo.get_active_config()
old_config.is_active = False

# 새 설정 활성화
new_config = repo.get_config_by_name("large_plant_10mw")
new_config.is_active = True

db.commit()
db.close()
```

---

## ⚠️ 주의사항

1. **데이터 중복 방지**: 설정값(`system_limit_mw`, `kg_per_mwh` 등)은 `h2_system_configs`에만 저장하고, `h2_market_indicators`에는 저장하지 않습니다.

2. **시간대 주의**: `timestamp`는 모두 UTC로 저장됩니다.

3. **Foreign Key**: `h2_simulation_results`의 `config_id`와 `market_indicator_id`는 각각 설정 ID와 시장 데이터 ID를 참조합니다.

4. **권역 코드**: `RegionCode` enum을 사용하여 일관성을 유지합니다.

---

## 📈 향후 확장

- [ ] `surplus_mw` 자동 수집 로직 추가
- [ ] 에이전트 자동 실행 스케줄러 추가
- [ ] 대시보드에서 시뮬레이션 결과 시각화
- [ ] 탄소 감축량 계산 로직 추가
- [ ] 저장소 상태 추적 로직 추가
