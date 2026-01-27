"""
LangGraph 기반 Biochar 도메인 오케스트레이터

기존 BiocharOrchestrator를 LangGraph 워크플로우로 전환한 버전입니다.
"""
from sqlalchemy.orm import Session
from typing import Dict, Any, Optional
import logging
from datetime import datetime

from langgraph.graph import StateGraph, END

from .workflow_state import BiocharOrchestratorState
from .workflow_nodes import (
    gather_context_node,
    decide_mode_node,
    policy_based_node,
    rule_based_node,
    route_by_mode
)

logger = logging.getLogger(__name__)


class LangGraphBiocharOrchestrator:
    """
    LangGraph 기반 Biochar 도메인 오케스트레이터
    
    역할:
    1. LangGraph 워크플로우로 환경 지표/설정 처리 프로세스 관리
    2. 상태 기반 워크플로우 추적
    3. 규칙 기반/정책 기반 자동 라우팅
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.workflow = self._build_workflow()
    
    def _build_workflow(self) -> StateGraph:
        """
        환경 지표/설정 처리 워크플로우 구성
        
        워크플로우 구조:
        1. gather_context → 컨텍스트 수집
        2. decide_mode → 실행 모드 결정
        3. policy_based 또는 rule_based → 실행
        4. END
        """
        workflow = StateGraph(BiocharOrchestratorState)
        
        # 노드 추가
        workflow.add_node("gather_context", self._wrap_gather_context)
        workflow.add_node("decide_mode", self._wrap_decide_mode)
        workflow.add_node("policy_based", self._wrap_policy_based)
        workflow.add_node("rule_based", self._wrap_rule_based)
        
        # 엣지 추가
        workflow.set_entry_point("gather_context")
        workflow.add_edge("gather_context", "decide_mode")
        
        # 조건부 라우팅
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
        
        return workflow.compile()
    
    def _wrap_gather_context(self, state: BiocharOrchestratorState) -> BiocharOrchestratorState:
        """gather_context_node를 db와 함께 호출"""
        return gather_context_node(state, self.db)
    
    def _wrap_decide_mode(self, state: BiocharOrchestratorState) -> BiocharOrchestratorState:
        """decide_mode_node를 db와 함께 호출"""
        return decide_mode_node(state, self.db)
    
    def _wrap_policy_based(self, state: BiocharOrchestratorState) -> BiocharOrchestratorState:
        """policy_based_node를 db와 함께 호출"""
        return policy_based_node(state, self.db)
    
    def _wrap_rule_based(self, state: BiocharOrchestratorState) -> BiocharOrchestratorState:
        """rule_based_node를 db와 함께 호출"""
        return rule_based_node(state, self.db)
    
    async def process_environmental_indicator(
        self,
        request_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        환경 지표 처리 오케스트레이션 (LangGraph 기반)
        
        Args:
            request_data: 환경 지표 요청 데이터
            
        Returns:
            처리 결과
        """
        try:
            logger.info(f"LangGraph 오케스트레이터: 환경 지표 처리 시작")
            
            # 초기 State 생성
            initial_state: BiocharOrchestratorState = {
                "request_data": request_data,
                "context": {},
                "execution_mode": None,
                "result": None,
                "timestamp": datetime.utcnow().isoformat(),
                "error": None,
                "step": None,
                "request_type": "indicator"
            }
            
            # 워크플로우 실행
            import asyncio
            
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
            
            final_state = self.workflow.invoke(initial_state)
            
            # 결과 추출
            result = final_state.get("result")
            if not result:
                result = {
                    "error": "워크플로우 실행 완료되었으나 결과가 없습니다",
                    "state": final_state
                }
            
            logger.info(f"LangGraph 오케스트레이터: 환경 지표 처리 완료 - 모드: {final_state.get('execution_mode')}")
            
            return result
            
        except Exception as e:
            logger.error(f"LangGraph 오케스트레이터 에러: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            
            return {
                "error": f"워크플로우 실행 실패: {str(e)}",
                "mode": "error"
            }
    
    async def process_environmental_config(
        self,
        request_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        환경 설정 처리 오케스트레이션 (LangGraph 기반)
        
        Args:
            request_data: 환경 설정 요청 데이터
            
        Returns:
            처리 결과
        """
        try:
            logger.info(f"LangGraph 오케스트레이터: 환경 설정 처리 시작")
            
            # 환경 설정은 일반적으로 규칙 기반
            # 초기 State 생성
            initial_state: BiocharOrchestratorState = {
                "request_data": request_data,
                "context": {},
                "execution_mode": "rule_based",  # 환경 설정은 규칙 기반
                "result": None,
                "timestamp": datetime.utcnow().isoformat(),
                "error": None,
                "step": None,
                "request_type": "config"
            }
            
            # 워크플로우 실행
            import asyncio
            
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
            
            final_state = self.workflow.invoke(initial_state)
            
            # 결과 추출
            result = final_state.get("result")
            if not result:
                result = {
                    "error": "워크플로우 실행 완료되었으나 결과가 없습니다",
                    "state": final_state
                }
            
            logger.info(f"LangGraph 오케스트레이터: 환경 설정 처리 완료")
            
            return result
            
        except Exception as e:
            logger.error(f"LangGraph 오케스트레이터 에러: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            
            return {
                "error": f"워크플로우 실행 실패: {str(e)}",
                "mode": "error"
            }

