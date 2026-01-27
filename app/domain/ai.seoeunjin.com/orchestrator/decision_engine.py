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
            "use_ml_prediction": True,
            "complex_optimization": True,
            "historical_data_available": True,
        }
    
    def determine_execution_mode(
        self,
        request_data: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None
    ) -> ExecutionMode:
        """
        실행 모드 결정 (현재는 규칙 기반, 추후 LLM으로 대체 예정)
        
        최적화는 일반적으로 정책 기반 (Agent 사용)
        
        Args:
            request_data: 요청 데이터
            context: 추가 컨텍스트
            
        Returns:
            ExecutionMode
        """
        # TODO: 추후 LLM 통합 시 아래 코드로 대체
        # return await self._llm_determine_mode(request_data, context)
        
        # 1. 명시적 플래그 확인
        if request_data.get("use_policy_based", False):
            logger.info("명시적 정책 기반 모드 요청")
            return ExecutionMode.POLICY_BASED
        
        # 2. 최적화는 기본적으로 정책 기반 (Agent 사용)
        # 최적화는 복잡한 의사결정이므로 Agent 사용
        logger.info("최적화 요청 → 정책 기반 모드 (Agent 사용)")
        return ExecutionMode.POLICY_BASED

