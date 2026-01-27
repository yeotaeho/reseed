"""
LLM 기반 의사결정 서비스 (추후 구현 예정)
ExaOne 또는 다른 LLM API를 사용하여 정책/규칙 판단

현재는 주석 처리되어 있으며, 추후 LLM API 통합 시 활성화 예정
"""
import os
import json
import logging
from typing import Dict, Any, Optional
from enum import Enum
# import httpx  # 추후 LLM 통합 시 사용
from datetime import datetime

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
        # TODO: 추후 LLM 통합 시 활성화
        # ExaOne API 설정 (환경 변수에서 로드)
        # self.exaone_api_key = os.getenv("EXAONE_API_KEY", "")
        # self.exaone_api_url = os.getenv(
        #     "EXAONE_API_URL", 
        #     "https://api.exaone.ai/v1/chat/completions"
        # )
        
        # 폴백: OpenAI 호환 API도 지원
        # self.openai_api_key = os.getenv("OPENAI_API_KEY", "")
        # self.openai_api_url = os.getenv(
        #     "OPENAI_API_URL",
        #     "https://api.openai.com/v1/chat/completions"
        # )
        
        # 캐시 설정 (Redis 사용 가능)
        # self.use_cache = os.getenv("LLM_DECISION_CACHE", "true").lower() == "true"
        # self.cache_ttl = int(os.getenv("LLM_DECISION_CACHE_TTL", "3600"))  # 1시간
        
        logger.info("LLMDecisionService 초기화 (현재 비활성화 상태)")
    
    async def determine_execution_mode(
        self,
        request_data: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None
    ) -> ExecutionMode:
        """
        LLM을 사용하여 실행 모드 결정 (추후 구현)
        
        Args:
            request_data: 요청 데이터
            context: 추가 컨텍스트 (과거 데이터, 시스템 상태 등)
            
        Returns:
            ExecutionMode
        """
        # TODO: 추후 LLM 통합 시 아래 코드 활성화
        # # 1. 캐시 확인 (동일한 요청 패턴)
        # cache_key = self._generate_cache_key(request_data)
        # if self.use_cache:
        #     cached_result = await self._get_cached_decision(cache_key)
        #     if cached_result:
        #         logger.info(f"캐시된 의사결정 사용: {cached_result}")
        #         return ExecutionMode(cached_result)
        # 
        # # 2. LLM 프롬프트 생성
        # prompt = self._build_decision_prompt(request_data, context)
        # 
        # # 3. LLM 호출
        # try:
        #     decision = await self._call_llm(prompt)
        #     
        #     # 4. 결과 캐싱
        #     if self.use_cache:
        #         await self._cache_decision(cache_key, decision)
        #     
        #     return ExecutionMode(decision)
        #     
        # except Exception as e:
        #     logger.error(f"LLM 의사결정 실패: {e}, 규칙 기반으로 폴백")
        #     # 폴백: 규칙 기반
        #     return ExecutionMode.RULE_BASED
        
        # 현재는 규칙 기반으로 폴백
        logger.warning("LLM 의사결정 서비스가 비활성화되어 있습니다. 규칙 기반으로 폴백")
        return ExecutionMode.RULE_BASED
    
    # TODO: 추후 LLM 통합 시 아래 메서드들 활성화
    # def _build_decision_prompt(
    #     self,
    #     request_data: Dict[str, Any],
    #     context: Optional[Dict[str, Any]] = None
    # ) -> str:
    #     """
    #     의사결정 프롬프트 생성
    #     """
    #     prompt = f"""당신은 재생에너지 시스템의 의사결정 오케스트레이터입니다.
    # 
    # 요청 데이터:
    # {json.dumps(request_data, ensure_ascii=False, indent=2)}
    # 
    # 추가 컨텍스트:
    # {json.dumps(context or {}, ensure_ascii=False, indent=2)}
    # 
    # 다음 중 어떤 실행 모드를 사용해야 할지 판단하세요:
    # 
    # 1. **정책 기반 (policy_based)**: 
    #    - 복잡한 최적화가 필요한 경우
    #    - 다중 에너지원 조합 (태양광 + 풍력 + 배터리)
    #    - ML/AI 예측이 필요한 경우
    #    - 시계열 분석이 필요한 경우
    #    - 비용 최적화가 중요한 경우
    #    - 과거 데이터 학습이 필요한 경우
    # 
    # 2. **규칙 기반 (rule_based)**:
    #    - 단순 계산이면 충분한 경우
    #    - 명확한 규칙으로 처리 가능한 경우
    #    - 빠른 응답이 필요한 경우
    #    - 표준 프로세스로 처리 가능한 경우
    # 
    # 응답 형식:
    # {{"mode": "policy_based" 또는 "rule_based", "reason": "판단 이유"}}
    # 
    # 한국어로 응답하세요."""
    #     
    #     return prompt
    # 
    # async def _call_llm(self, prompt: str) -> str:
    #     """
    #     LLM API 호출
    #     """
    #     # ExaOne 우선 시도
    #     if self.exaone_api_key:
    #         try:
    #             return await self._call_exaone(prompt)
    #         except Exception as e:
    #             logger.warning(f"ExaOne API 호출 실패: {e}, OpenAI로 폴백")
    #     
    #     # OpenAI 폴백
    #     if self.openai_api_key:
    #         return await self._call_openai(prompt)
    #     
    #     # API 키가 없으면 규칙 기반으로 폴백
    #     raise ValueError("LLM API 키가 설정되지 않았습니다")
    # 
    # async def _call_exaone(self, prompt: str) -> str:
    #     """
    #     ExaOne API 호출
    #     """
    #     async with httpx.AsyncClient(timeout=30.0) as client:
    #         response = await client.post(
    #             self.exaone_api_url,
    #             headers={
    #                 "Authorization": f"Bearer {self.exaone_api_key}",
    #                 "Content-Type": "application/json"
    #             },
    #             json={
    #                 "model": "exaone-3.5",  # 또는 사용 가능한 모델
    #                 "messages": [
    #                     {
    #                         "role": "system",
    #                         "content": "당신은 재생에너지 시스템 전문가입니다. 정확하고 간결하게 응답하세요."
    #                     },
    #                     {
    #                         "role": "user",
    #                         "content": prompt
    #                     }
    #                 ],
    #                 "temperature": 0.1,  # 일관성 있는 응답
    #                 "max_tokens": 200
    #             }
    #         )
    #         response.raise_for_status()
    #         result = response.json()
    #         
    #         # 응답 파싱
    #         content = result["choices"][0]["message"]["content"]
    #         return self._parse_llm_response(content)
    # 
    # async def _call_openai(self, prompt: str) -> str:
    #     """
    #     OpenAI 호환 API 호출
    #     """
    #     async with httpx.AsyncClient(timeout=30.0) as client:
    #         response = await client.post(
    #             self.openai_api_url,
    #             headers={
    #                 "Authorization": f"Bearer {self.openai_api_key}",
    #                 "Content-Type": "application/json"
    #             },
    #             json={
    #                 "model": "gpt-4o-mini",  # 비용 효율적인 모델
    #                 "messages": [
    #                     {
    #                         "role": "system",
    #                         "content": "You are an expert in renewable energy systems. Respond in Korean JSON format."
    #                     },
    #                     {
    #                         "role": "user",
    #                         "content": prompt
    #                     }
    #                 ],
    #                 "temperature": 0.1,
    #                 "max_tokens": 200,
    #                 "response_format": {"type": "json_object"}  # JSON 강제
    #             }
    #         )
    #         response.raise_for_status()
    #         result = response.json()
    #         
    #         content = result["choices"][0]["message"]["content"]
    #         return self._parse_llm_response(content)
    # 
    # def _parse_llm_response(self, content: str) -> str:
    #     """
    #     LLM 응답 파싱
    #     """
    #     try:
    #         # JSON 파싱 시도
    #         if "{" in content and "}" in content:
    #             import re
    #             json_match = re.search(r'\{[^}]+\}', content)
    #             if json_match:
    #                 parsed = json.loads(json_match.group())
    #                 mode = parsed.get("mode", "rule_based")
    #                 reason = parsed.get("reason", "")
    #                 logger.info(f"LLM 판단: {mode}, 이유: {reason}")
    #                 return mode
    #         
    #         # JSON이 아니면 텍스트에서 추출
    #         if "policy_based" in content.lower():
    #             return "policy_based"
    #         elif "rule_based" in content.lower():
    #             return "rule_based"
    #         else:
    #             # 기본값: 규칙 기반
    #             logger.warning(f"LLM 응답 파싱 실패, 기본값 사용: {content}")
    #             return "rule_based"
    #             
    #     except Exception as e:
    #         logger.error(f"LLM 응답 파싱 오류: {e}")
    #         return "rule_based"
    # 
    # def _generate_cache_key(self, request_data: Dict[str, Any]) -> str:
    #     """
    #     캐시 키 생성 (요청 패턴 기반)
    #     """
    #     # 중요한 필드만 추출하여 캐시 키 생성
    #     key_fields = {
    #         "energy_type": request_data.get("energy_type"),
    #         "region_code": request_data.get("region_code"),
    #         "has_battery": "battery" in str(request_data).lower(),
    #         "has_optimization": request_data.get("optimize_battery") or request_data.get("optimize_cost"),
    #     }
    #     import hashlib
    #     key_str = json.dumps(key_fields, sort_keys=True)
    #     return hashlib.md5(key_str.encode()).hexdigest()
    # 
    # async def _get_cached_decision(self, cache_key: str) -> Optional[str]:
    #     """
    #     캐시에서 의사결정 결과 조회
    #     """
    #     try:
    #         from app.config.redis_client import get_cache
    #         cached = get_cache(f"llm_decision:{cache_key}")
    #         return cached
    #     except Exception:
    #         return None
    # 
    # async def _cache_decision(self, cache_key: str, decision: str):
    #     """
    #     의사결정 결과 캐싱
    #     """
    #     try:
    #         from app.config.redis_client import set_cache
    #         set_cache(f"llm_decision:{cache_key}", decision, expire_seconds=self.cache_ttl)
    #     except Exception:
    #         pass

