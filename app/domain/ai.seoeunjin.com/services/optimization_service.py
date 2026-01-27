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
            greenh2_domain = str(project_root / "app" / "domain" / "greenh2.seoeunjin.com")
            # greenh2_domain을 sys.path의 맨 앞에 추가 (Python 3.13 호환성)
            if greenh2_domain in sys.path:
                sys.path.remove(greenh2_domain)
            sys.path.insert(0, greenh2_domain)
            
            # Python 3.13 호환성: 다른 도메인에서 로드된 모듈 제거
            modules_to_remove = []
            for module_name in list(sys.modules.keys()):
                if module_name in ['repository', 'models', 'bases', 'enums', 'services']:
                    modules_to_remove.append(module_name)
                elif any(module_name.startswith(prefix + '.') for prefix in ['repository', 'models', 'bases', 'enums', 'services']):
                    modules_to_remove.append(module_name)
            for module_name in modules_to_remove:
                del sys.modules[module_name]
            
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
            
            # RE100 도메인에서 잉여전력 조회
            re100_domain = str(project_root / "app" / "domain" / "re100")
            if re100_domain in sys.path:
                sys.path.remove(re100_domain)
            sys.path.insert(0, re100_domain)
            
            # Python 3.13 호환성: 다른 도메인에서 로드된 모듈 제거
            modules_to_remove = []
            for module_name in list(sys.modules.keys()):
                if module_name in ['repository', 'models', 'bases', 'enums', 'services']:
                    modules_to_remove.append(module_name)
                elif any(module_name.startswith(prefix + '.') for prefix in ['repository', 'models', 'bases', 'enums', 'services']):
                    modules_to_remove.append(module_name)
            for module_name in modules_to_remove:
                del sys.modules[module_name]
            
            from repository.re100_repository import RE100Repository
            
            re100_repo = RE100Repository(self.db)
            # 최신 리포트에서 잉여전력 조회
            reports = re100_repo.get_reports(limit=1, region_code=region_code)
            surplus_mw = 0.0
            surplus_duration_hours = 6.0  # 기본값: 6시간
            if reports and len(reports) > 0:
                latest_report = reports[0]
                if latest_report.surplus_mw:
                    surplus_mw = latest_report.surplus_mw
                elif latest_report.surplus_power_mw:
                    surplus_mw = latest_report.surplus_power_mw
                
                # 잉여 지속 시간 조회
                if latest_report.surplus_duration_hours:
                    surplus_duration_hours = latest_report.surplus_duration_hours
            else:
                logger.warning(f"잉여전력 데이터를 찾을 수 없습니다: {region_code}, 기본값 0.0 사용")
            
            # market_data에 surplus_mw 및 surplus_duration_hours 속성 추가 (동적 속성)
            if not hasattr(market_data, 'surplus_mw'):
                market_data.surplus_mw = surplus_mw
            else:
                market_data.surplus_mw = surplus_mw
            
            if not hasattr(market_data, 'surplus_duration_hours'):
                market_data.surplus_duration_hours = surplus_duration_hours
            else:
                market_data.surplus_duration_hours = surplus_duration_hours
            
            # 2. Biochar 도메인 데이터 조회
            biochar_domain = str(project_root / "app" / "domain" / "biochar.seoeunjin.com")
            # biochar_domain을 sys.path의 맨 앞에 추가 (Python 3.13 호환성)
            if biochar_domain in sys.path:
                sys.path.remove(biochar_domain)
            sys.path.insert(0, biochar_domain)
            
            # Python 3.13 호환성: 다른 도메인에서 로드된 모듈 제거
            modules_to_remove = []
            for module_name in list(sys.modules.keys()):
                if module_name in ['repository', 'models', 'bases', 'enums', 'services']:
                    modules_to_remove.append(module_name)
                elif any(module_name.startswith(prefix + '.') for prefix in ['repository', 'models', 'bases', 'enums', 'services']):
                    modules_to_remove.append(module_name)
            for module_name in modules_to_remove:
                del sys.modules[module_name]
            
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
            
            # 바이오차 시스템 설정 조회
            from models.biochar_system_config import BiocharSystemConfig
            biochar_config = self.db.query(BiocharSystemConfig).filter(
                BiocharSystemConfig.is_active == True
            ).first()
            if not biochar_config:
                logger.info("바이오차 시스템 설정 없음 - 바이오차 옵션 제외")
            
            # RE100 도메인에서 배터리 설정 조회 (이미 re100_domain이 sys.path에 있음)
            # Python 3.13 호환성: 다시 모듈 제거 및 재로드
            modules_to_remove = []
            for module_name in list(sys.modules.keys()):
                if module_name in ['repository', 'models', 'bases', 'enums', 'services']:
                    modules_to_remove.append(module_name)
                elif any(module_name.startswith(prefix + '.') for prefix in ['repository', 'models', 'bases', 'enums', 'services']):
                    modules_to_remove.append(module_name)
            for module_name in modules_to_remove:
                del sys.modules[module_name]
            
            if re100_domain in sys.path:
                sys.path.remove(re100_domain)
            sys.path.insert(0, re100_domain)
            
            from models.battery_system_config import BatterySystemConfig
            from models.battery_status import BatteryStatus
            
            battery_config = self.db.query(BatterySystemConfig).filter(
                BatterySystemConfig.is_active == True,
                BatterySystemConfig.region_code == region_code
            ).first()
            
            if not battery_config:
                # 지역 코드 없이 조회
                battery_config = self.db.query(BatterySystemConfig).filter(
                    BatterySystemConfig.is_active == True
                ).first()
            
            if not battery_config:
                logger.info("배터리 시스템 설정 없음 - 배터리 옵션 제외")
            
            # 배터리 현재 상태 조회
            battery_status = self.db.query(BatteryStatus).filter(
                BatteryStatus.region_code == region_code
            ).order_by(BatteryStatus.timestamp.desc()).first()
            
            if not battery_status and battery_config:
                logger.info("배터리 현재 상태 없음 - 기본값 사용")
            
            # 3. 최적화 실행
            ai_domain = str(Path(__file__).parent.parent)
            # ai_domain을 sys.path의 맨 앞에 추가 (Python 3.13 호환성)
            if ai_domain in sys.path:
                sys.path.remove(ai_domain)
            sys.path.insert(0, ai_domain)
            
            # Python 3.13 호환성: 다른 도메인에서 로드된 모듈 제거
            modules_to_remove = []
            for module_name in list(sys.modules.keys()):
                if module_name in ['orchestrator', 'repository', 'models', 'bases', 'enums', 'services']:
                    modules_to_remove.append(module_name)
                elif any(module_name.startswith(prefix + '.') for prefix in ['orchestrator', 'repository', 'models', 'bases', 'enums', 'services']):
                    modules_to_remove.append(module_name)
            for module_name in modules_to_remove:
                del sys.modules[module_name]
            
            from agent.h2_optimization_agent import H2OptimizationAgent
            
            # 이전 최적화 결과 조회 (시스템 상태 추적용)
            from repository.optimization_repository import OptimizationRepository
            opt_repo_temp = OptimizationRepository(self.db)
            previous_result = opt_repo_temp.get_latest_result(region_code)
            
            previous_action = None
            last_startup_time = None
            current_runtime_hours = None
            
            if previous_result:
                previous_action = previous_result.action
                # 이전 결과의 timestamp를 기반으로 가동 시간 계산
                if previous_result.action == 'PRODUCE_H2' and previous_result.timestamp:
                    from datetime import datetime, timedelta
                    time_diff = datetime.utcnow() - previous_result.timestamp
                    current_runtime_hours = time_diff.total_seconds() / 3600.0
                    # 이전 행동이 PRODUCE_H2가 아니었으면 기동 시간 기록
                    if previous_result.previous_action and previous_result.previous_action != 'PRODUCE_H2':
                        last_startup_time = previous_result.timestamp
            
            # 레거시 호환: Agent를 기존 방식으로 초기화
            agent = H2OptimizationAgent(
                db=self.db,
                system_config=system_config, 
                env_config=env_config, 
                biochar_config=biochar_config,
                battery_config=battery_config
            )
            result = agent.calculate_optimal_action(
                market_data, 
                env_indicator,
                battery_status=battery_status,
                previous_action=previous_action,
                last_startup_time=last_startup_time,
                current_runtime_hours=current_runtime_hours
            )
            
            # 4. 결과 저장 (이전 상태 정보 포함)
            from repository.optimization_repository import OptimizationRepository
            opt_repo = OptimizationRepository(self.db)
            saved_result = opt_repo.create_result(
                result, 
                region_code,
                previous_action=previous_action,
                last_startup_time=last_startup_time,
                current_runtime_hours=current_runtime_hours
            )
            
            logger.info(
                f"최적화 완료: {region_code}, "
                f"Action={result['action']}, "
                f"Profit={result['expected_profit']}원"
            )
            
            # 5. 배터리 상태 업데이트 (배터리 설정이 있는 경우)
            if battery_config:
                try:
                    # RE100 도메인 경로 추가 (모듈 로드 전에 먼저 설정)
                    re100_domain = str(project_root / "app" / "domain" / "re100")
                    if re100_domain in sys.path:
                        sys.path.remove(re100_domain)
                    sys.path.insert(0, re100_domain)
                    
                    # 모듈 캐시 정리 (models, repository 등) - RE100 도메인 모듈만
                    modules_to_remove = []
                    for module_name in list(sys.modules.keys()):
                        # RE100 도메인의 models, repository, services만 제거
                        if module_name.startswith('models.') or module_name.startswith('repository.') or module_name.startswith('services.'):
                            # RE100 도메인 모듈인지 확인하기 어려우므로 일단 제거
                            modules_to_remove.append(module_name)
                    for module_name in modules_to_remove:
                        try:
                            del sys.modules[module_name]
                        except KeyError:
                            pass
                    
                    # models와 repository 패키지를 먼저 등록 (battery_status_service가 import할 수 있도록)
                    import types
                    re100_models_path = project_root / "app" / "domain" / "re100" / "models"
                    re100_repository_path = project_root / "app" / "domain" / "re100" / "repository"
                    
                    if "models" not in sys.modules:
                        models_package = types.ModuleType("models")
                        models_package.__path__ = [str(re100_models_path)]
                        sys.modules["models"] = models_package
                    else:
                        # 기존 models 패키지의 __path__에 RE100 경로 추가
                        existing_models = sys.modules["models"]
                        if hasattr(existing_models, "__path__"):
                            if str(re100_models_path) not in existing_models.__path__:
                                existing_models.__path__.insert(0, str(re100_models_path))
                    
                    if "repository" not in sys.modules:
                        repository_package = types.ModuleType("repository")
                        repository_package.__path__ = [str(re100_repository_path)]
                        sys.modules["repository"] = repository_package
                    else:
                        # 기존 repository 패키지의 __path__에 RE100 경로 추가
                        existing_repository = sys.modules["repository"]
                        if hasattr(existing_repository, "__path__"):
                            if str(re100_repository_path) not in existing_repository.__path__:
                                existing_repository.__path__.insert(0, str(re100_repository_path))
                    
                    # importlib.util로 직접 모듈 로드
                    import importlib.util
                    service_path = project_root / "app" / "domain" / "re100" / "services" / "battery_status_service.py"
                    spec = importlib.util.spec_from_file_location("battery_status_service", service_path)
                    if spec and spec.loader:
                        # 모듈의 __file__ 속성 설정 (상대 import 해결을 위해)
                        battery_status_service_module = importlib.util.module_from_spec(spec)
                        battery_status_service_module.__file__ = str(service_path)
                        # 모듈의 __package__ 속성 설정
                        battery_status_service_module.__package__ = "services"
                        spec.loader.exec_module(battery_status_service_module)
                        BatteryStatusService = battery_status_service_module.BatteryStatusService
                    else:
                        raise ImportError(f"Could not load battery_status_service from {service_path}")
                    
                    battery_status_service = BatteryStatusService(self.db)
                    current_smp = market_data.smp_price or 0.0
                    
                    # 배터리 상태 생성/업데이트
                    updated_status = battery_status_service.create_or_update_status(
                        region_code=region_code,
                        battery_config=battery_config,
                        current_smp=current_smp,
                        previous_status=battery_status,
                        optimization_result=result,
                        forecast_hours=6
                    )
                    
                    logger.info(
                        f"배터리 상태 업데이트 완료: region={region_code}, "
                        f"soc={updated_status.soc_pct:.2f}%, "
                        f"expected_smp={updated_status.expected_future_smp:.2f}원/kWh"
                    )
                except Exception as e:
                    logger.warning(f"배터리 상태 업데이트 실패 (최적화는 성공): {str(e)}")
                    import traceback
                    logger.debug(traceback.format_exc())
            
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
