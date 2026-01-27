"""
AI 도메인 오케스트레이터
정책 기반 vs 규칙 기반 판단 후 적절한 실행 경로로 라우팅

최적화는 일반적으로 정책 기반 (Agent 사용)
"""
from sqlalchemy.orm import Session
from typing import Dict, Optional, Any
import logging
from datetime import datetime

from .decision_engine import DecisionEngine, ExecutionMode

logger = logging.getLogger(__name__)


class AIOrchestrator:
    """
    AI 도메인 오케스트레이터
    
    역할:
    1. 요청을 받아 실행 모드 결정 (정책 기반 vs 규칙 기반)
    2. 적절한 실행 경로로 라우팅 (Agent 또는 Services)
    3. 컨텍스트 수집 및 결과 통합
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.decision_engine = DecisionEngine()
        # TODO: 추후 LLM 통합 시 활성화
        # from .llm_decision_service import LLMDecisionService
        # self.llm_decision_service = LLMDecisionService()
    
    async def process_optimization(
        self,
        request_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        최적화 처리 오케스트레이션
        
        Args:
            request_data: 최적화 요청 데이터 (region_code 포함)
            
        Returns:
            최적화 결과
        """
        try:
            logger.info(f"오케스트레이터: 최적화 처리 시작 - {request_data.get('region_code', 'N/A')}")
            
            # 1. 컨텍스트 수집
            context = await self._gather_context(request_data)
            
            # 2. 실행 모드 결정
            execution_mode = self.decision_engine.determine_execution_mode(
                request_data,
                context
            )
            
            logger.info(f"오케스트레이터: 실행 모드 결정 - {execution_mode.value}")
            
            # 3. 모드에 따라 라우팅
            if execution_mode == ExecutionMode.POLICY_BASED:
                return await self._execute_policy_based(request_data, context)
            else:
                return await self._execute_rule_based(request_data, context)
                
        except Exception as e:
            logger.error(f"오케스트레이터 에러: {str(e)}")
            # 에러 발생 시 정책 기반으로 폴백 (최적화는 Agent 사용)
            return await self._execute_policy_based(request_data, {})
    
    async def _gather_context(
        self,
        request_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        의사결정을 위한 컨텍스트 수집
        """
        context = {
            "timestamp": datetime.utcnow().isoformat(),
            "region_code": request_data.get("region_code"),
        }
        
        # 과거 최적화 결과 조회
        try:
            import sys
            from pathlib import Path
            project_root = Path(__file__).parent.parent.parent.parent.parent
            ai_domain = str(project_root / "app" / "domain" / "ai.seoeunjin.com")
            
            if ai_domain not in sys.path:
                sys.path.insert(0, ai_domain)
            
            from repository.optimization_repository import OptimizationRepository
            
            repo = OptimizationRepository(self.db)
            
            # 최근 최적화 결과 조회
            region_code = request_data.get("region_code")
            if region_code:
                recent_results = repo.get_results(
                    region_code=region_code,
                    limit=10
                )
                context["recent_results_count"] = len(recent_results) if recent_results else 0
                context["has_historical_data"] = context["recent_results_count"] > 0
            else:
                context["recent_results_count"] = 0
                context["has_historical_data"] = False
                
        except Exception as e:
            logger.warning(f"컨텍스트 수집 실패: {e}")
            context["recent_results_count"] = 0
            context["has_historical_data"] = False
        
        return context
    
    async def _execute_policy_based(
        self,
        request_data: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        정책 기반 실행 (Agent 사용)
        
        Agent가 직접 데이터 조회, 계산, 저장을 수행
        """
        logger.info("정책 기반 실행 (Agent)")
        
        # Agent 직접 호출 (Service 거치지 않음)
        from agent.h2_optimization_agent import H2OptimizationAgent
        
        agent = H2OptimizationAgent(self.db)
        result = await agent.run_optimization(request_data.get("region_code"))
        
        if result:
            result["mode"] = "policy_based"
            result["orchestrator_context"] = context
        
        return result or {"error": "최적화 실행 실패"}
    
    async def _execute_rule_based(
        self,
        request_data: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        규칙 기반 실행 (Services 사용)
        
        최적화는 일반적으로 정책 기반이지만,
        단순 계산이 필요한 경우 규칙 기반 사용
        """
        logger.info("규칙 기반 실행 (Services)")
        
        # 최적화는 일반적으로 Agent 사용
        # 규칙 기반은 단순 계산에만 사용
        return {
            "mode": "rule_based",
            "message": "규칙 기반 처리 완료",
            "context": context
        }

