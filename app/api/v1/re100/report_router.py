from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
import traceback
import logging
import sys
from pathlib import Path

# RE100 도메인 경로 추가
# app/api/v1/re100/report_router.py에서 프로젝트 루트까지 5단계 올라가야 함
project_root = Path(__file__).parent.parent.parent.parent.parent
re100_domain = str(project_root / "app" / "domain" / "re100")
sys.path.insert(0, re100_domain)

from repository.re100_repository import RE100Repository
from bases.re100_bases import get_db
from enums.region_code import RegionCode
# RE100Orchestrator는 동적 import로 처리 (함수 내부에서)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/reports", tags=["renewable-energy"])

# 요청 스키마
class EnergyReportRequest(BaseModel):
    region_code: Optional[str] = None
    region_name: Optional[str] = None
    
    # 백엔드 계산용 입력 필드
    installed_capacity_mw: Optional[float] = None  # 설비 용량 (MW)
    current_demand_mw: Optional[float] = None  # 현재 전력 수요 (MW)
    energy_type: Optional[str] = "mixed"  # "solar", "wind", "mixed"
    
    # 프론트엔드 전달 필드 (하위 호환, 백엔드에서 재계산)
    surplus_power_mw: Optional[float] = None  # 백엔드 재계산
    predicted_duration_hours: Optional[float] = None  # 백엔드 재계산
    
    # 추가 필드들
    region: Optional[str] = None  # 지역명 (예: '경기도 안산시')
    expected_generation_mw: Optional[float] = None  # 예상 발전량 (백엔드 재계산)
    demand_source: Optional[str] = None  # 수요 데이터 출처
    surplus_mw: Optional[float] = None  # 잉여 전력량 (백엔드 재계산)
    is_curtailment_risk: Optional[bool] = None  # 잉여 전력 존재 여부 (백엔드 재계산)
    efficiency: Optional[float] = None  # 효율 (백엔드 재계산)

# 응답 스키마
class EnergyReportResponse(BaseModel):
    success: bool
    report_id: int
    message: str

def get_repository(db: Session = Depends(get_db)):
    return RE100Repository(db)

