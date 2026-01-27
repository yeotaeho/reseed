"""
RE100 도메인 오케스트레이터
정책 기반 vs 규칙 기반 판단 후 적절한 실행 경로로 라우팅

현재는 규칙 기반으로만 동작하며, 추후 LLM 통합 및 Agent 구현 예정
"""
from sqlalchemy.orm import Session
from typing import Dict, Optional, Any
import logging
from datetime import datetime

from .decision_engine import DecisionEngine, ExecutionMode

logger = logging.getLogger(__name__)


class RE100Orchestrator:
    """
    RE100 도메인 오케스트레이터
    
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
    
    async def process_energy_report(
        self,
        request_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        에너지 리포트 처리 오케스트레이션
        
        Args:
            request_data: 리포트 요청 데이터
            
        Returns:
            처리 결과
        """
        try:
            logger.info(f"오케스트레이터: 에너지 리포트 처리 시작 - {request_data.get('region_code', 'N/A')}")
            
            # 1. 컨텍스트 수집 (과거 데이터, 시스템 상태 등)
            context = await self._gather_context(request_data)
            
            # 2. 실행 모드 결정
            # TODO: 추후 LLM 통합 시 아래 코드로 대체
            # execution_mode = await self.llm_decision_service.determine_execution_mode(
            #     request_data,
            #     context
            # )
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
    
    async def process_surplus_calculation(
        self,
        request_data: Dict[str, Any],
        calculation_type: str  # "wind", "solar", "combined"
    ) -> Dict[str, Any]:
        """
        잉여 전력 계산 오케스트레이션
        
        Args:
            request_data: 계산 요청 데이터
            calculation_type: 계산 타입 ("wind", "solar", "combined")
            
        Returns:
            계산 결과
        """
        try:
            logger.info(f"오케스트레이터: 잉여 전력 계산 시작 - {calculation_type}")
            
            # 잉여 전력 계산은 일반적으로 규칙 기반
            # TODO: 추후 복잡한 최적화가 필요한 경우 정책 기반으로 전환 가능
            return await self._execute_rule_based_surplus(request_data, calculation_type)
            
        except Exception as e:
            logger.error(f"오케스트레이터 에러: {str(e)}")
            raise
    
    async def _gather_context(
        self,
        request_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        의사결정을 위한 컨텍스트 수집
        
        Args:
            request_data: 요청 데이터
            
        Returns:
            컨텍스트 딕셔너리
        """
        context = {
            "timestamp": datetime.utcnow().isoformat(),
            "region_code": request_data.get("region_code"),
        }
        
        # 과거 데이터 조회 (최근 리포트)
        try:
            # RE100 도메인 경로 추가
            import sys
            from pathlib import Path
            project_root = Path(__file__).parent.parent.parent.parent.parent
            re100_domain = str(project_root / "app" / "domain" / "re100")
            
            if re100_domain not in sys.path:
                sys.path.insert(0, re100_domain)
            
            from repository.re100_repository import RE100Repository
            
            repo = RE100Repository(self.db)
            
            # 최근 리포트 조회
            region_code = request_data.get("region_code")
            if region_code:
                recent_reports = repo.get_reports(
                    region_code=region_code,
                    limit=10
                )
                context["recent_reports_count"] = len(recent_reports) if recent_reports else 0
                context["has_historical_data"] = context["recent_reports_count"] > 0
            else:
                context["recent_reports_count"] = 0
                context["has_historical_data"] = False
                
        except Exception as e:
            logger.warning(f"컨텍스트 수집 실패: {e}")
            context["recent_reports_count"] = 0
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
        # from agent.re100_agent import RE100Agent
        # agent = RE100Agent(self.db)
        # return await agent.process_energy_report(request_data, context)
        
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
        
        # 기존 로직은 라우터에서 직접 처리하거나
        # 여기서 서비스를 호출할 수 있음
        # 현재는 라우터에서 직접 처리하도록 유지
        
        return {
            "mode": "rule_based",
            "message": "규칙 기반 처리 완료 (기존 서비스 로직 사용)",
            "context": context
        }
    
    async def _execute_rule_based_surplus(
        self,
        request_data: Dict[str, Any],
        calculation_type: str
    ) -> Dict[str, Any]:
        """
        규칙 기반 잉여 전력 계산 (Services 사용)
        
        기존 SurplusService를 호출하여 처리
        """
        logger.info(f"규칙 기반 잉여 전력 계산: {calculation_type}")
        
        # RE100 도메인 경로 추가
        import sys
        from pathlib import Path
        project_root = Path(__file__).parent.parent.parent.parent.parent
        re100_domain = str(project_root / "app" / "domain" / "re100")
        
        if re100_domain not in sys.path:
            sys.path.insert(0, re100_domain)
        
        from services.surplus_service import SurplusService
        
        service = SurplusService(self.db)
        
        # 계산 타입에 따라 적절한 메서드 호출
        if calculation_type == "wind":
            return service.calculate_wind_surplus(
                request_data.get("region_name", ""),
                request_data.get("wind_speed", 0.0),
                current_demand=request_data.get("current_demand"),
                save_to_db=request_data.get("save_to_db", True),
                use_realtime_demand=request_data.get("use_realtime_demand", True)
            )
        elif calculation_type == "solar":
            return service.calculate_solar_surplus(
                request_data.get("region_name", ""),
                request_data.get("irradiance", 0.0),
                current_demand=request_data.get("current_demand"),
                cloud_cover=request_data.get("cloud_cover", 0.0),
                save_to_db=request_data.get("save_to_db", True),
                use_realtime_demand=request_data.get("use_realtime_demand", True)
            )
        elif calculation_type == "combined":
            return service.calculate_combined_surplus(
                request_data.get("region_name", ""),
                request_data.get("wind_speed", 0.0),
                request_data.get("irradiance", 0.0),
                current_demand=request_data.get("current_demand"),
                cloud_cover=request_data.get("cloud_cover", 0.0),
                save_to_db=request_data.get("save_to_db", True),
                use_realtime_demand=request_data.get("use_realtime_demand", True)
            )
        else:
            raise ValueError(f"알 수 없는 계산 타입: {calculation_type}")

