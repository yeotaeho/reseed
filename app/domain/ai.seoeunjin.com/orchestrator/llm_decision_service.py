"""
LLM 기반 의사결정 서비스 (추후 구현 예정)
ExaOne 또는 다른 LLM API를 사용하여 정책/규칙 판단

현재는 주석 처리되어 있으며, 추후 LLM API 통합 시 활성화 예정
"""
import logging
from typing import Dict, Any, Optional
from enum import Enum

logger = logging.getLogger(__name__)

class ExecutionMode(Enum):
    """실행 모드"""
    POLICY_BASED = "policy_based"
    RULE_BASED = "rule_based"


class LLMDecisionService:
    """
    LLM 기반 의사결정 서비스 (추후 구현)
    
    현재는 사용하지 않으며, 추후 ExaOne 또는 다른 LLM API 통합 시 활성화 예정
    """
    
    def __init__(self):
        logger.info("LLMDecisionService 초기화 (현재 비활성화 상태)")
    
    async def determine_execution_mode(
        self,
        request_data: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None
    ) -> ExecutionMode:
        """
        LLM을 사용하여 실행 모드 결정 (추후 구현)
        """
        # TODO: 추후 LLM 통합 시 구현
        logger.warning("LLM 의사결정 서비스가 비활성화되어 있습니다. 규칙 기반으로 폴백")
        return ExecutionMode.POLICY_BASED  # 최적화는 기본적으로 정책 기반

