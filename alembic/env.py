from logging.config import fileConfig
import sys
from pathlib import Path

from sqlalchemy import engine_from_config
from sqlalchemy import pool

from alembic import context

# 프로젝트 루트 경로 추가
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "app" / "domain" / "biochar.seoeunjin.com"))
sys.path.insert(0, str(project_root / "app" / "domain" / "ai.seoeunjin.com"))

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# 여러 도메인의 Base와 모델 import (importlib 사용)
import importlib.util

# 바이오차 도메인 Base import
biochar_bases_path = project_root / "app" / "domain" / "biochar.seoeunjin.com" / "bases" / "biochar_bases.py"
if biochar_bases_path.exists():
    spec = importlib.util.spec_from_file_location("biochar_bases", biochar_bases_path)
    biochar_bases_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(biochar_bases_module)
    BiocharBase = biochar_bases_module.Base
else:
    raise ImportError(f"biochar_bases.py를 찾을 수 없습니다: {biochar_bases_path}")

# 바이오차 모델 import (metadata에 등록되도록)
biochar_model_path = project_root / "app" / "domain" / "biochar.seoeunjin.com" / "models" / "biochar_system_config.py"
if biochar_model_path.exists():
    spec = importlib.util.spec_from_file_location("biochar_system_config", biochar_model_path)
    biochar_model_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(biochar_model_module)

# AI 도메인 Base import
ai_bases_path = project_root / "app" / "domain" / "ai.seoeunjin.com" / "bases" / "ai_bases.py"
if ai_bases_path.exists():
    spec = importlib.util.spec_from_file_location("ai_bases", ai_bases_path)
    ai_bases_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ai_bases_module)
    AIBase = ai_bases_module.Base
else:
    raise ImportError(f"ai_bases.py를 찾을 수 없습니다: {ai_bases_path}")

# AI 모델 import (metadata에 등록되도록)
ai_model_path = project_root / "app" / "domain" / "ai.seoeunjin.com" / "models" / "optimization_result.py"
if ai_model_path.exists():
    spec = importlib.util.spec_from_file_location("optimization_result", ai_model_path)
    ai_model_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ai_model_module)

# 여러 도메인의 metadata를 하나로 통합
from sqlalchemy import MetaData
target_metadata = MetaData()

# 바이오차 도메인 metadata 통합
for table in BiocharBase.metadata.tables.values():
    table.metadata = target_metadata
    target_metadata._add_table(table.name, table.schema, table)

# AI 도메인 metadata 통합
for table in AIBase.metadata.tables.values():
    table.metadata = target_metadata
    target_metadata._add_table(table.name, table.schema, table)

# 환경 변수에서 데이터베이스 URL 가져오기
import os
from dotenv import load_dotenv

# .env 파일 로드
env_path = project_root / '.env'
if env_path.exists():
    load_dotenv(dotenv_path=env_path)

# 데이터베이스 URL 설정
database_url = os.getenv("NEON_DATABASE_URL")
if database_url:
    # channelBinding 파라미터 제거
    if "channelBinding" in database_url:
        from urllib.parse import urlparse, parse_qs, urlencode, urlunparse
        parsed = urlparse(database_url)
        query_params = parse_qs(parsed.query)
        if 'channelBinding' in query_params:
            del query_params['channelBinding']
        new_query = urlencode(query_params, doseq=True)
        database_url = urlunparse((
            parsed.scheme,
            parsed.netloc,
            parsed.path,
            parsed.params,
            new_query,
            parsed.fragment
        ))
    config.set_main_option("sqlalchemy.url", database_url)

# other values from the config, defined by the needs of env.py,
# can be acquired:
# my_important_option = config.get_main_option("my_important_option")
# ... etc.


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode.

    In this scenario we need to create an Engine
    and associate a connection with the context.

    """
    # 환경 변수에서 데이터베이스 URL 가져오기 (이미 위에서 설정됨)
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection, 
            target_metadata=target_metadata,
            compare_type=True,  # 컬럼 타입 변경 감지
            compare_server_default=True,  # 기본값 변경 감지
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
