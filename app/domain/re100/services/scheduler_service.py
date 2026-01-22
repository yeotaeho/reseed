from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from repository.re100_repository import RE100Repository
from bases.re100_bases import SessionLocal
from enums.region_code import RegionCode
from datetime import datetime
from typing import Optional, Dict
import logging

logger = logging.getLogger(__name__)

class EnergyDataScheduler:
    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self.latest_data: Optional[Dict] = None  # 프론트엔드로부터 받은 최신 데이터 저장
    
    def update_latest_data(self, region_name: str, surplus_power_mw: float, predicted_duration_hours: int):
        """프론트엔드로부터 최신 데이터 업데이트"""
        self.latest_data = {
            'region_name': region_name,
            'surplus_power_mw': surplus_power_mw,
            'predicted_duration_hours': predicted_duration_hours,
            'updated_at': datetime.utcnow()
        }
        logger.info(f"📊 최신 데이터 업데이트: region={region_name}, surplus={surplus_power_mw}MW, duration={predicted_duration_hours}h")
    
    async def save_energy_data(self):
        """10분마다 실행되는 저장 작업"""
        if not self.latest_data:
            logger.warning("⚠️ 저장할 데이터가 없습니다. 프론트엔드에서 데이터를 전송해주세요.")
            return
        
        db = SessionLocal()
        try:
            repository = RE100Repository(db)
            region_code = RegionCode.from_region_name(self.latest_data['region_name'])
            surplus_duration_hours = self.latest_data['predicted_duration_hours']
            
            report = repository.create_report(
                region_code=region_code,
                surplus_power_mw=self.latest_data['surplus_power_mw'],
                surplus_duration_hours=surplus_duration_hours,
            )
            logger.info(f"✅ 자동 저장 완료: 리포트 ID {report.id}, region={region_code}, surplus={self.latest_data['surplus_power_mw']}MW, duration={surplus_duration_hours}h, energy={report.surplus_power_kwh:.2f}kWh")
        except Exception as e:
            logger.error(f"❌ 자동 저장 실패: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
        finally:
            db.close()
    
    def start(self):
        """스케줄러 시작"""
        self.scheduler.add_job(
            self.save_energy_data,
            trigger=IntervalTrigger(minutes=10),
            id='save_energy_data',
            replace_existing=True
        )
        self.scheduler.start()
        logger.info("✅ 스케줄러 시작: 10분 간격 자동 저장")
    
    def shutdown(self):
        """스케줄러 종료"""
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("스케줄러 종료")

