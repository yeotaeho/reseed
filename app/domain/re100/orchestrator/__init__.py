"""
RE100 도메인 오케스트레이터 패키지

역할:
- 정책 기반 vs 규칙 기반 판단
- 적절한 실행 경로로 라우팅 (Agent 또는 Services)
- 컨텍스트 수집 및 결과 통합

LangGraph 기반 워크플로우 오케스트레이션 지원
"""

from .langgraph_re100_orchestrator import LangGraphRE100Orchestrator
from .decision_engine import DecisionEngine, ExecutionMode
from .llm_decision_service import LLMDecisionService

# 기존 코드 호환성을 위해 RE100Orchestrator 별칭 제공
# LangGraph 기반 구현 사용
RE100Orchestrator = LangGraphRE100Orchestrator

__all__ = [
    "RE100Orchestrator",  # LangGraph 기반 (기본값, 기존 코드 호환)
    "LangGraphRE100Orchestrator",  # 명시적 LangGraph 버전
    "DecisionEngine",
    "ExecutionMode",
    "LLMDecisionService",
]

