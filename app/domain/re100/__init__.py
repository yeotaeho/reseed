"""
RE100 도메인 패키지
재생에너지 리포트 관련 기능 제공
"""
import logging
import sys
from pathlib import Path
import importlib.util

logger = logging.getLogger(__name__)

def init_database():
    """
    RE100 도메인 데이터베이스 초기화
    테이블 자동 생성 및 초기 설정 데이터 생성
    """
    SessionLocal = None
    current_dir = Path(__file__).parent
    
    # 1단계: 테이블 생성 및 SessionLocal 가져오기
    tables_created = False
    try:
        # 상대 import 시도
        from .bases.re100_bases import create_tables, SessionLocal as ImportedSessionLocal
        tables_created = create_tables()
        SessionLocal = ImportedSessionLocal
        if tables_created:
            logger.info("✅ RE100 테이블 생성 완료 (상대 import)")
        else:
            logger.info("ℹ️ RE100 테이블이 이미 존재합니다 (상대 import)")
    except ImportError:
        # 절대 import 시도 (sys.path에 경로가 추가된 경우)
        try:
            from bases.re100_bases import create_tables, SessionLocal as ImportedSessionLocal
            tables_created = create_tables()
            SessionLocal = ImportedSessionLocal
            if tables_created:
                logger.info("✅ RE100 테이블 생성 완료 (절대 import)")
            else:
                logger.info("ℹ️ RE100 테이블이 이미 존재합니다 (절대 import)")
        except ImportError as e:
            # 직접 경로로 import
            bases_path = current_dir / "bases" / "re100_bases.py"
            
            if bases_path.exists():
                spec = importlib.util.spec_from_file_location("re100_bases", bases_path)
                re100_bases = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(re100_bases)
                tables_created = re100_bases.create_tables()
                SessionLocal = re100_bases.SessionLocal
                if tables_created:
                    logger.info("✅ RE100 테이블 생성 완료 (직접 경로)")
                else:
                    logger.info("ℹ️ RE100 테이블이 이미 존재합니다 (직접 경로)")
            else:
                logger.error(f"❌ re100_bases.py를 찾을 수 없습니다: {bases_path}")
                raise ImportError(f"re100_bases.py를 찾을 수 없습니다: {bases_path}") from e
    
    # 테이블 생성 실패 시에도 초기 데이터 생성을 시도 (테이블이 이미 존재할 수 있음)
    # if not tables_created:
    #     logger.warning("⚠️ 테이블 생성에 실패했거나 테이블이 이미 존재합니다. 초기 데이터 생성을 건너뜁니다.")
    #     return False
    
    # 2단계: 초기 데이터 생성 (없으면 생성)
    if SessionLocal is None:
        logger.error("❌ SessionLocal을 가져올 수 없어 초기 데이터 생성을 건너뜁니다.")
        return False
    
    try:
        # BatteryRepository import 시도
        BatteryRepository = None
        try:
            from .repository.battery_repository import BatteryRepository
            logger.info("✅ BatteryRepository import 성공 (상대 import)")
        except ImportError as e1:
            logger.debug(f"상대 import 실패: {str(e1)}")
            try:
                from repository.battery_repository import BatteryRepository
                logger.info("✅ BatteryRepository import 성공 (절대 import)")
            except ImportError as e2:
                logger.debug(f"절대 import 실패: {str(e2)}")
                # 직접 경로로 import
                repo_path = current_dir / "repository" / "battery_repository.py"
                
                if repo_path.exists():
                    logger.info(f"직접 경로로 import 시도: {repo_path}")
                    
                    # models 패키지 등록
                    import types
                    models_path = current_dir / "models"
                    if "models" not in sys.modules:
                        models_package = types.ModuleType("models")
                        models_package.__path__ = [str(models_path)]
                        sys.modules["models"] = models_package
                        logger.info("✅ models 패키지 등록 완료")
                    
                    # battery_system_config, battery_status 모델을 먼저 로드
                    model_mapping = {
                        "battery_system_config": "BatterySystemConfig",
                        "battery_status": "BatteryStatus"
                    }
                    for model_file, class_name in model_mapping.items():
                        model_module_name = f"models.{model_file}"
                        if model_module_name not in sys.modules:
                            model_path = models_path / f"{model_file}.py"
                            if model_path.exists():
                                try:
                                    model_spec = importlib.util.spec_from_file_location(model_module_name, model_path)
                                    model_module = importlib.util.module_from_spec(model_spec)
                                    model_module.__file__ = str(model_path)
                                    model_spec.loader.exec_module(model_module)
                                    sys.modules[model_module_name] = model_module
                                    logger.info(f"✅ {model_module_name} 모델 로드 완료")
                                except Exception as model_load_error:
                                    logger.warning(f"⚠️ {model_module_name} 모델 로드 실패: {str(model_load_error)}")
                                    # Base.registry에서 모델 클래스를 찾아서 등록 시도
                                    try:
                                        from bases.re100_bases import Base
                                        for mapper in Base.registry.mappers:
                                            if mapper.class_.__name__ == class_name:
                                                model_module = types.ModuleType(model_module_name)
                                                setattr(model_module, class_name, mapper.class_)
                                                sys.modules[model_module_name] = model_module
                                                logger.info(f"✅ {model_module_name} 모듈 등록 완료 (Base.registry에서 재사용)")
                                                break
                                    except Exception as registry_error:
                                        logger.debug(f"Base.registry에서 모델 찾기 실패: {str(registry_error)}")
                            else:
                                logger.warning(f"⚠️ 모델 파일을 찾을 수 없습니다: {model_path}")
                    
                    # 이제 battery_repository를 로드
                    spec = importlib.util.spec_from_file_location("repository.battery_repository", repo_path)
                    battery_repo_module = importlib.util.module_from_spec(spec)
                    battery_repo_module.__file__ = str(repo_path)
                    
                    spec.loader.exec_module(battery_repo_module)
                    BatteryRepository = battery_repo_module.BatteryRepository
                    logger.info("✅ BatteryRepository import 성공 (직접 경로)")
                else:
                    logger.error(f"❌ battery_repository.py를 찾을 수 없습니다: {repo_path}")
        
        if BatteryRepository is None:
            logger.error("❌ BatteryRepository를 가져올 수 없어 배터리 초기 데이터 생성을 건너뜁니다.")
            return True  # 테이블 생성은 성공했으므로 True 반환
        
        logger.info("🔄 배터리 초기 데이터 생성 시작...")
        
        db = SessionLocal()
        try:
            battery_repo = BatteryRepository(db)
            
            # 기본 배터리 시스템 설정 생성
            default_battery_config = battery_repo.get_config_by_name("default_battery")
            
            if not default_battery_config:
                logger.info("기본 배터리 설정이 없습니다. 생성합니다...")
                battery_config = battery_repo.create_config(
                    config_name="default_battery",
                    region_code=None,  # 전역 설정
                    capacity_kwh=1000.0,
                    round_trip_efficiency_pct=85.0,
                    max_charge_rate_kw=500.0,
                    max_discharge_rate_kw=500.0,
                    battery_type='lithium_ion',
                    operating_temperature_c=25.0,
                    charge_discharge_rate_c=1.0,
                    cycle_count=0,
                    scale_category='medium',
                    use_calculated_efficiency=True,
                    use_calculated_capacity=False,
                    target_power_mw=None,
                    current_soc_pct=60.0,
                    cycle_degradation_cost=100.0,
                    use_calculated_cycle_cost=False,
                    initial_investment_cost=None,
                    replacement_cost=0.0,
                    total_cycle_life=None,
                    description="기본 배터리 저장 시스템 설정 (논문 기반 효율 계산 활성화)",
                    is_active=True,
                )
                logger.info(f"✅ 기본 배터리 시스템 설정 생성 완료: default_battery (ID: {battery_config.id})")
            else:
                logger.info(f"기본 배터리 설정 이미 존재: default_battery (ID: {default_battery_config.id})")
            
            # 활성 설정 확인 (없으면 기본 설정 활성화)
            active_battery_config = battery_repo.get_active_config()
            if not active_battery_config:
                default_battery_config = battery_repo.get_config_by_name("default_battery")
                if default_battery_config:
                    default_battery_config.is_active = True
                    db.commit()
                    logger.info("✅ default_battery 설정 활성화 완료")
            
            # 초기 배터리 상태 생성 (선택적)
            try:
                latest_status = battery_repo.get_latest_status()
                if not latest_status:
                    logger.info("배터리 상태가 없습니다. 생성합니다...")
                    # 기본 배터리 상태 생성
                    initial_status = battery_repo.create_status(
                        region_code=None,
                        soc_pct=60.0,
                        available_capacity_kwh=400.0,  # 1000kWh * (95% - 60%) / 100
                        expected_future_smp=None,  # 나중에 업데이트됨
                        forecast_hours=6,
                    )
                    logger.info(f"✅ 초기 배터리 상태 생성 완료 (ID: {initial_status.id}, SOC: {initial_status.soc_pct}%)")
                else:
                    logger.info(f"배터리 상태 이미 존재: 최신 상태 ID={latest_status.id}")
            except Exception as status_error:
                logger.error(f"❌ 배터리 상태 초기 데이터 생성 중 오류: {str(status_error)}")
                import traceback
                logger.error(traceback.format_exc())
                    
        except Exception as e:
            logger.error(f"❌ 배터리 초기 데이터 생성 중 오류 발생: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
        finally:
            if db:
                db.close()
                
    except ImportError as e:
        logger.error(f"❌ BatteryRepository import 실패, 배터리 초기 데이터 생성 건너뜀: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
    except Exception as e:
        logger.error(f"❌ 배터리 초기 데이터 생성 중 예상치 못한 오류: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
    
    return True
