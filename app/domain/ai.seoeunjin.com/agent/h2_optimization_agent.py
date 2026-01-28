"""
통합 최적화 에이전트 - 4가지 옵션 (전력판매, 수소, 바이오차, 배터리)

최적화됨:
- 모듈 캐싱으로 중복 로드 방지
- sys.path 조작 최소화
- 불필요한 모듈 캐시 정리 제거
"""
from typing import Dict, Optional
import logging
from sqlalchemy.orm import Session
from pathlib import Path
import sys
import asyncio
from datetime import datetime, timedelta
import importlib.util
import types

logger = logging.getLogger(__name__)

# 프로젝트 루트 경로 (모듈 레벨에서 한 번만 계산)
_PROJECT_ROOT = Path(__file__).parent.parent.parent.parent.parent
_AI_DOMAIN = str(_PROJECT_ROOT / "app" / "domain" / "ai.seoeunjin.com")
_GREENH2_DOMAIN = str(_PROJECT_ROOT / "app" / "domain" / "greenh2.seoeunjin.com")
_BIOCHAR_DOMAIN = str(_PROJECT_ROOT / "app" / "domain" / "biochar.seoeunjin.com")
_RE100_DOMAIN = str(_PROJECT_ROOT / "app" / "domain" / "re100")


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
        
        # 패키지 경로인 경우 __package__ 설정
        if '.' in module_name:
            module.__package__ = '.'.join(module_name.split('.')[:-1])
        
        sys.modules[module_name] = module
        spec.loader.exec_module(module)
        return module
    raise ImportError(f"모듈 로드 실패: {file_path}")


