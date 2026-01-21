"""
데이터베이스 연결 테스트 스크립트
"""
import sys
import os
from pathlib import Path

# 루트 디렉토리를 Python 경로에 추가
root_dir = Path(__file__).parent.parent.parent
sys.path.insert(0, str(root_dir))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bases.re100_bases import DATABASE_URL, engine, SessionLocal
from models.renewable_energy_report import RenewableEnergyReport
from enums.region_code import RegionCode
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_connection():
    """데이터베이스 연결 테스트"""
    try:
        logger.info("=" * 50)
        logger.info("데이터베이스 연결 테스트 시작")
        logger.info("=" * 50)
        
        # 1. DATABASE_URL 확인
        logger.info(f"\n1. DATABASE_URL 확인:")
        if DATABASE_URL == "postgresql://user:password@host.neon.tech/dbname?sslmode=require":
            logger.error("❌ NEON_DATABASE_URL 환경 변수가 설정되지 않았습니다!")
            logger.error("   .env 파일을 생성하고 NEON_DATABASE_URL을 설정해주세요.")
            return False
        else:
            logger.info(f"   ✅ DATABASE_URL 설정됨: {DATABASE_URL[:50]}...")
        
        # 2. 연결 테스트
        logger.info(f"\n2. 데이터베이스 연결 테스트:")
        with engine.connect() as conn:
            result = conn.execute("SELECT 1")
            logger.info("   ✅ 데이터베이스 연결 성공")
        
        # 3. 테이블 존재 확인
        logger.info(f"\n3. 테이블 존재 확인:")
        db = SessionLocal()
        try:
            # 테이블이 존재하는지 확인
            result = db.execute("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = 'renewable_energy_reports'
                );
            """)
            table_exists = result.scalar()
            
            if table_exists:
                logger.info("   ✅ renewable_energy_reports 테이블 존재")
            else:
                logger.error("   ❌ renewable_energy_reports 테이블이 존재하지 않습니다!")
                logger.error("   NeonDB에서 SQL 마이그레이션을 실행해주세요.")
                return False
        finally:
            db.close()
        
        # 4. 샘플 데이터 삽입 테스트
        logger.info(f"\n4. 샘플 데이터 삽입 테스트:")
        db = SessionLocal()
        try:
            test_report = RenewableEnergyReport(
                timestamp=datetime.utcnow(),
                region_code=RegionCode.SEOUL.value,
                surplus_power_mw=150.5,
                is_curtailment_active=True,
                predicted_duration_mins=120,
            )
            db.add(test_report)
            db.commit()
            logger.info(f"   ✅ 샘플 데이터 삽입 성공 (ID: {test_report.id})")
            
            # 삽입한 데이터 삭제 (테스트용)
            db.delete(test_report)
            db.commit()
            logger.info("   ✅ 테스트 데이터 삭제 완료")
        except Exception as e:
            db.rollback()
            logger.error(f"   ❌ 데이터 삽입 실패: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            return False
        finally:
            db.close()
        
        logger.info("\n" + "=" * 50)
        logger.info("✅ 모든 테스트 통과!")
        logger.info("=" * 50)
        return True
        
    except Exception as e:
        logger.error("\n" + "=" * 50)
        logger.error(f"❌ 테스트 실패: {str(e)}")
        logger.error("=" * 50)
        import traceback
        logger.error(traceback.format_exc())
        return False

if __name__ == "__main__":
    success = test_connection()
    sys.exit(0 if success else 1)

