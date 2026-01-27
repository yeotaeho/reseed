# LangGraph 오케스트레이터 향후 개선 사항

이 문서는 LangGraph 기반 오케스트레이터의 향후 개선 사항에 대한 구현 가이드입니다.

---

## 1. LLM 기반 의사결정 노드 추가

### 목표
`llm_decision_service`를 통합하여 LLM이 실행 모드(규칙 기반/정책 기반)를 동적으로 결정하도록 구현

### 현재 상태
- `llm_decision_service.py` 파일 존재 (주석 처리됨)
- `DecisionEngine`은 현재 규칙 기반으로만 동작

### 구현 단계

#### 1단계: LLM 서비스 설정

```python
# app/domain/ai.seoeunjin.com/orchestrator/llm_decision_service.py

from typing import Dict, Any, Optional
import logging
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate

logger = logging.getLogger(__name__)

class LLMDecisionService:
    """LLM 기반 의사결정 서비스"""
    
    def __init__(self, model_name: str = "gpt-4o-mini"):
        self.llm = ChatOpenAI(model=model_name, temperature=0)
        self.prompt_template = ChatPromptTemplate.from_messages([
            ("system", """당신은 에너지 최적화 시스템의 의사결정 엔진입니다.
            
요청 데이터와 컨텍스트를 분석하여 다음 중 하나를 선택하세요:
- "policy_based": 복잡한 최적화가 필요하거나 ML 예측이 필요한 경우
- "rule_based": 단순 계산이나 규칙 기반 처리로 충분한 경우

판단 기준:
1. 복잡도: 다중 에너지원 조합, 배터리 최적화, 시계열 예측 필요 시 → policy_based
2. 데이터: 과거 데이터가 충분하고 패턴이 명확한 경우 → rule_based
3. 요청 특성: 명시적 플래그나 특수 요구사항 확인
"""),
            ("user", """요청 데이터:
{request_data}

컨텍스트:
{context}

실행 모드를 결정하세요: policy_based 또는 rule_based
이유도 함께 설명해주세요."""),
        ])
    
    async def determine_execution_mode(
        self,
        request_data: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        LLM을 사용한 실행 모드 결정
        
        Returns:
            "policy_based" 또는 "rule_based"
        """
        try:
            prompt = self.prompt_template.format_messages(
                request_data=str(request_data),
                context=str(context or {})
            )
            
            response = await self.llm.ainvoke(prompt)
            decision = response.content.strip().lower()
            
            # 응답 파싱
            if "policy_based" in decision or "정책" in decision:
                mode = "policy_based"
            elif "rule_based" in decision or "규칙" in decision:
                mode = "rule_based"
            else:
                # 기본값: 정책 기반
                mode = "policy_based"
            
            logger.info(f"LLM 의사결정 결과: {mode} (응답: {decision[:100]})")
            return mode
            
        except Exception as e:
            logger.error(f"LLM 의사결정 실패: {e}, 기본값(policy_based) 사용")
            return "policy_based"
```

#### 2단계: 워크플로우 노드 업데이트

```python
# app/domain/ai.seoeunjin.com/orchestrator/workflow_nodes.py

async def decide_mode_node_llm(state: OrchestratorState, db=None) -> OrchestratorState:
    """
    LLM 기반 실행 모드 결정 노드
    """
    logger.info("노드 실행: LLM 기반 실행 모드 결정")
    
    request_data = state.get("request_data", {})
    context = state.get("context", {})
    
    try:
        from .llm_decision_service import LLMDecisionService
        
        llm_service = LLMDecisionService()
        execution_mode = await llm_service.determine_execution_mode(
            request_data,
            context
        )
        
        logger.info(f"LLM 실행 모드 결정: {execution_mode}")
        
        return {
            **state,
            "execution_mode": execution_mode,
            "step": "decide_mode_llm"
        }
    except Exception as e:
        logger.error(f"LLM 의사결정 실패: {e}, 규칙 기반으로 폴백")
        # 폴백: 규칙 기반 DecisionEngine 사용
        from .decision_engine import DecisionEngine
        decision_engine = DecisionEngine()
        execution_mode = decision_engine.determine_execution_mode(
            request_data,
            context
        )
        return {
            **state,
            "execution_mode": execution_mode.value,
            "step": "decide_mode_fallback"
        }
```

