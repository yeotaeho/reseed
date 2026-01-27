"""
LangGraph 워크플로우 노드 함수들 (RE100 도메인)
각 노드는 워크플로우의 한 단계를 담당합니다.
"""
from typing import Dict, Any
import logging
from datetime import datetime
import sys
from pathlib import Path

from .workflow_state import RE100OrchestratorState

logger = logging.getLogger(__name__)

# RE100 도메인 경로 추가 (RegionCode enum import용)
# workflow_nodes.py 위치: app/domain/re100/orchestrator/workflow_nodes.py
# re100_domain 위치: app/domain/re100 (orchestrator의 부모)
_current_dir = Path(__file__).parent.parent  # orchestrator의 부모 = re100
re100_domain_str = str(_current_dir)
if re100_domain_str not in sys.path:
    sys.path.insert(0, re100_domain_str)

try:
    from enums.region_code import RegionCode
except ImportError:
    logger.warning("RegionCode enum을 import할 수 없습니다. region_name 변환이 제한됩니다.")
    RegionCode = None


def gather_context_node(state: RE100OrchestratorState, db=None) -> RE100OrchestratorState:
    """
    컨텍스트 수집 노드
    
    의사결정을 위한 컨텍스트 정보를 수집합니다.
    - 과거 리포트 조회
    - 시스템 상태 확인
    """
    logger.info("노드 실행: 컨텍스트 수집 (RE100)")
    
    request_data = state.get("request_data", {})
    
    # region_code 추출 (region_name도 지원)
    region_code = request_data.get("region_code")
    if not region_code:
        region_name = request_data.get("region_name")
        if region_name and RegionCode:
            try:
                region_code = RegionCode.from_region_name(region_name)
            except (AttributeError, ValueError):
                region_code = None
    
    context = {
        "timestamp": datetime.utcnow().isoformat(),
        "region_code": region_code,
    }
    
    # 과거 리포트 조회
    if region_code and db:
        try:
            # sys.path에 확실히 추가 (중복 제거 후 맨 앞에)
            if re100_domain_str in sys.path:
                if sys.path[0] != re100_domain_str:
                    sys.path.remove(re100_domain_str)
                    sys.path.insert(0, re100_domain_str)
            else:
                sys.path.insert(0, re100_domain_str)
            
            # importlib를 사용하여 직접 모듈 로드 (의존성 포함)
            import importlib.util
            import types
            
            # 1. models 패키지 등록 및 모듈 로드
            if "models" not in sys.modules:
                models_package = types.ModuleType("models")
                models_package.__path__ = [str(Path(re100_domain_str) / "models")]
                sys.modules["models"] = models_package
            
            # models.renewable_energy_report 모듈 로드
            models_module_file = Path(re100_domain_str) / "models" / "renewable_energy_report.py"
            if models_module_file.exists() and "models.renewable_energy_report" not in sys.modules:
                spec = importlib.util.spec_from_file_location("models.renewable_energy_report", models_module_file)
                if spec and spec.loader:
                    models_module = importlib.util.module_from_spec(spec)
                    sys.modules["models.renewable_energy_report"] = models_module
                    spec.loader.exec_module(models_module)
            
            # 2. repository 패키지 등록
            if "repository" not in sys.modules:
                repo_package = types.ModuleType("repository")
                repo_package.__path__ = [str(Path(re100_domain_str) / "repository")]
                sys.modules["repository"] = repo_package
            
            # 3. repository.re100_repository 모듈 로드
            repo_module_file = Path(re100_domain_str) / "repository" / "re100_repository.py"
            if repo_module_file.exists():
                if "repository.re100_repository" not in sys.modules:
                    spec = importlib.util.spec_from_file_location("repository.re100_repository", repo_module_file)
                    if spec and spec.loader:
                        repo_module = importlib.util.module_from_spec(spec)
                        sys.modules["repository.re100_repository"] = repo_module
                        spec.loader.exec_module(repo_module)
                        RE100Repository = repo_module.RE100Repository
                    else:
                        # fallback: 일반 import
                        from repository.re100_repository import RE100Repository
                else:
                    # 이미 로드된 경우
                    RE100Repository = sys.modules["repository.re100_repository"].RE100Repository
            else:
                # fallback: 일반 import
                from repository.re100_repository import RE100Repository
            
            repo = RE100Repository(db)
            recent_reports = repo.get_reports(
                region_code=region_code,
                limit=10
            )
            context["recent_reports_count"] = len(recent_reports) if recent_reports else 0
            context["has_historical_data"] = context["recent_reports_count"] > 0
        except Exception as e:
            logger.warning(f"컨텍스트 수집 실패: {e}")
            import traceback
            logger.debug(traceback.format_exc())
            context["recent_reports_count"] = 0
            context["has_historical_data"] = False
    else:
        context["recent_reports_count"] = 0
        context["has_historical_data"] = False
    
    return {
        **state,
        "context": context,
        "step": "gather_context"
    }


