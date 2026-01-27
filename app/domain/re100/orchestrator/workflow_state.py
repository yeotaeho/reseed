"""
LangGraph 워크플로우 State 정의 (RE100 도메인)
"""
from typing import TypedDict, Optional, Dict, Any
from datetime import datetime


class RE100OrchestratorState(TypedDict):
    """
    RE100 오케스트레이터 워크플로우 상태
    
    LangGraph에서 사용하는 State 객체로,
    워크플로우 전체에서 공유되는 상태 정보를 담습니다.
    """
    # 입력 데이터
    request_data: Dict[str, Any]  # 리포트 요청 데이터 (region_code 등)
    
    # 컨텍스트 정보
    context: Dict[str, Any]  # 수집된 컨텍스트 (과거 데이터, 시스템 상태 등)
    
    # 실행 모드 결정 결과
    execution_mode: Optional[str]  # "policy_based" 또는 "rule_based"
    
    # 실행 결과
    result: Optional[Dict[str, Any]]  # 최종 실행 결과
    
    # 메타 정보
    timestamp: Optional[str]  # 처리 시작 시간
    error: Optional[str]  # 에러 메시지 (있는 경우)
    step: Optional[str]  # 현재 실행 중인 단계
    
    # RE100 특화 필드
    calculation_type: Optional[str]  # 잉여 전력 계산 타입 ("wind", "solar", "combined")