#### 3단계: 오케스트레이터 업데이트

```python
# app/domain/ai.seoeunjin.com/orchestrator/langgraph_orchestrator.py

def _build_workflow(self) -> StateGraph:
    """LLM 기반 의사결정 노드 사용"""
    workflow = StateGraph(OrchestratorState)
    
    workflow.add_node("gather_context", self._wrap_gather_context)
    workflow.add_node("decide_mode", self._wrap_decide_mode_llm)  # LLM 버전 사용
    workflow.add_node("policy_based", self._wrap_policy_based)
    workflow.add_node("rule_based", self._wrap_rule_based)
    
    # ... 나머지 엣지 설정 동일
```

### 환경 변수 설정

```env
# .env 파일에 추가
OPENAI_API_KEY=your_api_key_here
# 또는 다른 LLM 제공자 사용 시
ANTHROPIC_API_KEY=your_api_key_here  # Claude 사용 시
```

### 의존성 추가

```txt
# requirements.txt에 추가
langchain-openai>=0.2.0
# 또는
langchain-anthropic>=0.2.0  # Claude 사용 시
```

### 테스트 방법

```python
# 테스트 스크립트
from orchestrator import LangGraphAIOrchestrator
from bases.ai_bases import SessionLocal

db = SessionLocal()
orchestrator = LangGraphAIOrchestrator(db)

# LLM 기반 의사결정 테스트
result = await orchestrator.process_optimization({
    "region_code": "KR-JJ",
    "use_llm_decision": True  # LLM 사용 플래그
})
```

---

## 2. 체크포인트 기능 활성화

### 목표
워크플로우 실행 중간 상태를 저장하여 실패 시 복구하거나 재시도할 수 있도록 구현

### 구현 단계

#### 1단계: 체크포인트 저장소 설정

```python
# app/domain/ai.seoeunjin.com/orchestrator/checkpoint_storage.py

from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.postgres import PostgresSaver
from sqlalchemy import create_engine
import os

def get_checkpointer():
    """
    체크포인트 저장소 생성
    
    환경 변수에 따라 메모리 또는 PostgreSQL 사용
    """
    checkpoint_type = os.getenv("CHECKPOINT_TYPE", "memory")
    
    if checkpoint_type == "postgres":
        # PostgreSQL 기반 체크포인트 (프로덕션 권장)
        database_url = os.getenv("NEON_DATABASE_URL")
        if not database_url:
            raise ValueError("NEON_DATABASE_URL 환경 변수가 필요합니다")
        
        engine = create_engine(database_url)
        return PostgresSaver(engine)
    else:
        # 메모리 기반 체크포인트 (개발/테스트용)
        return MemorySaver()
```

#### 2단계: 오케스트레이터에 체크포인트 통합