def decide_mode_node(state: RE100OrchestratorState, db=None) -> RE100OrchestratorState:
    """
    실행 모드 결정 노드
    
    규칙 기반 vs 정책 기반을 판단합니다.
    """
    logger.info("노드 실행: 실행 모드 결정 (RE100)")
    
    request_data = state.get("request_data", {})
    context = state.get("context", {})
    
    # DecisionEngine 사용
    from .decision_engine import DecisionEngine, ExecutionMode
    
    decision_engine = DecisionEngine()
    execution_mode = decision_engine.determine_execution_mode(
        request_data,
        context
    )
    
    logger.info(f"실행 모드 결정: {execution_mode.value}")
    
    return {
        **state,
        "execution_mode": execution_mode.value,
        "step": "decide_mode"
    }


def policy_based_node(state: RE100OrchestratorState, db=None) -> RE100OrchestratorState:
    """
    정책 기반 실행 노드 (Agent 사용)
    
    TODO: 추후 Agent 구현 시 활성화
    현재는 규칙 기반으로 폴백
    """
    logger.info("노드 실행: 정책 기반 (Agent) - RE100")
    
    # Agent 미구현으로 rule_based_node 호출
    logger.warning("Agent가 구현되지 않아 규칙 기반으로 폴백")
    
    # rule_based_node를 호출하여 실제 계산 수행
    result_state = rule_based_node(state, db)
    
    # 결과에 폴백 표시 추가
    if result_state.get("result"):
        result_state["result"]["mode"] = "policy_based_fallback"
        result_state["result"]["message"] = "정책 기반 실행 (Agent 미구현, 규칙 기반으로 폴백하여 계산 완료)"
    
    result_state["step"] = "policy_based"
    
    return result_state