def _ensure_domain_path(domain_path: str):
    """도메인 경로를 sys.path 맨 앞에 추가 (이미 있으면 이동)"""
    if domain_path in sys.path:
        if sys.path[0] != domain_path:
            sys.path.remove(domain_path)
            sys.path.insert(0, domain_path)
    else:
        sys.path.insert(0, domain_path)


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
        
        Args:
            region_code: 지역 코드 (예: "KR-JJ")
            
        Returns:
            최적화 결과 딕셔너리 또는 None
        """
        try:
            logger.info(f"Agent: 최적화 실행 시작 - {region_code}")
            
            # 1. 여러 도메인 데이터 조회 (병렬 실행으로 성능 최적화)
            results = await asyncio.gather(
                self._fetch_h2_data(region_code),
                self._fetch_biochar_data(),
                self._fetch_biochar_config(),
                self._fetch_battery_data(region_code),
                self._fetch_surplus_data(region_code),
                self._fetch_previous_result(region_code),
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
            
            # 4. 배터리 상태 업데이트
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
        _ensure_domain_path(_GREENH2_DOMAIN)
        
        # importlib로 직접 로드 (모듈 캐시 문제 방지)
        h2_repo_module = _load_module_from_path(
            "greenh2_h2_repository",
            Path(_GREENH2_DOMAIN) / "repository" / "h2_repository.py"
        )
        H2Repository = h2_repo_module.H2Repository
        
        h2_repo = H2Repository(self.db)
        system_config = h2_repo.get_active_config(region_code)
        market_data = h2_repo.get_latest_indicator(region_code)
        
        return system_config, market_data
    
    async def _fetch_biochar_data(self):
        """Biochar 도메인 데이터 조회"""
        _ensure_domain_path(_BIOCHAR_DOMAIN)
        
        # 필요한 모델 모듈들을 먼저 로드
        _load_module_from_path(
            "biochar_carbon_market_indicator",
            Path(_BIOCHAR_DOMAIN) / "models" / "carbon_market_indicator.py"
        )
        _load_module_from_path(
            "biochar_environmental_config",
            Path(_BIOCHAR_DOMAIN) / "models" / "environmental_config.py"
        )
        
        carbon_repo_module = _load_module_from_path(
            "biochar_carbon_repository",
            Path(_BIOCHAR_DOMAIN) / "repository" / "carbon_repository.py"
        )
        CarbonRepository = carbon_repo_module.CarbonRepository
        
        carbon_repo = CarbonRepository(self.db)
        env_config = carbon_repo.get_active_config()
        env_indicator = carbon_repo.get_latest_indicator()
        
        return env_config, env_indicator
    
    async def _fetch_biochar_config(self):
        """바이오차 시스템 설정 조회"""
        _ensure_domain_path(_BIOCHAR_DOMAIN)
        
        biochar_config_module = _load_module_from_path(
            "biochar_system_config_model",
            Path(_BIOCHAR_DOMAIN) / "models" / "biochar_system_config.py"
        )
        BiocharSystemConfig = biochar_config_module.BiocharSystemConfig
        
        biochar_config = self.db.query(BiocharSystemConfig).filter(
            BiocharSystemConfig.is_active == True
        ).first()
        
        if not biochar_config:
            logger.info("바이오차 시스템 설정 없음 - 바이오차 옵션 제외")
        
        return biochar_config
    
    async def _fetch_battery_data(self, region_code: str):
        """배터리 데이터 조회"""
        _ensure_domain_path(_RE100_DOMAIN)
        
        battery_config_module = _load_module_from_path(
            "re100_battery_system_config",
            Path(_RE100_DOMAIN) / "models" / "battery_system_config.py"
        )
        battery_status_module = _load_module_from_path(
            "re100_battery_status",
            Path(_RE100_DOMAIN) / "models" / "battery_status.py"
        )
        BatterySystemConfig = battery_config_module.BatterySystemConfig
        BatteryStatus = battery_status_module.BatteryStatus
        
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
        """잉여전력 데이터 조회"""
        _ensure_domain_path(_RE100_DOMAIN)
        
        re100_repo_module = _load_module_from_path(
            "re100_repository_module",
            Path(_RE100_DOMAIN) / "repository" / "re100_repository.py"
        )
        RE100Repository = re100_repo_module.RE100Repository
        
        re100_repo = RE100Repository(self.db)
        reports = re100_repo.get_reports(limit=1, region_code=region_code)
        
        surplus_mw = 0.0
        surplus_duration_hours = 6.0
        
        if reports and len(reports) > 0:
            latest_report = reports[0]
            if latest_report.surplus_mw is not None:
                surplus_mw = latest_report.surplus_mw
            elif getattr(latest_report, 'surplus_power_mw', None) is not None:
                surplus_mw = latest_report.surplus_power_mw
            
            if getattr(latest_report, 'surplus_duration_hours', None) is not None:
                surplus_duration_hours = latest_report.surplus_duration_hours
            
            logger.info(f"잉여전력 데이터 조회 성공: region_code={region_code}, surplus_mw={surplus_mw}MW, duration={surplus_duration_hours}h")
        else:
            logger.warning(f"잉여전력 데이터를 찾을 수 없습니다: {region_code}, 기본값 0.0 사용")
        
        return {
            "surplus_mw": surplus_mw,
            "surplus_duration_hours": surplus_duration_hours
        }
    
    async def _fetch_previous_result(self, region_code: str):
        """이전 최적화 결과 조회"""
        _ensure_domain_path(_AI_DOMAIN)
        
        opt_repo_module = _load_module_from_path(
            "ai_optimization_repository",
            Path(_AI_DOMAIN) / "repository" / "optimization_repository.py"
        )
        OptimizationRepository = opt_repo_module.OptimizationRepository
        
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
        _ensure_domain_path(_AI_DOMAIN)
        
        opt_repo_module = _load_module_from_path(
            "ai_optimization_repository",
            Path(_AI_DOMAIN) / "repository" / "optimization_repository.py"
        )
        OptimizationRepository = opt_repo_module.OptimizationRepository
        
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
            _ensure_domain_path(_RE100_DOMAIN)
            
            # 패키지 등록 (models, repository)
            import types
            models_path = Path(_RE100_DOMAIN) / "models"
            repository_path = Path(_RE100_DOMAIN) / "repository"
            
            # models 패키지 등록
            if "models" not in sys.modules:
                models_package = types.ModuleType("models")
                models_package.__path__ = [str(models_path)]
                sys.modules["models"] = models_package
            else:
                existing_models = sys.modules["models"]
                if hasattr(existing_models, "__path__"):
                    if str(models_path) not in existing_models.__path__:
                        existing_models.__path__.insert(0, str(models_path))
            
            # repository 패키지 등록
            if "repository" not in sys.modules:
                repository_package = types.ModuleType("repository")
                repository_package.__path__ = [str(repository_path)]
                sys.modules["repository"] = repository_package
            else:
                existing_repository = sys.modules["repository"]
                if hasattr(existing_repository, "__path__"):
                    if str(repository_path) not in existing_repository.__path__:
                        existing_repository.__path__.insert(0, str(repository_path))
            
            # 필요한 모델 모듈들을 먼저 로드 (패키지 경로로)
            _load_module_from_path(
                "models.battery_status",
                Path(_RE100_DOMAIN) / "models" / "battery_status.py"
            )
            _load_module_from_path(
                "models.battery_system_config",
                Path(_RE100_DOMAIN) / "models" / "battery_system_config.py"
            )
            
            # 필요한 repository 모듈을 먼저 로드 (패키지 경로로)
            _load_module_from_path(
                "repository.battery_repository",
                Path(_RE100_DOMAIN) / "repository" / "battery_repository.py"
            )
            
            battery_service_module = _load_module_from_path(
                "re100_battery_status_service",
                Path(_RE100_DOMAIN) / "services" / "battery_status_service.py"
            )
            BatteryStatusService = battery_service_module.BatteryStatusService
            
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
    
    def _load_biochar_calculator(self):
        """바이오차 계산기 모듈 로드 (캐싱)"""
        if H2OptimizationAgent._biochar_calculator_module is None:
            calculator_path = Path(_BIOCHAR_DOMAIN) / "services" / "biochar_conversion_calculator.py"
            H2OptimizationAgent._biochar_calculator_module = _load_module_from_path(
                "biochar_conversion_calculator",
                calculator_path
            )
        return H2OptimizationAgent._biochar_calculator_module
    
    def _load_battery_capacity_calculator(self):
        """배터리 용량 계산기 모듈 로드 (캐싱)"""
        if H2OptimizationAgent._battery_capacity_calculator_module is None:
            calculator_path = Path(_RE100_DOMAIN) / "services" / "battery_capacity_calculator.py"
            H2OptimizationAgent._battery_capacity_calculator_module = _load_module_from_path(
                "battery_capacity_calculator",
                calculator_path
            )
        return H2OptimizationAgent._battery_capacity_calculator_module
    
    def _load_battery_efficiency_calculator(self):
        """배터리 효율 계산기 모듈 로드 (캐싱)"""
        if H2OptimizationAgent._battery_efficiency_calculator_module is None:
            calculator_path = Path(_RE100_DOMAIN) / "services" / "battery_efficiency_calculator.py"
            H2OptimizationAgent._battery_efficiency_calculator_module = _load_module_from_path(
                "battery_efficiency_calculator",
                calculator_path
            )
        return H2OptimizationAgent._battery_efficiency_calculator_module
    
    def _load_battery_cost_calculator(self):
        """배터리 비용 계산기 모듈 로드 (캐싱)"""
        if H2OptimizationAgent._battery_cost_calculator_module is None:
            calculator_path = Path(_RE100_DOMAIN) / "services" / "battery_cost_calculator.py"
            H2OptimizationAgent._battery_cost_calculator_module = _load_module_from_path(
                "battery_cost_calculator",
                calculator_path
            )
        return H2OptimizationAgent._battery_cost_calculator_module
    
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
            previous_action: 이전 행동
            last_startup_time: 마지막 기동 시간
            current_runtime_hours: 현재 가동 시간
            system_config: H2SystemConfig 객체 (레거시 호환용)
            env_config: EnvironmentalConfig 객체 (레거시 호환용)
            biochar_config: BiocharSystemConfig 객체 (레거시 호환용)
            battery_config: BatterySystemConfig 객체 (레거시 호환용)
        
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
        surplus_mw = getattr(market_data, 'surplus_mw', None)
        surplus_mw = float(surplus_mw) if surplus_mw is not None else 0.0
        
        logger.info(f"최적화 계산 시작: surplus_mw={surplus_mw}MW")
        
        if surplus_mw <= 0:
            logger.info(f"잉여 전력이 없어 IDLE 상태로 반환: surplus_mw={surplus_mw}MW")
            return self._idle_result(market_data, env_indicator)
        
        # 2. 각 옵션별 계산
        surplus_duration_hours = getattr(market_data, 'surplus_duration_hours', None)
        surplus_duration_hours = float(surplus_duration_hours) if surplus_duration_hours is not None else 6.0
        
        # 총 잉여전력량 계산 (kWh)
        surplus_kwh_total = surplus_mw * 1000.0 * surplus_duration_hours
        surplus_kwh_hourly = surplus_mw * 1000.0
        
        smp_price = market_data.smp_price or 0.0
        
        # ① 전력 판매 (총량 기준)
        sell_value, sell_carbon = self._calculate_sell(surplus_kwh_total, smp_price)
        
        # ② 그린수소 생산 (시간당 기준, 지속시간 고려)
        h2_value, h2_carbon, h2_details = self._calculate_hydrogen(
            surplus_mw, surplus_duration_hours, market_data, env_indicator,
            previous_action, last_startup_time, current_runtime_hours
        )
        
        # ③ 바이오차 생산 (총량 기준)
        biochar_value, biochar_carbon, biochar_details = self._calculate_biochar(
            surplus_kwh_total, surplus_duration_hours, env_indicator
        )
        
        # ④ 배터리 저장 (시간당 기준)
        storage_value, storage_carbon, storage_details = self._calculate_storage(
            surplus_kwh_hourly, smp_price, battery_status
        )
        
        # 3. 탄소 가중치 적용하여 총 점수 계산
        carbon_weight_per_kg = carbon_weight / 1000.0
        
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
        
        # 4. 선택 불가 옵션 제거
        valid_options = {k: v for k, v in scores.items() if v != float('-inf')}
        
        if not valid_options:
            return self._idle_result(market_data, env_indicator)
        
        # 5. 점수 기반 비율 분배
        decision, reason_codes = self._distribute_by_score(valid_options, scores)
        
        # 6. 최종 결과 반환
        return {
            "action": self._get_primary_action(decision),
            "expected_profit": self._calculate_weighted_profit(decision, values),
            "decision": decision,
            "scores": scores,
            "values": values,
            "carbon_impacts": carbon_impacts,
            "reason_codes": reason_codes,
            "h2_production_kg": h2_details.get('production_kg', 0.0),
            "carbon_reduction_kg": h2_carbon,
            "h2_sales_revenue": h2_details.get('sales_revenue', 0.0),
            "carbon_value": h2_details.get('carbon_value', 0.0),
            "subsidy_revenue": h2_details.get('subsidy_revenue', 0.0),
            "total_cost": h2_details.get('total_cost', 0.0),
            "biochar_output_ton": biochar_details.get('output_ton', 0.0),
            "biochar_carbon_removed_kg": biochar_carbon,
            "storage_kwh": storage_details.get('storage_kwh', 0.0),
            "storage_profit": storage_value,
            "usable_mw": surplus_mw,
            "surplus_mw": surplus_mw,
            "surplus_kwh": surplus_kwh_total,
            "surplus_duration_hours": surplus_duration_hours,
            "smp_price": smp_price,
            "h2_price": market_data.h2_price or 0.0,
            "carbon_credit_price": env_indicator.carbon_credit_price_ton or 0.0,
            "previous_action": previous_action,
        }
    
    def _calculate_sell(self, surplus_kwh_total: float, smp_price: float):
        """전력 판매 가치 계산 (총량 기준)"""
        value = surplus_kwh_total * smp_price
        carbon_impact = 0.0
        return value, carbon_impact
    
    def _calculate_hydrogen(self, surplus_mw: float, duration_hours: float, market_data, env_indicator,
                           previous_action=None, last_startup_time=None, current_runtime_hours=None):
        """그린수소 생산 가치 계산"""
        # 저장소 용량 체크
        storage_level = getattr(market_data, 'h2_storage_level', 0.0)
        if storage_level >= 90.0:
            return float('-inf'), 0.0, {}
        
        # 시스템 용량 제한
        usable_mw_raw = min(surplus_mw, self.sys.system_limit_mw or 0.0)
        
        if usable_mw_raw <= 0:
            return 0.0, 0.0, {}
        
        # 전력 변환 효율 적용
        power_conversion_efficiency = getattr(self.sys, 'power_conversion_efficiency', 0.95) or 0.95
        usable_mw = usable_mw_raw * power_conversion_efficiency
        
        if usable_mw <= 0:
            return 0.0, 0.0, {}
        
        # 수소 생산량 계산
        mwh = usable_mw * duration_hours
        kg_per_mwh_theoretical = self.sys.kg_per_mwh or 18.5
        efficiency_pct = self.sys.efficiency_pct or 95.0
        h2_production = mwh * kg_per_mwh_theoretical * (efficiency_pct / 100.0)
        
        # 수익 계산
        h2_price = market_data.h2_price or 0.0
        h2_sales_revenue = h2_production * h2_price
        
        # 탄소 감축 계산
        # 공식: (그레이수소 배출량 - 그린수소 생산 시 계통 배출량)
        grid_emission_factor = self.env.grid_emission_factor or 0.45  # kgCO2/kWh
        power_consumed_kwh = mwh * 1000.0
        grid_emission_kg = power_consumed_kwh * grid_emission_factor
        
        # 그레이수소 벤치마크 배출량 (kgCO2/kgH2)
        benchmark_emission = self.env.benchmark_emission_factor or 9.1
        gray_h2_emission_kg = h2_production * benchmark_emission
        
        # 탄소 감축량 = 그레이수소 대체 효과 - 실제 배출량
        carbon_reduction_kg = max(0, gray_h2_emission_kg - grid_emission_kg)
        
        carbon_price_per_kg = (env_indicator.carbon_credit_price_ton or 0.0) / 1000.0
        carbon_value = carbon_reduction_kg * carbon_price_per_kg
        
        # 보조금
        green_h2_subsidy = self.env.green_h2_subsidy or 0.0
        subsidy_revenue = h2_production * green_h2_subsidy
        
        # 비용 계산
        water_cost = h2_production * (self.sys.water_cost_per_kg or 0.0)
        maintenance_cost = (self.sys.maintenance_cost_per_hour or 0.0) * duration_hours
        
        # startup_cost는 기동 시에만 발생
        startup_cost = 0.0
        if previous_action and previous_action not in ['PRODUCE_H2', 'PRODUCE_H2_PARTIAL']:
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
            'power_conversion_loss_mw': usable_mw_raw - usable_mw
        }
        
        return net_value, carbon_reduction_kg, details
    
    def _calculate_biochar(self, surplus_kwh_total: float, duration_hours: float, env_indicator):
        """바이오차 생산 가치 계산"""
        if not self.biochar:
            return float('-inf'), 0.0, {}
        
        # 바이오매스 가용성 체크
        if not getattr(self.biochar, 'biomass_available', True):
            return float('-inf'), 0.0, {}
        
        # 일일 잉여전력으로 변환
        if duration_hours > 0:
            daily_surplus_kwh = (surplus_kwh_total / duration_hours) * 24.0
        else:
            daily_surplus_kwh = surplus_kwh_total
        
        # 전력 기반 처리 가능량 계산
        try:
            calculator = self._load_biochar_calculator()
            power_assist = calculator.get_power_assist_kwh_per_ton_from_config(self.biochar)
        except Exception as e:
            logger.warning(f"논문 기반 전력 보조 투입량 계산 실패, 고정값 사용: {str(e)}")
            power_assist = self.biochar.power_assist_kwh_per_ton or 50.0
        
        power_based_capacity = daily_surplus_kwh / power_assist
        
        # 바이오매스 재고량 체크
        biomass_inventory_ton = getattr(self.biochar, 'biomass_inventory_ton', None)
        if biomass_inventory_ton is not None and biomass_inventory_ton <= 0:
            return float('-inf'), 0.0, {}
        
        # 바이오매스 용량 제한
        try:
            calculator = self._load_biochar_calculator()
            biomass_capacity = calculator.get_biomass_capacity_ton_per_day_from_config(self.biochar)
        except Exception as e:
            logger.warning(f"논문 기반 설비 처리 용량 계산 실패, 고정값 사용: {str(e)}")
            biomass_capacity = getattr(self.biochar, 'biomass_capacity_ton_per_day', 100.0)
        
        # 처리 가능량
        input_ton = min(power_based_capacity, biomass_capacity)
        if biomass_inventory_ton is not None:
            input_ton = min(input_ton, biomass_inventory_ton)
        
        # 바이오차 생산량
        try:
            calculator = self._load_biochar_calculator()
            conversion_rate = calculator.get_conversion_rate_from_config(self.biochar)
        except Exception as e:
            logger.warning(f"논문 기반 전환율 계산 실패, 고정값 사용: {str(e)}")
            conversion_rate = getattr(self.biochar, 'conversion_rate_pct', 30.0) or 30.0
        
        biochar_output = (input_ton * conversion_rate) / 100.0
        
        # 탄소 제거량
        try:
            calculator = self._load_biochar_calculator()
            carbon_removal_factor = calculator.get_carbon_removal_factor_from_config(self.biochar)
        except Exception as e:
            logger.warning(f"논문 기반 탄소 제거 계수 계산 실패, 고정값 사용: {str(e)}")
            carbon_removal_factor = self.biochar.carbon_removal_factor or 2.18
        
        co2_removed_kg = biochar_output * carbon_removal_factor * 1000.0
        
        # 가치 계산
        carbon_price_per_kg = (env_indicator.carbon_credit_price_ton or 0.0) / 1000.0
        carbon_credit_value = co2_removed_kg * carbon_price_per_kg
        
        # 운영 비용
        try:
            calculator = self._load_biochar_calculator()
            operating_cost_per_ton = calculator.get_operating_cost_per_ton_from_config(self.biochar)
        except Exception as e:
            logger.warning(f"논문 기반 운영 비용 계산 실패, 고정값 사용: {str(e)}")
            operating_cost_per_ton = self.biochar.operating_cost_per_ton or 200000.0
        
        operating_cost = biochar_output * operating_cost_per_ton
        
        # 순수익
        net_value = carbon_credit_value - operating_cost
        
        details = {
            'output_ton': biochar_output,
            'carbon_credit_value': carbon_credit_value,
            'operating_cost': operating_cost
        }
        
        return net_value, co2_removed_kg, details
    
    def _calculate_storage(self, surplus_kwh_hourly: float, smp_price: float, battery_status):
        """배터리 저장 가치 계산"""
        if not self.battery:
            return float('-inf'), 0.0, {}
        
        # 배터리 SOC 체크
        current_soc = self.battery.current_soc_pct or 60.0
        if battery_status:
            current_soc = battery_status.soc_pct or current_soc
        
        if current_soc >= 95.0:
            return float('-inf'), 0.0, {}
        
        # 저장 가능량 계산
        try:
            calculator = self._load_battery_capacity_calculator()
            capacity_data = calculator.get_capacity_and_rates_from_config(self.battery)
            capacity = capacity_data['capacity_kwh']
            max_charge_rate = capacity_data['max_charge_rate_kw']
            
            if surplus_kwh_hourly > max_charge_rate:
                surplus_kwh_hourly = max_charge_rate
        except Exception as e:
            logger.warning(f"배터리 용량 계산 실패, 고정값 사용: {str(e)}")
            capacity = self.battery.capacity_kwh or 1000.0
            max_charge_rate = self.battery.max_charge_rate_kw or 500.0
        
        available_capacity = capacity * (95.0 - current_soc) / 100.0
        storage_kwh = min(surplus_kwh_hourly, available_capacity)
        
        if storage_kwh <= 0:
            return 0.0, 0.0, {}
        
        # 왕복 효율
        try:
            calculator = self._load_battery_efficiency_calculator()
            efficiency = calculator.get_round_trip_efficiency_pct_from_config(self.battery)
        except Exception as e:
            logger.warning(f"배터리 효율 계산 실패, 고정값 사용: {str(e)}")
            efficiency = self.battery.round_trip_efficiency_pct or 85.0
        
        # 예상 미래 SMP
        expected_future_smp = smp_price * 1.2
        
        if battery_status and battery_status.expected_future_smp:
            expected_future_smp = battery_status.expected_future_smp
        elif smp_price < 50.0:
            expected_future_smp = smp_price * 1.5
        elif smp_price > 150.0:
            expected_future_smp = smp_price * 0.9
        
        # 차익 계산
        future_value = expected_future_smp * (efficiency / 100.0)
        net_value = (future_value - smp_price) * storage_kwh
        
        # 사이클 비용
        try:
            calculator = self._load_battery_cost_calculator()
            cycle_degradation_cost = calculator.get_cycle_degradation_cost_from_config(self.battery)
        except Exception as e:
            logger.warning(f"배터리 사이클 비용 계산 실패, 고정값 사용: {str(e)}")
            cycle_degradation_cost = getattr(self.battery, 'cycle_degradation_cost', 100.0) or 100.0
        
        cycle_cost_per_kwh = cycle_degradation_cost / capacity
        cycle_cost = cycle_cost_per_kwh * storage_kwh
        net_value -= cycle_cost
        
        carbon_impact = 0.0
        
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
        
        # 양수 점수만 고려
        positive_scores = {k: max(0, v) for k, v in valid_options.items()}
        total_score = sum(positive_scores.values())
        
        if total_score > 0:
            for option, score in positive_scores.items():
                if score > 0:
                    ratio = score / total_score
                    if ratio >= 0.005:
                        decision[option] = round(ratio, 3)
            
            # 정규화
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
        """주요 행동 결정"""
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
            "surplus_mw": 0.0,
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
