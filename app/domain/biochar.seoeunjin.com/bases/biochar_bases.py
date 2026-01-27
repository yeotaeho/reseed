from sqlalchemy import create_engine, DDL, event, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.schema import CreateTable
import os
import logging
from pathlib import Path
from dotenv import load_dotenv

# 로거 초기화
logger = logging.getLogger(__name__)

# 루트 디렉토리의 .env 파일 로드
# app/domain/biochar.seoeunjin.com/bases/biochar_bases.py
# -> bases -> biochar.seoeunjin.com -> domain -> app -> reseed (루트)
root_dir = Path(__file__).parent.parent.parent.parent.parent
env_path = root_dir / '.env'

if env_path.exists():
    load_dotenv(dotenv_path=env_path)
    logger.info(f"✅ .env 파일 로드 성공: {env_path}")
else:
    load_dotenv()
    logger.warning(f"⚠️ 루트에 .env 파일을 찾을 수 없습니다: {env_path}")

# NeonDB 연결 문자열
DATABASE_URL = os.getenv(
    "NEON_DATABASE_URL",
    "postgresql://user:password@host.neon.tech/dbname?sslmode=require"
)

# channelBinding 파라미터 제거 (psycopg2가 인식하지 못함)
if DATABASE_URL and "channelBinding" in DATABASE_URL:
    from urllib.parse import urlparse, parse_qs, urlencode, urlunparse
    parsed = urlparse(DATABASE_URL)
    query_params = parse_qs(parsed.query)
    
    if 'channelBinding' in query_params:
        del query_params['channelBinding']
        logger.info("⚠️ channelBinding 파라미터를 제거했습니다.")
    
    new_query = urlencode(query_params, doseq=True)
    DATABASE_URL = urlunparse((
        parsed.scheme,
        parsed.netloc,
        parsed.path,
        parsed.params,
        new_query,
        parsed.fragment
    ))

# DATABASE_URL이 기본값인지 확인
if DATABASE_URL == "postgresql://user:password@host.neon.tech/dbname?sslmode=require":
    logger.warning("⚠️ NEON_DATABASE_URL 환경 변수가 설정되지 않았습니다. 기본값을 사용합니다.")
    logger.warning("⚠️ .env 파일에 NEON_DATABASE_URL을 설정해주세요.")

logger.info(f"데이터베이스 연결 시도: {DATABASE_URL[:50]}...")

# Base 선언 (모델에서 사용)
from sqlalchemy.ext.declarative import declarative_base
Base = declarative_base()

try:
    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
        echo=False
    )
    with engine.connect() as conn:
        logger.info("✅ 데이터베이스 연결 성공")