@router.post("/energy", response_model=EnergyReportResponse)
async def save_energy_report(
    request: EnergyReportRequest,
    repository: RE100Repository = Depends(get_repository),
    db: Session = Depends(get_db)
):
    """
    재생에너지 리포트 저장 및 시스템 설정 자동 저장
    
    오케스트레이터를 통해 처리:
    1. 오케스트레이터가 정책/규칙 기반 판단
    2. 적절한 실행 경로로 라우팅 (Agent 또는 Services)
    3. 결과 반환
    """
    try:
        logger.info(f"리포트 저장 요청 받음: {request.dict()}")
        # 오케스트레이터를 통한 처리 (의사결정 및 라우팅)
        # 오케스트레이터가 SurplusService 호출 및 잉여전력 계산을 담당
        region_code = None
        region_name = None
        
        try:
            # RE100 도메인 경로를 sys.path 맨 앞에 확실히 배치
            # 파일 상단의 re100_domain 변수 사용
            re100_domain_str = str(project_root / "app" / "domain" / "re100")
            if re100_domain_str in sys.path:
                sys.path.remove(re100_domain_str)
            sys.path.insert(0, re100_domain_str)
            
            # orchestrator 패키지 및 모든 하위 모듈 캐시 제거
            modules_to_remove = []
            for module_name in list(sys.modules.keys()):
                if module_name == 'orchestrator' or module_name.startswith('orchestrator.'):
                    modules_to_remove.append(module_name)
            for module_name in modules_to_remove:
                try:
                    del sys.modules[module_name]
                except KeyError:
                    pass
            
            from orchestrator import RE100Orchestrator
            orchestrator = RE100Orchestrator(db)
            orchestrator_result = await orchestrator.process_energy_report(request.dict())
            logger.info(f"오케스트레이터 처리 완료: {orchestrator_result.get('mode', 'unknown')}")
            
            # 오케스트레이터 결과에서 계산된 값 추출
            if orchestrator_result and 'calculated_data' in orchestrator_result:
                calc_data = orchestrator_result['calculated_data']
                request.expected_generation_mw = calc_data.get('expected_generation_mw', request.expected_generation_mw)
                request.surplus_mw = calc_data.get('surplus_mw', request.surplus_mw)
                request.surplus_power_mw = calc_data.get('surplus_mw', request.surplus_power_mw)
                request.predicted_duration_hours = calc_data.get('predicted_duration_hours', request.predicted_duration_hours)
                request.is_curtailment_risk = calc_data.get('is_curtailment_risk', request.is_curtailment_risk)
                request.efficiency = calc_data.get('efficiency', request.efficiency)
                request.demand_source = calc_data.get('demand_source', request.demand_source)
                logger.info(f"✅ 오케스트레이터 계산 결과 반영: 잉여전력={request.surplus_mw}MW")
        except (ImportError, AttributeError) as e:
            logger.warning(f"오케스트레이터 import 실패, 기존 로직으로 진행: {e}")
            logger.debug(traceback.format_exc())
        
        # 권역코드 결정 (region_name이 있으면 변환, 없으면 region_code 사용)
        if request.region_name:
            # 프론트엔드 지역명 매핑
            region_mapping = {
                "수도권": RegionCode.SEOUL.value,
                "강원": RegionCode.GANGWON.value,
                "충청": RegionCode.CHUNGCHEONG.value,
                "호남": RegionCode.HONAM.value,
                "경남": RegionCode.GYEONGNAM.value,
                "제주": RegionCode.JEJU.value,
            }
            if request.region_name in region_mapping:
                region_code = region_mapping[request.region_name]
            else:
                region_code = RegionCode.from_region_name(request.region_name)
        elif request.region_code:
            region_code = request.region_code
        else:
            region_code = RegionCode.SEOUL.value  # 기본값
        
        region_name = request.region or request.region_name or "수도권"
        
        logger.info(f"저장할 데이터: region_code={region_code}, region={region_name}, surplus_power_mw={request.surplus_power_mw}MW, surplus_duration_hours={request.predicted_duration_hours}h")
        
        # repository.create_report 호출 시 오케스트레이터 계산 결과 전달
        report = repository.create_report(
            region_code=region_code,
            region=region_name,
            energy_type=request.energy_type,
            installed_capacity_mw=request.installed_capacity_mw,
            expected_generation_mw=request.expected_generation_mw,
            current_demand_mw=request.current_demand_mw,
            demand_source=request.demand_source,
            surplus_power_mw=request.surplus_power_mw,
            surplus_mw=request.surplus_mw or request.surplus_power_mw,
            surplus_duration_hours=request.predicted_duration_hours,
            is_curtailment_risk=request.is_curtailment_risk,
            efficiency=request.efficiency,
        )
        
        logger.info(f"리포트 저장 성공: ID={report.id}")
        
        # 세 테이블에도 데이터 저장 (항상 새로 생성)
        try:
            # RE100 도메인 경로 확인 및 추가
            re100_domain = project_root / "app" / "domain" / "re100"
            re100_domain_str = str(re100_domain)
            if re100_domain_str not in sys.path:
                sys.path.insert(0, re100_domain_str)
            elif sys.path[0] != re100_domain_str:
                # 이미 있지만 맨 앞이 아니면 맨 앞으로 이동
                sys.path.remove(re100_domain_str)
                sys.path.insert(0, re100_domain_str)
            
            # importlib을 사용하여 직접 로드
            import importlib.util
            import types
            
            # models 패키지를 먼저 설정 (이미 있으면 재사용)
            models_path = re100_domain / "models"
            if models_path.exists():
                if "models" not in sys.modules:
                    models_package = types.ModuleType("models")
                    models_package.__path__ = [str(models_path)]
                    sys.modules["models"] = models_package
                
                # 배터리 모델들 로드 (이미 로드되어 있으면 건너뛰기)
                battery_models = ["battery_status", "battery_system_config"]
                for model_name in battery_models:
                    model_module_name = f"models.{model_name}"
                    if model_module_name not in sys.modules:
                        model_path = models_path / f"{model_name}.py"
                        if model_path.exists():
                            model_spec = importlib.util.spec_from_file_location(model_module_name, model_path)
                            model_module = importlib.util.module_from_spec(model_spec)
                            model_module.__file__ = str(model_path)
                            model_spec.loader.exec_module(model_module)
                            sys.modules[model_module_name] = model_module
            
            # repository 패키지 등록
            repo_path = re100_domain / "repository"
            if "repository" not in sys.modules:
                import types
                repo_package = types.ModuleType("repository")
                repo_package.__path__ = [str(repo_path)]
                sys.modules["repository"] = repo_package
            
            # 배터리 repository 로드
            battery_repo_path = repo_path / "battery_repository.py"
            if battery_repo_path.exists():
                spec = importlib.util.spec_from_file_location("repository.battery_repository", battery_repo_path)
                battery_repo_module = importlib.util.module_from_spec(spec)
                battery_repo_module.__file__ = str(battery_repo_path)
                spec.loader.exec_module(battery_repo_module)
                sys.modules["repository.battery_repository"] = battery_repo_module
                BatteryRepository = battery_repo_module.BatteryRepository
            else:
                # 일반 import 시도
                from repository.battery_repository import BatteryRepository
                battery_repo_module = sys.modules.get("repository.battery_repository")
            
            battery_repo = BatteryRepository(db)
            
            # 배터리 시스템 설정 저장 (항상 새로 생성)
            # RE100 docs 참고: 중규모 리튬이온 배터리 기본값 사용
            battery_config = battery_repo.create_config(
                config_name=f"{request.region_name or request.region or 'default'}_battery_config_{report.id}",
                region_code=region_code,
                capacity_kwh=500.0,  # 중규모 기본값 (RE100 docs)
                round_trip_efficiency_pct=90.0,  # 리튬이온, 중규모 (RE100 docs)
                max_charge_rate_kw=500.0,  # 1C 기준
                max_discharge_rate_kw=500.0,  # 1C 기준
                battery_type='lithium_ion',  # 리튬이온 배터리
                operating_temperature_c=25.0,  # 최적 온도
                charge_discharge_rate_c=1.0,  # 1C 기준
                scale_category='medium',  # 중규모
                current_soc_pct=60.0,  # 초기 충전 상태
                cycle_degradation_cost=206250.0,  # 중규모 500kWh 기준 (RE100 docs)
                initial_investment_cost=750000000.0,  # 500kWh × 1,500,000원/kWh (RE100 docs)
                total_cycle_life=6000,  # 리튬이온 배터리 (RE100 docs)
                description=f"자동 생성된 배터리 설정 (리포트 ID: {report.id})",
                is_active=True,
            )
            logger.info(f"배터리 시스템 설정 생성: ID={battery_config.id}, region_code={region_code}")
            
            # 배터리 설정 계산값 업데이트 (논문 기반 계산 적용)
            try:
                # RE100 도메인이 sys.path에 있는지 확인
                if re100_domain_str not in sys.path:
                    sys.path.insert(0, re100_domain_str)
                elif sys.path[0] != re100_domain_str:
                    sys.path.remove(re100_domain_str)
                    sys.path.insert(0, re100_domain_str)
                
                # services 패키지 등록
                services_path = re100_domain / "services"
                if "services" not in sys.modules:
                    import types
                    services_package = types.ModuleType("services")
                    services_package.__path__ = [str(services_path)]
                    sys.modules["services"] = services_package
                
                # BatterySystemConfigService 로드
                battery_service_path = services_path / "battery_system_config_service.py"
                if battery_service_path.exists():
                    # 서비스가 사용하는 모듈들이 sys.modules에 있는지 확인
                    # models와 repository는 이미 위에서 로드했으므로 재사용 가능
                    
                    spec = importlib.util.spec_from_file_location("services.battery_system_config_service", battery_service_path)
                    battery_service_module = importlib.util.module_from_spec(spec)
                    battery_service_module.__file__ = str(battery_service_path)
                    spec.loader.exec_module(battery_service_module)
                    sys.modules["services.battery_system_config_service"] = battery_service_module
                    BatterySystemConfigService = battery_service_module.BatterySystemConfigService
                    
                    battery_service = BatterySystemConfigService(db)
                    updated_battery_config = battery_service.update_calculated_values(config_id=battery_config.id)
                    if updated_battery_config:
                        logger.info(f"배터리 설정 계산값 업데이트 완료: ID={battery_config.id}")
                        battery_config = updated_battery_config  # 업데이트된 설정 사용
                    else:
                        logger.warning(f"배터리 설정 계산값 업데이트 실패: ID={battery_config.id}")
                else:
                    logger.warning("배터리 시스템 설정 서비스를 찾을 수 없습니다")
            except Exception as e:
                logger.warning(f"배터리 설정 계산값 업데이트 중 오류 발생 (설정은 생성됨): {str(e)}")
                import traceback
                logger.debug(traceback.format_exc())
            
            # 배터리 상태 저장 (시간별 상태)
            battery_status = battery_repo.create_status(
                region_code=region_code,
                soc_pct=battery_config.current_soc_pct,
                available_capacity_kwh=battery_config.capacity_kwh * (battery_config.current_soc_pct / 100),
                expected_future_smp=None,  # 필요시 계산하여 추가
                forecast_hours=6,
            )
            logger.info(f"배터리 상태 저장: ID={battery_status.id}, region_code={region_code}")
            
        except Exception as e:
            logger.warning(f"배터리 데이터 저장 실패 (리포트는 저장됨): {str(e)}")
            import traceback
            logger.warning(traceback.format_exc())
        
        # 바이오차 시스템 설정 저장
        try:
            # Biochar 도메인 경로 추가
            biochar_domain = project_root / "app" / "domain" / "biochar.seoeunjin.com"
            biochar_domain_str = str(biochar_domain)
            if biochar_domain_str in sys.path:
                sys.path.remove(biochar_domain_str)
            sys.path.insert(0, biochar_domain_str)
            
            # importlib을 사용하여 직접 로드
            import importlib.util
            import types
            
            # models 패키지를 먼저 설정 (이미 있으면 재사용)
            models_path = biochar_domain / "models"
            if models_path.exists():
                # models 패키지가 없거나 다른 경로면 새로 생성
                if "models" not in sys.modules or not hasattr(sys.modules["models"], "__path__") or str(models_path) not in sys.modules["models"].__path__:
                    models_package = types.ModuleType("models")
                    models_package.__path__ = [str(models_path)]
                    sys.modules["models"] = models_package
                
                # biochar_system_config 모델 로드 (이미 로드되어 있으면 건너뛰기)
                biochar_model_path = models_path / "biochar_system_config.py"
                model_module_name = "models.biochar_system_config"
                if model_module_name not in sys.modules and biochar_model_path.exists():
                    model_spec = importlib.util.spec_from_file_location(model_module_name, biochar_model_path)
                    model_module = importlib.util.module_from_spec(model_spec)
                    model_module.__file__ = str(biochar_model_path)
                    model_spec.loader.exec_module(model_module)
                    sys.modules[model_module_name] = model_module
                elif model_module_name in sys.modules:
                    # 이미 로드되어 있으면 재사용
                    logger.debug(f"바이오차 모델 이미 로드됨: {model_module_name}")
            
            # 바이오차 repository 로드
            biochar_repo_path = biochar_domain / "repository" / "biochar_repository.py"
            if biochar_repo_path.exists():
                spec = importlib.util.spec_from_file_location("repository.biochar_repository", biochar_repo_path)
                biochar_repo_module = importlib.util.module_from_spec(spec)
                biochar_repo_module.__file__ = str(biochar_repo_path)
                spec.loader.exec_module(biochar_repo_module)
                BiocharRepository = biochar_repo_module.BiocharRepository
            else:
                # 일반 import 시도
                from repository.biochar_repository import BiocharRepository
            
            biochar_repo = BiocharRepository(db)
            
            # 바이오차 시스템 설정 저장 (항상 새로 생성)
            # Biochar docs 참고: 농업 부산물, 중규모, 500°C, 수분 15% 기준값 사용
            biochar_config = biochar_repo.create_config(
                config_name=f"{request.region_name or request.region or 'default'}_biochar_config_{report.id}",
                region_code=region_code,
                conversion_rate_pct=32.0,  # 농업 부산물 기본 수율 (Biochar docs)
                carbon_removal_factor=1.55,  # 농업 부산물, 재생에너지 50% (Biochar docs)
                power_assist_kwh_per_ton=60.0,  # 농업 부산물, 500°C, 수분 15% (Biochar docs)
                operating_cost_per_ton=200000.0,  # 중규모, 500°C, 수분 15% (Biochar docs)
                biomass_capacity_ton_per_day=3.6,  # 중규모, 20h 가동, 90% 효율 (Biochar docs)
                biomass_type='agricultural',  # 농업 부산물
                pyrolysis_temperature=500.0,  # 최적 온도
                residence_time_min=30.0,  # 표준 체류 시간
                heating_rate=10.0,  # 최적 가열 속도
                moisture_content_pct=15.0,  # 표준 수분 함량
                renewable_energy_ratio=0.5,  # 재생에너지 50%
                scale_category='medium',  # 중규모
                hourly_capacity_kg=200.0,  # 중규모 기본값 (Biochar docs)
                operating_hours_per_day=20.0,  # 일일 가동 시간
                equipment_efficiency=0.90,  # 설비 효율
                description=f"자동 생성된 바이오차 설정 (리포트 ID: {report.id})",
                is_active=True,
            )
            logger.info(f"바이오차 시스템 설정 생성: ID={biochar_config.id}, region_code={region_code}")
            
            # 바이오차 설정 계산값 업데이트 (논문 기반 계산 적용)
            try:
                # BiocharSystemConfigService 로드
                biochar_service_path = biochar_domain / "services" / "biochar_system_config_service.py"
                if biochar_service_path.exists():
                    spec = importlib.util.spec_from_file_location("services.biochar_system_config_service", biochar_service_path)
                    biochar_service_module = importlib.util.module_from_spec(spec)
                    biochar_service_module.__file__ = str(biochar_service_path)
                    spec.loader.exec_module(biochar_service_module)
                    BiocharSystemConfigService = biochar_service_module.BiocharSystemConfigService
                    
                    biochar_service = BiocharSystemConfigService(db)
                    updated_biochar_config = biochar_service.update_calculated_values(config_id=biochar_config.id)
                    if updated_biochar_config:
                        logger.info(f"바이오차 설정 계산값 업데이트 완료: ID={biochar_config.id}")
                        biochar_config = updated_biochar_config  # 업데이트된 설정 사용
                    else:
                        logger.warning(f"바이오차 설정 계산값 업데이트 실패: ID={biochar_config.id}")
                else:
                    logger.warning("바이오차 시스템 설정 서비스를 찾을 수 없습니다")
            except Exception as e:
                logger.warning(f"바이오차 설정 계산값 업데이트 중 오류 발생 (설정은 생성됨): {str(e)}")
                import traceback
                logger.debug(traceback.format_exc())
                
        except Exception as e:
            logger.warning(f"바이오차 데이터 저장 실패 (리포트는 저장됨): {str(e)}")
            import traceback
            logger.warning(traceback.format_exc())
        
        # H2 시스템 설정 저장
        try:
            # GreenH2 도메인 경로 추가
            greenh2_domain = project_root / "app" / "domain" / "greenh2.seoeunjin.com"
            greenh2_domain_str = str(greenh2_domain)
            if greenh2_domain_str in sys.path:
                sys.path.remove(greenh2_domain_str)
            sys.path.insert(0, greenh2_domain_str)
            
            # importlib을 사용하여 직접 로드
            import importlib.util
            import types
            
            # models 패키지를 먼저 설정 (이미 있으면 재사용)
            models_path = greenh2_domain / "models"
            if models_path.exists():
                if "models" not in sys.modules or not hasattr(sys.modules["models"], "__path__") or str(models_path) not in sys.modules["models"].__path__:
                    models_package = types.ModuleType("models")
                    models_package.__path__ = [str(models_path)]
                    sys.modules["models"] = models_package
                
                # h2_system_config 모델 로드 (이미 로드되어 있으면 건너뛰기)
                h2_model_path = models_path / "h2_system_config.py"
                model_module_name = "models.h2_system_config"
                if model_module_name not in sys.modules and h2_model_path.exists():
                    model_spec = importlib.util.spec_from_file_location(model_module_name, h2_model_path)
                    model_module = importlib.util.module_from_spec(model_spec)
                    model_module.__file__ = str(h2_model_path)
                    model_spec.loader.exec_module(model_module)
                    sys.modules[model_module_name] = model_module
                elif model_module_name in sys.modules:
                    logger.debug(f"H2 모델 이미 로드됨: {model_module_name}")
            
            # H2 repository 로드
            h2_repo_path = greenh2_domain / "repository" / "h2_repository.py"
            if h2_repo_path.exists():
                spec = importlib.util.spec_from_file_location("repository.h2_repository", h2_repo_path)
                h2_repo_module = importlib.util.module_from_spec(spec)
                h2_repo_module.__file__ = str(h2_repo_path)
                spec.loader.exec_module(h2_repo_module)
                H2Repository = h2_repo_module.H2Repository
            else:
                # 일반 import 시도
                from repository.h2_repository import H2Repository
            
            h2_repo = H2Repository(db)
            
            # H2 시스템 설정 저장 (항상 새로 생성)
            # GreenH2 docs 참고: 제주 실증 플랜트 기준값 사용
            h2_config = h2_repo.create_system_config(
                config_name=f"{request.region_name or request.region or 'default'}_h2_config_{report.id}",
                region_code=region_code,
                system_limit_mw=3.3,  # 제주 실증 플랜트 기준 (GreenH2 docs)
                kg_per_mwh=18.5,  # 제주 실증 플랜트 기준 (GreenH2 docs)
                efficiency_pct=95.0,  # 제주 실증 플랜트 기준 (GreenH2 docs)
                water_cost_per_kg=100.0,  # 제주 실증 플랜트 기준 (GreenH2 docs)
                maintenance_cost_per_hour=0.0,
                startup_cost=50000.0,
                storage_limit_kg=10000.0,
                description=f"자동 생성된 H2 설정 (리포트 ID: {report.id})",
            )
            logger.info(f"H2 시스템 설정 생성: ID={h2_config.id}, region_code={region_code}")
                
        except Exception as e:
            logger.warning(f"H2 데이터 저장 실패 (리포트는 저장됨): {str(e)}")
            import traceback
            logger.warning(traceback.format_exc())
        
        return EnergyReportResponse(
            success=True,
            report_id=report.id,
            message="재생에너지 리포트가 성공적으로 저장되었습니다."
        )
    except Exception as e:
        error_trace = traceback.format_exc()
        logger.error(f"리포트 저장 실패: {str(e)}\n{error_trace}")
        raise HTTPException(status_code=500, detail=f"저장 실패: {str(e)}")

@router.get("/energy")
async def get_energy_reports(
    limit: int = 100,
    skip: int = 0,
    region_code: Optional[str] = None,
    repository: RE100Repository = Depends(get_repository)
):
    """재생에너지 리포트 조회"""
    reports = repository.get_reports(limit=limit, skip=skip, region_code=region_code)
    return {"reports": reports, "count": len(reports)}