def rule_based_node(state: RE100OrchestratorState, db=None) -> RE100OrchestratorState:
    """
    규칙 기반 실행 노드 (Services 사용)
    
    SurplusService를 호출하여 잉여전력 계산
    - 설비 용량: PowerCapacityRepository에서 자동 조회
    - 전력 수요: KepcoAPIService에서 자동 조회
    - 기상 데이터: WeatherAPIService에서 자동 조회
    """
    logger.info("노드 실행: 규칙 기반 (Services) - RE100")
    
    request_data = state.get("request_data", {})
    context = state.get("context", {})
    
    try:
        import sys
        import os
        from pathlib import Path
        
        # RE100 도메인 경로 확실히 설정
        # workflow_nodes.py 위치: app/domain/re100/orchestrator/workflow_nodes.py
        # re100_domain 위치: app/domain/re100
        try:
            current_file = Path(__file__).resolve()
            re100_domain = str(current_file.parent.parent)  # orchestrator의 부모 = re100
        except (NameError, AttributeError):
            # __file__이 없는 경우 (예: 인터랙티브 모드)
            # 프로젝트 루트에서 계산
            project_root = Path.cwd()
            re100_domain = str(project_root / "app" / "domain" / "re100")
        
        logger.info(f"RE100 도메인 경로: {re100_domain}")
        surplus_service_path = Path(re100_domain) / "services" / "surplus_service.py"
        logger.info(f"surplus_service.py 존재 여부: {surplus_service_path.exists()}")
        
        if not surplus_service_path.exists():
            raise FileNotFoundError(f"surplus_service.py를 찾을 수 없습니다: {surplus_service_path}")
        
        # sys.path에 확실히 추가 (중복 제거 후 맨 앞에 추가)
        if re100_domain in sys.path:
            sys.path.remove(re100_domain)
        sys.path.insert(0, re100_domain)
        
        logger.info(f"sys.path[0] 설정 완료: {sys.path[0]}")
        
        # 모듈 캐시에서 제거 (필요시)
        modules_to_remove = [
            name for name in list(sys.modules.keys())
            if name.startswith('services.surplus_') or name.startswith('services.weather_')
        ]
        for module_name in modules_to_remove:
            try:
                del sys.modules[module_name]
            except KeyError:
                pass
        
        # import 시도
        # surplus_service.py는 내부에서 repository, services 등을 import하므로
        # sys.path가 제대로 설정되어 있어야 함
        
        # Python이 패키지를 인식하도록 services와 repository 디렉토리 확인
        services_dir = Path(re100_domain) / "services"
        repository_dir = Path(re100_domain) / "repository"
        
        if not services_dir.exists():
            raise FileNotFoundError(f"services 디렉토리를 찾을 수 없습니다: {services_dir}")
        if not repository_dir.exists():
            raise FileNotFoundError(f"repository 디렉토리를 찾을 수 없습니다: {repository_dir}")
        
        # sys.path에 re100_domain이 맨 앞에 있는지 확인
        if sys.path[0] != re100_domain:
            logger.warning(f"sys.path[0]이 re100_domain과 다릅니다. 재설정합니다.")
            if re100_domain in sys.path:
                sys.path.remove(re100_domain)
            sys.path.insert(0, re100_domain)
        
        # models 디렉토리도 확인
        models_dir = Path(re100_domain) / "models"
        if not models_dir.exists():
            raise FileNotFoundError(f"models 디렉토리를 찾을 수 없습니다: {models_dir}")
        
        # 모듈 캐시에서 관련 모듈 제거 (더 광범위하게)
        # re100 도메인의 모든 모듈 제거
        modules_to_remove = []
        for name in list(sys.modules.keys()):
            # re100 도메인 관련 모듈만 제거
            if (name.startswith('services.') or name.startswith('repository.') or 
                name.startswith('enums.') or name.startswith('models.') or
                name in ['services', 'repository', 'enums', 'models']):
                # 다른 도메인의 모듈은 제외 (예: biochar.seoeunjin.com)
                if 'biochar' not in name and 'greenh2' not in name and 'ai.seoeunjin' not in name:
                    modules_to_remove.append(name)
        
        logger.debug(f"제거할 모듈 수: {len(modules_to_remove)}")
        for module_name in modules_to_remove:
            try:
                del sys.modules[module_name]
            except KeyError:
                pass
        
        # 일반 import 시도 (sys.path가 제대로 설정되어 있으면 작동해야 함)
        try:
            # surplus_service.py가 내부에서 사용하는 모듈들을 먼저 import
            # 이렇게 하면 패키지 구조가 제대로 인식됨
            # 순서가 중요: models -> repository -> services
            try:
                import models  # models 패키지를 먼저 import (repository가 필요함)
                logger.debug("models 패키지 import 성공")
            except ImportError as models_err:
                logger.warning(f"models 패키지 import 실패: {models_err}, 계속 시도")
            
            try:
                import repository  # repository가 models를 사용함
                logger.debug("repository 패키지 import 성공")
            except ImportError as repo_err:
                logger.warning(f"repository 패키지 import 실패: {repo_err}, 계속 시도")
            
            try:
                import services
                import enums
                logger.debug("services, enums 패키지 import 성공")
            except ImportError as pkg_err:
                logger.debug(f"패키지 import 경고 (무시 가능): {pkg_err}")
            
            from services.surplus_service import SurplusService
            from services.weather_api_service import WeatherAPIService
            logger.info("✅ SurplusService 및 WeatherAPIService import 성공")
        except ImportError as import_err:
            logger.error(f"❌ Import 실패: {import_err}")
            logger.error(f"sys.path[0]: {sys.path[0]}")
            logger.error(f"re100_domain: {re100_domain}")
            logger.error(f"services 디렉토리 존재: {services_dir.exists()}")
            logger.error(f"repository 디렉토리 존재: {repository_dir.exists()}")
            import traceback
            logger.error(traceback.format_exc())
            raise
        
        service = SurplusService(db)
        weather_api = WeatherAPIService()
        
        # region_code 추출 (RE100 호환성: region_name도 지원)
        region_code = request_data.get("region_code")
        
        # region_code가 없으면 region_name에서 변환 시도
        if not region_code:
            region_name = request_data.get("region_name")
            if region_name and RegionCode:
                try:
                    region_code = RegionCode.from_region_name(region_name)
                    logger.info(f"region_name '{region_name}'을 region_code '{region_code}'로 변환했습니다.")
                except (AttributeError, ValueError) as e:
                    logger.warning(f"region_name '{region_name}'을 region_code로 변환 실패: {e}")
                    region_code = None
        
        if not region_code:
            logger.error("region_code 또는 region_name이 필요합니다")
            return {
                **state,
                "result": {
                    "mode": "rule_based",
                    "message": "region_code 또는 region_name이 필요합니다",
                    "error": "region_code or region_name required"
                },
                "step": "rule_based"
            }
        
        energy_type = request_data.get("energy_type", "mixed")
        
        # 기상 데이터 자동 조회 (WeatherAPIService는 지역명 필요)
        # region_code를 대표 지역명으로 변환
        region_code_to_name = {
            "KR-SU": "서울",  # 수도권 → 서울
            "KR-GW": "강원",  # 강원
            "KR-CC": "대전",  # 충청 → 대전
            "KR-HN": "전주",  # 호남 → 전주
            "KR-GN": "부산",  # 경남 → 부산
            "KR-JJ": "제주"   # 제주
        }
        weather_region = region_code_to_name.get(region_code, "서울")  # 기본값: 서울
        weather_data = weather_api.get_weather_forecast(weather_region, forecast_hours=1)
        
        wind_speed = None
        irradiance = None
        cloud_cover = 0.0
        
        if weather_data:
            wind_speed = weather_data.get("wind_speed")
            # 일사량은 하늘상태(sky)와 시간으로 추정 (WeatherAPIService에 일사량 계산 로직이 있으면 사용)
            # 임시로 기본값 사용 (실제로는 SolarCalculator가 내부에서 계산)
            irradiance = weather_data.get("irradiance", 500.0)  # 기본값 500 W/m²
            sky_code = weather_data.get("sky")
            if sky_code:
                # 하늘상태를 구름량으로 변환 (1=맑음, 3=구름많음, 4=흐림)
                cloud_cover = {1: 0.0, 3: 0.5, 4: 0.8}.get(sky_code, 0.0)
        
        # 기상 데이터가 없으면 기본값 사용
        if wind_speed is None:
            wind_speed = 5.0  # 기본 풍속 (m/s)
            logger.warning(f"기상 데이터 조회 실패, 기본값 사용: wind_speed={wind_speed}m/s")
        
        if irradiance is None:
            irradiance = 500.0  # 기본 일사량 (W/m²)
            logger.warning(f"일사량 데이터 없음, 기본값 사용: irradiance={irradiance}W/m²")
        
        # SurplusService 호출 (백엔드에서 자동 조회)
        # 설비 용량: 최신 리포트(region_code로 조회) > wind_power/solar_power 테이블 순으로 자동 조회
        # 전력 수요: KepcoAPIService에서 자동 조회
        # region_code만 사용 (GreenH2 방식)
        if energy_type == "wind":
            calc_result = service.calculate_wind_surplus(
                region=region_code,  # region_code만 사용
                wind_speed=wind_speed,
                current_demand=None,  # None이면 KepcoAPIService에서 자동 조회
                installed_capacity=None,  # None이면 최신 리포트(region_code로 조회) 또는 DB에서 자동 조회
                save_to_db=False,  # Router에서 저장
                use_realtime_demand=True  # 실시간 수요 사용
            )
        elif energy_type == "solar":
            calc_result = service.calculate_solar_surplus(
                region=region_code,  # region_code만 사용
                irradiance=irradiance,
                current_demand=None,  # None이면 KepcoAPIService에서 자동 조회
                installed_capacity=None,  # None이면 최신 리포트(region_code로 조회) 또는 DB에서 자동 조회
                cloud_cover=cloud_cover,
                save_to_db=False,
                use_realtime_demand=True
            )
        else:  # mixed
            calc_result = service.calculate_combined_surplus(
                region=region_code,  # region_code만 사용
                wind_speed=wind_speed,
                irradiance=irradiance,
                current_demand=None,  # None이면 KepcoAPIService에서 자동 조회
                total_capacity=None,  # None이면 최신 리포트(region_code로 조회) 또는 DB에서 자동 조회
                cloud_cover=cloud_cover,
                save_to_db=False,
                use_realtime_demand=True
            )
        
        if "error" in calc_result:
            logger.error(f"잉여전력 계산 실패: {calc_result['error']}")
            return {
                **state,
                "result": {
                    "mode": "rule_based",
                    "message": f"잉여전력 계산 실패: {calc_result['error']}",
                    "error": calc_result['error']
                },
                "step": "rule_based"
            }
        
        logger.info(f"✅ 규칙 기반 잉여전력 계산 완료: {calc_result.get('surplus_mw', 0)}MW")
        
        return {
            **state,
            "result": {
                "mode": "rule_based",
                "message": "규칙 기반 처리 완료 (SurplusService 계산)",
                "context": context,
                "calculated_data": calc_result
            },
            "step": "rule_based"
        }
        
    except Exception as e:
        logger.error(f"규칙 기반 계산 실패: {e}")
        import traceback
        logger.debug(traceback.format_exc())
        
        return {
            **state,
            "result": {
                "mode": "rule_based",
                "message": f"규칙 기반 처리 실패: {str(e)}",
                "context": context,
                "error": str(e)
            },
            "step": "rule_based"
        }


