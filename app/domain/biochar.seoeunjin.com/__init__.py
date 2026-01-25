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

    # 1단계: 테이블 생성
    tables_created = False
    try:
        # 상대 import 시도
        from .bases.biochar_bases import create_tables, SessionLocal as ImportedSessionLocal
        tables_created = create_tables()
        SessionLocal = ImportedSessionLocal
        if tables_created:
            logger.info("✅ Biochar 테이블 생성 완료 (상대 import)")
        else:
            logger.warning("⚠️ Biochar 테이블 생성 실패 또는 이미 존재 (상대 import)")
    except ImportError:
        # 절대 import 시도 (sys.path에 경로가 추가된 경우)
        try:
            from bases.biochar_bases import create_tables, SessionLocal as ImportedSessionLocal
            tables_created = create_tables()
            SessionLocal = ImportedSessionLocal
            if tables_created:
                logger.info("✅ Biochar 테이블 생성 완료 (절대 import)")
            else:
                logger.warning("⚠️ Biochar 테이블 생성 실패 또는 이미 존재 (절대 import)")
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
                    logger.warning("⚠️ Biochar 테이블 생성 실패 또는 이미 존재 (직접 경로)")
            else:
                logger.error(f"❌ biochar_bases.py를 찾을 수 없습니다: {bases_path}")
                raise ImportError(f"biochar_bases.py를 찾을 수 없습니다: {bases_path}") from e
    
    # 테이블 생성 실패 시 초기 데이터 생성을 건너뜀
    if not tables_created:
        logger.warning("⚠️ 테이블 생성에 실패했거나 테이블이 이미 존재합니다. 초기 데이터 생성을 건너뜁니다.")
        return False
    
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