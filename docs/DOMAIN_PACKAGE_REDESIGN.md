# 도메인별 패키지 구조 재설계 가이드

## 목차
1. [현재 구조의 문제점](#현재-구조의-문제점)
2. [장기 재설계 방안](#장기-재설계-방안)
3. [권장 마이그레이션 전략](#권장-마이그레이션-전략)
4. [결론](#결론)

---

## 현재 구조의 문제점

### 1. 패키지 이름 충돌

현재 구조에서는 여러 도메인이 동일한 패키지 이름을 사용하고 있습니다:

```
app/domain/
├── re100/
│   ├── models/          # "models" 패키지
│   └── repository/      # "repository" 패키지
├── biochar.seoeunjin.com/
│   ├── models/          # 같은 "models" 패키지 → 충돌!
│   └── repository/      # 같은 "repository" 패키지 → 충돌!
└── greenh2.seoeunjin.com/
    ├── models/          # 같은 "models" 패키지 → 충돌!
    └── repository/      # 같은 "repository" 패키지 → 충돌!
```

**문제점:**
- `sys.modules`에 동일한 이름으로 등록되면 나중에 로드된 도메인이 이전 도메인을 덮어씀
- 동적 모듈 로드 시 예측 불가능한 동작
- 패키지 경로 충돌로 인한 import 오류

### 2. sys.path 조작의 복잡성

`main.py`에서 각 도메인 경로를 `sys.path`에 추가하고, 모듈 캐시를 수동으로 관리해야 합니다:

```python
# main.py 예시
sys.path.insert(0, str(project_root / "app" / "domain" / "re100"))
sys.path.insert(0, str(project_root / "app" / "domain" / "greenh2.seoeunjin.com"))

# 모듈 캐시 수동 삭제
for module_name in list(sys.modules.keys()):
    if module_name in ['repository', 'models', 'bases', 'enums', 'services']:
        del sys.modules[module_name]
```

**문제점:**
- 로드 순서에 의존적
- 모듈 캐시 관리 복잡
- 디버깅 어려움

### 3. 일관성 없는 Import 방식

현재 코드베이스에서 여러 가지 import 방식을 혼용하고 있습니다:

- **절대 경로**: `from models.battery_status import BatteryStatus`
- **상대 경로**: `from ..models.battery_status import BatteryStatus`
- **동적 로드**: `importlib.util.spec_from_file_location`

**문제점:**
- 코드 일관성 부족
- IDE 자동완성 지원 제한
- 리팩토링 어려움

---

## 장기 재설계 방안

### 방안 1: 네임스페이스 패키지 (Namespace Packages) ⭐ 권장

각 도메인을 네임스페이스로 분리하여 명확한 패키지 구조를 만듭니다.

#### 구조

```
app/
└── domain/
    ├── __init__.py  # 네임스페이스 패키지
    ├── re100/
    │   ├── __init__.py
    │   ├── models/
    │   │   ├── __init__.py
    │   │   └── battery_status.py
    │   └── repository/
    │       ├── __init__.py
    │       └── battery_repository.py
    ├── biochar/
    │   ├── __init__.py
    │   ├── models/
    │   └── repository/
    └── greenh2/
        ├── __init__.py
        ├── models/
        └── repository/
```

#### Import 방식

```python
# 명확하고 충돌 없는 import
from domain.re100.models.battery_status import BatteryStatus
from domain.biochar.models.carbon_market_indicator import EnvironmentalIndicator
from domain.greenh2.models.h2_system_config import H2SystemConfig

# 도메인 내부에서는 상대 경로도 가능
from ..models.battery_status import BatteryStatus
```

#### 장점

- ✅ 패키지 이름 충돌 완전 해소
- ✅ 명확하고 직관적인 import 경로
- ✅ Python 표준 방식 (PEP 420)
- ✅ IDE 자동완성 완벽 지원
- ✅ 타입 체킹 도구 지원

#### 단점

- ❌ 기존 코드 대량 수정 필요
- ❌ 마이그레이션 작업 필요 (1-2개월)

---

### 방안 2: 도메인별 고유 패키지 이름

각 도메인 내부 패키지에 도메인 접두사를 추가합니다.

#### 구조

```
app/domain/
├── re100/
│   ├── re100_models/        # re100_ 접두사
│   │   └── battery_status.py
│   └── re100_repository/    # re100_ 접두사
│       └── battery_repository.py
├── biochar/
│   ├── biochar_models/      # biochar_ 접두사
│   └── biochar_repository/
└── greenh2/
    ├── greenh2_models/       # greenh2_ 접두사
    └── greenh2_repository/
```

#### Import 방식

```python
from re100.re100_models.battery_status import BatteryStatus
from biochar.biochar_models.carbon_market_indicator import EnvironmentalIndicator
```

#### 장점

- ✅ 기존 구조와 유사하여 이해하기 쉬움
- ✅ 패키지 이름 충돌 방지
- ✅ 점진적 마이그레이션 가능

#### 단점

- ❌ 패키지 이름이 길어짐
- ❌ 중복된 접두사로 인한 가독성 저하

---

### 방안 3: 공통 인터페이스 계층 + 도메인 격리

공통 인터페이스를 정의하고 도메인을 명확히 격리합니다.

#### 구조

```
app/
├── domain/
│   ├── common/              # 공통 인터페이스
│   │   ├── __init__.py
│   │   ├── base_repository.py
│   │   ├── base_service.py
│   │   └── base_model.py
│   ├── re100/
│   │   ├── __init__.py
│   │   ├── models/
│   │   ├── repository/
│   │   └── services/
│   ├── biochar/
│   └── greenh2/
└── integration/             # 도메인 간 통합
    ├── __init__.py
    ├── optimization_agent.py
    └── cross_domain_service.py
```

#### Import 방식

```python
# 도메인 내부에서는 상대 경로
from ..models.battery_status import BatteryStatus

# 외부에서는 절대 경로
from domain.re100.models.battery_status import BatteryStatus

# 통합 계층에서는
from domain.re100.repository.battery_repository import BatteryRepository
from domain.biochar.repository.carbon_repository import CarbonRepository
```

#### 장점

- ✅ 도메인 간 의존성 명확화
- ✅ 공통 로직 재사용 가능
- ✅ 테스트 용이성 향상
- ✅ 확장성 좋음

#### 단점

- ❌ 구조가 복잡해짐
- ❌ 초기 설계 비용 증가

---

### 방안 4: 하이브리드 접근 (점진적 마이그레이션)

현재 구조를 유지하면서 점진적으로 개선합니다.

#### Phase 1: 공통 유틸리티 생성

```python
# app/domain/common/module_loader.py
class DomainModuleLoader:
    """도메인별 모듈 로더 - 통합 관리"""
    
    _loaded_domains = {}
    
    @staticmethod
    def load_domain_module(domain: str, module_path: str):
        """도메인 모듈을 안전하게 로드"""
        # 패키지 충돌 방지 로직
        # 캐싱
        # 에러 처리
        pass
```

#### Phase 2: 도메인별 __init__.py 개선

```python
# app/domain/re100/__init__.py
from .models import *  # 명시적 export
from .repository import *
from .services import *

# 사용: from domain.re100 import BatteryStatus
```

#### Phase 3: 네임스페이스 패키지로 전환

- 점진적으로 각 도메인을 네임스페이스 패키지로 변경

#### 장점

- ✅ 기존 코드와 호환
- ✅ 점진적 개선 가능
- ✅ 리스크 최소화

#### 단점

- ❌ 완전한 해결까지 시간 소요
- ❌ 중간 단계에서 복잡성 증가 가능

---

## 권장 마이그레이션 전략

### 단계별 접근법

#### 1단계: 공통 모듈 로더 도입 (즉시 적용 가능)

**목표:** 안전한 도메인 모듈 로딩 메커니즘 구축

```python
# app/domain/common/loader.py
import sys
import types
from pathlib import Path
from typing import Dict, Optional

class SafeModuleLoader:
    """안전한 도메인 모듈 로더"""
    
    _loaded_domains: Dict[str, str] = {}
    
    @classmethod
    def load_domain(cls, domain_name: str, domain_path: Path) -> str:
        """
        도메인을 격리된 네임스페이스로 로드
        
        Args:
            domain_name: 도메인 이름 (예: 're100', 'biochar')
            domain_path: 도메인 경로
            
        Returns:
            네임스페이스 이름
        """
        if domain_name in cls._loaded_domains:
            return cls._loaded_domains[domain_name]
        
        # 네임스페이스 패키지 생성
        namespace = f"domain_{domain_name}"
        
        # 패키지 등록
        if namespace not in sys.modules:
            package = types.ModuleType(namespace)
            package.__path__ = [str(domain_path)]
            sys.modules[namespace] = package
        
        cls._loaded_domains[domain_name] = namespace
        return namespace
    
    @classmethod
    def load_module(cls, domain_name: str, module_path: Path, module_name: str):
        """도메인 내 모듈 로드"""
        namespace = cls.load_domain(domain_name, module_path.parent)
        full_module_name = f"{namespace}.{module_name}"
        # ... 모듈 로드 로직
```

**적용 범위:**
- `h2_optimization_agent.py`
- `workflow_nodes.py`
- 기타 동적 모듈 로드가 필요한 부분

---

#### 2단계: 도메인별 명시적 Export (1-2주)

**목표:** 각 도메인의 공개 API 명확화

```python
# app/domain/re100/__init__.py
"""
RE100 도메인 패키지
재생에너지 리포트 관련 기능 제공
"""

# Models
from .models.battery_status import BatteryStatus
from .models.battery_system_config import BatterySystemConfig
from .models.renewable_energy_report import RenewableEnergyReport

# Repositories
from .repository.battery_repository import BatteryRepository
from .repository.re100_repository import RE100Repository

# Services
from .services.battery_status_service import BatteryStatusService

__all__ = [
    # Models
    'BatteryStatus',
    'BatterySystemConfig',
    'RenewableEnergyReport',
    # Repositories
    'BatteryRepository',
    'RE100Repository',
    # Services
    'BatteryStatusService',
]
```

**사용 예시:**
```python
# 기존: from models.battery_status import BatteryStatus
# 개선: from domain.re100 import BatteryStatus
```

---

#### 3단계: 네임스페이스 패키지 전환 (1-2개월)

**목표:** 완전한 네임스페이스 패키지 구조로 전환

**마이그레이션 순서:**
1. **re100 도메인** (가장 단순)
2. **biochar 도메인**
3. **greenh2 도메인**
4. **ai 도메인** (다른 도메인에 의존)

**각 도메인별 작업:**
1. 디렉토리 구조 확인
2. `__init__.py` 파일 생성/수정
3. Import 경로 변경
4. 테스트 실행
5. 문서 업데이트

**체크리스트:**
- [ ] `__init__.py` 파일 생성
- [ ] 모든 import 경로 수정
- [ ] 테스트 통과 확인
- [ ] 문서 업데이트
- [ ] 코드 리뷰

---

#### 4단계: 공통 인터페이스 도입 (3-6개월)

**목표:** 도메인 간 일관성 확보 및 재사용성 향상

```python
# app/domain/common/base_repository.py
from abc import ABC, abstractmethod
from typing import Generic, TypeVar, Optional, List
from sqlalchemy.orm import Session

T = TypeVar('T')

class BaseRepository(ABC, Generic[T]):
    """공통 Repository 인터페이스"""
    
    def __init__(self, db: Session):
        self.db = db
    
    @abstractmethod
    def create(self, entity: T) -> T:
        """엔티티 생성"""
        pass
    
    @abstractmethod
    def get_by_id(self, id: int) -> Optional[T]:
        """ID로 조회"""
        pass
    
    @abstractmethod
    def get_all(self, limit: int = 100, skip: int = 0) -> List[T]:
        """전체 조회"""
        pass
```

**적용:**
- 각 도메인의 Repository가 `BaseRepository` 상속
- 공통 로직 추출
- 테스트 용이성 향상

---

## 마이그레이션 예시

### Before (현재)

```python
# h2_optimization_agent.py
_ensure_domain_path(_RE100_DOMAIN)

# 패키지 등록 (models, repository)
import types
models_path = Path(_RE100_DOMAIN) / "models"
repository_path = Path(_RE100_DOMAIN) / "repository"

# models 패키지 등록
if "models" not in sys.modules:
    models_package = types.ModuleType("models")
    models_package.__path__ = [str(models_path)]
    sys.modules["models"] = models_package

_load_module_from_path(
    "models.battery_status",
    Path(_RE100_DOMAIN) / "models" / "battery_status.py"
)
```

### After (개선 후)

```python
# h2_optimization_agent.py
from domain.common.loader import SafeModuleLoader

# 간단한 모듈 로드
battery_status_module = SafeModuleLoader.load_module(
    domain_name="re100",
    module_path=Path(_RE100_DOMAIN) / "models" / "battery_status.py",
    module_name="battery_status"
)

# 또는 네임스페이스 패키지 사용 시
from domain.re100.models.battery_status import BatteryStatus
```

---

## 결론

### 현재 방식의 평가

현재 방식은 **임시 해결책으로는 작동**하지만, 다음과 같은 문제가 있습니다:

- ❌ 패키지 이름 충돌 위험
- ❌ 복잡한 sys.path 조작
- ❌ 유지보수 어려움
- ❌ IDE 지원 제한

### 권장 사항

**단기 (즉시):**
1. 공통 모듈 로더 도입 (`SafeModuleLoader`)
2. 중복 코드 제거

**중기 (1-2개월):**
1. 도메인별 명시적 Export
2. 네임스페이스 패키지로 점진적 전환

**장기 (3-6개월):**
1. 공통 인터페이스 도입
2. 완전한 네임스페이스 패키지 구조

### 최종 목표 구조

```
app/
└── domain/
    ├── __init__.py
    ├── common/              # 공통 인터페이스
    │   ├── base_repository.py
    │   └── base_service.py
    ├── re100/               # 네임스페이스 패키지
    │   ├── __init__.py
    │   ├── models/
    │   ├── repository/
    │   └── services/
    ├── biochar/
    ├── greenh2/
    └── ai/
```

**이렇게 하면:**
- ✅ 패키지 충돌 완전 해소
- ✅ 명확한 import 경로
- ✅ 유지보수성 향상
- ✅ IDE 완벽 지원
- ✅ 확장성 확보

---

## 참고 자료

- [PEP 420 - Implicit Namespace Packages](https://www.python.org/dev/peps/pep-0420/)
- [Python Packaging User Guide](https://packaging.python.org/)
- [Domain-Driven Design](https://martinfowler.com/bliki/DomainDrivenDesign.html)

---

**작성일:** 2026-01-28  
**작성자:** AI Assistant  
**버전:** 1.0

