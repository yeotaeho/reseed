from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from repository.h2_repository import H2Repository
from bases.greenh2_bases import SessionLocal
from enums.region_code import RegionCode
from datetime import datetime
from typing import Optional, Dict
import logging

logger = logging.getLogger(__name__)

class H2DataScheduler:
    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self.latest_data: Optional[Dict] = None  # 프론트엔드로부터 받은 최신 데이터 저장
    
    def update_latest_data(self, region_name: str, smp_price: float, h2_price: float):
        """프론트엔드로부터 최신 데이터 업데이트"""
        self.latest_data = {
            'region_name': region_name,
            'smp_price': smp_price,
            'h2_price': h2_price,
            'updated_at': datetime.utcnow()
        }
        logger.info(f"📊 최신 수소 데이터 업데이트: region={region_name}, smp={smp_price}원/kWh, h2={h2_price}원/kg")
    
    async def save_h2_data(self):
        """10분마다 실행되는 저장 작업"""
        if not self.latest_data:
            logger.warning("⚠️ 저장할 수소 데이터가 없습니다. 프론트엔드에서 데이터를 전송해주세요.")
            return
        
        db = SessionLocal()
        try:
            repository = H2Repository(db)
            region_code = RegionCode.from_region_name(self.latest_data['region_name'])
            
            indicator = repository.create_indicator(
                region_code=region_code,
                smp_price=self.latest_data['smp_price'],
                h2_price=self.latest_data['h2_price'],
            )
            logger.info(f"✅ 수소 시장 지표 자동 저장 완료: ID {indicator.id}, region={region_code}, smp={self.latest_data['smp_price']}원/kWh, h2={self.latest_data['h2_price']}원/kg")
        except Exception as e:
            logger.error(f"❌ 수소 데이터 자동 저장 실패: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
        finally:
            db.close()
    
    def start(self):
        """스케줄러 시작"""
        self.scheduler.add_job(
            self.save_h2_data,
            trigger=IntervalTrigger(minutes=10),
            id='save_h2_data',
            replace_existing=True
        )
        self.scheduler.start()
        logger.info("✅ 수소 스케줄러 시작: 10분 간격 자동 저장")
    
    def shutdown(self):
        """스케줄러 종료"""
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("수소 스케줄러 종료")

