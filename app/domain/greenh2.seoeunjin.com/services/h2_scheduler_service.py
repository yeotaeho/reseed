from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from services.smp_service import fetch_and_save_smp
from services.h2_price_service import crawl_and_save_h2_prices
import logging


logger = logging.getLogger(__name__)


class H2DataScheduler:
    """
    Green H2 도메인용 스케줄러.

    - 5분마다: 수소 가격 크롤링 및 DB 저장
    - 1시간마다: SMP API 호출 및 DB 저장
    """

    def __init__(self):
        self.scheduler = AsyncIOScheduler()

    def start(self):
        """스케줄러 시작"""
        # 5분마다 수소 가격 크롤링 및 저장
        self.scheduler.add_job(
            crawl_and_save_h2_prices,
            trigger=IntervalTrigger(minutes=5),
            id="crawl_h2_prices",
            replace_existing=True,
        )
        
        # 1시간마다 SMP API 호출 및 DB 저장
        self.scheduler.add_job(
            fetch_and_save_smp,
            trigger=IntervalTrigger(hours=1),
            id="fetch_smp_api",
            replace_existing=True,
        )
        
        self.scheduler.start()
        logger.info("✅ Green H2 스케줄러 시작:")
        logger.info("   - 5분 간격: 수소 가격 크롤링 및 DB 저장")
        logger.info("   - 1시간 간격: SMP API 호출 및 DB 저장")

    def shutdown(self):
        """스케줄러 종료"""
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("Green H2 스케줄러 종료")

