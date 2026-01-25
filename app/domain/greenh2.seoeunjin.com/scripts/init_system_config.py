"""
Green H2 시스템 설정 초기화 스크립트

제주 수전해 실증 플랜트 기준으로 기본 설정값을 생성합니다.
이 스크립트는 최초 1회만 실행하면 됩니다.
"""

import sys
from pathlib import Path

# sys.path에 도메인 디렉토리 추가
current_dir = Path(__file__).parent.parent
sys.path.insert(0, str(current_dir))

from bases.greenh2_bases import SessionLocal, create_tables
from repository.h2_repository import H2Repository
import logging

# UTF-8 출력 설정 (Windows PowerShell)
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

# 로거 설정
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def init_default_config():
    """기본 시스템 설정을 생성합니다."""
    
    logger.info("=" * 80)
    logger.info("Green H2 시스템 설정 초기화")
    logger.info("=" * 80)
    
    # 1. 테이블 생성
    logger.info("\n[1단계] 테이블 생성 확인...")
    try:
        create_tables()
        logger.info("SUCCESS: 테이블 생성 완료")
    except Exception as e:
        logger.error(f"ERROR: 테이블 생성 실패: {e}")
        return
    
    # 2. 기본 설정 추가
    logger.info("\n[2단계] 기본 시스템 설정 추가...")
    
    db = SessionLocal()
    try:
        repo = H2Repository(db)
        
        # 기존 설정 확인
        existing_config = repo.get_config_by_name("jeju_demo_plant")
        
        if existing_config:
            logger.info(f"WARNING: 'jeju_demo_plant' 설정이 이미 존재합니다 (ID: {existing_config.id})")
            logger.info("기존 설정을 유지합니다.")
        else:
            # 제주 실증 플랜트 기본 설정 생성
            config = repo.create_system_config(
                config_name="jeju_demo_plant",
                region_code="KR-JJ",  # 제주
                system_limit_mw=3.3,  # 3.3MW 설비
                kg_per_mwh=18.5,  # 1MWh당 18.5kg 생산
                efficiency_pct=95.0,  # 95% 효율
                water_cost_per_kg=100.0,  # kg당 100원
                maintenance_cost_per_hour=0.0,  # 시간당 유지보수 비용
                startup_cost=50000.0,  # 기동 비용 5만원
                storage_limit_kg=10000.0,  # 최대 저장량 10톤
                description="제주 수전해 실증 플랜트 (3.3MW, 행원/동복)"
            )
            logger.info(f"SUCCESS: 기본 설정 생성 완료 (ID: {config.id})")
            logger.info(f"  - 설비 용량: {config.system_limit_mw} MW")
            logger.info(f"  - 생산 계수: {config.kg_per_mwh} kg/MWh")
            logger.info(f"  - 효율: {config.efficiency_pct}%")
            logger.info(f"  - 저장 한계: {config.storage_limit_kg} kg")
        
        # 추가 설정 예시 (10MW 대형 플랜트)
        existing_large = repo.get_config_by_name("large_plant_10mw")
        
        if not existing_large:
            config_large = repo.create_system_config(
                config_name="large_plant_10mw",
                region_code="KR-SU",  # 수도권
                system_limit_mw=10.0,  # 10MW 설비
                kg_per_mwh=18.5,
                efficiency_pct=95.0,
                water_cost_per_kg=80.0,  # 대량 생산으로 물값 절감
                maintenance_cost_per_hour=5000.0,
                startup_cost=100000.0,
                storage_limit_kg=50000.0,  # 50톤
                description="대형 상업 플랜트 (10MW)",
            )
            config_large.is_active = False  # 비활성화
            db.commit()
            logger.info(f"SUCCESS: 대형 플랜트 설정 생성 완료 (ID: {config_large.id}, 비활성)")
        
        logger.info("\n[3단계] 활성 설정 확인...")
        active_config = repo.get_active_config()
        
        if active_config:
            logger.info(f"SUCCESS: 현재 활성 설정: {active_config.config_name}")
            logger.info(f"  - Region: {active_config.region_code}")
            logger.info(f"  - 용량: {active_config.system_limit_mw} MW")
        else:
            logger.warning("WARNING: 활성화된 설정이 없습니다.")
            logger.info("jeju_demo_plant 설정을 활성화합니다...")
            if existing_config:
                existing_config.is_active = True
                db.commit()
                logger.info("SUCCESS: jeju_demo_plant 활성화 완료")
        
    except Exception as e:
        logger.error(f"ERROR: 설정 생성 실패: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()
    
    logger.info("\n" + "=" * 80)
    logger.info("초기화 완료!")
    logger.info("=" * 80)

if __name__ == "__main__":
    init_default_config()
