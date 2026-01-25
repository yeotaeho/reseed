# ✅ Green H2 데이터 구조 재설계 완료

## 🎯 변경 사항 요약

### 기존 문제점
- `h2_market_indicators` 테이블에 **설정값(상수)**과 **시계열 데이터**가 혼재
- 매 5분마다 `system_limit_mw`, `kg_per_mwh` 같은 변하지 않는 값도 계속 저장
- 설비 용량 변경 시 과거 데이터까지 수정 필요

### 해결 방법: 테이블 분리
```
[기존] h2_market_indicators (모든 데이터 혼재)
                ↓
[변경] 3개 테이블로 분리:
  1. h2_system_configs      - 설비 설정 (상수)
  2. h2_market_indicators   - 시장 지표 (시계열)
  3. h2_simulation_results  - 에이전트 결과
```

---

## 📝 수정된 파일 목록

### 1. 모델 파일 (Models)

#### ✏️ 수정: `app/domain/greenh2.seoeunjin.com/models/h2_market_indicator.py`
- 설비 스펙 컬럼 제거 (`system_limit_mw`, `kg_per_mwh`, `efficiency_pct` 등)
- 시계열 데이터만 유지 (`smp_price`, `h2_price`, `surplus_mw`)

**변경 전**:
```python
class H2MarketIndicator(Base):
    smp_price = Column(Float)
    h2_price = Column(Float)
    system_limit_mw = Column(Float)  # ❌ 삭제됨
    kg_per_mwh = Column(Float)       # ❌ 삭제됨
    efficiency_pct = Column(Float)   # ❌ 삭제됨
    # ... 기타 설비 관련 컬럼들
```

**변경 후**:
```python
class H2MarketIndicator(Base):
    """시계열 시장 데이터만 저장"""
    smp_price = Column(Float)        # ✅ API
    h2_price = Column(Float)         # ✅ 크롤링
    surplus_mw = Column(Float)       # ✅ CSV/API
```

#### 🆕 신규: `app/domain/greenh2.seoeunjin.com/models/h2_system_config.py`
- 설비 카탈로그 스펙과 운영 비용 저장
- 주요 필드: `system_limit_mw`, `kg_per_mwh`, `efficiency_pct`, `water_cost_per_kg` 등

#### 🆕 신규: `app/domain/greenh2.seoeunjin.com/models/h2_simulation_result.py`
- 에이전트 의사결정 과정과 결과 저장
- 주요 필드: `action`, `expected_profit`, `h2_production_kg`, `carbon_reduction_kg` 등

#### ✏️ 수정: `app/domain/greenh2.seoeunjin.com/models/__init__.py`
```python
from .h2_market_indicator import H2MarketIndicator
from .h2_system_config import H2SystemConfig
from .h2_simulation_result import H2SimulationResult
```

---

### 2. Repository 파일

#### ✏️ 수정: `app/domain/greenh2.seoeunjin.com/repository/h2_repository.py`
- 3개 모델을 모두 import
- 각 모델별로 CRUD 메서드 추가:
  - `create_indicator()`, `get_indicators()`, `get_latest_indicator()` (시장 데이터)
  - `create_system_config()`, `get_active_config()`, `get_config_by_name()` (설정)
  - `create_simulation_result()`, `get_simulation_results()` (시뮬레이션)

**주요 변경**:
```python
# 변경 전: 설비 스펙도 함께 저장
def create_indicator(smp_price, h2_price, system_limit_mw, ...):
    pass

# 변경 후: 시장 데이터만 저장
def create_indicator(smp_price, h2_price, surplus_mw):
    pass

# 신규: 설정 관리
def create_system_config(config_name, system_limit_mw, ...):
    pass

def get_active_config(region_code):
    pass
```

---

### 3. Base 파일

#### ✏️ 수정: `app/domain/greenh2.seoeunjin.com/bases/greenh2_bases.py`
- `create_tables()` 함수 수정
- 3개 모델을 모두 import하여 테이블 생성
- 각 모델의 DDL을 자동 생성하고 Base.metadata에 등록

**변경 전**:
```python
def create_tables():
    from models.h2_market_indicator import H2MarketIndicator
    # 1개 모델만 처리
```

**변경 후**:
```python
def create_tables():
    models_to_import = [
        ("h2_market_indicator", "H2MarketIndicator"),
        ("h2_system_config", "H2SystemConfig"),
        ("h2_simulation_result", "H2SimulationResult"),
    ]
    # 3개 모델 모두 처리
```

---

### 4. 스크립트 및 문서

#### 🆕 신규: `app/domain/greenh2.seoeunjin.com/scripts/init_system_config.py`
- 초기 설정 데이터를 자동 생성하는 스크립트
- 제주 실증 플랜트 설정(`jeju_demo_plant`)과 대형 플랜트 설정(`large_plant_10mw`) 생성

