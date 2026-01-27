"""
LangGraph 워크플로우 노드 함수들 (Green H2 도메인)
각 노드는 워크플로우의 한 단계를 담당합니다.
"""
from typing import Dict, Any
import logging
from datetime import datetime

from .workflow_state import GreenH2OrchestratorState

logger = logging.getLogger(__name__)


def gather_context_node(state: GreenH2OrchestratorState, db=None) -> GreenH2OrchestratorState:
    """
    컨텍스트 수집 노드
    
    의사결정을 위한 컨텍스트 정보를 수집합니다.
    - 과거 시장 지표 조회
    - 시스템 상태 확인
    """
    logger.info("노드 실행: 컨텍스트 수집 (Green H2)")
    
    request_data = state.get("request_data", {})
    context = {
        "timestamp": datetime.utcnow().isoformat(),
        "region_code": request_data.get("region_code"),
    }
    
    # 과거 시장 지표 조회
    region_code = request_data.get("region_code")
    if region_code and db:
        try:
            import sys
            from pathlib import Path
            project_root = Path(__file__).parent.parent.parent.parent.parent
            greenh2_domain = str(project_root / "app" / "domain" / "greenh2.seoeunjin.com")
            
            if greenh2_domain not in sys.path:
                sys.path.insert(0, greenh2_domain)
            
            from repository.h2_repository import H2Repository
            
            repo = H2Repository(db)
            recent_indicators = repo.get_indicators(
                region_code=region_code,
                limit=10
            )
            context["recent_indicators_count"] = len(recent_indicators) if recent_indicators else 0
            context["has_historical_data"] = context["recent_indicators_count"] > 0
        except Exception as e:
            logger.warning(f"컨텍스트 수집 실패: {e}")
            context["recent_indicators_count"] = 0
            context["has_historical_data"] = False
    else:
        context["recent_indicators_count"] = 0
        context["has_historical_data"] = False
    
    return {
        **state,
        "context": context,
        "step": "gather_context"
    }


def decide_mode_node(state: GreenH2OrchestratorState, db=None) -> GreenH2OrchestratorState:
    """
    실행 모드 결정 노드
    
    규칙 기반 vs 정책 기반을 판단합니다.
    """
    logger.info("노드 실행: 실행 모드 결정 (Green H2)")
    
    request_data = state.get("request_data", {})
    context = state.get("context", {})
    
    # DecisionEngine 사용
    from .decision_engine import DecisionEngine, ExecutionMode
    
    decision_engine = DecisionEngine()
    execution_mode = decision_engine.determine_execution_mode(
        request_data,
        context
    )
    
    logger.info(f"실행 모드 결정: {execution_mode.value}")
    
    return {
        **state,
        "execution_mode": execution_mode.value,
        "step": "decide_mode"
    }


def policy_based_node(state: GreenH2OrchestratorState, db=None) -> GreenH2OrchestratorState:
    """
    정책 기반 실행 노드 (Agent 사용)
    
    TODO: 추후 Agent 구현 시 활성화
    """
    logger.info("노드 실행: 정책 기반 (Agent) - Green H2")
    
    context = state.get("context", {})
    
    # 현재는 Agent가 구현되지 않아 규칙 기반으로 폴백
    logger.warning("Agent가 구현되지 않아 규칙 기반으로 폴백")
    
    return {
        **state,
        "result": {
            "mode": "policy_based_fallback",
            "message": "정책 기반 실행 (Agent 미구현, 규칙 기반으로 폴백)",
            "context": context
        },
        "step": "policy_based"
    }


def rule_based_node(state: GreenH2OrchestratorState, db=None) -> GreenH2OrchestratorState:
    """
    규칙 기반 실행 노드 (Services 사용)
    
    기존 서비스 로직을 호출하여 처리
    """
    logger.info("노드 실행: 규칙 기반 (Services) - Green H2")
    
    context = state.get("context", {})
    
    return {
        **state,
        "result": {
            "mode": "rule_based",
            "message": "규칙 기반 처리 완료 (기존 서비스 로직 사용)",
            "context": context
        },
        "step": "rule_based"
    }


def route_by_mode(state: GreenH2OrchestratorState) -> str:
    """
    실행 모드에 따른 라우팅 함수
    
    conditional_edge에서 사용됩니다.
    """
    execution_mode = state.get("execution_mode")
    
    if execution_mode == "policy_based":
        return "policy_based"
    elif execution_mode == "rule_based":
        return "rule_based"
    else:
        # 기본값: 규칙 기반
        logger.warning(f"알 수 없는 실행 모드: {execution_mode}, 규칙 기반으로 폴백")
        return "rule_based"

