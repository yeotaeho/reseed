from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from repository.carbon_repository import CarbonRepository
from bases.biochar_bases import SessionLocal
from enums.region_code import RegionCode
from datetime import datetime
from typing import Optional, Dict
import logging

logger = logging.getLogger(__name__)

class CarbonDataScheduler:
    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self.latest_data: Optional[Dict] = None  # 프론트엔드로부터 받은 최신 데이터 저장
    
    def update_latest_data(self, region_name: str, carbon_credit_price: float):
        """프론트엔드로부터 최신 데이터 업데이트"""
        self.latest_data = {
            'region_name': region_name,
            'carbon_credit_price': carbon_credit_price,
            'updated_at': datetime.utcnow()
        }
        logger.info(f"📊 최신 탄소 데이터 업데이트: region={region_name}, carbon_credit={carbon_credit_price}원/tCO2")
    
    async def save_carbon_data(self):
        """10분마다 실행되는 저장 작업"""
        if not self.latest_data:
            logger.warning("⚠️ 저장할 탄소 데이터가 없습니다. 프론트엔드에서 데이터를 전송해주세요.")
            return
        
        db = SessionLocal()
        try:
            repository = CarbonRepository(db)
            region_code = RegionCode.from_region_name(self.latest_data['region_name'])
            
            indicator = repository.create_indicator(
                region_code=region_code,
                carbon_credit_price=self.latest_data['carbon_credit_price'],
            )
            logger.info(f"✅ 탄소 시장 지표 자동 저장 완료: ID {indicator.id}, region={region_code}, carbon_credit={self.latest_data['carbon_credit_price']}원/tCO2")
        except Exception as e:
            logger.error(f"❌ 탄소 데이터 자동 저장 실패: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
        finally:
            db.close()
    
    def start(self):
        """스케줄러 시작"""
        self.scheduler.add_job(
            self.save_carbon_data,
            trigger=IntervalTrigger(minutes=10),
            id='save_carbon_data',
            replace_existing=True
        )
        self.scheduler.start()
        logger.info("✅ 탄소 스케줄러 시작: 10분 간격 자동 저장")
    
    def shutdown(self):
        """스케줄러 종료"""
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("탄소 스케줄러 종료")