```python
# app/domain/ai.seoeunjin.com/orchestrator/langgraph_orchestrator.py

from .checkpoint_storage import get_checkpointer

class LangGraphAIOrchestrator:
    def __init__(self, db: Session):
        self.db = db
        self.checkpointer = get_checkpointer()
        self.workflow = self._build_workflow()
    
    def _build_workflow(self) -> StateGraph:
        """체크포인트가 활성화된 워크플로우"""
        workflow = StateGraph(OrchestratorState)
        
        # ... 노드 및 엣지 설정 동일
        
        # 체크포인트와 함께 컴파일
        return workflow.compile(checkpointer=self.checkpointer)
    
    async def process_optimization(
        self,
        request_data: Dict[str, Any],
        thread_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        체크포인트를 사용한 최적화 처리
        
        Args:
            request_data: 최적화 요청 데이터
            thread_id: 스레드 ID (체크포인트 식별용, 없으면 자동 생성)
        """
        import uuid
        
        if not thread_id:
            thread_id = str(uuid.uuid4())
        
        config = {
            "configurable": {
                "thread_id": thread_id
            }
        }
        
        initial_state: OrchestratorState = {
            "request_data": request_data,
            "context": {},
            "execution_mode": None,
            "result": None,
            "timestamp": datetime.utcnow().isoformat(),
            "error": None,
            "step": None
        }
        
        # 체크포인트와 함께 실행
        final_state = self.workflow.invoke(initial_state, config=config)
        
        return final_state.get("result", {})
    
    async def resume_optimization(
        self,
        thread_id: str
    ) -> Dict[str, Any]:
        """
        중단된 워크플로우 재개
        
        Args:
            thread_id: 재개할 스레드 ID
        """
        config = {
            "configurable": {
                "thread_id": thread_id
            }
        }
        
        # 마지막 상태에서 재개
        final_state = self.workflow.invoke(None, config=config)
        
        return final_state.get("result", {})
```

#### 3단계: 데이터베이스 스키마 생성 (PostgreSQL 사용 시)

```sql
-- 체크포인트 테이블 생성 (LangGraph가 자동 생성하지만, 수동 생성도 가능)
CREATE TABLE IF NOT EXISTS checkpoints (
    thread_id VARCHAR(255) PRIMARY KEY,
    checkpoint_ns VARCHAR(255),
    checkpoint_id VARCHAR(255),
    checkpoint JSONB,
    parent_checkpoint_id VARCHAR(255),
    metadata JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_checkpoints_thread ON checkpoints(thread_id);
CREATE INDEX IF NOT EXISTS idx_checkpoints_parent ON checkpoints(parent_checkpoint_id);
```

### 환경 변수 설정

```env
# .env 파일에 추가
CHECKPOINT_TYPE=postgres  # 또는 "memory" (개발용)
```

### 사용 예시

```python
# 체크포인트와 함께 실행
orchestrator = LangGraphAIOrchestrator(db)
thread_id = "optimization_123"

# 첫 실행
result = await orchestrator.process_optimization(
    {"region_code": "KR-JJ"},
    thread_id=thread_id
)

# 실패 시 재시도 (같은 thread_id 사용)
try:
    result = await orchestrator.process_optimization(
        {"region_code": "KR-JJ"},
        thread_id=thread_id
    )
except Exception as e:
    # 재개
    result = await orchestrator.resume_optimization(thread_id)
```

---

## 3. 워크플로우 시각화 도구 추가

### 목표
LangGraph 워크플로우를 시각적으로 표현하여 디버깅 및 문서화 용이성 향상

### 구현 단계

#### 1단계: 시각화 유틸리티 생성

```python
# app/domain/ai.seoeunjin.com/orchestrator/visualization.py

from langgraph.graph import StateGraph
from typing import Optional
import os

def visualize_workflow(
    workflow: StateGraph,
    output_path: Optional[str] = None,
    format: str = "png"
) -> str:
    """
    워크플로우 시각화
    
    Args:
        workflow: LangGraph 워크플로우 객체
        output_path: 출력 파일 경로 (없으면 자동 생성)
        format: 출력 형식 ("png", "svg", "pdf")
    
    Returns:
        출력 파일 경로
    """
    try:
        # Mermaid 다이어그램 생성
        mermaid_diagram = workflow.get_graph().draw_mermaid()
        
        if output_path is None:
            output_path = f"workflow_diagram.{format}"
        
        # 파일로 저장
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(mermaid_diagram)
        
        print(f"워크플로우 다이어그램 저장: {output_path}")
        return output_path
        
    except Exception as e:
        print(f"시각화 실패: {e}")
        # 대안: 텍스트 기반 다이어그램
        return _generate_text_diagram(workflow, output_path)


def _generate_text_diagram(workflow: StateGraph, output_path: str) -> str:
    """텍스트 기반 다이어그램 생성"""
    graph = workflow.get_graph()
    
    diagram = "# AI Orchestrator Workflow\n\n"
    diagram += "```mermaid\n"
    diagram += "graph TD\n"
    
    # 노드 추가
    for node in graph.nodes:
        diagram += f"    {node.id}[{node.id}]\n"
    
    # 엣지 추가
    for edge in graph.edges:
        diagram += f"    {edge.source} --> {edge.target}\n"
    
    diagram += "```\n"
    
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(diagram)
    
    return output_path