except Exception as e:
    logger.error(f"❌ 데이터베이스 연결 실패: {str(e)}")
    raise

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    """DB 세션 생성 (의존성 주입용)"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def create_tables():
    """
    Biochar 도메인의 모든 테이블을 자동 생성
    SQLAlchemy DDL과 metadata를 사용하여 테이블 생성
    
    순환 참조를 피하기 위해 모델이 모두 import된 후에 호출해야 함
    """
    try:
        # 모든 모델 import (순환 참조 방지를 위해 함수 내부에서 import)
        models_to_import = [
            ("carbon_market_indicator", "EnvironmentalIndicator"),
            ("environmental_config", "EnvironmentalConfig"),
            ("biochar_system_config", "BiocharSystemConfig"),  # 새로 추가
        ]
        
        imported_models = []
        
        import sys
        from pathlib import Path
        import importlib
        import importlib.util
        
        current_dir = Path(__file__).parent.parent
        
        for model_file, model_class_name in models_to_import:
            model_class = None
            
            # 1. 직접 import 시도
            try:
                model_module = importlib.import_module(f"models.{model_file}")
                model_class = getattr(model_module, model_class_name)
                imported_models.append(model_class)
                logger.info(f"✅ {model_class_name} import 성공 (직접)")
            except (ImportError, AttributeError) as e:
                # 2. 직접 경로로 import
                model_path = current_dir / "models" / f"{model_file}.py"
                
                if model_path.exists():
                    try:
                        spec = importlib.util.spec_from_file_location(f"models.{model_file}", model_path)
                        model_module = importlib.util.module_from_spec(spec)
                        spec.loader.exec_module(model_module)
                        model_class = getattr(model_module, model_class_name)
                        imported_models.append(model_class)
                        logger.info(f"✅ {model_class_name} import 성공 (절대경로)")
                    except Exception as import_error:
                        logger.warning(f"⚠️ {model_class_name} import 실패 (절대경로): {str(import_error)}")
                        continue
                else:
                    logger.warning(f"⚠️ {model_file}.py를 찾을 수 없습니다: {model_path}")
                    continue
            
            if model_class is None:
                logger.warning(f"⚠️ {model_class_name} import 실패")
                continue
        
        if not imported_models:
            raise ImportError("모든 모델 import에 실패했습니다.")
        
        # 첫 번째 모델을 변수에 할당 (디버깅 로그용)
        EnvironmentalIndicator = imported_models[0]
        
        # 모델이 올바른 Base를 사용하는지 확인
        model_base = EnvironmentalIndicator.__class__.__bases__[0] if EnvironmentalIndicator.__class__.__bases__ else None
        logger.info(f"EnvironmentalIndicator의 Base: {model_base}")
        logger.info(f"현재 Base: {Base}")
        logger.info(f"Base가 같은 인스턴스인가: {model_base is Base}")
        
        # Base.metadata에 테이블이 등록되었는지 확인
        logger.info(f"Base.metadata.tables (모델 import 후): {list(Base.metadata.tables.keys())}")
        
        # 모든 모델을 Base.metadata에 등록
        for model_class in imported_models:
            if hasattr(model_class, '__table__'):
                table_name = model_class.__tablename__
                if table_name not in Base.metadata.tables:
                    logger.warning(f"Base.metadata에 {table_name} 테이블이 등록되지 않았습니다. 명시적으로 등록합니다.")
                    table = model_class.__table__
                    table.metadata = Base.metadata
                    Base.metadata._add_table(table.name, table.schema, table)
                    logger.info(f"Base.metadata에 {table_name} 테이블 등록 완료")
            else:
                logger.error(f"{model_class.__name__}에 __table__ 속성이 없습니다.")
                raise ValueError(f"{model_class.__name__} 모델이 Base를 올바르게 상속받지 않았습니다.")
        
        logger.info(f"최종 Base.metadata.tables: {list(Base.metadata.tables.keys())}")
        
        # 생성될 DDL 확인 (디버깅용)
        for model_class in imported_models:
            table = model_class.__table__
            ddl_stmt = str(CreateTable(table).compile(engine))
            logger.info(f"생성될 DDL ({model_class.__tablename__}):\n{ddl_stmt}")
        
        # 테이블 생성 전 현재 테이블 목록 확인
        with engine.connect() as conn_before:
            tables_before = conn_before.execute(
                text("""
                    SELECT table_name 
                    FROM information_schema.tables 
                    WHERE table_schema = 'public'
                    ORDER BY table_name;
                """)
            ).fetchall()
            logger.info(f"테이블 생성 전 테이블 목록: {[t[0] for t in tables_before]}")
        
        # Base.metadata를 사용하여 테이블 생성
        with engine.begin() as conn:
            Base.metadata.create_all(bind=conn, checkfirst=True)
            logger.info("✅ Biochar 테이블 생성 DDL 실행 완료 (create_all 사용)")
        
        table_names = ", ".join([m.__tablename__ for m in imported_models])
        logger.info(f"✅ Biochar 테이블 자동 생성 완료: {table_names}")
        
        # 테이블 생성 후 확인 (새로운 연결 사용)
        with engine.connect() as conn:
            # 모든 테이블 목록 확인 (디버깅용)
            all_tables = conn.execute(
                text("""
                    SELECT table_name 
                    FROM information_schema.tables 
                    WHERE table_schema = 'public'
                    ORDER BY table_name;
                """)
            )
            tables_after = [row[0] for row in all_tables.fetchall()]
            logger.info(f"테이블 생성 후 테이블 목록: {tables_after}")
            
            # 각 테이블이 제대로 생성되었는지 확인
            for model_class in imported_models:
                table_name = model_class.__tablename__
                result = conn.execute(
                    text(f"""
                        SELECT EXISTS (
                            SELECT FROM information_schema.tables 
                            WHERE table_schema = 'public' 
                            AND LOWER(table_name) = LOWER('{table_name}')
                        );
                    """)
                )
                table_exists = result.scalar()
                
                if table_exists:
                    logger.info(f"  ✓ {table_name} 테이블 확인 완료")
                    
                    # 테이블 구조 확인
                    columns_result = conn.execute(
                        text(f"""
                            SELECT column_name, data_type 
                            FROM information_schema.columns 
                            WHERE table_schema = 'public' 
                            AND LOWER(table_name) = LOWER('{table_name}')
                            ORDER BY ordinal_position;
                        """)
                    )
                    columns = columns_result.fetchall()
                    logger.info(f"  ✓ 테이블 컬럼 수: {len(columns)}")
                    for col_name, col_type in columns:
                        logger.info(f"    - {col_name}: {col_type}")
                else:
                    logger.warning(f"  ⚠️ {table_name} 테이블이 생성되지 않았습니다")
                    logger.warning(f"  현재 데이터베이스의 모든 테이블: {tables_after}")
        
        return True
    except Exception as e:
        logger.warning(f"⚠️ Biochar 테이블 자동 생성 중 오류 (이미 존재할 수 있음): {str(e)}")
        import traceback
        logger.debug(traceback.format_exc())
        return False

def get_table_ddl():
    """
    테이블 생성 DDL 문을 반환 (디버깅/로깅용)
    """
    try:
        # 여러 방법으로 import 시도
        try:
            from models.carbon_market_indicator import EnvironmentalIndicator
            from models.environmental_config import EnvironmentalConfig
        except ImportError:
            try:
                from ..models.carbon_market_indicator import EnvironmentalIndicator
                from ..models.environmental_config import EnvironmentalConfig
            except ImportError:
                import sys
                from pathlib import Path
                import importlib.util
                
                current_dir = Path(__file__).parent.parent
                
                # EnvironmentalIndicator import
                model_path = current_dir / "models" / "carbon_market_indicator.py"
                if model_path.exists():
                    spec = importlib.util.spec_from_file_location("carbon_market_indicator", model_path)
                    model_module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(model_module)
                    EnvironmentalIndicator = model_module.EnvironmentalIndicator
                else:
                    raise ImportError(f"carbon_market_indicator.py를 찾을 수 없습니다: {model_path}")
                
                # EnvironmentalConfig import
                config_path = current_dir / "models" / "environmental_config.py"
                if config_path.exists():
                    spec = importlib.util.spec_from_file_location("environmental_config", config_path)
                    config_module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(config_module)
                    EnvironmentalConfig = config_module.EnvironmentalConfig
                else:
                    raise ImportError(f"environmental_config.py를 찾을 수 없습니다: {config_path}")
        
        # 첫 번째 모델의 테이블 반환 (DDL 확인용)
        table = EnvironmentalIndicator.__table__
        ddl = CreateTable(table).compile(engine)
        return str(ddl)
    except Exception as e:
        logger.error(f"DDL 생성 실패: {str(e)}")
        return None

