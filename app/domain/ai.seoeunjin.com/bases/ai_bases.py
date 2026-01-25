import os
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv
import logging
from pathlib import Path

# 로거 초기화
logger = logging.getLogger(__name__)

# 루트 디렉토리의 .env 파일 로드
root_dir = Path(__file__).parent.parent.parent.parent.parent
env_path = root_dir / '.env'

if env_path.exists():
    load_dotenv(dotenv_path=env_path)
    logger.info(f"✅ .env 파일 로드 성공: {env_path}")
else:
    load_dotenv()
    logger.warning(f"⚠️ 루트에 .env 파일을 찾을 수 없습니다: {env_path}")

DATABASE_URL = os.getenv(
    "NEON_DATABASE_URL",
    "postgresql://user:password@host.neon.tech/dbname?sslmode=require"
)

# DATABASE_URL이 기본값인지 확인
if DATABASE_URL == "postgresql://user:password@host.neon.tech/dbname?sslmode=require":
    logger.warning("⚠️ NEON_DATABASE_URL 환경 변수가 설정되지 않았습니다. 기본값을 사용합니다.")
    logger.warning("⚠️ .env 파일에 NEON_DATABASE_URL을 설정해주세요.")

# channelBinding 파라미터 제거 (psycopg2 호환성)
if DATABASE_URL and "channelBinding" in DATABASE_URL:
    from urllib.parse import urlparse, parse_qs, urlencode, urlunparse
    parsed = urlparse(DATABASE_URL)
    query_params = parse_qs(parsed.query)
    query_params.pop("channelBinding", None)
    new_query = urlencode(query_params, doseq=True)
    DATABASE_URL = urlunparse(parsed._replace(query=new_query))

logger.info(f"데이터베이스 연결 시도: {DATABASE_URL[:50]}...")

# Base 선언 (모델에서 사용)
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
    AI 도메인의 모든 테이블을 자동 생성
    SQLAlchemy DDL과 metadata를 사용하여 테이블 생성
    """
    try:
        # 모든 모델 import (순환 참조 방지를 위해 함수 내부에서 import)
        import sys
        from pathlib import Path
        import importlib
        import importlib.util
        
        current_dir = Path(__file__).parent.parent
        models_to_import = [
            ("optimization_result", "OptimizationResult"),
        ]
        
        imported_models = []
        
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
        
        # Base.metadata를 사용하여 테이블 생성
        with engine.begin() as conn:
            Base.metadata.create_all(bind=conn, checkfirst=True)
            logger.info("✅ AI 테이블 생성 DDL 실행 완료 (create_all 사용)")
        
        table_names = ", ".join([m.__tablename__ for m in imported_models])
        logger.info(f"✅ AI 테이블 자동 생성 완료: {table_names}")
        
        return True
    except Exception as e:
        logger.warning(f"⚠️ AI 테이블 자동 생성 중 오류 (이미 존재할 수 있음): {str(e)}")
        import traceback
        logger.debug(traceback.format_exc())
        return False
