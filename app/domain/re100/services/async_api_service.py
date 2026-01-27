"""
비동기 API 서비스
KEPCO API와 기상청 API를 병렬로 호출하여 성능 향상
"""
import logging
import httpx
from typing import Optional, Dict, List
from datetime import datetime
import asyncio

logger = logging.getLogger(__name__)


class AsyncAPIService:
    """비동기 API 호출 서비스"""
    
    @staticmethod
    async def fetch_multiple_apis(
        kepco_params: Optional[Dict] = None,
        weather_params: Optional[Dict] = None,
        timeout: float = 30.0
    ) -> Dict:
        """
        여러 API를 병렬로 호출
        
        Args:
            kepco_params: KEPCO API 파라미터 {"url": str, "params": dict}
            weather_params: 기상청 API 파라미터 {"url": str, "params": dict}
            timeout: 타임아웃 (초)
        
        Returns:
            {
                "kepco": response_data or None,
                "weather": response_data or None,
                "errors": {"kepco": error_msg, "weather": error_msg}
            }
        """
        results = {
            "kepco": None,
            "weather": None,
            "errors": {}
        }
        
        tasks = []
        task_names = []
        
        # KEPCO API 호출 태스크
        if kepco_params:
            tasks.append(AsyncAPIService._fetch_json(
                kepco_params["url"],
                kepco_params.get("params", {}),
                timeout=timeout
            ))
            task_names.append("kepco")
        
        # 기상청 API 호출 태스크
        if weather_params:
            tasks.append(AsyncAPIService._fetch_json(
                weather_params["url"],
                weather_params.get("params", {}),
                timeout=timeout
            ))
            task_names.append("weather")
        
        if not tasks:
            return results
        
        # 병렬 실행
        try:
            responses = await asyncio.gather(*tasks, return_exceptions=True)
            
            for i, response in enumerate(responses):
                task_name = task_names[i]
                
                if isinstance(response, Exception):
                    results["errors"][task_name] = str(response)
                    logger.error(f"❌ {task_name.upper()} API 호출 실패: {str(response)}")
                else:
                    results[task_name] = response
                    logger.info(f"✅ {task_name.upper()} API 호출 성공")
            
        except Exception as e:
            logger.error(f"❌ API 병렬 호출 중 오류: {str(e)}")
        
        return results
    
    @staticmethod
    async def _fetch_json(
        url: str,
        params: Dict,
        timeout: float = 30.0
    ) -> Optional[Dict]:
        """
        비동기 HTTP GET 요청 (JSON 응답)
        
        Args:
            url: API URL
            params: 쿼리 파라미터
            timeout: 타임아웃 (초)
        
        Returns:
            JSON 응답 딕셔너리 또는 None
        """
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.get(url, params=params)
                response.raise_for_status()
                return response.json()
                
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP 오류: {e.response.status_code} - {e.response.text[:200]}")
            raise
        except httpx.TimeoutException:
            logger.error(f"API 타임아웃: {url}")
            raise
        except Exception as e:
            logger.error(f"API 호출 실패: {url} - {str(e)}")
            raise


async def fetch_demand_and_weather_parallel(
    kepco_url: str,
    kepco_params: Dict,
    weather_url: str,
    weather_params: Dict
) -> tuple[Optional[float], Optional[Dict]]:
    """
    전력 수요와 기상 예보를 병렬로 조회
    
    Args:
        kepco_url: KEPCO API URL
        kepco_params: KEPCO API 파라미터
        weather_url: 기상청 API URL
        weather_params: 기상청 API 파라미터
    
    Returns:
        (demand_mw, weather_data) 튜플
    """
    service = AsyncAPIService()
    
    results = await service.fetch_multiple_apis(
        kepco_params={"url": kepco_url, "params": kepco_params},
        weather_params={"url": weather_url, "params": weather_params}
    )
    
    # KEPCO 응답 파싱
    demand_mw = None
    if results["kepco"]:
        try:
            # KEPCO API 응답 구조에 맞게 파싱
            response_body = results["kepco"].get("response", {}).get("body", {})
            items = response_body.get("items", {}).get("item", [])
            
            if isinstance(items, dict):
                items = [items]
            
            if items:
                # 첫 번째 항목에서 수요예측 값 추출
                for field in ['slfd', 'forecastLoad', 'demand', 'demand_mw']:
                    if field in items[0]:
                        try:
                            demand_mw = float(items[0][field])
                            break
                        except (ValueError, TypeError):
                            continue
        except Exception as e:
            logger.error(f"KEPCO 응답 파싱 실패: {str(e)}")
    
    # 기상청 응답은 그대로 반환
    weather_data = results["weather"]
    
    return demand_mw, weather_data

