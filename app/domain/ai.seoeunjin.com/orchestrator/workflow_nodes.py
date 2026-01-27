"""
LangGraph 워크플로우 노드 함수들
각 노드는 워크플로우의 한 단계를 담당합니다.
"""
from typing import Dict, Any
import logging
from datetime import datetime

from .workflow_state import OrchestratorState

logger = logging.getLogger(__name__)


def gather_context_node(state: OrchestratorState, db=None) -> OrchestratorState:
    """
    컨텍스트 수집 노드
    
    의사결정을 위한 컨텍스트 정보를 수집합니다.
    - 과거 최적화 결과 조회
    - 시스템 상태 확인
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
            import sys
            from pathlib import Path
            project_root = Path(__file__).parent.parent.parent.parent.parent
            ai_domain = str(project_root / "app" / "domain" / "ai.seoeunjin.com")
            ai_domain_str = str(ai_domain)
            
            # AI 도메인 경로를 sys.path 맨 앞에 확실히 배치
            if ai_domain_str in sys.path:
                sys.path.remove(ai_domain_str)
            sys.path.insert(0, ai_domain_str)
            
            # 모듈 캐시 정리 (repository와 models 패키지 제거)
            modules_to_remove = []
            for module_name in list(sys.modules.keys()):
                if module_name == 'repository' or module_name == 'models' or \
                   module_name.startswith('repository.') or module_name.startswith('models.'):
                    modules_to_remove.append(module_name)
            for module_name in modules_to_remove:
                try:
                    del sys.modules[module_name]
                except KeyError:
                    pass
            
            from repository.optimization_repository import OptimizationRepository
            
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
    
    규칙 기반 vs 정책 기반을 판단합니다.
    """
    logger.info("노드 실행: 실행 모드 결정")
    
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


def policy_based_node(state: OrchestratorState, db=None) -> OrchestratorState:
    """
    정책 기반 실행 노드 (Agent 사용)
    
    Agent가 직접 데이터 조회, 계산, 저장을 수행합니다.
    """
    logger.info("노드 실행: 정책 기반 (Agent)")
    
    request_data = state.get("request_data", {})
    context = state.get("context", {})
    
    try:
        # Agent 직접 호출
        import sys
        from pathlib import Path
        project_root = Path(__file__).parent.parent.parent.parent.parent
        ai_domain = str(project_root / "app" / "domain" / "ai.seoeunjin.com")
        ai_domain_str = str(ai_domain)
        
        # AI 도메인 경로를 sys.path 맨 앞에 확실히 배치
        if ai_domain_str in sys.path:
            sys.path.remove(ai_domain_str)
        sys.path.insert(0, ai_domain_str)
        
        # 모듈 캐시 정리
        modules_to_remove = []
        for module_name in list(sys.modules.keys()):
            if module_name == 'agent' or module_name.startswith('agent.'):
                modules_to_remove.append(module_name)
        for module_name in modules_to_remove:
            try:
                del sys.modules[module_name]
            except KeyError:
                pass
        
        from agent.h2_optimization_agent import H2OptimizationAgent
        
        agent = H2OptimizationAgent(db)
        
        # 비동기 호출 처리
        # LangGraph는 동기 함수를 기대하므로, 비동기 처리는 별도로 관리
        import asyncio
        
        # 이미 실행 중인 이벤트 루프가 있는지 확인
        try:
            loop = asyncio.get_running_loop()
            # 실행 중인 루프가 있으면 새 스레드에서 실행
            import concurrent.futures
            import threading
            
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
                result = future.result(timeout=300)  # 5분 타임아웃
                
        except RuntimeError:
            # 실행 중인 루프가 없으면 새로 생성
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
    
    최적화는 일반적으로 정책 기반이지만,
    단순 계산이 필요한 경우 규칙 기반 사용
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
    
    conditional_edge에서 사용됩니다.
    """
    execution_mode = state.get("execution_mode")
    
    if execution_mode == "policy_based":
        return "policy_based"
    elif execution_mode == "rule_based":
        return "rule_based"
    else:
        # 기본값: 정책 기반 (최적화는 Agent 사용)
        logger.warning(f"알 수 없는 실행 모드: {execution_mode}, 정책 기반으로 폴백")
        return "policy_based"

