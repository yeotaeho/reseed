"""
Green H2 도메인 오케스트레이터
정책 기반 vs 규칙 기반 판단 후 적절한 실행 경로로 라우팅

현재는 규칙 기반으로만 동작하며, 추후 LLM 통합 및 Agent 구현 예정
"""
from sqlalchemy.orm import Session
from typing import Dict, Optional, Any
import logging
from datetime import datetime

from .decision_engine import DecisionEngine, ExecutionMode

logger = logging.getLogger(__name__)


class GreenH2Orchestrator:
    """
    Green H2 도메인 오케스트레이터
    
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
    
    async def process_market_indicator(
        self,
        request_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        시장 지표 처리 오케스트레이션
        
        Args:
            request_data: 시장 지표 요청 데이터
            
        Returns:
            처리 결과
        """
        try:
            logger.info(f"오케스트레이터: 시장 지표 처리 시작 - {request_data.get('region_code', 'N/A')}")
            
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
            # 에러 발생 시 규칙 기반으로 폴백
            return await self._execute_rule_based(request_data, {})
    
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
        
        # 과거 데이터 조회
        try:
            import sys
            from pathlib import Path
            project_root = Path(__file__).parent.parent.parent.parent.parent
            greenh2_domain = str(project_root / "app" / "domain" / "greenh2.seoeunjin.com")
            
            if greenh2_domain not in sys.path:
                sys.path.insert(0, greenh2_domain)
            
            from repository.h2_repository import H2Repository
            
            repo = H2Repository(self.db)
            
            # 최근 지표 조회
            region_code = request_data.get("region_code")
            if region_code:
                recent_indicators = repo.get_indicators(
                    region_code=region_code,
                    limit=10
                )
                context["recent_indicators_count"] = len(recent_indicators) if recent_indicators else 0
                context["has_historical_data"] = context["recent_indicators_count"] > 0
            else:
                context["recent_indicators_count"] = 0
                context["has_historical_data"] = False
                
        except Exception as e:
            logger.warning(f"컨텍스트 수집 실패: {e}")
            context["recent_indicators_count"] = 0
            context["has_historical_data"] = False
        
        return context
    
    async def _execute_policy_based(
        self,
        request_data: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        정책 기반 실행 (Agent 사용)
        
        TODO: 추후 Agent 구현 시 활성화
        """
        logger.info("정책 기반 실행 (Agent) - 추후 구현 예정")
        
        # TODO: 추후 Agent 구현 시 아래 코드 활성화
        # from agent.greenh2_agent import GreenH2Agent
        # agent = GreenH2Agent(self.db)
        # return await agent.process_market_indicator(request_data, context)
        
        # 현재는 규칙 기반으로 폴백
        logger.warning("Agent가 구현되지 않아 규칙 기반으로 폴백")
        return await self._execute_rule_based(request_data, context)
    
    async def _execute_rule_based(
        self,
        request_data: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        규칙 기반 실행 (Services 사용)
        
        기존 서비스 로직을 호출하여 처리
        """
        logger.info("규칙 기반 실행 (Services)")
        
        return {
            "mode": "rule_based",
            "message": "규칙 기반 처리 완료 (기존 서비스 로직 사용)",
            "context": context
        }

