"""
의사결정 엔진: 정책 기반 vs 규칙 기반 판단
현재는 규칙 기반으로 동작하며, 추후 LLM 통합 예정
"""
from typing import Dict, Any, Optional
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class ExecutionMode(Enum):
    """실행 모드"""
    POLICY_BASED = "policy_based"  # 정책 기반 (Agent 사용)
    RULE_BASED = "rule_based"      # 규칙 기반 (Services 사용)


class DecisionEngine:
    """의사결정 엔진 (현재는 규칙 기반, 추후 LLM 통합 예정)"""
    
    def __init__(self):
        # 정책 기반 사용 조건 설정 (현재는 하드코딩, 추후 LLM으로 판단)
        self.policy_based_conditions = {
            "use_ml_prediction": True,  # ML 예측 사용 여부
            "complex_optimization": True,  # 복잡한 최적화 필요 여부
            "historical_data_available": True,  # 과거 데이터 필요 여부
        }
    
    def determine_execution_mode(
        self,
        request_data: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None
    ) -> ExecutionMode:
        """
        실행 모드 결정 (현재는 규칙 기반, 추후 LLM으로 대체 예정)
        
        판단 기준:
        1. 요청에 ML/정책 기반 플래그가 있으면 → POLICY_BASED
        2. 복잡한 최적화가 필요하면 → POLICY_BASED
        3. 단순 계산이면 → RULE_BASED
        
        Args:
            request_data: 요청 데이터
            context: 추가 컨텍스트 (과거 데이터, 시스템 상태 등)
            
        Returns:
            ExecutionMode
        """
        # TODO: 추후 LLM 통합 시 아래 코드로 대체
        # return await self._llm_determine_mode(request_data, context)
        
        # 1. 명시적 플래그 확인
        if request_data.get("use_policy_based", False):
            logger.info("명시적 정책 기반 모드 요청")
            return ExecutionMode.POLICY_BASED
        
        # 2. 복잡도 기반 판단
        if self._requires_complex_optimization(request_data):
            logger.info("복잡한 최적화 필요 → 정책 기반 모드")
            return ExecutionMode.POLICY_BASED
        
        # 3. 기본값: 규칙 기반
        logger.info("규칙 기반 모드 사용")
        return ExecutionMode.RULE_BASED
    
    def _requires_complex_optimization(
        self,
        request_data: Dict[str, Any]
    ) -> bool:
        """
        복잡한 최적화가 필요한지 판단
        
        판단 기준:
        - 다중 에너지원 조합
        - 배터리 최적화 필요
        - 시계열 예측 필요
        - 비용 최적화 필요
        """
        # 다중 에너지원 조합
        energy_types = request_data.get("energy_type", "")
        if isinstance(energy_types, str) and "mixed" in energy_types.lower():
            return True
        
        # 배터리 최적화 요청
        if request_data.get("optimize_battery", False):
            return True
        
        # 시계열 예측 요청
        if request_data.get("forecast_hours", 0) > 24:
            return True
        
        # 비용 최적화 요청
        if request_data.get("optimize_cost", False):
            return True
        
        return False
    
    # TODO: 추후 LLM 통합 시 사용할 메서드
    # async def _llm_determine_mode(
    #     self,
    #     request_data: Dict[str, Any],
    #     context: Optional[Dict[str, Any]] = None
    # ) -> ExecutionMode:
    #     """
    #     LLM을 사용한 실행 모드 결정
    #     
    #     LLM 통합 시 llm_decision_service를 호출하여 판단
    #     """
    #     from .llm_decision_service import LLMDecisionService
    #     llm_service = LLMDecisionService()
    #     return await llm_service.determine_execution_mode(request_data, context)