def generate_workflow_documentation(
    workflow: StateGraph,
    output_path: str = "WORKFLOW_DOCUMENTATION.md"
) -> str:
    """
    워크플로우 문서 생성
    
    Args:
        workflow: LangGraph 워크플로우 객체
        output_path: 출력 파일 경로
    
    Returns:
        출력 파일 경로
    """
    graph = workflow.get_graph()
    
    doc = "# AI Orchestrator Workflow Documentation\n\n"
    doc += "## 개요\n\n"
    doc += "이 문서는 LangGraph 기반 AI 오케스트레이터 워크플로우를 설명합니다.\n\n"
    
    doc += "## 워크플로우 구조\n\n"
    doc += "```mermaid\n"
    doc += workflow.get_graph().draw_mermaid()
    doc += "\n```\n\n"
    
    doc += "## 노드 설명\n\n"
    for node in graph.nodes:
        doc += f"### {node.id}\n\n"
        doc += f"- **역할**: {node.id} 단계 처리\n"
        doc += f"- **입력**: State 객체\n"
        doc += f"- **출력**: 업데이트된 State 객체\n\n"
    
    doc += "## 엣지 설명\n\n"
    for edge in graph.edges:
        doc += f"- `{edge.source}` → `{edge.target}`\n"
    
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(doc)
    
    return output_path
```

#### 2단계: FastAPI 엔드포인트 추가

```python
# app/api/v1/optimization_router.py

@router.get("/workflow/diagram")
async def get_workflow_diagram():
    """
    워크플로우 다이어그램 반환
    """
    from orchestrator.langgraph_orchestrator import LangGraphAIOrchestrator
    from bases.ai_bases import SessionLocal
    
    db = SessionLocal()
    orchestrator = LangGraphAIOrchestrator(db)
    
    mermaid_diagram = orchestrator.workflow.get_graph().draw_mermaid()
    
    return {
        "diagram": mermaid_diagram,
        "format": "mermaid"
    }


@router.get("/workflow/documentation")
async def get_workflow_documentation():
    """
    워크플로우 문서 반환
    """
    from orchestrator.visualization import generate_workflow_documentation
    from orchestrator.langgraph_orchestrator import LangGraphAIOrchestrator
    from bases.ai_bases import SessionLocal
    
    db = SessionLocal()
    orchestrator = LangGraphAIOrchestrator(db)
    
    doc_path = generate_workflow_documentation(orchestrator.workflow)
    
    with open(doc_path, "r", encoding="utf-8") as f:
        documentation = f.read()
    
    return {
        "documentation": documentation,
        "format": "markdown"
    }
```

#### 3단계: 스크립트로 자동 생성

```python
# scripts/generate_workflow_docs.py

#!/usr/bin/env python3
"""
워크플로우 문서 자동 생성 스크립트
"""
import sys
from pathlib import Path

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / "app"))

from domain.ai.seoeunjin.com.orchestrator.langgraph_orchestrator import LangGraphAIOrchestrator
from domain.ai.seoeunjin.com.bases.ai_bases import SessionLocal
from domain.ai.seoeunjin.com.orchestrator.visualization import (
    visualize_workflow,
    generate_workflow_documentation
)

