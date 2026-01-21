from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import SQLAlchemyError
import os
import logging
from pathlib import Path
from dotenv import load_dotenv

# 로거 초기화
logger = logging.getLogger(__name__)

# 루트 디렉토리의 .env 파일 로드
# re100.seoeunjin.com 폴더에서 실행되므로 상위 디렉토리(루트)로 이동
root_dir = Path(__file__).parent.parent.parent
env_path = root_dir / '.env'

if env_path.exists():
    load_dotenv(dotenv_path=env_path)
    logger.info(f"✅ .env 파일 로드 성공: {env_path}")
else:
    # .env 파일이 없으면 현재 디렉토리에서도 시도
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
    
    # channelBinding 파라미터 제거
    if 'channelBinding' in query_params:
        del query_params['channelBinding']
        logger.info("⚠️ channelBinding 파라미터를 제거했습니다.")
    
    # 쿼리 문자열 재구성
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

logger.info(f"데이터베이스 연결 시도: {DATABASE_URL[:50]}...")  # 보안을 위해 일부만 표시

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
    # 연결 테스트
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