def surplus_calculation_node(state: RE100OrchestratorState, db=None) -> RE100OrchestratorState:
    """
    잉여 전력 계산 노드 (규칙 기반)
    
    SurplusService를 호출하여 잉여 전력 계산
    """
    logger.info("노드 실행: 잉여 전력 계산 (RE100)")
    
    request_data = state.get("request_data", {})
    calculation_type = state.get("calculation_type", "combined")
    
    try:
        import sys
        from pathlib import Path
        
        # RE100 도메인 경로 확실히 설정
        project_root = Path(__file__).parent.parent.parent.parent.parent
        re100_domain = str(project_root / "app" / "domain" / "re100")
        
        # sys.path에 확실히 추가 (중복 제거 후 맨 앞에 추가)
        if re100_domain in sys.path:
            sys.path.remove(re100_domain)
        sys.path.insert(0, re100_domain)
        
        # 모듈 캐시에서 제거 (필요시)
        modules_to_remove = [
            name for name in sys.modules.keys()
            if name.startswith('services.surplus_')
        ]
        for module_name in modules_to_remove:
            try:
                del sys.modules[module_name]
            except KeyError:
                pass
        
        # import 시도
        from services.surplus_service import SurplusService
        
        service = SurplusService(db)
        
        # 계산 타입에 따라 적절한 메서드 호출
        if calculation_type == "wind":
            result = service.calculate_wind_surplus(
                request_data.get("region_name", ""),
                request_data.get("wind_speed", 0.0),
                current_demand=request_data.get("current_demand"),
                save_to_db=request_data.get("save_to_db", True),
                use_realtime_demand=request_data.get("use_realtime_demand", True)
            )
        elif calculation_type == "solar":
            result = service.calculate_solar_surplus(
                request_data.get("region_name", ""),
                request_data.get("irradiance", 0.0),
                current_demand=request_data.get("current_demand"),
                cloud_cover=request_data.get("cloud_cover", 0.0),
                save_to_db=request_data.get("save_to_db", True),
                use_realtime_demand=request_data.get("use_realtime_demand", True)
            )
        elif calculation_type == "combined":
            result = service.calculate_combined_surplus(
                request_data.get("region_name", ""),
                request_data.get("wind_speed", 0.0),
                request_data.get("irradiance", 0.0),
                current_demand=request_data.get("current_demand"),
                cloud_cover=request_data.get("cloud_cover", 0.0),
                save_to_db=request_data.get("save_to_db", True),
                use_realtime_demand=request_data.get("use_realtime_demand", True)
            )
        else:
            raise ValueError(f"알 수 없는 계산 타입: {calculation_type}")
        
        return {
            **state,
            "result": result,
            "step": "surplus_calculation"
        }
        
    except Exception as e:
        logger.error(f"잉여 전력 계산 실패: {e}")
        return {
            **state,
            "error": str(e),
            "result": {"error": f"잉여 전력 계산 실패: {str(e)}"},
            "step": "surplus_calculation"
        }


def route_by_mode(state: RE100OrchestratorState) -> str:
    """
    실행 모드에 따른 라우팅 함수
    
    conditional_edge에서 사용됩니다.
    """
    execution_mode = state.get("execution_mode")
    
    if execution_mode == "policy_based":
        return "policy_based"
    elif execution_mode == "rule_based":
        return "rule_based"
    else:
        # 기본값: 규칙 기반
        logger.warning(f"알 수 없는 실행 모드: {execution_mode}, 규칙 기반으로 폴백")
        return "rule_based"

