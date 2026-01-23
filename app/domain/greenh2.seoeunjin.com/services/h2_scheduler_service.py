from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from services.smp_service import download_smp_csv
import logging


logger = logging.getLogger(__name__)


class H2DataScheduler:
    """
    Green H2 도메인용 스케줄러.

    프론트엔드에서 받은 데이터를 10분마다 저장하던 로직은 모두 제거하고,
    이제는 SMP CSV를 1시간마다 다운로드하는 작업만 수행합니다.
    """

    def __init__(self):
        self.scheduler = AsyncIOScheduler()

    def start(self):
        """스케줄러 시작 (1시간 간격 SMP CSV 다운로드만 수행)"""
        self.scheduler.add_job(
            download_smp_csv,
            trigger=IntervalTrigger(hours=1),
            id="download_smp_csv",
            replace_existing=True,
        )
        self.scheduler.start()
        logger.info("✅ Green H2 스케줄러 시작: 1시간 간격 SMP CSV 다운로드")

    def shutdown(self):
        """스케줄러 종료"""
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("Green H2 스케줄러 종료")

