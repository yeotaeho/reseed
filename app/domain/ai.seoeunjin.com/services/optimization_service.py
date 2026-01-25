import logging
from typing import Optional, Dict
from sqlalchemy.orm import Session
from pathlib import Path
import sys

logger = logging.getLogger(__name__)

class OptimizationService:
    """최적화 서비스 - 여러 도메인 데이터를 조합하여 최적화 실행"""
    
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
            # 프로젝트 루트 경로
            project_root = Path(__file__).parent.parent.parent.parent.parent
            
            # 1. Green H2 도메인 데이터 조회
            greenh2_domain = project_root / "app" / "domain" / "greenh2.seoeunjin.com"
            if str(greenh2_domain) not in sys.path:
                sys.path.insert(0, str(greenh2_domain))
            
            # 모듈 캐시 제거
            modules_to_remove = [k for k in sys.modules.keys() 
                                if k.startswith('repository.') or k.startswith('models.')]
            for mod in modules_to_remove:
                del sys.modules[mod]
            
            from repository.h2_repository import H2Repository
            from models.h2_system_config import H2SystemConfig
            
            h2_repo = H2Repository(self.db)
            
            # 시스템 설정 조회 (지역별 활성 설정)
            system_config = h2_repo.get_active_config(region_code)
            if not system_config:
                logger.warning(f"시스템 설정을 찾을 수 없습니다: {region_code}")
                return None
            
            # 최신 시장 데이터 조회
            market_data = h2_repo.get_latest_indicator(region_code)
            if not market_data:
                logger.warning(f"시장 데이터를 찾을 수 없습니다: {region_code}")
                return None
            
            # 2. Biochar 도메인 데이터 조회
            biochar_domain = project_root / "app" / "domain" / "biochar.seoeunjin.com"
            if str(biochar_domain) not in sys.path:
                sys.path.insert(0, str(biochar_domain))
            
            # 모듈 캐시 제거
            modules_to_remove = [k for k in sys.modules.keys() 
                                if k.startswith('repository.') or k.startswith('models.')]
            for mod in modules_to_remove:
                del sys.modules[mod]
            
            from repository.carbon_repository import CarbonRepository
            
            carbon_repo = CarbonRepository(self.db)
            
            # 환경 설정 조회
            env_config = carbon_repo.get_active_config()
            if not env_config:
                logger.warning("활성 환경 설정을 찾을 수 없습니다")
                return None
            
            # 최신 환경 지표 조회
            env_indicator = carbon_repo.get_latest_indicator()
            if not env_indicator:
                logger.warning("환경 지표를 찾을 수 없습니다")
                return None
            
            # 3. 최적화 실행
            ai_domain = Path(__file__).parent.parent
            if str(ai_domain) not in sys.path:
                sys.path.insert(0, str(ai_domain))
            
            from orchestrator.h2_optimization_agent import H2OptimizationAgent
            
            agent = H2OptimizationAgent(system_config, env_config)
            result = agent.calculate_optimal_action(market_data, env_indicator)
            
            # 4. 결과 저장
            from repository.optimization_repository import OptimizationRepository
            opt_repo = OptimizationRepository(self.db)
            saved_result = opt_repo.create_result(result, region_code)
            
            logger.info(
                f"최적화 완료: {region_code}, "
                f"Action={result['action']}, "
                f"Profit={result['expected_profit']}원"
            )
            
            # JSON 반환을 위한 딕셔너리 반환
            return {
                "success": True,
                "region_code": region_code,
                "result": result,
                "result_id": saved_result.id,
                "timestamp": saved_result.timestamp.isoformat() if saved_result.timestamp else None,
            }
            
        except Exception as e:
            logger.error(f"최적화 실행 실패: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            return {
                "success": False,
                "error": str(e),
                "region_code": region_code,
            }
