"""
LangGraph 워크플로우 노드 함수들

최적화됨:
- 모듈 로드 로직 단순화
- 중복 코드 제거
"""
from typing import Dict, Any
import logging
from datetime import datetime
from pathlib import Path
import sys
import importlib.util

from .workflow_state import OrchestratorState

logger = logging.getLogger(__name__)

# 프로젝트 루트 경로 (모듈 레벨에서 한 번만 계산)
_PROJECT_ROOT = Path(__file__).parent.parent.parent.parent.parent
_AI_DOMAIN = str(_PROJECT_ROOT / "app" / "domain" / "ai.seoeunjin.com")


def _load_module_from_path(module_name: str, file_path: Path):
    """파일 경로에서 모듈 로드 (캐싱 지원)"""
    if module_name in sys.modules:
        return sys.modules[module_name]
    
    if not file_path.exists():
        raise ImportError(f"모듈 파일을 찾을 수 없습니다: {file_path}")
    
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec and spec.loader:
        module = importlib.util.module_from_spec(spec)
        module.__file__ = str(file_path)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)
        return module
    raise ImportError(f"모듈 로드 실패: {file_path}")


def _ensure_domain_path(domain_path: str):
    """도메인 경로를 sys.path 맨 앞에 추가"""
    if domain_path in sys.path:
        if sys.path[0] != domain_path:
            sys.path.remove(domain_path)
            sys.path.insert(0, domain_path)
    else:
        sys.path.insert(0, domain_path)


def gather_context_node(state: OrchestratorState, db=None) -> OrchestratorState:
    """
    컨텍스트 수집 노드
    
    의사결정을 위한 컨텍스트 정보를 수집합니다.
    """
    logger.info("노드 실행: 컨텍스트 수집")
    
    request_data = state.get("request_data", {})
    context = {
        "timestamp": datetime.utcnow().isoformat(),
        "region_code": request_data.get("region_code"),
    }
    
    # 과거 최적화 결과 조회
    region_code = request_data.get("region_code")
    if region_code and db:
        try:
            _ensure_domain_path(_AI_DOMAIN)
            
            opt_repo_module = _load_module_from_path(
                "ai_optimization_repository",
                Path(_AI_DOMAIN) / "repository" / "optimization_repository.py"
            )
            OptimizationRepository = opt_repo_module.OptimizationRepository
            
            repo = OptimizationRepository(db)
            recent_results = repo.get_results(
                region_code=region_code,
                limit=10
            )
            context["recent_results_count"] = len(recent_results) if recent_results else 0
            context["has_historical_data"] = context["recent_results_count"] > 0
        except Exception as e:
            logger.warning(f"컨텍스트 수집 실패: {e}")
            context["recent_results_count"] = 0
            context["has_historical_data"] = False
    else:
        context["recent_results_count"] = 0
        context["has_historical_data"] = False
    
    return {
        **state,
        "context": context,
        "step": "gather_context"
    }


def decide_mode_node(state: OrchestratorState, db) -> OrchestratorState:
    """
    실행 모드 결정 노드
    """
    logger.info("노드 실행: 실행 모드 결정")
    
    request_data = state.get("request_data", {})
    context = state.get("context", {})
    
    from .decision_engine import DecisionEngine
    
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


def policy_based_node(state: OrchestratorState, db=None) -> OrchestratorState:
    """
    정책 기반 실행 노드 (Agent 사용)
    """
    logger.info("노드 실행: 정책 기반 (Agent)")
    
    request_data = state.get("request_data", {})
    context = state.get("context", {})
    
    try:
        _ensure_domain_path(_AI_DOMAIN)
        
        agent_module = _load_module_from_path(
            "h2_optimization_agent_module",
            Path(_AI_DOMAIN) / "agent" / "h2_optimization_agent.py"
        )
        H2OptimizationAgent = agent_module.H2OptimizationAgent
        
        agent = H2OptimizationAgent(db)
        
        # 비동기 호출 처리
        import asyncio
        
        try:
            loop = asyncio.get_running_loop()
            # 실행 중인 루프가 있으면 새 스레드에서 실행
            import concurrent.futures
            
            def run_in_thread():
                new_loop = asyncio.new_event_loop()
                asyncio.set_event_loop(new_loop)
                try:
                    return new_loop.run_until_complete(
                        agent.run_optimization(request_data.get("region_code"))
                    )
                finally:
                    new_loop.close()
            
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(run_in_thread)
                result = future.result(timeout=300)
                
        except RuntimeError:
            # 실행 중인 루프가 없으면 직접 실행
            result = asyncio.run(
                agent.run_optimization(request_data.get("region_code"))
            )
        
        if result:
            result["mode"] = "policy_based"
            result["orchestrator_context"] = context
        
        return {
            **state,
            "result": result or {"error": "최적화 실행 실패"},
            "step": "policy_based"
        }
        
    except Exception as e:
        logger.error(f"정책 기반 실행 실패: {e}")
        return {
            **state,
            "error": str(e),
            "result": {"error": f"정책 기반 실행 실패: {str(e)}"},
            "step": "policy_based"
        }


def rule_based_node(state: OrchestratorState, db=None) -> OrchestratorState:
    """
    규칙 기반 실행 노드 (Services 사용)
    """
    logger.info("노드 실행: 규칙 기반 (Services)")
    
    context = state.get("context", {})
    
    return {
        **state,
        "result": {
            "mode": "rule_based",
            "message": "규칙 기반 처리 완료",
            "context": context
        },
        "step": "rule_based"
    }


def route_by_mode(state: OrchestratorState) -> str:
    """
    실행 모드에 따른 라우팅 함수
    """
    execution_mode = state.get("execution_mode")
    
    if execution_mode == "policy_based":
        return "policy_based"
    elif execution_mode == "rule_based":
        return "rule_based"
    else:
        logger.warning(f"알 수 없는 실행 모드: {execution_mode}, 정책 기반으로 폴백")
        return "policy_based"
