"""
Biochar 도메인 패키지
탄소 시장 지표 관련 기능 제공
"""
import logging
import sys
from pathlib import Path
import importlib.util
import types

logger = logging.getLogger(__name__)

def init_database():
    """
    Biochar 도메인 데이터베이스 초기화
    테이블 자동 생성 및 초기 설정 데이터 생성
    """
    SessionLocal = None
    
    # 함수 시작 부분에서 sys.path 설정
    current_dir = Path(__file__).parent
    if str(current_dir) not in sys.path:
        sys.path.insert(0, str(current_dir))

    # 1단계: 테이블 생성 및 SessionLocal 가져오기
    tables_created = False
    try:
        # 상대 import 시도
        from .bases.biochar_bases import create_tables, SessionLocal as ImportedSessionLocal
        tables_created = create_tables()
        SessionLocal = ImportedSessionLocal
        if tables_created:
            logger.info("✅ Biochar 테이블 생성 완료 (상대 import)")
        else:
            logger.info("ℹ️ Biochar 테이블이 이미 존재합니다 (상대 import)")
    except ImportError:
        # 절대 import 시도 (sys.path에 경로가 추가된 경우)
        try:
            from bases.biochar_bases import create_tables, SessionLocal as ImportedSessionLocal
            tables_created = create_tables()
            SessionLocal = ImportedSessionLocal
            if tables_created:
                logger.info("✅ Biochar 테이블 생성 완료 (절대 import)")
            else:
                logger.info("ℹ️ Biochar 테이블이 이미 존재합니다 (절대 import)")
        except ImportError as e:
            # 직접 경로로 import
            bases_path = current_dir / "bases" / "biochar_bases.py"
            
            if bases_path.exists():
                spec = importlib.util.spec_from_file_location("biochar_bases", bases_path)
                biochar_bases = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(biochar_bases)
                tables_created = biochar_bases.create_tables()
                SessionLocal = biochar_bases.SessionLocal
                if tables_created:
                    logger.info("✅ Biochar 테이블 생성 완료 (직접 경로)")
                else:
                    logger.info("ℹ️ Biochar 테이블이 이미 존재합니다 (직접 경로)")
            else:
                logger.error(f"❌ biochar_bases.py를 찾을 수 없습니다: {bases_path}")
                raise ImportError(f"biochar_bases.py를 찾을 수 없습니다: {bases_path}") from e
    
    # 테이블 생성 실패 시에도 초기 데이터 생성을 시도 (테이블이 이미 존재할 수 있음)
    # if not tables_created:
    #     logger.warning("⚠️ 테이블 생성에 실패했거나 테이블이 이미 존재합니다. 초기 데이터 생성을 건너뜁니다.")
    #     return False
    
    # 2단계: 초기 데이터 생성 (없으면 생성)
    if SessionLocal is None:
        logger.error("❌ SessionLocal을 가져올 수 없어 초기 데이터 생성을 건너뜁니다.")
        return False
    
    try:
        # Repository import 시도
        CarbonRepository = None
        try:
            # models 패키지를 sys.modules에 등록하여 상대 import 가능하게 함
            models_path = current_dir / "models"
            if "models" not in sys.modules:
                models_package = types.ModuleType("models")
                models_package.__path__ = [str(models_path)]
                sys.modules["models"] = models_package
                logger.debug("✅ 'models' 패키지를 sys.modules에 등록했습니다.")

            # 각 모델 모듈을 sys.modules에 등록
            for model_file in ["carbon_market_indicator", "environmental_config"]:
                model_path = models_path / f"{model_file}.py"
                model_module_name = f"models.{model_file}"
                if model_path.exists() and model_module_name not in sys.modules:
                    spec = importlib.util.spec_from_file_location(model_module_name, model_path)
                    model_module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(model_module)
                    sys.modules[model_module_name] = model_module
                    logger.debug(f"✅ 모델 '{model_module_name}'을 sys.modules에 등록했습니다.")
            
            from .repository.carbon_repository import CarbonRepository
        except ImportError:
            try:
                from repository.carbon_repository import CarbonRepository
            except ImportError:
                # 직접 경로로 import
                repo_path = current_dir / "repository" / "carbon_repository.py"
                
                if repo_path.exists():
                    spec = importlib.util.spec_from_file_location("repository.carbon_repository", repo_path)
                    carbon_repo_module = importlib.util.module_from_spec(spec)
                    
                    # 모듈의 __file__ 속성 설정 (import 경로 해결을 위해)
                    carbon_repo_module.__file__ = str(repo_path)
                    
                    spec.loader.exec_module(carbon_repo_module)
                    CarbonRepository = carbon_repo_module.CarbonRepository
                else:
                    raise ImportError(f"carbon_repository.py를 찾을 수 없습니다: {repo_path}")
        
        if CarbonRepository is None:
            logger.error("❌ CarbonRepository를 가져올 수 없어 초기 데이터 생성을 건너뜁니다.")
            return False
        
        logger.info("🔄 초기 데이터 생성 시작...")
        
        db = SessionLocal()
        try:
            repo = CarbonRepository(db)
            
            # 기본 환경 설정 생성 (테이블이 없으면 예외 처리)
            try:
                existing_config = repo.get_config_by_name("default_korea")
            except Exception as table_error:
                # 테이블이 아직 생성되지 않은 경우
                if "does not exist" in str(table_error) or "UndefinedTable" in str(type(table_error).__name__):
                    logger.warning(f"⚠️ 테이블이 아직 생성되지 않았습니다. 초기 데이터 생성을 건너뜁니다: {str(table_error)}")
                    return False
                else:
                    # 다른 오류는 다시 발생시킴
                    raise
            
            # 기본 환경 설정 생성
            
            if not existing_config:
                config = repo.create_config(
                    config_name="default_korea",
                    benchmark_emission_factor=9.1,
                    green_h2_subsidy=2500.0,
                    grid_emission_factor=0.45,
                    description="한국 기본 환경 지표 설정 (그레이 수소 배출량 기준, 그리드 탄소 집약도)",
                    is_active=True,
                )
                logger.info(f"✅ 기본 환경 설정 생성 완료: default_korea (ID: {config.id})")
            else:
                logger.debug(f"기본 설정 이미 존재: default_korea (ID: {existing_config.id})")
            
            # 활성 설정 확인 (없으면 기본 설정 활성화)
            active_config = repo.get_active_config()
            if not active_config:
                default_config = repo.get_config_by_name("default_korea")
                if default_config:
                    default_config.is_active = True
                    db.commit()
                    logger.info("✅ default_korea 설정 활성화 완료")
            
            # BiocharSystemConfig 초기 데이터 생성
            try:
                # BiocharRepository import 시도
                # 모델은 이미 biochar_bases.py의 create_tables()에서 로드되었으므로
                # 모델을 다시 로드하지 않고 Repository만 import합니다
                BiocharRepository = None
                
                # models 패키지 등록
                models_path = current_dir / "models"
                if "models" not in sys.modules:
                    models_package = types.ModuleType("models")
                    models_package.__path__ = [str(models_path)]
                    sys.modules["models"] = models_package
                    logger.debug("✅ models 패키지 등록 완료")
                
                # biochar_system_config 모델이 이미 로드되었는지 확인
                # biochar_bases.py의 create_tables()에서 이미 로드했으므로
                # 모델 클래스를 찾아서 sys.modules에 등록만 합니다
                biochar_model_module_name = "models.biochar_system_config"
                if biochar_model_module_name not in sys.modules:
                    try:
                        # Base.metadata에서 이미 등록된 테이블 확인
                        from bases.biochar_bases import Base
                        if "biochar_system_configs" in Base.metadata.tables:
                            # 이미 테이블이 등록되어 있으므로 모델 클래스를 찾아서 등록
                            # Base.registry에서 모델 클래스를 찾습니다
                            for mapper in Base.registry.mappers:
                                if mapper.class_.__name__ == "BiocharSystemConfig":
                                    # 모델 클래스를 찾았으므로 모듈을 생성하여 등록
                                    biochar_model_module = types.ModuleType(biochar_model_module_name)
                                    biochar_model_module.BiocharSystemConfig = mapper.class_
                                    sys.modules[biochar_model_module_name] = biochar_model_module
                                    logger.info("✅ biochar_system_config 모듈 등록 완료 (기존 모델 재사용)")
                                    break
                    except Exception as model_check_error:
                        logger.debug(f"모델 확인 중 오류 (무시): {str(model_check_error)}")
                
                try:
                    from .repository.biochar_repository import BiocharRepository
                    logger.info("✅ BiocharRepository import 성공 (상대 import)")
                except ImportError as e1:
                    logger.debug(f"상대 import 실패: {str(e1)}")
                    try:
                        from repository.biochar_repository import BiocharRepository
                        logger.info("✅ BiocharRepository import 성공 (절대 import)")
                    except ImportError as e2:
                        logger.debug(f"절대 import 실패: {str(e2)}")
                        # 직접 경로로 import
                        biochar_repo_path = current_dir / "repository" / "biochar_repository.py"
                        if biochar_repo_path.exists():
                            logger.info(f"직접 경로로 import 시도: {biochar_repo_path}")
                            
                            # repository 패키지 등록
                            repo_dir = current_dir / "repository"
                            if "repository" not in sys.modules:
                                repo_package = types.ModuleType("repository")
                                repo_package.__path__ = [str(repo_dir)]
                                sys.modules["repository"] = repo_package
                            
                            # repository 모듈을 sys.modules에 등록
                            repo_module_name = "repository.biochar_repository"
                            if repo_module_name not in sys.modules:
                                spec = importlib.util.spec_from_file_location(repo_module_name, biochar_repo_path)
                                biochar_repo_module = importlib.util.module_from_spec(spec)
                                biochar_repo_module.__file__ = str(biochar_repo_path)
                                
                                # models 모듈을 미리 등록 (Repository가 import할 수 있도록)
                                if biochar_model_module_name not in sys.modules:
                                    # Base.registry에서 모델 클래스를 찾아서 등록
                                    try:
                                        from bases.biochar_bases import Base
                                        for mapper in Base.registry.mappers:
                                            if mapper.class_.__name__ == "BiocharSystemConfig":
                                                biochar_model_module = types.ModuleType(biochar_model_module_name)
                                                biochar_model_module.BiocharSystemConfig = mapper.class_
                                                sys.modules[biochar_model_module_name] = biochar_model_module
                                                logger.info("✅ biochar_system_config 모듈 등록 완료 (기존 모델 재사용)")
                                                break
                                    except Exception as model_reg_error:
                                        logger.debug(f"모델 등록 중 오류 (무시): {str(model_reg_error)}")
                                
                                spec.loader.exec_module(biochar_repo_module)
                                sys.modules[repo_module_name] = biochar_repo_module
                                BiocharRepository = biochar_repo_module.BiocharRepository
                                logger.info("✅ BiocharRepository import 성공 (직접 경로)")
                            else:
                                # 이미 로드된 모듈 사용
                                BiocharRepository = sys.modules[repo_module_name].BiocharRepository
                                logger.info("✅ BiocharRepository import 성공 (캐시된 모듈)")
                        else:
                            logger.error(f"❌ biochar_repository.py를 찾을 수 없습니다: {biochar_repo_path}")
                
                if BiocharRepository:
                    logger.info("🔄 바이오차 시스템 설정 초기 데이터 생성 시작...")
                    biochar_repo = BiocharRepository(db)
                    
                    # 기본 바이오차 시스템 설정 생성
                    default_biochar_config = biochar_repo.get_config_by_name("default_biochar")
                    
                    if not default_biochar_config:
                        logger.info("기본 바이오차 설정이 없습니다. 생성합니다...")
                        biochar_config = biochar_repo.create_config(
                            config_name="default_biochar",
                            region_code=None,  # 전역 설정
                            conversion_rate_pct=30.0,
                            carbon_removal_factor=2.18,
                            power_assist_kwh_per_ton=50.0,
                            operating_cost_per_ton=200000.0,
                            biomass_capacity_ton_per_day=100.0,
                            biomass_type='agricultural',
                            pyrolysis_temperature=500.0,
                            residence_time_min=30.0,
                            heating_rate=10.0,
                            moisture_content_pct=15.0,
                            use_calculated_rate=True,
                            carbon_content_pct=None,
                            renewable_energy_ratio=0.5,
                            scale_category='medium',
                            hourly_capacity_kg=None,
                            operating_hours_per_day=20.0,
                            equipment_efficiency=0.90,
                            biomass_available=True,
                            description="기본 바이오차 생산 시스템 설정 (논문 기반 계산 활성화)",
                            is_active=True,
                        )
                        logger.info(f"✅ 기본 바이오차 시스템 설정 생성 완료: default_biochar (ID: {biochar_config.id})")
                    else:
                        logger.info(f"기본 바이오차 설정 이미 존재: default_biochar (ID: {default_biochar_config.id})")
                    
                    # 활성 설정 확인 (없으면 기본 설정 활성화)
                    active_biochar_config = biochar_repo.get_active_config()
                    if not active_biochar_config:
                        default_biochar_config = biochar_repo.get_config_by_name("default_biochar")
                        if default_biochar_config:
                            default_biochar_config.is_active = True
                            db.commit()
                            logger.info("✅ default_biochar 설정 활성화 완료")
                else:
                    logger.error("❌ BiocharRepository를 가져올 수 없어 바이오차 시스템 설정 생성을 건너뜁니다.")
            except Exception as biochar_error:
                logger.error(f"❌ 바이오차 시스템 설정 초기 데이터 생성 중 오류: {str(biochar_error)}")
                import traceback
                logger.error(traceback.format_exc())
                    
        except Exception as e:
            logger.error(f"❌ 초기 데이터 생성 중 오류 발생: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
        finally:
            if db:
                db.close()
                
    except ImportError as e:
        logger.error(f"❌ Repository import 실패, 초기 데이터 생성 건너뜀: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
    except Exception as e:
        logger.error(f"❌ 초기 데이터 생성 중 예상치 못한 오류: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
    
    return True