# AI 도메인 오케스트레이터 (LangGraph 기반)

## 개요

AI 도메인 오케스트레이터는 LangGraph를 사용하여 최적화 워크플로우를 관리합니다.

## 아키텍처

### LangGraph 워크플로우 구조

```
[입력] request_data
    ↓
[노드 1] gather_context
    ↓ (컨텍스트 수집)
[노드 2] decide_mode
    ↓ (실행 모드 결정)
    ├─→ [노드 3a] policy_based (Agent 사용)
    └─→ [노드 3b] rule_based (Services 사용)
    ↓
[출력] result
```

### 워크플로우 단계

1. **gather_context**: 컨텍스트 수집
   - 과거 최적화 결과 조회
   - 시스템 상태 확인

2. **decide_mode**: 실행 모드 결정
   - 규칙 기반 vs 정책 기반 판단
   - `DecisionEngine` 사용

3. **policy_based**: 정책 기반 실행
   - `H2OptimizationAgent` 호출
   - 복잡한 최적화 로직 수행

4. **rule_based**: 규칙 기반 실행
   - 단순 계산 로직 수행
   - (현재는 최적화에서 거의 사용되지 않음)

## 사용 방법

### 기본 사용

```python
from sqlalchemy.orm import Session
from orchestrator import AIOrchestrator

# 오케스트레이터 생성
orchestrator = AIOrchestrator(db)

# 최적화 실행
result = await orchestrator.process_optimization({
    "region_code": "KR-JJ"
})
```

### LangGraph 버전 명시적 사용

```python
from orchestrator import LangGraphAIOrchestrator

orchestrator = LangGraphAIOrchestrator(db)
result = await orchestrator.process_optimization({
    "region_code": "KR-JJ"
})
```

## 파일 구조

```
orchestrator/
├── __init__.py                 # 패키지 초기화 (AIOrchestrator = LangGraphAIOrchestrator)
├── langgraph_orchestrator.py   # LangGraph 기반 오케스트레이터 (메인)
├── workflow_state.py           # State 정의 (TypedDict)
├── workflow_nodes.py           # 노드 함수들 (각 단계)
├── decision_engine.py          # 실행 모드 결정 엔진
├── llm_decision_service.py     # LLM 기반 의사결정 (추후 구현)
└── ai_orchestrator.py          # 기존 구현 (레거시, 참고용)
```

## LangGraph의 장점

1. **상태 관리 자동화**: State 객체로 전체 워크플로우 상태 추적
2. **시각화 가능**: 워크플로우 그래프를 시각적으로 표현
3. **체크포인트/재시도**: 중간 상태 저장으로 실패 시 복구 가능
4. **병렬 실행**: 독립적인 노드 병렬 실행 가능
5. **LLM 통합 용이**: LangChain과 자연스럽게 통합

## 향후 개선 사항

- [ ] LLM 기반 의사결정 노드 추가 (`llm_decision_service` 통합)
- [ ] 체크포인트 기능 활성화 (상태 저장/복구)
- [ ] 워크플로우 시각화 도구 추가
- [ ] 병렬 노드 실행 최적화
- [ ] 에러 처리 및 재시도 로직 강화

## 참고

- LangGraph 공식 문서: https://langchain-ai.github.io/langgraph/
- 기존 구현: `ai_orchestrator.py` (레거시, 참고용)

