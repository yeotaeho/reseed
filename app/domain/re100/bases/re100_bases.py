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
# app/domain/re100.seoeunjin.com/bases/re100_bases.py
# -> bases -> re100.seoeunjin.com -> domain -> app -> reseed (루트)
root_dir = Path(__file__).parent.parent.parent.parent.parent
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

def create_tables():
    """
    RE100 도메인의 모든 테이블을 자동 생성
    SQLAlchemy DDL과 metadata를 사용하여 테이블 생성
    
    순환 참조를 피하기 위해 모델이 모두 import된 후에 호출해야 함
    """
    try:
        # 모델 import (순환 참조 방지를 위해 함수 내부에서 import)
        # 여러 방법으로 import 시도
        BatterySystemConfig = None
        BatteryStatus = None
        
        try:
            from models.renewable_energy_report import RenewableEnergyReport
            from models.solar_power import SolarPower
            from models.wind_power import WindPower
            # 배터리 모델은 선택적이므로 개별적으로 처리
            try:
                from models.battery_system_config import BatterySystemConfig
            except ImportError:
                logger.debug("battery_system_config 모델 import 실패 (첫 번째 시도), 계속 진행")
            try:
                from models.battery_status import BatteryStatus
            except ImportError:
                logger.debug("battery_status 모델 import 실패 (첫 번째 시도), 계속 진행")
        except ImportError:
            # 상대 import 시도
            try:
                from ..models.renewable_energy_report import RenewableEnergyReport
                from ..models.solar_power import SolarPower
                from ..models.wind_power import WindPower
                # 배터리 모델은 선택적이므로 개별적으로 처리
                try:
                    from ..models.battery_system_config import BatterySystemConfig
                except ImportError:
                    logger.debug("battery_system_config 모델 import 실패 (두 번째 시도), 계속 진행")
                try:
                    from ..models.battery_status import BatteryStatus
                except ImportError:
                    logger.debug("battery_status 모델 import 실패 (두 번째 시도), 계속 진행")
            except ImportError:
                # 직접 경로로 import
                import sys
                from pathlib import Path
                import importlib.util
                
                current_dir = Path(__file__).parent.parent
                
                # renewable_energy_report 모델 import
                model_path = current_dir / "models" / "renewable_energy_report.py"
                if model_path.exists():
                    spec = importlib.util.spec_from_file_location("renewable_energy_report", model_path)
                    model_module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(model_module)
                    RenewableEnergyReport = model_module.RenewableEnergyReport
                else:
                    raise ImportError(f"renewable_energy_report.py를 찾을 수 없습니다: {model_path}")
                
                # solar_power 모델 import
                solar_power_path = current_dir / "models" / "solar_power.py"
                if solar_power_path.exists():
                    spec = importlib.util.spec_from_file_location("solar_power", solar_power_path)
                    solar_module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(solar_module)
                    SolarPower = solar_module.SolarPower
                else:
                    raise ImportError(f"solar_power.py를 찾을 수 없습니다: {solar_power_path}")
                
                # wind_power 모델 import
                wind_power_path = current_dir / "models" / "wind_power.py"
                if wind_power_path.exists():
                    spec = importlib.util.spec_from_file_location("wind_power", wind_power_path)
                    wind_module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(wind_module)
                    WindPower = wind_module.WindPower
                else:
                    raise ImportError(f"wind_power.py를 찾을 수 없습니다: {wind_power_path}")
                
                # battery_system_config 모델 import (선택적)
                if BatterySystemConfig is None:
                    battery_config_path = current_dir / "models" / "battery_system_config.py"
                    if battery_config_path.exists():
                        try:
                            spec = importlib.util.spec_from_file_location("battery_system_config", battery_config_path)
                            battery_config_module = importlib.util.module_from_spec(spec)
                            spec.loader.exec_module(battery_config_module)
                            BatterySystemConfig = battery_config_module.BatterySystemConfig
                            logger.info(f"✅ BatterySystemConfig import 성공 (직접 경로)")
                        except Exception as e:
                            logger.warning(f"⚠️ battery_system_config.py import 실패: {str(e)}")
                            BatterySystemConfig = None
                    else:
                        logger.debug(f"battery_system_config.py 파일이 없습니다: {battery_config_path} (선택적 모델)")
                
                # battery_status 모델 import (선택적)
                if BatteryStatus is None:
                    battery_status_path = current_dir / "models" / "battery_status.py"
                    if battery_status_path.exists():
                        try:
                            spec = importlib.util.spec_from_file_location("battery_status", battery_status_path)
                            battery_status_module = importlib.util.module_from_spec(spec)
                            spec.loader.exec_module(battery_status_module)
                            BatteryStatus = battery_status_module.BatteryStatus
                            logger.info(f"✅ BatteryStatus import 성공 (직접 경로)")
                        except Exception as e:
                            logger.warning(f"⚠️ battery_status.py import 실패: {str(e)}")
                            BatteryStatus = None
                    else:
                        logger.debug(f"battery_status.py 파일이 없습니다: {battery_status_path} (선택적 모델)")
        
        # 모든 모델을 Base.metadata에 등록
        models_to_register = [
            (RenewableEnergyReport, 'energy_status'),
            (SolarPower, 'solar_power'),
            (WindPower, 'wind_power'),
        ]
        
        # 배터리 모델이 있으면 추가 (안전하게 체크)
        if BatterySystemConfig is not None:
            models_to_register.append((BatterySystemConfig, 'battery_system_configs'))
            logger.info("✅ BatterySystemConfig 모델을 테이블 생성 목록에 추가")
        else:
            logger.info("ℹ️ BatterySystemConfig 모델이 없어 테이블 생성을 건너뜁니다 (선택적)")
        
        if BatteryStatus is not None:
            models_to_register.append((BatteryStatus, 'battery_status'))
            logger.info("✅ BatteryStatus 모델을 테이블 생성 목록에 추가")
        else:
            logger.info("ℹ️ BatteryStatus 모델이 없어 테이블 생성을 건너뜁니다 (선택적)")
        
        logger.info(f"Base.metadata.tables (모델 import 후): {list(Base.metadata.tables.keys())}")
        
        for model_class, table_name in models_to_register:
            if hasattr(model_class, '__table__'):
                # 테이블이 Base.metadata에 등록되지 않은 경우
                if table_name not in Base.metadata.tables:
                    logger.warning(f"Base.metadata에 {table_name} 테이블이 등록되지 않았습니다. 명시적으로 등록합니다.")
                    # 테이블을 현재 Base.metadata에 등록
                    table = model_class.__table__
                    # 테이블의 metadata를 현재 Base.metadata로 변경
                    table.metadata = Base.metadata
                    Base.metadata._add_table(table.name, table.schema, table)
                    logger.info(f"Base.metadata에 {table_name} 테이블 등록 완료")
            else:
                logger.error(f"{model_class.__name__}에 __table__ 속성이 없습니다. 모델이 제대로 정의되지 않았습니다.")
                raise ValueError(f"모델 {model_class.__name__}이 Base를 올바르게 상속받지 않았습니다.")
        
        logger.info(f"최종 Base.metadata.tables: {list(Base.metadata.tables.keys())}")
        
        # 생성될 DDL 확인 (디버깅용)
        for model_class, table_name in models_to_register:
            table = model_class.__table__
            ddl_stmt = str(CreateTable(table).compile(engine))
            logger.info(f"생성될 {table_name} DDL:\n{ddl_stmt}")
        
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
            logger.info("✅ RE100 테이블 생성 DDL 실행 완료 (create_all 사용)")
        
        logger.info("✅ RE100 테이블 자동 생성 완료: energy_status")
        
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
            
            # 테이블이 제대로 생성되었는지 확인 (text() 사용)
            # PostgreSQL에서는 소문자로 저장되므로 LOWER() 사용
            result = conn.execute(
                text("""
                    SELECT EXISTS (
                        SELECT FROM information_schema.tables 
                        WHERE table_schema = 'public' 
                        AND LOWER(table_name) = LOWER('energy_status')
                    );
                """)
            )
            table_exists = result.scalar()
            
            if table_exists:
                logger.info("  ✓ energy_status 테이블 확인 완료")
                
                # 테이블 구조 확인
                columns_result = conn.execute(
                    text("""
                        SELECT column_name, data_type 
                        FROM information_schema.columns 
                        WHERE table_schema = 'public' 
                        AND LOWER(table_name) = LOWER('energy_status')
                        ORDER BY ordinal_position;
                    """)
                )
                columns = columns_result.fetchall()
                logger.info(f"  ✓ 테이블 컬럼 수: {len(columns)}")
                for col_name, col_type in columns:
                    logger.info(f"    - {col_name}: {col_type}")
            else:
                logger.warning("  ⚠️ energy_status 테이블이 생성되지 않았습니다")
                logger.warning(f"  현재 데이터베이스의 모든 테이블: {tables_after}")
                
                # 직접 테이블 존재 여부 확인 (다른 방법)
                try:
                    direct_check = conn.execute(
                        text("SELECT COUNT(*) FROM energy_status")
                    )
                    logger.info(f"  직접 쿼리 결과: {direct_check.scalar()} 행")
                except Exception as e:
                    logger.error(f"  직접 쿼리 실패 (테이블이 없음): {str(e)}")
        
        return True
    except Exception as e:
        logger.warning(f"⚠️ RE100 테이블 자동 생성 중 오류 (이미 존재할 수 있음): {str(e)}")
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
            from models.renewable_energy_report import RenewableEnergyReport
        except ImportError:
            # 상대 import 시도
            try:
                from ..models.renewable_energy_report import RenewableEnergyReport
            except ImportError:
                # 직접 경로로 import
                import sys
                from pathlib import Path
                import importlib.util
                
                current_dir = Path(__file__).parent.parent
                model_path = current_dir / "models" / "renewable_energy_report.py"
                
                if model_path.exists():
                    spec = importlib.util.spec_from_file_location("renewable_energy_report", model_path)
                    model_module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(model_module)
                    RenewableEnergyReport = model_module.RenewableEnergyReport
                else:
                    raise ImportError(f"renewable_energy_report.py를 찾을 수 없습니다: {model_path}")
        
        table = RenewableEnergyReport.__table__
        ddl = CreateTable(table).compile(engine)
        return str(ddl)
    except Exception as e:
        logger.error(f"DDL 생성 실패: {str(e)}")
        return None
