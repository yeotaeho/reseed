from typing import Dict, Optional
import logging
from sqlalchemy.orm import Session
from pathlib import Path
import sys
import asyncio
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class H2OptimizationAgent:
    """통합 최적화 에이전트 - 4가지 옵션 (전력판매, 수소, 바이오차, 배터리)"""
    
    # 클래스 변수로 계산 서비스 모듈 캐싱 (성능 최적화)
    _biochar_calculator_module = None
    _battery_capacity_calculator_module = None
    _battery_efficiency_calculator_module = None
    _battery_cost_calculator_module = None
    
    def __init__(self, db: Session = None, system_config=None, env_config=None, biochar_config=None, battery_config=None):
        """
        Args:
            db: 데이터베이스 세션 (새로운 방식)
            system_config: H2SystemConfig 객체 (레거시 호환용)
            env_config: EnvironmentalConfig 객체 (레거시 호환용)
            biochar_config: BiocharSystemConfig 객체 (레거시 호환용)
            battery_config: BatterySystemConfig 객체 (레거시 호환용)
        """
        self.db = db
        # 레거시 호환: 설정을 직접 전달받은 경우
        if system_config is not None and env_config is not None:
            self.sys = system_config
            self.env = env_config
            self.biochar = biochar_config
            self.battery = battery_config
        else:
            # 새로운 방식: 나중에 run_optimization에서 설정
            self.sys = None
            self.env = None
            self.biochar = None
            self.battery = None
    
    async def run_optimization(self, region_code: str) -> Optional[Dict]:
        """
        최적화 실행 (데이터 조회 + 계산 + 저장)
        
        기존 optimization_service.py의 로직을 모두 포함
        
        Args:
            region_code: 지역 코드 (예: "KR-JJ")
            
        Returns:
            최적화 결과 딕셔너리 또는 None
        """
        try:
            logger.info(f"Agent: 최적화 실행 시작 - {region_code}")
            
            # 1. 여러 도메인 데이터 조회 (병렬 실행으로 성능 최적화)
            h2_task = self._fetch_h2_data(region_code)
            biochar_data_task = self._fetch_biochar_data()
            biochar_config_task = self._fetch_biochar_config()
            battery_task = self._fetch_battery_data(region_code)
            surplus_task = self._fetch_surplus_data(region_code)
            previous_task = self._fetch_previous_result(region_code)
            
            # 모든 작업을 동시에 실행 (병렬 처리)
            results = await asyncio.gather(
                h2_task,
                biochar_data_task,
                biochar_config_task,
                battery_task,
                surplus_task,
                previous_task,
                return_exceptions=True
            )
            
            # 결과 처리
            if isinstance(results[0], Exception):
                logger.error(f"H2 데이터 조회 실패: {results[0]}")
                return None
            system_config, market_data = results[0]
            if not system_config or not market_data:
                logger.warning(f"필수 데이터를 찾을 수 없습니다: {region_code}")
                return None
            
            if isinstance(results[1], Exception):
                logger.error(f"Biochar 데이터 조회 실패: {results[1]}")
                return None
            env_config, env_indicator = results[1]
            if not env_config or not env_indicator:
                logger.warning("환경 데이터를 찾을 수 없습니다")
                return None
            
            biochar_config = results[2] if not isinstance(results[2], Exception) else None
            battery_config, battery_status = results[3] if not isinstance(results[3], Exception) else (None, None)
            surplus_data = results[4] if not isinstance(results[4], Exception) else {"surplus_mw": 0.0, "surplus_duration_hours": 6.0}
            previous_action, last_startup_time, current_runtime_hours = results[5] if not isinstance(results[5], Exception) else (None, None, None)
            
            # market_data에 surplus 정보 추가
            surplus_mw_value = surplus_data.get('surplus_mw', 0.0)
            surplus_duration_value = surplus_data.get('surplus_duration_hours', 6.0)
            
            # market_data 객체에 속성 설정 (SQLAlchemy 모델이어도 동적 속성 추가 가능)
            setattr(market_data, 'surplus_mw', surplus_mw_value)
            setattr(market_data, 'surplus_duration_hours', surplus_duration_value)
            
            logger.info(f"market_data에 surplus 정보 설정: surplus_mw={surplus_mw_value}MW, duration={surplus_duration_value}h")
            
            # Agent 초기화 (설정 저장)
            self.sys = system_config
            self.env = env_config
            self.biochar = biochar_config
            self.battery = battery_config
            
            # 2. 최적화 계산
            result = self.calculate_optimal_action(
                market_data,
                env_indicator,
                battery_status=battery_status,
                previous_action=previous_action,
                last_startup_time=last_startup_time,
                current_runtime_hours=current_runtime_hours
            )
            
            # 3. 결과 저장 (Repository 직접 사용)
            saved_result = await self._save_result(
                result,
                region_code,
                previous_action=previous_action,
                last_startup_time=last_startup_time,
                current_runtime_hours=current_runtime_hours
            )
            
            # 4. 배터리 상태 업데이트 (Repository/Service 직접 사용)
            if battery_config:
                await self._update_battery_status(
                    region_code,
                    battery_config,
                    battery_status,
                    market_data,
                    result
                )
            
            logger.info(
                f"최적화 완료: {region_code}, "
                f"Action={result['action']}, "
                f"Profit={result['expected_profit']}원"
            )
            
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
    
    async def _fetch_h2_data(self, region_code: str):
        """Green H2 도메인 데이터 조회"""
        project_root = Path(__file__).parent.parent.parent.parent.parent
        greenh2_domain = str(project_root / "app" / "domain" / "greenh2.seoeunjin.com")
        
        if greenh2_domain in sys.path:
            sys.path.remove(greenh2_domain)
        sys.path.insert(0, greenh2_domain)
        
        # 모듈 캐시 정리
        modules_to_remove = []
        for module_name in list(sys.modules.keys()):
            if module_name in ['repository', 'models', 'bases', 'enums', 'services']:
                modules_to_remove.append(module_name)
            elif any(module_name.startswith(prefix + '.') for prefix in ['repository', 'models', 'bases', 'enums', 'services']):
                modules_to_remove.append(module_name)
        for module_name in modules_to_remove:
            del sys.modules[module_name]
        
        from repository.h2_repository import H2Repository
        
        h2_repo = H2Repository(self.db)
        system_config = h2_repo.get_active_config(region_code)
        market_data = h2_repo.get_latest_indicator(region_code)
        
        return system_config, market_data
    
    async def _fetch_biochar_data(self):
        """Biochar 도메인 데이터 조회 (모듈 캐시 최적화)"""
        project_root = Path(__file__).parent.parent.parent.parent.parent
        biochar_domain = str(project_root / "app" / "domain" / "biochar.seoeunjin.com")
        biochar_domain_str = str(biochar_domain)
        
        # Biochar 도메인 경로를 sys.path 맨 앞에 확실히 배치
        if biochar_domain_str in sys.path:
            sys.path.remove(biochar_domain_str)
        sys.path.insert(0, biochar_domain_str)
        
        # 모듈 캐시 정리 (repository와 models 패키지 제거)
        modules_to_remove = []
        for module_name in list(sys.modules.keys()):
            if module_name == 'repository' or module_name == 'models' or \
               module_name.startswith('repository.carbon_') or module_name.startswith('models.biochar_') or \
               module_name.startswith('repository.biochar_'):
                modules_to_remove.append(module_name)
        for module_name in modules_to_remove:
            try:
                del sys.modules[module_name]
            except KeyError:
                pass
        
        from repository.carbon_repository import CarbonRepository
        
        carbon_repo = CarbonRepository(self.db)
        env_config = carbon_repo.get_active_config()
        env_indicator = carbon_repo.get_latest_indicator()
        
        return env_config, env_indicator
    
    async def _fetch_biochar_config(self):
        """바이오차 시스템 설정 조회 (모듈 캐시 최적화)"""
        project_root = Path(__file__).parent.parent.parent.parent.parent
        biochar_domain = str(project_root / "app" / "domain" / "biochar.seoeunjin.com")
        
        # sys.path 조작 최소화
        if biochar_domain not in sys.path:
            sys.path.insert(0, biochar_domain)
        elif sys.path[0] != biochar_domain:
            sys.path.remove(biochar_domain)
            sys.path.insert(0, biochar_domain)
        
        # 모듈이 이미 로드되어 있으면 재사용
        try:
            from models.biochar_system_config import BiocharSystemConfig
        except ImportError:
            # 모듈이 없을 때만 재로드
            modules_to_remove = [
                name for name in sys.modules.keys()
                if name.startswith('models.biochar_')
            ]
            for module_name in modules_to_remove:
                try:
                    del sys.modules[module_name]
                except KeyError:
                    pass
            from models.biochar_system_config import BiocharSystemConfig
        
        biochar_config = self.db.query(BiocharSystemConfig).filter(
            BiocharSystemConfig.is_active == True
        ).first()
        
        if not biochar_config:
            logger.info("바이오차 시스템 설정 없음 - 바이오차 옵션 제외")
        
        return biochar_config
    
    async def _fetch_battery_data(self, region_code: str):
        """배터리 데이터 조회 (모듈 캐시 최적화)"""
        project_root = Path(__file__).parent.parent.parent.parent.parent
        re100_domain = str(project_root / "app" / "domain" / "re100")
        
        # sys.path 조작 최소화
        if re100_domain not in sys.path:
            sys.path.insert(0, re100_domain)
        elif sys.path[0] != re100_domain:
            sys.path.remove(re100_domain)
            sys.path.insert(0, re100_domain)
        
        # 모듈이 이미 로드되어 있으면 재사용
        try:
            from models.battery_system_config import BatterySystemConfig
            from models.battery_status import BatteryStatus
        except ImportError:
            # 모듈이 없을 때만 캐시 정리 후 재로드
            modules_to_remove = [
                name for name in sys.modules.keys()
                if name.startswith('models.battery_') or name.startswith('repository.battery_')
            ]
            for module_name in modules_to_remove:
                try:
                    del sys.modules[module_name]
                except KeyError:
                    pass
            from models.battery_system_config import BatterySystemConfig
            from models.battery_status import BatteryStatus
        
        battery_config = self.db.query(BatterySystemConfig).filter(
            BatterySystemConfig.is_active == True,
            BatterySystemConfig.region_code == region_code
        ).first()
        
        if not battery_config:
            battery_config = self.db.query(BatterySystemConfig).filter(
                BatterySystemConfig.is_active == True
            ).first()
        
        if not battery_config:
            logger.info("배터리 시스템 설정 없음 - 배터리 옵션 제외")
        
        battery_status = self.db.query(BatteryStatus).filter(
            BatteryStatus.region_code == region_code
        ).order_by(BatteryStatus.timestamp.desc()).first()
        
        if not battery_status and battery_config:
            logger.info("배터리 현재 상태 없음 - 기본값 사용")
        
        return battery_config, battery_status
    
    async def _fetch_surplus_data(self, region_code: str):
        """잉여전력 데이터 조회 (모듈 캐시 최적화)"""
        project_root = Path(__file__).parent.parent.parent.parent.parent
        re100_domain = str(project_root / "app" / "domain" / "re100")
        
        # sys.path 조작 최소화
        if re100_domain not in sys.path:
            sys.path.insert(0, re100_domain)
        elif sys.path[0] != re100_domain:
            sys.path.remove(re100_domain)
            sys.path.insert(0, re100_domain)
        
        # 모듈이 이미 로드되어 있으면 재사용
        try:
            from repository.re100_repository import RE100Repository
        except ImportError:
            # 모듈이 없을 때만 캐시 정리 후 재로드
            modules_to_remove = [
                name for name in sys.modules.keys()
                if name.startswith('repository.re100_')
            ]
            for module_name in modules_to_remove:
                try:
                    del sys.modules[module_name]
                except KeyError:
                    pass
            from repository.re100_repository import RE100Repository
        
        re100_repo = RE100Repository(self.db)
        reports = re100_repo.get_reports(limit=1, region_code=region_code)
        
        surplus_mw = 0.0
        surplus_duration_hours = 6.0
        
        if reports and len(reports) > 0:
            latest_report = reports[0]
            # surplus_mw가 None이 아닌 경우 사용 (0.0도 유효한 값)
            if latest_report.surplus_mw is not None:
                surplus_mw = latest_report.surplus_mw
            elif latest_report.surplus_power_mw is not None:
                surplus_mw = latest_report.surplus_power_mw
            
            # surplus_duration_hours도 None 체크
            if latest_report.surplus_duration_hours is not None:
                surplus_duration_hours = latest_report.surplus_duration_hours
            
            logger.info(f"잉여전력 데이터 조회 성공: region_code={region_code}, surplus_mw={surplus_mw}MW, duration={surplus_duration_hours}h")
        else:
            logger.warning(f"잉여전력 데이터를 찾을 수 없습니다: {region_code}, 기본값 0.0 사용")
        
        return {
            "surplus_mw": surplus_mw,
            "surplus_duration_hours": surplus_duration_hours
        }
    
    async def _fetch_previous_result(self, region_code: str):
        """이전 최적화 결과 조회 (모듈 캐시 최적화)"""
        project_root = Path(__file__).parent.parent.parent.parent.parent
        ai_domain = str(project_root / "app" / "domain" / "ai.seoeunjin.com")
        
        # sys.path 조작 최소화
        if ai_domain not in sys.path:
            sys.path.insert(0, ai_domain)
        elif sys.path[0] != ai_domain:
            sys.path.remove(ai_domain)
            sys.path.insert(0, ai_domain)
        
        # 모듈이 이미 로드되어 있으면 재사용
        try:
            from repository.optimization_repository import OptimizationRepository
        except ImportError:
            # 모듈이 없을 때만 재로드
            modules_to_remove = [
                name for name in sys.modules.keys()
                if name.startswith('repository.optimization_')
            ]
            for module_name in modules_to_remove:
                try:
                    del sys.modules[module_name]
                except KeyError:
                    pass
            from repository.optimization_repository import OptimizationRepository
        
        opt_repo = OptimizationRepository(self.db)
        previous_result = opt_repo.get_latest_result(region_code)
        
        previous_action = None
        last_startup_time = None
        current_runtime_hours = None
        
        if previous_result:
            previous_action = previous_result.action
            if previous_result.action == 'PRODUCE_H2' and previous_result.timestamp:
                time_diff = datetime.utcnow() - previous_result.timestamp
                current_runtime_hours = time_diff.total_seconds() / 3600.0
                if previous_result.previous_action and previous_result.previous_action != 'PRODUCE_H2':
                    last_startup_time = previous_result.timestamp
        
        return previous_action, last_startup_time, current_runtime_hours
    
    async def _save_result(
        self,
        result: Dict,
        region_code: str,
        previous_action: Optional[str] = None,
        last_startup_time: Optional[datetime] = None,
        current_runtime_hours: Optional[float] = None
    ):
        """최적화 결과 저장"""
        project_root = Path(__file__).parent.parent.parent.parent.parent
        ai_domain = str(project_root / "app" / "domain" / "ai.seoeunjin.com")
        ai_domain_str = str(ai_domain)
        
        # AI 도메인 경로를 sys.path 맨 앞에 확실히 배치
        if ai_domain_str in sys.path:
            sys.path.remove(ai_domain_str)
        sys.path.insert(0, ai_domain_str)
        
        # 모듈 캐시 정리 (repository와 models 패키지 제거)
        modules_to_remove = []
        for module_name in list(sys.modules.keys()):
            if module_name == 'repository' or module_name == 'models' or \
               module_name.startswith('repository.') or module_name.startswith('models.'):
                modules_to_remove.append(module_name)
        for module_name in modules_to_remove:
            try:
                del sys.modules[module_name]
            except KeyError:
                pass
        
        from repository.optimization_repository import OptimizationRepository
        
        opt_repo = OptimizationRepository(self.db)
        saved_result = opt_repo.create_result(
            result,
            region_code,
            previous_action=previous_action,
            last_startup_time=last_startup_time,
            current_runtime_hours=current_runtime_hours
        )
        
        return saved_result
    
    async def _update_battery_status(
        self,
        region_code: str,
        battery_config,
        battery_status,
        market_data,
        result: Dict
    ):
        """배터리 상태 업데이트"""
        try:
            project_root = Path(__file__).parent.parent.parent.parent.parent
            re100_domain = str(project_root / "app" / "domain" / "re100")
            
            if re100_domain in sys.path:
                sys.path.remove(re100_domain)
            sys.path.insert(0, re100_domain)
            
            # 모듈 캐시 정리
            modules_to_remove = []
            for module_name in list(sys.modules.keys()):
                if module_name.startswith('models.') or module_name.startswith('repository.') or module_name.startswith('services.'):
                    modules_to_remove.append(module_name)
            for module_name in modules_to_remove:
                try:
                    del sys.modules[module_name]
                except KeyError:
                    pass
            
            # models와 repository 패키지 등록
            import types
            re100_models_path = project_root / "app" / "domain" / "re100" / "models"
            re100_repository_path = project_root / "app" / "domain" / "re100" / "repository"
            
            if "models" not in sys.modules:
                models_package = types.ModuleType("models")
                models_package.__path__ = [str(re100_models_path)]
                sys.modules["models"] = models_package
            else:
                existing_models = sys.modules["models"]
                if hasattr(existing_models, "__path__"):
                    if str(re100_models_path) not in existing_models.__path__:
                        existing_models.__path__.insert(0, str(re100_models_path))
            
            if "repository" not in sys.modules:
                repository_package = types.ModuleType("repository")
                repository_package.__path__ = [str(re100_repository_path)]
                sys.modules["repository"] = repository_package
            else:
                existing_repository = sys.modules["repository"]
                if hasattr(existing_repository, "__path__"):
                    if str(re100_repository_path) not in existing_repository.__path__:
                        existing_repository.__path__.insert(0, str(re100_repository_path))
            
            # importlib.util로 직접 모듈 로드
            import importlib.util
            service_path = project_root / "app" / "domain" / "re100" / "services" / "battery_status_service.py"
            spec = importlib.util.spec_from_file_location("battery_status_service", service_path)
            if spec and spec.loader:
                battery_status_service_module = importlib.util.module_from_spec(spec)
                battery_status_service_module.__file__ = str(service_path)
                battery_status_service_module.__package__ = "services"
                spec.loader.exec_module(battery_status_service_module)
                BatteryStatusService = battery_status_service_module.BatteryStatusService
            else:
                raise ImportError(f"Could not load battery_status_service from {service_path}")
            
            battery_status_service = BatteryStatusService(self.db)
            current_smp = market_data.smp_price or 0.0
            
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
    
    def calculate_optimal_action(
        self, 
        market_data, 
        env_indicator,
        battery_status=None,
        carbon_weight=100000.0,
        previous_action=None,
        last_startup_time=None,
        current_runtime_hours=None,
        system_config=None,
        env_config=None,
        biochar_config=None,
        battery_config=None
    ) -> Dict:
        """
        최적 행동 계산 - 4가지 옵션 점수 기반 비율 분배
        
        Args:
            market_data: H2MarketIndicator 객체 (smp_price, h2_price, surplus_mw)
            env_indicator: EnvironmentalIndicator 객체 (carbon_credit_price_ton)
            battery_status: BatteryStatus 객체 (optional)
            carbon_weight: 탄소 가중치 (원/tCO₂)
            previous_action: 이전 행동 ("PRODUCE_H2", "SELL_POWER", "IDLE" 등)
            last_startup_time: 마지막 기동 시간 (datetime)
            current_runtime_hours: 현재 가동 시간 (시간)
            system_config: H2SystemConfig 객체 (레거시 호환용, optional)
            env_config: EnvironmentalConfig 객체 (레거시 호환용, optional)
            biochar_config: BiocharSystemConfig 객체 (레거시 호환용, optional)
            battery_config: BatterySystemConfig 객체 (레거시 호환용, optional)
        
        Returns:
            최적화 결과 딕셔너리
        """
        # 레거시 호환: calculate_optimal_action에서 설정을 전달받은 경우
        if system_config is not None:
            self.sys = system_config
        if env_config is not None:
            self.env = env_config
        if biochar_config is not None:
            self.biochar = biochar_config
        if battery_config is not None:
            self.battery = battery_config
        
        # 설정이 없으면 에러
        if self.sys is None or self.env is None:
            raise ValueError("시스템 설정이 초기화되지 않았습니다. run_optimization()을 사용하거나 설정을 전달하세요.")
        
        # 1. 잉여 전력 확인
        # market_data에서 surplus_mw 가져오기 (속성이 있으면 사용, 없으면 0.0)
        surplus_mw = getattr(market_data, 'surplus_mw', None)
        if surplus_mw is None:
            surplus_mw = 0.0
        else:
            surplus_mw = float(surplus_mw)  # 명시적 변환
        
        logger.info(f"최적화 계산 시작: surplus_mw={surplus_mw}MW")
        
        if surplus_mw <= 0:
            logger.info(f"잉여 전력이 없어 IDLE 상태로 반환: surplus_mw={surplus_mw}MW")
            return self._idle_result(market_data, env_indicator)
        
        # 2. 각 옵션별 계산
        # 잉여 지속 시간 조회 (바이오차 계산용)
        surplus_duration_hours = getattr(market_data, 'surplus_duration_hours', None)
        if surplus_duration_hours is None:
            surplus_duration_hours = 6.0
        else:
            surplus_duration_hours = float(surplus_duration_hours)  # 명시적 변환
        
        # 총 잉여전력량 계산 (kWh) - 프론트엔드와 동일하게 총량 기준
        # surplus_mw는 시간당이므로, 총량 = 시간당 × 지속시간
        surplus_kwh_total = surplus_mw * 1000.0 * surplus_duration_hours  # 총 잉여전력 (kWh)
        surplus_kwh_hourly = surplus_mw * 1000.0  # 시간당 잉여전력 (kWh/h)
        
        smp_price = market_data.smp_price or 0.0
        
        # ① 전력 판매 (총량 기준)
        sell_value, sell_carbon = self._calculate_sell(surplus_kwh_total, smp_price)
        
        # ② 그린수소 생산 (시간당 기준, 지속시간 고려)
        h2_value, h2_carbon, h2_details = self._calculate_hydrogen(
            surplus_mw, surplus_duration_hours, market_data, env_indicator,
            previous_action, last_startup_time, current_runtime_hours
        )
        
        # ③ 바이오차 생산 (총량 기준, 일일 기준으로 변환)
        biochar_value, biochar_carbon, biochar_details = self._calculate_biochar(
            surplus_kwh_total, surplus_duration_hours, env_indicator
        )
        
        # ④ 배터리 저장 (시간당 기준)
        storage_value, storage_carbon, storage_details = self._calculate_storage(
            surplus_kwh_hourly, smp_price, battery_status
        )
        
        # 3. 탄소 가중치 적용하여 총 점수 계산 (프론트엔드와 동일하게 고정 가중치 사용)
        # 프론트엔드: carbonWeight = 100000 (원/tCO₂)
        # 탄소 영향은 kg 단위이므로, tCO₂로 변환 후 가중치 적용
        carbon_weight_per_kg = carbon_weight / 1000.0  # 원/tCO₂ → 원/kg
        
        scores = {
            'sell': sell_value + (sell_carbon * carbon_weight_per_kg),
            'hydrogen': h2_value + (h2_carbon * carbon_weight_per_kg),
            'biochar': biochar_value + (biochar_carbon * carbon_weight_per_kg),
            'storage': storage_value + (storage_carbon * carbon_weight_per_kg)
        }
        
        values = {
            'sell': sell_value,
            'hydrogen': h2_value,
            'biochar': biochar_value,
            'storage': storage_value
        }
        
        carbon_impacts = {
            'sell': sell_carbon,
            'hydrogen': h2_carbon,
            'biochar': biochar_carbon,
            'storage': storage_carbon
        }
        
        # 4. 선택 불가 옵션 제거 (점수가 -Infinity인 경우)
        valid_options = {k: v for k, v in scores.items() if v != float('-inf')}
        
        if not valid_options:
            return self._idle_result(market_data, env_indicator)
        
        # 5. 점수 기반 비율 분배
        decision, reason_codes = self._distribute_by_score(valid_options, scores)
        
        # 6. 최종 결과 반환
        return {
            # 기존 호환성 유지를 위한 필드
            "action": self._get_primary_action(decision),
            "expected_profit": self._calculate_weighted_profit(decision, values),
            
            # 새로운 4가지 옵션 분배 결과
            "decision": decision,
            "scores": scores,
            "values": values,
            "carbon_impacts": carbon_impacts,
            "reason_codes": reason_codes,
            
            # 수소 생산 상세 (기존 호환성)
            "h2_production_kg": h2_details.get('production_kg', 0.0),
            "carbon_reduction_kg": h2_carbon,
            "h2_sales_revenue": h2_details.get('sales_revenue', 0.0),
            "carbon_value": h2_details.get('carbon_value', 0.0),
            "subsidy_revenue": h2_details.get('subsidy_revenue', 0.0),
            "total_cost": h2_details.get('total_cost', 0.0),
            
            # 바이오차 상세
            "biochar_output_ton": biochar_details.get('output_ton', 0.0),
            "biochar_carbon_removed_kg": biochar_carbon,
            
            # 배터리 상세
            "storage_kwh": storage_details.get('storage_kwh', 0.0),
            "storage_profit": storage_value,
            
            # 공통 정보
            "usable_mw": surplus_mw,
            "surplus_mw": surplus_mw,  # optimization_result 테이블용 (renewable_energy_report에서 가져온 값)
            "surplus_kwh": surplus_kwh_total,
            "surplus_duration_hours": surplus_duration_hours,
            "smp_price": smp_price,
            "h2_price": market_data.h2_price or 0.0,
            "carbon_credit_price": env_indicator.carbon_credit_price_ton or 0.0,
            
            # 시스템 상태 추적 (정확도 향상용)
            # last_startup_time과 current_runtime_hours는 result_data에 포함하지 않음
            # (repository에서 파라미터로 직접 전달받음)
            "previous_action": previous_action,
        }
    
    def _calculate_sell(self, surplus_kwh_total: float, smp_price: float):
        """전력 판매 가치 계산 (총량 기준)"""
        # 총 잉여전력량 × SMP = 총 판매 수익
        value = surplus_kwh_total * smp_price
        carbon_impact = 0.0  # 전력 판매는 탄소 영향 없음
        return value, carbon_impact
    
    def _calculate_hydrogen(self, surplus_mw: float, duration_hours: float, market_data, env_indicator,
                           previous_action=None, last_startup_time=None, current_runtime_hours=None):
        """그린수소 생산 가치 계산 (지속시간 고려, 전력 변환 효율 및 startup_cost 반영)"""
        # 저장소 용량 체크
        storage_level = getattr(market_data, 'h2_storage_level', 0.0)
        if storage_level >= 90.0:
            return float('-inf'), 0.0, {}
        
        # 시스템 용량 제한
        usable_mw_raw = min(surplus_mw, self.sys.system_limit_mw or 0.0)
        
        if usable_mw_raw <= 0:
            return 0.0, 0.0, {}
        
        # 전력 변환 효율 적용 (AC→DC 변환 손실 반영)
        power_conversion_efficiency = getattr(self.sys, 'power_conversion_efficiency', 0.95) or 0.95
        usable_mw = usable_mw_raw * power_conversion_efficiency
        
        if usable_mw <= 0:
            return 0.0, 0.0, {}
        
        # 수소 생산량 계산 (지속시간 고려)
        mwh = usable_mw * duration_hours  # 총 사용 전력 (MWh, 변환 효율 적용 후)
        kg_per_mwh_theoretical = self.sys.kg_per_mwh or 18.5
        efficiency_pct = self.sys.efficiency_pct or 95.0
        h2_production = mwh * kg_per_mwh_theoretical * (efficiency_pct / 100.0)
        
        # 수익 계산
        h2_price = market_data.h2_price or 0.0
        h2_sales_revenue = h2_production * h2_price
        
        # 탄소 감축 계산 (지속시간 고려)
        grid_emission_factor = self.env.grid_emission_factor or 0.45
        power_consumed_kwh = mwh * 1000.0
        grid_emission_kg = power_consumed_kwh * grid_emission_factor
        
        benchmark_emission = self.env.benchmark_emission_factor or 9.1
        gray_h2_emission_kg = h2_production * benchmark_emission
        carbon_reduction_kg = max(0, gray_h2_emission_kg - grid_emission_kg)
        
        carbon_price_per_kg = (env_indicator.carbon_credit_price_ton or 0.0) / 1000.0
        carbon_value = carbon_reduction_kg * carbon_price_per_kg
        
        # 보조금
        green_h2_subsidy = self.env.green_h2_subsidy or 0.0
        subsidy_revenue = h2_production * green_h2_subsidy
        
        # 비용 계산 (지속시간 고려)
        water_cost = h2_production * (self.sys.water_cost_per_kg or 0.0)
        maintenance_cost = (self.sys.maintenance_cost_per_hour or 0.0) * duration_hours
        
        # startup_cost는 기동 시에만 발생 (이전 행동이 IDLE이거나 SELL_POWER인 경우)
        startup_cost = 0.0
        if previous_action and previous_action not in ['PRODUCE_H2', 'PRODUCE_H2_PARTIAL']:
            # 이전에 수소 생산이 아니었으면 기동 비용 발생
            startup_cost = self.sys.startup_cost or 0.0
            logger.debug(f"수소 생산 기동 비용 발생: {startup_cost}원 (이전 행동: {previous_action})")
        
        total_cost = water_cost + maintenance_cost + startup_cost
        
        # 순수익
        net_value = h2_sales_revenue + carbon_value + subsidy_revenue - total_cost
        
        details = {
            'production_kg': h2_production,
            'sales_revenue': h2_sales_revenue,
            'carbon_value': carbon_value,
            'subsidy_revenue': subsidy_revenue,
            'total_cost': total_cost,
            'startup_cost': startup_cost,
            'water_cost': water_cost,
            'maintenance_cost': maintenance_cost,
            'power_conversion_loss_mw': usable_mw_raw - usable_mw  # 변환 손실량
        }
        
        return net_value, carbon_reduction_kg, details
    
    def _calculate_biochar(self, surplus_kwh_total: float, duration_hours: float, env_indicator):
        """바이오차 생산 가치 계산 (프론트엔드와 동일한 로직, 논문 기반 계산 적용)"""
        if not self.biochar:
            return float('-inf'), 0.0, {}
        
        # 바이오매스 가용성 체크
        if not getattr(self.biochar, 'biomass_available', True):
            return float('-inf'), 0.0, {}
        
        # 프론트엔드와 동일한 계산: 일일 기준으로 변환
        # 일일 잉여전력 = 총 잉여전력 ÷ 지속시간 × 24시간
        # 단, 지속시간이 0이거나 없으면 총량을 그대로 사용 (하루치로 가정)
        if duration_hours > 0:
            daily_surplus_kwh = (surplus_kwh_total / duration_hours) * 24.0
        else:
            daily_surplus_kwh = surplus_kwh_total  # 하루치로 가정
        
        # 전력 기반 처리 가능량 계산 (논문 기반 계산 또는 고정값)
        try:
            # 모듈 캐싱 활용 (성능 최적화)
            if H2OptimizationAgent._biochar_calculator_module is None:
                import sys
                import importlib.util
                from pathlib import Path
                
                project_root = Path(__file__).parent.parent.parent.parent.parent
                biochar_domain_path = project_root / "app" / "domain" / "biochar.seoeunjin.com"
                
                if str(biochar_domain_path) not in sys.path:
                    sys.path.insert(0, str(biochar_domain_path))
                
                calculator_path = biochar_domain_path / "services" / "biochar_conversion_calculator.py"
                spec = importlib.util.spec_from_file_location("biochar_conversion_calculator", calculator_path)
                if spec and spec.loader:
                    H2OptimizationAgent._biochar_calculator_module = importlib.util.module_from_spec(spec)
                    H2OptimizationAgent._biochar_calculator_module.__file__ = str(calculator_path)
                    H2OptimizationAgent._biochar_calculator_module.__package__ = "services"
                    spec.loader.exec_module(H2OptimizationAgent._biochar_calculator_module)
            
            get_power_assist_kwh_per_ton_from_config = H2OptimizationAgent._biochar_calculator_module.get_power_assist_kwh_per_ton_from_config
            power_assist = get_power_assist_kwh_per_ton_from_config(self.biochar)
        except Exception as e:
            # 계산 실패 시 고정값 사용
            logger.warning(f"논문 기반 전력 보조 투입량 계산 실패, 고정값 사용: {str(e)}")
            import traceback
            logger.debug(traceback.format_exc())
            power_assist = self.biochar.power_assist_kwh_per_ton or 50.0
        
        power_based_capacity = daily_surplus_kwh / power_assist  # ton/day
        
        # 바이오매스 재고량 체크 (정확도 향상)
        biomass_inventory_ton = getattr(self.biochar, 'biomass_inventory_ton', None)
        if biomass_inventory_ton is not None and biomass_inventory_ton <= 0:
            # 재고가 없으면 생산 불가
            return float('-inf'), 0.0, {}
        
        # 바이오매스 용량 제한 (논문 기반 계산 또는 고정값)
        try:
            # 모듈 캐싱 활용 (이미 로드된 모듈 재사용)
            if H2OptimizationAgent._biochar_calculator_module is None:
                import sys
                import importlib.util
                from pathlib import Path
                
                project_root = Path(__file__).parent.parent.parent.parent.parent
                biochar_domain_path = project_root / "app" / "domain" / "biochar.seoeunjin.com"
                
                if str(biochar_domain_path) not in sys.path:
                    sys.path.insert(0, str(biochar_domain_path))
                
                calculator_path = biochar_domain_path / "services" / "biochar_conversion_calculator.py"
                spec = importlib.util.spec_from_file_location("biochar_conversion_calculator", calculator_path)
                if spec and spec.loader:
                    H2OptimizationAgent._biochar_calculator_module = importlib.util.module_from_spec(spec)
                    H2OptimizationAgent._biochar_calculator_module.__file__ = str(calculator_path)
                    H2OptimizationAgent._biochar_calculator_module.__package__ = "services"
                    spec.loader.exec_module(H2OptimizationAgent._biochar_calculator_module)
            
            get_biomass_capacity_ton_per_day_from_config = H2OptimizationAgent._biochar_calculator_module.get_biomass_capacity_ton_per_day_from_config
            biomass_capacity = get_biomass_capacity_ton_per_day_from_config(self.biochar)
        except Exception as e:
            # 계산 실패 시 고정값 사용
            logger.warning(f"논문 기반 설비 처리 용량 계산 실패, 고정값 사용: {str(e)}")
            import traceback
            logger.debug(traceback.format_exc())
            biomass_capacity = getattr(self.biochar, 'biomass_capacity_ton_per_day', 100.0)
        
        # 처리 가능량 = min(전력 기반 용량, 설비 용량, 재고량)
        input_ton = min(power_based_capacity, biomass_capacity)
        if biomass_inventory_ton is not None:
            input_ton = min(input_ton, biomass_inventory_ton)
        
        # 바이오차 생산량 (논문 기반 계산 적용)
        try:
            # 모듈 캐싱 활용 (이미 로드된 모듈 재사용)
            if H2OptimizationAgent._biochar_calculator_module is None:
                import sys
                import importlib.util
                from pathlib import Path
                
                project_root = Path(__file__).parent.parent.parent.parent.parent
                biochar_domain_path = project_root / "app" / "domain" / "biochar.seoeunjin.com"
                
                if str(biochar_domain_path) not in sys.path:
                    sys.path.insert(0, str(biochar_domain_path))
                
                calculator_path = biochar_domain_path / "services" / "biochar_conversion_calculator.py"
                spec = importlib.util.spec_from_file_location("biochar_conversion_calculator", calculator_path)
                if spec and spec.loader:
                    H2OptimizationAgent._biochar_calculator_module = importlib.util.module_from_spec(spec)
                    H2OptimizationAgent._biochar_calculator_module.__file__ = str(calculator_path)
                    H2OptimizationAgent._biochar_calculator_module.__package__ = "services"
                    spec.loader.exec_module(H2OptimizationAgent._biochar_calculator_module)
            
            get_conversion_rate_from_config = H2OptimizationAgent._biochar_calculator_module.get_conversion_rate_from_config
            conversion_rate = get_conversion_rate_from_config(self.biochar)
        except Exception as e:
            # 계산 실패 시 고정값 사용
            logger.warning(f"논문 기반 전환율 계산 실패, 고정값 사용: {str(e)}")
            import traceback
            logger.debug(traceback.format_exc())
            conversion_rate = getattr(self.biochar, 'conversion_rate_pct', 30.0) or 30.0
        
        biochar_output = (input_ton * conversion_rate) / 100.0  # ton/day
        
        # 탄소 제거량 (논문 기반 계산 또는 고정값)
        try:
            # 모듈 캐싱 활용 (이미 로드된 모듈 재사용)
            if H2OptimizationAgent._biochar_calculator_module is None:
                import sys
                import importlib.util
                from pathlib import Path
                
                project_root = Path(__file__).parent.parent.parent.parent.parent
                biochar_domain_path = project_root / "app" / "domain" / "biochar.seoeunjin.com"
                
                if str(biochar_domain_path) not in sys.path:
                    sys.path.insert(0, str(biochar_domain_path))
                
                calculator_path = biochar_domain_path / "services" / "biochar_conversion_calculator.py"
                spec = importlib.util.spec_from_file_location("biochar_conversion_calculator", calculator_path)
                if spec and spec.loader:
                    H2OptimizationAgent._biochar_calculator_module = importlib.util.module_from_spec(spec)
                    H2OptimizationAgent._biochar_calculator_module.__file__ = str(calculator_path)
                    H2OptimizationAgent._biochar_calculator_module.__package__ = "services"
                    spec.loader.exec_module(H2OptimizationAgent._biochar_calculator_module)
            
            get_carbon_removal_factor_from_config = H2OptimizationAgent._biochar_calculator_module.get_carbon_removal_factor_from_config
            carbon_removal_factor = get_carbon_removal_factor_from_config(self.biochar)
        except Exception as e:
            # 계산 실패 시 고정값 사용
            logger.warning(f"논문 기반 탄소 제거 계수 계산 실패, 고정값 사용: {str(e)}")
            import traceback
            logger.debug(traceback.format_exc())
            carbon_removal_factor = self.biochar.carbon_removal_factor or 2.18
        
        co2_removed_kg = biochar_output * carbon_removal_factor * 1000.0  # tCO₂ → kg
        
        # 가치 계산
        carbon_price_per_kg = (env_indicator.carbon_credit_price_ton or 0.0) / 1000.0
        carbon_credit_value = co2_removed_kg * carbon_price_per_kg
        
        # 운영 비용 (논문 기반 계산 또는 고정값)
        try:
            # 모듈 캐싱 활용 (이미 로드된 모듈 재사용)
            if H2OptimizationAgent._biochar_calculator_module is None:
                import sys
                import importlib.util
                from pathlib import Path
                
                project_root = Path(__file__).parent.parent.parent.parent.parent
                biochar_domain_path = project_root / "app" / "domain" / "biochar.seoeunjin.com"
                
                if str(biochar_domain_path) not in sys.path:
                    sys.path.insert(0, str(biochar_domain_path))
                
                calculator_path = biochar_domain_path / "services" / "biochar_conversion_calculator.py"
                spec = importlib.util.spec_from_file_location("biochar_conversion_calculator", calculator_path)
                if spec and spec.loader:
                    H2OptimizationAgent._biochar_calculator_module = importlib.util.module_from_spec(spec)
                    H2OptimizationAgent._biochar_calculator_module.__file__ = str(calculator_path)
                    H2OptimizationAgent._biochar_calculator_module.__package__ = "services"
                    spec.loader.exec_module(H2OptimizationAgent._biochar_calculator_module)
            
            get_operating_cost_per_ton_from_config = H2OptimizationAgent._biochar_calculator_module.get_operating_cost_per_ton_from_config
            operating_cost_per_ton = get_operating_cost_per_ton_from_config(self.biochar)
        except Exception as e:
            # 계산 실패 시 고정값 사용
            logger.warning(f"논문 기반 운영 비용 계산 실패, 고정값 사용: {str(e)}")
            import traceback
            logger.debug(traceback.format_exc())
            operating_cost_per_ton = self.biochar.operating_cost_per_ton or 200000.0
        
        operating_cost = biochar_output * operating_cost_per_ton
        
        # 순수익 (일일 기준)
        net_value = carbon_credit_value - operating_cost
        
        details = {
            'output_ton': biochar_output,
            'carbon_credit_value': carbon_credit_value,
            'operating_cost': operating_cost
        }
        
        return net_value, co2_removed_kg, details
    
    def _calculate_storage(self, surplus_kwh_hourly: float, smp_price: float, battery_status):
        """배터리 저장 가치 계산 (시간당 기준)"""
        if not self.battery:
            return float('-inf'), 0.0, {}
        
        # 배터리 SOC 체크
        current_soc = self.battery.current_soc_pct or 60.0
        if battery_status:
            current_soc = battery_status.soc_pct or current_soc
        
        if current_soc >= 95.0:
            return float('-inf'), 0.0, {}
        
        # 저장 가능량 (시간당 기준)
        # 용량 및 충방전 속도 동적 계산 (한국-독일 ESS 프로젝트 사례 기반)
        try:
            # 모듈 캐싱 활용 (성능 최적화)
            if H2OptimizationAgent._battery_capacity_calculator_module is None:
                import sys
                import importlib.util
                from pathlib import Path
                
                project_root = Path(__file__).parent.parent.parent.parent.parent
                re100_domain_path = project_root / "app" / "domain" / "re100"
                
                if str(re100_domain_path) not in sys.path:
                    sys.path.insert(0, str(re100_domain_path))
                
                calculator_path = re100_domain_path / "services" / "battery_capacity_calculator.py"
                spec = importlib.util.spec_from_file_location("battery_capacity_calculator", calculator_path)
                if spec and spec.loader:
                    H2OptimizationAgent._battery_capacity_calculator_module = importlib.util.module_from_spec(spec)
                    H2OptimizationAgent._battery_capacity_calculator_module.__file__ = str(calculator_path)
                    H2OptimizationAgent._battery_capacity_calculator_module.__package__ = "services"
                    spec.loader.exec_module(H2OptimizationAgent._battery_capacity_calculator_module)
                else:
                    raise ImportError(f"Could not load battery_capacity_calculator from {calculator_path}")
            
            get_capacity_and_rates_from_config = H2OptimizationAgent._battery_capacity_calculator_module.get_capacity_and_rates_from_config
            capacity_data = get_capacity_and_rates_from_config(self.battery)
            capacity = capacity_data['capacity_kwh']
            max_charge_rate = capacity_data['max_charge_rate_kw']
            max_discharge_rate = capacity_data['max_discharge_rate_kw']
            
            # 충방전 속도 제약 조건 적용 (향후 확장 가능)
            # 현재는 시간당 잉여전력이 충방전 속도를 초과하지 않도록 제한
            if surplus_kwh_hourly > max_charge_rate:
                surplus_kwh_hourly = max_charge_rate
        except Exception as e:
            # 계산 실패 시 고정값 사용
            logger.warning(f"한국-독일 ESS 프로젝트 사례 기반 배터리 용량 계산 실패, 고정값 사용: {str(e)}")
            import traceback
            logger.debug(traceback.format_exc())
            capacity = self.battery.capacity_kwh or 1000.0
            max_charge_rate = self.battery.max_charge_rate_kw or 500.0
            max_discharge_rate = self.battery.max_discharge_rate_kw or 500.0
        
        available_capacity = capacity * (95.0 - current_soc) / 100.0
        storage_kwh = min(surplus_kwh_hourly, available_capacity)
        
        if storage_kwh <= 0:
            return 0.0, 0.0, {}
        
        # 왕복 효율 (논문 기반 계산 또는 고정값)
        try:
            # 모듈 캐싱 활용 (성능 최적화)
            if H2OptimizationAgent._battery_efficiency_calculator_module is None:
                import sys
                import importlib.util
                from pathlib import Path
                
                project_root = Path(__file__).parent.parent.parent.parent.parent
                re100_domain_path = project_root / "app" / "domain" / "re100"
                
                if str(re100_domain_path) not in sys.path:
                    sys.path.insert(0, str(re100_domain_path))
                
                calculator_path = re100_domain_path / "services" / "battery_efficiency_calculator.py"
                spec = importlib.util.spec_from_file_location("battery_efficiency_calculator", calculator_path)
                if spec and spec.loader:
                    H2OptimizationAgent._battery_efficiency_calculator_module = importlib.util.module_from_spec(spec)
                    H2OptimizationAgent._battery_efficiency_calculator_module.__file__ = str(calculator_path)
                    H2OptimizationAgent._battery_efficiency_calculator_module.__package__ = "services"
                    spec.loader.exec_module(H2OptimizationAgent._battery_efficiency_calculator_module)
                else:
                    raise ImportError(f"Could not load battery_efficiency_calculator from {calculator_path}")
            
            get_round_trip_efficiency_pct_from_config = H2OptimizationAgent._battery_efficiency_calculator_module.get_round_trip_efficiency_pct_from_config
            efficiency = get_round_trip_efficiency_pct_from_config(self.battery)
        except Exception as e:
            # 계산 실패 시 고정값 사용
            logger.warning(f"논문 기반 배터리 왕복 효율 계산 실패, 고정값 사용: {str(e)}")
            import traceback
            logger.debug(traceback.format_exc())
            efficiency = self.battery.round_trip_efficiency_pct or 85.0
        
        # 예상 미래 SMP (개선된 예측)
        expected_future_smp = smp_price * 1.2  # 기본값: 현재의 1.2배 (더 보수적)
        
        # 배터리 상태에서 예측값이 있으면 사용
        if battery_status and battery_status.expected_future_smp:
            expected_future_smp = battery_status.expected_future_smp
        # SMP가 매우 낮으면(50원/kWh 이하) 미래 상승 가능성 높음
        elif smp_price < 50.0:
            expected_future_smp = smp_price * 1.5  # 낮을 때는 더 큰 상승 기대
        # SMP가 높으면(150원/kWh 이상) 미래 하락 가능성
        elif smp_price > 150.0:
            expected_future_smp = smp_price * 0.9  # 높을 때는 하락 가능성
        
        # 차익 계산 (효율 고려)
        future_value = expected_future_smp * (efficiency / 100.0)
        net_value = (future_value - smp_price) * storage_kwh
        
        # 사이클 비용 차감 (저장량에 비례)
        # 사이클 저하 비용 동적 계산 (KEEI 보고서 기반)
        try:
            # 모듈 캐싱 활용 (성능 최적화)
            if H2OptimizationAgent._battery_cost_calculator_module is None:
                import sys
                import importlib.util
                from pathlib import Path
                
                project_root = Path(__file__).parent.parent.parent.parent.parent
                re100_domain_path = project_root / "app" / "domain" / "re100"
                
                if str(re100_domain_path) not in sys.path:
                    sys.path.insert(0, str(re100_domain_path))
                
                calculator_path = re100_domain_path / "services" / "battery_cost_calculator.py"
                spec = importlib.util.spec_from_file_location("battery_cost_calculator", calculator_path)
                if spec and spec.loader:
                    H2OptimizationAgent._battery_cost_calculator_module = importlib.util.module_from_spec(spec)
                    H2OptimizationAgent._battery_cost_calculator_module.__file__ = str(calculator_path)
                    H2OptimizationAgent._battery_cost_calculator_module.__package__ = "services"
                    spec.loader.exec_module(H2OptimizationAgent._battery_cost_calculator_module)
                else:
                    raise ImportError(f"Could not load battery_cost_calculator from {calculator_path}")
            
            get_cycle_degradation_cost_from_config = H2OptimizationAgent._battery_cost_calculator_module.get_cycle_degradation_cost_from_config
            cycle_degradation_cost = get_cycle_degradation_cost_from_config(self.battery)
        except Exception as e:
            # 계산 실패 시 고정값 사용
            logger.warning(f"KEEI 보고서 기반 배터리 사이클 저하 비용 계산 실패, 고정값 사용: {str(e)}")
            import traceback
            logger.debug(traceback.format_exc())
            cycle_degradation_cost = getattr(self.battery, 'cycle_degradation_cost', 100.0) or 100.0
        
        cycle_cost_per_kwh = cycle_degradation_cost / capacity
        cycle_cost = cycle_cost_per_kwh * storage_kwh
        net_value -= cycle_cost
        
        carbon_impact = 0.0  # 배터리 저장은 직접적인 탄소 영향 없음
        
        details = {
            'storage_kwh': storage_kwh,
            'future_smp': expected_future_smp,
            'cycle_cost': cycle_cost
        }
        
        return net_value, carbon_impact, details
    
    def _distribute_by_score(self, valid_options: dict, all_scores: dict):
        """점수 기반 비율 분배"""
        decision = {'sell': 0.0, 'hydrogen': 0.0, 'biochar': 0.0, 'storage': 0.0}
        reason_codes = []
        
        # 임계값: 5% 이상 차이날 때만 선택
        threshold = 0.05
        
        # 모든 유효 옵션의 양수 점수 합계
        positive_scores = {k: max(0, v) for k, v in valid_options.items()}
        total_score = sum(positive_scores.values())
        
        if total_score > 0:
            # 각 옵션을 점수 비율에 따라 배분
            for option, score in positive_scores.items():
                if score > 0:
                    ratio = score / total_score
                    # 최소 0.5% 이상인 경우만 배분
                    if ratio >= 0.005:
                        decision[option] = round(ratio, 3)
            
            # 합계를 1.0으로 정규화
            total_ratio = sum(decision.values())
            if total_ratio > 0:
                for key in decision:
                    decision[key] = round(decision[key] / total_ratio, 3)
        else:
            # 모든 점수가 0 이하인 경우 최고 점수 옵션에 100% 할당
            best_option = max(valid_options.items(), key=lambda x: x[1])[0]
            decision[best_option] = 1.0
        
        # Reason codes 생성
        if decision['sell'] > 0.2:
            reason_codes.append('HIGH_SMP')
        if decision['hydrogen'] > 0.2:
            reason_codes.extend(['HIGH_H2_VALUE', 'H2_STORAGE_AVAILABLE'])
        if decision['biochar'] > 0.2:
            reason_codes.extend(['HIGH_CARBON_VALUE', 'BIOMASS_AVAILABLE'])
        if decision['storage'] > 0.2:
            reason_codes.extend(['HIGH_FUTURE_SMP', 'BATTERY_CAPACITY_AVAILABLE'])
        
        if decision['hydrogen'] > 0 and decision['biochar'] > 0 and decision['hydrogen'] + decision['biochar'] > 0.4:
            reason_codes.append('BALANCED_OPTIMIZATION')
        
        return decision, reason_codes
    
    def _get_primary_action(self, decision: dict) -> str:
        """주요 행동 결정 (기존 호환성)"""
        max_option = max(decision.items(), key=lambda x: x[1])
        
        action_map = {
            'sell': 'SELL_POWER',
            'hydrogen': 'PRODUCE_H2',
            'biochar': 'PRODUCE_BIOCHAR',
            'storage': 'STORE_BATTERY'
        }
        
        if max_option[1] < 0.1:
            return 'IDLE'
        
        return action_map.get(max_option[0], 'IDLE')
    
    def _calculate_weighted_profit(self, decision: dict, values: dict) -> float:
        """가중 평균 수익 계산"""
        weighted_profit = 0.0
        for option, ratio in decision.items():
            value = values.get(option, 0.0)
            if value != float('-inf'):
                weighted_profit += ratio * value
        return round(weighted_profit, 2)
    
    def _idle_result(self, market_data, env_indicator):
        """IDLE 상태 결과"""
        return {
            "action": "IDLE",
            "expected_profit": 0.0,
            "decision": {'sell': 0.0, 'hydrogen': 0.0, 'biochar': 0.0, 'storage': 0.0},
            "scores": {'sell': 0.0, 'hydrogen': 0.0, 'biochar': 0.0, 'storage': 0.0},
            "values": {'sell': 0.0, 'hydrogen': 0.0, 'biochar': 0.0, 'storage': 0.0},
            "carbon_impacts": {'sell': 0.0, 'hydrogen': 0.0, 'biochar': 0.0, 'storage': 0.0},
            "reason_codes": ['NO_SURPLUS_POWER'],
            "h2_production_kg": 0.0,
            "carbon_reduction_kg": 0.0,
            "usable_mw": 0.0,
            "surplus_mw": 0.0,  # optimization_result 테이블용
            "surplus_kwh": 0.0,
            "surplus_duration_hours": 0.0,
            "h2_sales_revenue": 0.0,
            "carbon_value": 0.0,
            "subsidy_revenue": 0.0,
            "total_cost": 0.0,
            "biochar_output_ton": 0.0,
            "biochar_carbon_removed_kg": 0.0,
            "storage_kwh": 0.0,
            "storage_profit": 0.0,
            "smp_price": market_data.smp_price or 0.0,
            "h2_price": market_data.h2_price or 0.0,
            "carbon_credit_price": env_indicator.carbon_credit_price_ton or 0.0,
        }