def main():
    db = SessionLocal()
    orchestrator = LangGraphAIOrchestrator(db)
    
    # 다이어그램 생성
    diagram_path = visualize_workflow(
        orchestrator.workflow,
        output_path="docs/workflow_diagram.png"
    )
    print(f"✓ 다이어그램 생성: {diagram_path}")
    
    # 문서 생성
    doc_path = generate_workflow_documentation(
        orchestrator.workflow,
        output_path="docs/WORKFLOW_DOCUMENTATION.md"
    )
    print(f"✓ 문서 생성: {doc_path}")

if __name__ == "__main__":
    main()
```

### 사용 방법

```bash
# 워크플로우 다이어그램 생성
python scripts/generate_workflow_docs.py

# API를 통한 다이어그램 조회
curl http://localhost:8000/api/v1/optimization/workflow/diagram
```

---

## 4. RE100, Green H2, Biochar 도메인에도 LangGraph 적용

### 목표
다른 도메인들도 LangGraph 기반 오케스트레이터로 전환하여 일관된 아키텍처 유지

### 구현 단계

#### 1단계: 공통 워크플로우 템플릿 생성

```python
# app/domain/common/orchestrator/base_langgraph_orchestrator.py

"""
공통 LangGraph 오케스트레이터 베이스 클래스
모든 도메인에서 재사용 가능한 기본 구조 제공
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, TypedDict, Optional
from sqlalchemy.orm import Session
from langgraph.graph import StateGraph, END
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class BaseOrchestratorState(TypedDict):
    """기본 오케스트레이터 State"""
    request_data: Dict[str, Any]
    context: Dict[str, Any]
    execution_mode: Optional[str]
    result: Optional[Dict[str, Any]]
    timestamp: Optional[str]
    error: Optional[str]
    step: Optional[str]


class BaseLangGraphOrchestrator(ABC):
    """
    공통 LangGraph 오케스트레이터 베이스 클래스
    
    모든 도메인 오케스트레이터가 상속받아 사용
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.workflow = self._build_workflow()
    
    @abstractmethod
    def _build_workflow(self) -> StateGraph:
        """도메인별 워크플로우 구성 (서브클래스에서 구현)"""
        pass
    
    @abstractmethod
    def gather_context_node(self, state: BaseOrchestratorState) -> BaseOrchestratorState:
        """컨텍스트 수집 노드 (도메인별 구현)"""
        pass
    
    @abstractmethod
    def decide_mode_node(self, state: BaseOrchestratorState) -> BaseOrchestratorState:
        """실행 모드 결정 노드 (도메인별 구현)"""
        pass
    
    @abstractmethod
    def policy_based_node(self, state: BaseOrchestratorState) -> BaseOrchestratorState:
        """정책 기반 실행 노드 (도메인별 구현)"""
        pass
    
    @abstractmethod
    def rule_based_node(self, state: BaseOrchestratorState) -> BaseOrchestratorState:
        """규칙 기반 실행 노드 (도메인별 구현)"""
        pass
    
    def route_by_mode(self, state: BaseOrchestratorState) -> str:
        """실행 모드에 따른 라우팅 (공통 로직)"""
        execution_mode = state.get("execution_mode")
        if execution_mode == "policy_based":
            return "policy_based"
        elif execution_mode == "rule_based":
            return "rule_based"
        else:
            return "rule_based"  # 기본값
    
    async def process_request(
        self,
        request_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """요청 처리 (공통 로직)"""
        initial_state: BaseOrchestratorState = {
            "request_data": request_data,
            "context": {},
            "execution_mode": None,
            "result": None,
            "timestamp": datetime.utcnow().isoformat(),
            "error": None,
            "step": None
        }
        
        final_state = self.workflow.invoke(initial_state)
        return final_state.get("result", {})
```

#### 2단계: RE100 도메인 적용

```python
# app/domain/re100/orchestrator/langgraph_re100_orchestrator.py

from typing import Dict, Any
from sqlalchemy.orm import Session
from langgraph.graph import StateGraph, END
from domain.common.orchestrator.base_langgraph_orchestrator import (
    BaseLangGraphOrchestrator,
    BaseOrchestratorState
)

class LangGraphRE100Orchestrator(BaseLangGraphOrchestrator):
    """RE100 도메인 LangGraph 오케스트레이터"""
    
    def _build_workflow(self) -> StateGraph:
        workflow = StateGraph(BaseOrchestratorState)
        
        workflow.add_node("gather_context", self.gather_context_node)
        workflow.add_node("decide_mode", self.decide_mode_node)
        workflow.add_node("policy_based", self.policy_based_node)
        workflow.add_node("rule_based", self.rule_based_node)
        
        workflow.set_entry_point("gather_context")
        workflow.add_edge("gather_context", "decide_mode")
        workflow.add_conditional_edges(
            "decide_mode",
            self.route_by_mode,
            {
                "policy_based": "policy_based",
                "rule_based": "rule_based"
            }
        )
        workflow.add_edge("policy_based", END)
        workflow.add_edge("rule_based", END)
        
        return workflow.compile()
    
    def gather_context_node(self, state: BaseOrchestratorState) -> BaseOrchestratorState:
        """RE100 컨텍스트 수집"""
        # RE100 도메인별 로직 구현
        pass
    
    def decide_mode_node(self, state: BaseOrchestratorState) -> BaseOrchestratorState:
        """RE100 실행 모드 결정"""
        # RE100 도메인별 로직 구현
        pass
    
    def policy_based_node(self, state: BaseOrchestratorState) -> BaseOrchestratorState:
        """RE100 정책 기반 실행"""
        # RE100 Agent 호출
        pass
    
    def rule_based_node(self, state: BaseOrchestratorState) -> BaseOrchestratorState:
        """RE100 규칙 기반 실행"""
        # RE100 Services 호출
        pass
```

#### 3단계: Green H2 도메인 적용

```python
# app/domain/greenh2.seoeunjin.com/orchestrator/langgraph_greenh2_orchestrator.py

# RE100과 동일한 패턴으로 구현
# Green H2 도메인 특성에 맞게 노드 함수 구현
```

#### 4단계: Biochar 도메인 적용

```python
# app/domain/biochar.seoeunjin.com/orchestrator/langgraph_biochar_orchestrator.py

# RE100과 동일한 패턴으로 구현
# Biochar 도메인 특성에 맞게 노드 함수 구현
```

### 마이그레이션 체크리스트

각 도메인에 대해 다음 단계를 수행:

- [ ] `BaseLangGraphOrchestrator` 상속 클래스 생성
- [ ] 도메인별 State 정의 (필요시)
- [ ] `gather_context_node` 구현
- [ ] `decide_mode_node` 구현
- [ ] `policy_based_node` 구현 (Agent 호출)
- [ ] `rule_based_node` 구현 (Services 호출)
- [ ] 워크플로우 그래프 구성
- [ ] 기존 오케스트레이터와 호환성 유지 (별칭 설정)
- [ ] 라우터 업데이트 (선택사항)
- [ ] 테스트 작성

### 우선순위

1. **RE100 도메인** (높음)
   - 복잡한 계산 경로가 많음
   - LangGraph 적용 효과가 큼

2. **Green H2 도메인** (중간)
   - 시장 지표 처리 로직
   - 중간 복잡도

3. **Biochar 도메인** (낮음)
   - 상대적으로 단순한 로직
   - 마지막에 적용

---

## 구현 순서 권장사항

1. **1단계**: LLM 기반 의사결정 노드 추가 (AI 도메인)
2. **2단계**: 체크포인트 기능 활성화 (AI 도메인)
3. **3단계**: 워크플로우 시각화 도구 추가 (공통)
4. **4단계**: RE100 도메인 LangGraph 적용
5. **5단계**: Green H2, Biochar 도메인 LangGraph 적용

각 단계는 독립적으로 구현 가능하며, 필요에 따라 순서를 조정할 수 있습니다.

