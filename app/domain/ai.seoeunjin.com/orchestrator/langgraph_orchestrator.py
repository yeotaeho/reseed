"""
LangGraph 기반 AI 도메인 오케스트레이터

기존 AIOrchestrator를 LangGraph 워크플로우로 전환한 버전입니다.
"""
from sqlalchemy.orm import Session
from typing import Dict, Any, Optional
import logging
from datetime import datetime

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from .workflow_state import OrchestratorState
from .workflow_nodes import (
    gather_context_node,
    decide_mode_node,
    policy_based_node,
    rule_based_node,
    route_by_mode
)

logger = logging.getLogger(__name__)


class LangGraphAIOrchestrator:
    """
    LangGraph 기반 AI 도메인 오케스트레이터
    
    역할:
    1. LangGraph 워크플로우로 최적화 프로세스 관리
    2. 상태 기반 워크플로우 추적
    3. 규칙 기반/정책 기반 자동 라우팅
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.workflow = self._build_workflow()
    
    def _build_workflow(self) -> StateGraph:
        """
        LangGraph 워크플로우 구성
        
        워크플로우 구조:
        1. gather_context → 컨텍스트 수집
        2. decide_mode → 실행 모드 결정
        3. policy_based 또는 rule_based → 실행
        4. END
        """
        # StateGraph 생성
        workflow = StateGraph(OrchestratorState)
        
        # 노드 추가
        workflow.add_node("gather_context", self._wrap_gather_context)
        workflow.add_node("decide_mode", self._wrap_decide_mode)
        workflow.add_node("policy_based", self._wrap_policy_based)
        workflow.add_node("rule_based", self._wrap_rule_based)
        
        # 엣지 추가
        workflow.set_entry_point("gather_context")
        workflow.add_edge("gather_context", "decide_mode")
        
        # 조건부 라우팅 (decide_mode → policy_based 또는 rule_based)
        workflow.add_conditional_edges(
            "decide_mode",
            route_by_mode,
            {
                "policy_based": "policy_based",
                "rule_based": "rule_based"
            }
        )
        
        # 종료 엣지
        workflow.add_edge("policy_based", END)
        workflow.add_edge("rule_based", END)
        
        # 체크포인트 설정 (선택사항)
        # memory = MemorySaver()
        # workflow = workflow.compile(checkpointer=memory)
        
        return workflow.compile()
    
    def _wrap_gather_context(self, state: OrchestratorState) -> OrchestratorState:
        """gather_context_node를 db와 함께 호출"""
        return gather_context_node(state, self.db)
    
    def _wrap_decide_mode(self, state: OrchestratorState) -> OrchestratorState:
        """decide_mode_node를 db와 함께 호출"""
        # decide_mode는 DB가 필요 없지만, 향후 확장을 위해 전달
        return decide_mode_node(state, self.db)
    
    def _wrap_policy_based(self, state: OrchestratorState) -> OrchestratorState:
        """policy_based_node를 db와 함께 호출"""
        return policy_based_node(state, self.db)
    
    def _wrap_rule_based(self, state: OrchestratorState) -> OrchestratorState:
        """rule_based_node를 db와 함께 호출"""
        return rule_based_node(state, self.db)
    
    async def process_optimization(
        self,
        request_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        최적화 처리 오케스트레이션 (LangGraph 기반)
        
        Args:
            request_data: 최적화 요청 데이터 (region_code 포함)
            
        Returns:
            최적화 결과
        """
        try:
            logger.info(f"LangGraph 오케스트레이터: 최적화 처리 시작 - {request_data.get('region_code', 'N/A')}")
            
            # 초기 State 생성
            initial_state: OrchestratorState = {
                "request_data": request_data,
                "context": {},
                "execution_mode": None,
                "result": None,
                "timestamp": datetime.utcnow().isoformat(),
                "error": None,
                "step": None
            }
            
            # 워크플로우 실행
            # LangGraph는 동기 실행이므로, 비동기 래퍼 필요
            import asyncio
            
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
            
            # 워크플로우 실행 (동기)
            final_state = self.workflow.invoke(initial_state)
            
            # 결과 추출
            result = final_state.get("result")
            if not result:
                result = {
                    "error": "워크플로우 실행 완료되었으나 결과가 없습니다",
                    "state": final_state
                }
            
            logger.info(f"LangGraph 오케스트레이터: 최적화 처리 완료 - 모드: {final_state.get('execution_mode')}")
            
            return result
            
        except Exception as e:
            logger.error(f"LangGraph 오케스트레이터 에러: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            
            return {
                "error": f"워크플로우 실행 실패: {str(e)}",
                "mode": "error"
            }

