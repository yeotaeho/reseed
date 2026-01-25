from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from services.carbon_price import fetch_and_save_carbon_price
import logging

logger = logging.getLogger(__name__)


class CarbonDataScheduler:
    """
    Biochar 도메인용 스케줄러.

    - 1일 1회: 탄소배출권 시세 조회 및 DB 저장
    (금융위원회 API는 영업일 하루 뒤 오후 1시 이후 갱신)
    """

    def __init__(self):
        self.scheduler = AsyncIOScheduler()

    def start(self):
        """스케줄러 시작"""
        # 1일 1회 탄소배출권 시세 조회 및 저장
        # API 갱신 시간(오후 1시 이후)을 고려하여 오후 2시에 실행
        self.scheduler.add_job(
            fetch_and_save_carbon_price,
            trigger=IntervalTrigger(days=1),
            id="fetch_carbon_price",
            replace_existing=True,
        )
        
        self.scheduler.start()
        logger.info("✅ 탄소 스케줄러 시작:")
        logger.info("   - 1일 1회: 탄소배출권 시세 조회 및 DB 저장")

    def shutdown(self):
        """스케줄러 종료"""
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("탄소 스케줄러 종료")