**실행 방법**:
```bash
conda activate torch313
python app/domain/greenh2.seoeunjin.com/scripts/init_system_config.py
```

#### 🆕 신규: `app/domain/greenh2.seoeunjin.com/docs/DATA_STRUCTURE_GUIDE.md`
- 전체 데이터 구조 설명
- 테이블별 컬럼 정의
- 에이전트 로직 예시 코드
- 초기 설정 및 사용 방법

---

## 🚀 사용 방법

### 1단계: 초기 설정
```bash
# 가상환경 활성화
conda activate torch313

# 테이블 생성 및 기본 설정 추가
python app/domain/greenh2.seoeunjin.com/scripts/init_system_config.py
```

### 2단계: 서버 실행
```bash
# 메인 서버 실행
python app/main.py
```

자동으로 실행되는 스케줄러:
- **5분마다**: 수소 가격 크롤링 → `h2_market_indicators` 저장
- **1시간마다**: SMP API 호출 → `h2_market_indicators` 저장

### 3단계: 에이전트 로직 구현 (예정)
```python
from repository.h2_repository import H2Repository

# 1. 설정 불러오기
config = repo.get_active_config(region_code="KR-JJ")

# 2. 최신 시장 데이터
market = repo.get_latest_indicator(region_code="KR-JJ")

# 3. 에이전트 계산
usable_mw = min(market.surplus_mw, config.system_limit_mw)
h2_production = usable_mw * config.kg_per_mwh * (config.efficiency_pct / 100)

# 4. 의사결정
if h2_profit > power_profit:
    action = "produce_h2"
else:
    action = "sell_power"

# 5. 결과 저장
repo.create_simulation_result(action=action, expected_profit=profit, ...)
```

---

## 📊 데이터 흐름도

```
┌─────────────────────────────────────────────────────────┐
│                  외부 데이터 소스                          │
├─────────────────────────────────────────────────────────┤
│  1. 수소 가격 (크롤링, 5분 간격)                           │
│  2. SMP (API, 1시간 간격)                                │
│  3. 잉여전력 (CSV/API, 예정)                              │
└─────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────┐
│         h2_market_indicators (시계열 데이터)              │
├─────────────────────────────────────────────────────────┤
│  - timestamp                                            │
│  - smp_price                                            │
│  - h2_price                                             │
│  - surplus_mw                                           │
└─────────────────────────────────────────────────────────┘
                           ↓
                    ┌─────────────┐
                    │ 에이전트 로직  │
                    └─────────────┘
                           ↓
┌─────────────────────────────────────────────────────────┐
│      h2_simulation_results (의사결정 결과)                │
├─────────────────────────────────────────────────────────┤
│  - action (produce_h2 / sell_power)                     │
│  - expected_profit                                      │
│  - h2_production_kg                                     │
│  - carbon_reduction_kg                                  │
└─────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│       h2_system_configs (설비 설정, 거의 변경 없음)         │
├─────────────────────────────────────────────────────────┤
│  - system_limit_mw: 3.3                                 │
│  - kg_per_mwh: 18.5                                     │
│  - efficiency_pct: 95.0                                 │
│  - water_cost_per_kg: 100.0                             │
└─────────────────────────────────────────────────────────┘
         ↑
    (참조하여 계산)
```

---

## 🎉 완료된 작업

- ✅ `h2_market_indicator.py` 정리 (설비 스펙 컬럼 제거)
- ✅ `h2_system_config.py` 생성 (설비 설정 모델)
- ✅ `h2_simulation_result.py` 생성 (시뮬레이션 결과 모델)
- ✅ `h2_repository.py` 업데이트 (3개 모델 CRUD 지원)
- ✅ `greenh2_bases.py` 업데이트 (3개 테이블 생성 지원)
- ✅ `init_system_config.py` 생성 (초기화 스크립트)
- ✅ `DATA_STRUCTURE_GUIDE.md` 작성 (사용 가이드)

---

## 📌 다음 단계

1. **초기화 스크립트 실행**: `python app/domain/greenh2.seoeunjin.com/scripts/init_system_config.py`
2. **서버 실행 확인**: `python app/main.py`
3. **에이전트 로직 구현**: 위 예시 코드를 참고하여 의사결정 알고리즘 개발
4. **프론트엔드 연동**: 시뮬레이션 결과를 대시보드에 시각화

---

## 🔗 참고 문서

- 데이터 구조 가이드: `app/domain/greenh2.seoeunjin.com/docs/DATA_STRUCTURE_GUIDE.md`
- 초기화 스크립트: `app/domain/greenh2.seoeunjin.com/scripts/init_system_config.py`
