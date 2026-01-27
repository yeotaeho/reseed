"""
최적화 서비스 - 여러 도메인 데이터를 조합하여 최적화 실행

최적화됨:
- Agent 직접 호출로 단순화
- 중복 코드 제거
"""
import logging
from typing import Optional, Dict
from sqlalchemy.orm import Session
from pathlib import Path
import sys
import asyncio
import importlib.util

logger = logging.getLogger(__name__)

# 프로젝트 루트 경로 (모듈 레벨에서 한 번만 계산)
_PROJECT_ROOT = Path(__file__).parent.parent.parent.parent.parent
_AI_DOMAIN = str(_PROJECT_ROOT / "app" / "domain" / "ai.seoeunjin.com")


def _load_module_from_path(module_name: str, file_path: Path):
    """파일 경로에서 모듈 로드 (캐싱 지원)"""
    if module_name in sys.modules:
        return sys.modules[module_name]
    
    if not file_path.exists():
        raise ImportError(f"모듈 파일을 찾을 수 없습니다: {file_path}")
    
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec and spec.loader:
        module = importlib.util.module_from_spec(spec)
        module.__file__ = str(file_path)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)
        return module
    raise ImportError(f"모듈 로드 실패: {file_path}")


class OptimizationService:
    """최적화 서비스 - Agent를 통해 최적화 실행"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def run_optimization(self, region_code: str) -> Optional[Dict]:
        """
        특정 지역에 대한 최적화 실행
        
        Args:
            region_code: 지역 코드 (예: "KR-JJ")
        
        Returns:
            최적화 결과 딕셔너리 또는 None
        """
        try:
            # Agent 모듈 로드
            agent_module = _load_module_from_path(
                "h2_optimization_agent_module",
                Path(_AI_DOMAIN) / "agent" / "h2_optimization_agent.py"
            )
            H2OptimizationAgent = agent_module.H2OptimizationAgent
            
            # Agent 생성 및 최적화 실행
            agent = H2OptimizationAgent(db=self.db)
            
            # 비동기 실행
            try:
                loop = asyncio.get_running_loop()
                # 이미 실행 중인 루프가 있으면 새 스레드에서 실행
                import concurrent.futures
                
                def run_in_thread():
                    new_loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(new_loop)
                    try:
                        return new_loop.run_until_complete(
                            agent.run_optimization(region_code)
                        )
                    finally:
                        new_loop.close()
                
                with concurrent.futures.ThreadPoolExecutor() as executor:
                    future = executor.submit(run_in_thread)
                    result = future.result(timeout=300)
                    
            except RuntimeError:
                # 실행 중인 루프가 없으면 직접 실행
                result = asyncio.run(agent.run_optimization(region_code))
            
            return result
            
        except Exception as e:
            logger.error(f"최적화 실행 실패: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            return {
                "success": False,
                "error": str(e),
                "region_code": region_code,
            }
